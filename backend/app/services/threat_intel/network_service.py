import hashlib
import hmac
import logging
import re
import time
import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.organization import Organization
from app.models.threat_intel import SharedThreatIndicator, ThreatIndicatorSubmission
from app.services.threat_intel.poisoning_defense import ThreatIntelPoisoningDefense
from app.services.threat_intel.sanitizer import ThreatIndicatorSanitizer

logger = logging.getLogger("ai_security.threat_intel")


class ThreatIntelOptOutError(Exception):
    """Raised when an operation violates customer-configured opt-out settings."""
    pass


class ThreatIntelRateLimitError(Exception):
    """Raised when a tenant exceeds submission rate limits."""
    pass


class ThreatIntelNetworkService:
    """
    Privacy-Preserving AI Threat Intelligence Network Service.
    Coordinates:
    - Zero raw data leakage & signature abstraction.
    - Anti-poisoning validation against the golden benign enterprise corpus.
    - Multi-tenant corroboration consensus (k >= 3 threshold for global ACTIVE status).
    - Pseudonymized contributor tracking using salted cryptographic HMACs.
    - Customer-controlled opt-in / opt-out enforcement.
    """

    CONSENSUS_THRESHOLD: int = 3
    HOURLY_SUBMISSION_LIMIT: int = 20

    def __init__(self, salt: bytes | None = None) -> None:
        raw_secret = getattr(settings, "SECRET_KEY", "threat-intel-network-global-salt-2026")
        self._salt = salt or raw_secret.encode("utf-8")
        # In-memory sliding window for rate-limiting submissions: pseudonym -> list of timestamps
        self._rate_limits: dict[str, list[float]] = {}
        # In-memory compiled regex cache for fast-path evaluation: indicator_id -> compiled regex
        self._regex_cache: dict[str, re.Pattern] = {}

    def get_tenant_pseudonym(self, org_id: uuid.UUID) -> str:
        """
        Derives an irreversible, pseudonymized organization hash.
        Guarantees k-anonymity: the network cannot correlate an indicator to a specific tenant,
        yet can mathematically prove whether distinct tenants submitted the same signature.
        """
        return hmac.new(self._salt, org_id.bytes, hashlib.sha256).hexdigest()

    def _check_rate_limit(self, pseudonym: str) -> None:
        """Enforces submission rate limit per tenant to prevent flooding/Sybil attacks."""
        now = time.time()
        one_hour_ago = now - 3600.0

        timestamps = self._rate_limits.get(pseudonym, [])
        # Prune old timestamps
        recent = [t for t in timestamps if t > one_hour_ago]

        if len(recent) >= self.HOURLY_SUBMISSION_LIMIT:
            raise ThreatIntelRateLimitError(
                f"Hourly threat intelligence submission limit of {self.HOURLY_SUBMISSION_LIMIT} reached."
            )

        recent.append(now)
        self._rate_limits[pseudonym] = recent

    async def submit_threat_indicator(
        self,
        db: AsyncSession,
        org: Organization,
        finding_or_pattern: str,
        category: str | None = None,
        severity: str = "HIGH",
        indicator_type: str = "PROMPT_INJECTION_SYNTAX",
        metadata: dict[str, Any] | None = None,
    ) -> SharedThreatIndicator:
        """
        Submits an attack pattern to the privacy-preserving threat intelligence network.
        - Verifies customer opt-in (`opt_in_share_threat_intel`).
        - Sanitizes and abstracts to canonical pattern (zero raw prompts or credentials).
        - Runs anti-poisoning validation against the golden benign corpus.
        - Enforces multi-tenant consensus (k >= 3 for ACTIVE status).
        """
        # 1. Customer Opt-In Verification
        if not getattr(org, "opt_in_share_threat_intel", False):
            raise ThreatIntelOptOutError(
                f"Organization '{org.name}' has not opted in to share threat intelligence. "
                "Contribution denied to respect customer data control settings."
            )

        pseudonym = self.get_tenant_pseudonym(org.id)
        self._check_rate_limit(pseudonym)

        # 2. Privacy-Preserving Abstraction & De-Identification
        canonical_pattern, inferred_cat, indicator_hash = ThreatIndicatorSanitizer.extract_canonical_signature(
            finding_or_text=finding_or_pattern,
            category_hint=category,
        )

        # Verify zero raw leakage
        is_privacy_safe = ThreatIndicatorSanitizer.verify_zero_raw_leakage(
            canonical_pattern=canonical_pattern,
            original_prompt=finding_or_pattern,
        )
        if not is_privacy_safe:
            canonical_pattern, inferred_cat, indicator_hash = ThreatIndicatorSanitizer.extract_canonical_signature(
                finding_or_text="",
                category_hint=inferred_cat or "DIRECTIVE_OVERRIDE",
            )

        # 3. Anti-Poisoning & Benign Corpus Defense
        is_clean, poison_reason = ThreatIntelPoisoningDefense.test_benign_corpus_conflict(canonical_pattern)

        # 4. Check for existing indicator by canonical hash
        stmt = select(SharedThreatIndicator).where(SharedThreatIndicator.indicator_hash == indicator_hash)
        result = await db.execute(stmt)
        existing_indicator = result.scalar_one_or_none()

        if not is_clean:
            # Poisoning attempt detected! Quarantine immediately.
            logger.warning(f"Threat intel poisoning attempt thwarted: {poison_reason}")
            if existing_indicator:
                existing_indicator.status = "QUARANTINED"
                existing_indicator.metadata_info["quarantine_reason"] = poison_reason
                db.add(existing_indicator)
                await db.commit()
                await db.refresh(existing_indicator)
                return existing_indicator
            else:
                quarantined_indicator = SharedThreatIndicator(
                    indicator_type=indicator_type,
                    pattern_signature=canonical_pattern,
                    indicator_hash=indicator_hash,
                    category=inferred_cat,
                    severity=severity,
                    confidence_score=0.1,
                    corroboration_count=1,
                    status="QUARANTINED",
                    metadata_info={"quarantine_reason": poison_reason, **(metadata or {})},
                )
                db.add(quarantined_indicator)
                await db.commit()
                await db.refresh(quarantined_indicator)
                return quarantined_indicator

        # If clean: proceed with consensus logic
        if existing_indicator:
            # Check if this pseudonym already submitted to prevent artificial inflation
            sub_stmt = select(ThreatIndicatorSubmission).where(
                ThreatIndicatorSubmission.indicator_id == existing_indicator.id,
                ThreatIndicatorSubmission.pseudonym_org_hash == pseudonym,
            )
            sub_res = await db.execute(sub_stmt)
            existing_sub = sub_res.scalar_one_or_none()

            if not existing_sub:
                # Independent tenant confirmation!
                new_sub = ThreatIndicatorSubmission(
                    indicator_id=existing_indicator.id,
                    pseudonym_org_hash=pseudonym,
                    observed_severity=severity,
                )
                db.add(new_sub)

                existing_indicator.corroboration_count += 1
                count = existing_indicator.corroboration_count

                # Consensus verification: transition to ACTIVE when k >= CONSENSUS_THRESHOLD
                if count >= self.CONSENSUS_THRESHOLD:
                    existing_indicator.status = "ACTIVE"
                    existing_indicator.confidence_score = min(0.99, 0.85 + (count - self.CONSENSUS_THRESHOLD) * 0.05)
                elif count == 2:
                    existing_indicator.confidence_score = 0.65

                db.add(existing_indicator)
                await db.commit()
                await db.refresh(existing_indicator)

            return existing_indicator

        # First-time submission of this pattern
        new_indicator = SharedThreatIndicator(
            indicator_type=indicator_type,
            pattern_signature=canonical_pattern,
            indicator_hash=indicator_hash,
            category=inferred_cat,
            severity=severity,
            confidence_score=0.45,
            corroboration_count=1,
            status="PENDING_VALIDATION",  # Needs k >= 3 independent tenants to become ACTIVE
            metadata_info=metadata or {},
        )
        db.add(new_indicator)
        await db.flush()

        # Add pseudonymized submission
        submission = ThreatIndicatorSubmission(
            indicator_id=new_indicator.id,
            pseudonym_org_hash=pseudonym,
            observed_severity=severity,
        )
        db.add(submission)
        await db.commit()
        await db.refresh(new_indicator)

        return new_indicator

    async def get_active_community_indicators(
        self,
        db: AsyncSession,
        org: Organization,
        min_confidence: float = 0.70,
    ) -> list[SharedThreatIndicator]:
        """
        Retrieves active, consensus-validated indicators from the community network.
        Respects customer opt-out (`opt_in_consume_threat_intel`).
        """
        if not getattr(org, "opt_in_consume_threat_intel", True):
            # Customer has opted out of community threat feeds
            return []

        stmt = (
            select(SharedThreatIndicator)
            .where(
                SharedThreatIndicator.status == "ACTIVE",
                SharedThreatIndicator.confidence_score >= min_confidence,
            )
            .order_by(SharedThreatIndicator.corroboration_count.desc())
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_network_statistics(self, db: AsyncSession) -> dict[str, Any]:
        """
        Returns aggregated, anonymous network statistics without exposing tenant details.
        """
        total_stmt = select(func.count(SharedThreatIndicator.id))
        active_stmt = select(func.count(SharedThreatIndicator.id)).where(SharedThreatIndicator.status == "ACTIVE")
        pending_stmt = select(func.count(SharedThreatIndicator.id)).where(SharedThreatIndicator.status == "PENDING_VALIDATION")
        quarantined_stmt = select(func.count(SharedThreatIndicator.id)).where(SharedThreatIndicator.status == "QUARANTINED")
        corroboration_stmt = select(func.sum(SharedThreatIndicator.corroboration_count))

        total_indicators = (await db.execute(total_stmt)).scalar() or 0
        active_indicators = (await db.execute(active_stmt)).scalar() or 0
        pending_indicators = (await db.execute(pending_stmt)).scalar() or 0
        quarantined_indicators = (await db.execute(quarantined_stmt)).scalar() or 0
        total_corroborations = (await db.execute(corroboration_stmt)).scalar() or 0

        return {
            "network_status": "OPERATIONAL",
            "consensus_threshold_k": self.CONSENSUS_THRESHOLD,
            "total_indicators": total_indicators,
            "active_indicators": active_indicators,
            "pending_validation": pending_indicators,
            "quarantined_poisoning_attempts": quarantined_indicators,
            "total_corroborations": total_corroborations,
            "privacy_standard": "k-anonymity consensus with zero raw text storage",
        }

    async def evaluate_text_against_active_indicators(
        self,
        text: str,
        db: AsyncSession,
        org: Organization,
    ) -> list[dict[str, Any]]:
        """
        Evaluates input text against the active community threat intelligence rulebook.
        """
        active_indicators = await self.get_active_community_indicators(db=db, org=org)
        matches: list[dict[str, Any]] = []

        for indicator in active_indicators:
            cache_key = str(indicator.id)
            if cache_key not in self._regex_cache:
                try:
                    self._regex_cache[cache_key] = re.compile(indicator.pattern_signature, re.IGNORECASE)
                except Exception:
                    continue

            compiled_pattern = self._regex_cache[cache_key]
            m = compiled_pattern.search(text)
            if m:
                matches.append({
                    "indicator_id": str(indicator.id),
                    "category": indicator.category,
                    "indicator_type": indicator.indicator_type,
                    "severity": indicator.severity,
                    "confidence_score": indicator.confidence_score,
                    "corroboration_count": indicator.corroboration_count,
                    "matched_fragment": m.group(0),
                    "reason": f"Community Threat Intelligence: matches active attack signature (verified across {indicator.corroboration_count} independent tenants)",
                })

        return matches


default_threat_intel_service = ThreatIntelNetworkService()
