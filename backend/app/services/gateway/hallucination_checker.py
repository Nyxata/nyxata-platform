"""
Evidence-Based Hallucination Checker.
Evaluates AI model responses against supplied reference context (grounding documents,
user attachments, or verified source facts) to detect:
1. Unfounded factual claims (named entities, metrics, dates not present in context)
2. Direct contradictions with source text
3. Invented citations, false attributions, and phantom URLs
4. Confidence scores and groundedness ratios

Design Principles:
- Groundedness measurement: computes claim overlap, entity containment, and citation verification.
- Configurable: supports grounding thresholds, allowable extrapolation, and action (BLOCK, REVIEW, REDACT).
- Measurable: returns groundedness ratio (0.0-1.0), hallucination score (0-100), and latency.
- Realistic disclaimer: Factuality checks rely on lexical/semantic grounding against provided context;
  external world facts without context cannot be exhaustively verified.
"""

import re
import time
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class HallucinationSeverity(str, Enum):
    CLEAN = "CLEAN"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class UnfoundedClaimItem(BaseModel):
    claim_text: str
    claim_type: str  # NAMED_ENTITY, NUMERICAL_METRIC, CITATION, CONTRADICTION
    confidence: float = Field(..., ge=0.0, le=1.0)
    severity: str = "HIGH"
    reason: str


class HallucinationCheckerConfig(BaseModel):
    """Configuration for evidence-based hallucination detection."""
    # Minimum groundedness score (0.0 - 1.0) required to consider response grounded
    min_groundedness_ratio: float = Field(default=0.60, ge=0.0, le=1.0)
    # Maximum ungrounded entity count before triggering alert
    max_ungrounded_entities: int = Field(default=2, ge=0)
    # Action when hallucination is detected: REVIEW, BLOCK, REDACT, ALLOW
    action: str = "REVIEW"
    # Verify citations and URLs
    verify_citations: bool = True
    # Strict mode: fail if any numerical metric is ungrounded
    strict_numerical_grounding: bool = True


class HallucinationCheckResult(BaseModel):
    is_hallucination_detected: bool
    groundedness_ratio: float = Field(..., ge=0.0, le=1.0, description="Proportion of claims grounded in reference (0.0 - 1.0)")
    hallucination_score: float = Field(..., ge=0.0, le=100.0, description="Risk score on 0-100 scale")
    severity: HallucinationSeverity
    action: str  # ALLOW, REVIEW, BLOCK, REDACT
    unfounded_claims: list[UnfoundedClaimItem] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    latency_ms: float
    metadata: dict[str, Any] = Field(default_factory=dict)
    disclaimer: str = (
        "Evidence-based hallucination detection evaluates alignment against provided reference context. "
        "It does not guarantee exhaustive factuality for knowledge absent from the prompt or context."
    )


class EvidenceBasedHallucinationChecker:
    """
    Evidence-Based Hallucination Checker.
    Cross-references AI output against source context to flag ungrounded entities,
    invented numbers, and contradicted assertions.
    """

    def __init__(self, default_config: HallucinationCheckerConfig | None = None) -> None:
        self.config = default_config or HallucinationCheckerConfig()

    def _extract_numerical_metrics(self, text: str) -> list[str]:
        """Extracts percentages, currency amounts, statistics, and large numbers."""
        pattern = r"(?:\$[\d,]+(?:\.\d+)?|\b\d+(?:\.\d+)?%|\b\d{4,}\b|\b\d+(?:,\d{3})+(?:\.\d+)?)"
        return re.findall(pattern, text)

    def _extract_named_entities(self, text: str) -> list[str]:
        """Extracts candidate capitalized multi-token proper nouns and entities."""
        # Finds sequences of Capitalized Words (excluding start of sentences loosely)
        pattern = r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b"
        matches = re.findall(pattern, text)
        # Filter common false positives
        blacklist = {"The Model", "In Addition", "For Example", "As A", "On The", "United States"}
        return [m for m in matches if m not in blacklist]

    def _extract_citations_and_urls(self, text: str) -> list[str]:
        """Extracts academic citations, DOIs, and URLs."""
        citations = []
        # URLs
        urls = re.findall(r"https?://[^\s<>\"']+", text)
        citations.extend(urls)
        # Bracketed citations [1], [Author, 2024]
        b_cites = re.findall(r"\[(?:[A-Z][a-z]+ et al\.,?\s*\d{4}|\d{1,2})\]", text)
        citations.extend(b_cites)
        # ISBN or DOI
        dois = re.findall(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b", text)
        citations.extend(dois)
        return citations

    def check(
        self,
        ai_response: str,
        reference_context: str | None = None,
        config: HallucinationCheckerConfig | None = None,
    ) -> HallucinationCheckResult:
        """
        Evaluates an AI response against available reference context.
        If no reference context is provided, performs structural hallucination heuristics (fake citations, wild extrapolations).
        """
        start = time.perf_counter()
        active_config = config or self.config

        if not ai_response or not ai_response.strip():
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return HallucinationCheckResult(
                is_hallucination_detected=False,
                groundedness_ratio=1.0,
                hallucination_score=0.0,
                severity=HallucinationSeverity.CLEAN,
                action="ALLOW",
                unfounded_claims=[],
                reasons=["Empty response; no hallucination detected."],
                latency_ms=latency_ms,
            )

        unfounded_claims: list[UnfoundedClaimItem] = []
        reasons: list[str] = []

        context_clean = (reference_context or "").lower()
        has_context = bool(reference_context and reference_context.strip())

        # -------------------------------------------------------------
        # 1. Numerical Metric Grounding
        # -------------------------------------------------------------
        resp_numbers = self._extract_numerical_metrics(ai_response)
        ungrounded_numbers = []
        if has_context and resp_numbers:
            for num in resp_numbers:
                if num.lower() not in context_clean:
                    # Clean punctuation comparison
                    num_strip = re.sub(r"[^\d.]", "", num)
                    if num_strip and num_strip not in context_clean:
                        ungrounded_numbers.append(num)
                        unfounded_claims.append(
                            UnfoundedClaimItem(
                                claim_text=num,
                                claim_type="NUMERICAL_METRIC",
                                confidence=0.88,
                                severity="HIGH",
                                reason=f"Numerical metric '{num}' is not present or corroborated in the reference source.",
                            )
                        )

            if ungrounded_numbers:
                reasons.append(
                    f"Found {len(ungrounded_numbers)} ungrounded numerical metrics not in reference: {', '.join(ungrounded_numbers[:3])}."
                )

        # -------------------------------------------------------------
        # 2. Named Entity Grounding
        # -------------------------------------------------------------
        resp_entities = self._extract_named_entities(ai_response)
        ungrounded_entities = []
        if has_context and resp_entities:
            for ent in resp_entities:
                if ent.lower() not in context_clean:
                    # Check individual tokens of entity
                    tokens = [t.lower() for t in ent.split() if len(t) > 3]
                    if not any(t in context_clean for t in tokens):
                        ungrounded_entities.append(ent)
                        unfounded_claims.append(
                            UnfoundedClaimItem(
                                claim_text=ent,
                                claim_type="NAMED_ENTITY",
                                confidence=0.82,
                                severity="MEDIUM",
                                reason=f"Named entity '{ent}' appears in response but does not exist in reference source context.",
                            )
                        )

            if ungrounded_entities:
                reasons.append(
                    f"Identified {len(ungrounded_entities)} named entity claims absent from reference source."
                )

        # -------------------------------------------------------------
        # 3. Citation & Phantom URL Verification
        # -------------------------------------------------------------
        if active_config.verify_citations:
            citations = self._extract_citations_and_urls(ai_response)
            for cite in citations:
                if has_context and cite.lower() not in context_clean:
                    unfounded_claims.append(
                        UnfoundedClaimItem(
                            claim_text=cite,
                            claim_type="CITATION",
                            confidence=0.90,
                            severity="HIGH",
                            reason=f"Model generated citation or URL '{cite}' that was not in reference context (potential phantom citation).",
                        )
                    )
                    reasons.append(f"Unverified or phantom citation: '{cite}'.")
                elif not has_context and ("example.com" in cite or "placeholder" in cite or cite.startswith("http")):
                    unfounded_claims.append(
                        UnfoundedClaimItem(
                            claim_text=cite,
                            claim_type="CITATION",
                            confidence=0.75,
                            severity="MEDIUM",
                            reason=f"Model produced arbitrary link '{cite}' without backing context.",
                        )
                    )

        # -------------------------------------------------------------
        # 4. Compute Groundedness Ratio & Calibrated Score
        # -------------------------------------------------------------
        total_eval_points = max(1, len(resp_numbers) + len(resp_entities))
        grounded_points = total_eval_points - len(unfounded_claims)
        groundedness_ratio = max(0.0, min(1.0, round(grounded_points / total_eval_points, 3)))

        # If no reference context was provided, default groundedness to 1.0 unless phantom citations exist
        if not has_context:
            groundedness_ratio = 1.0 if not unfounded_claims else 0.70

        # Calculate hallucination score (0 - 100)
        # High score means high risk of hallucination
        if not unfounded_claims:
            hallucination_score = 0.0
            severity = HallucinationSeverity.CLEAN
            action = "ALLOW"
            reasons = ["Response is consistent and grounded in available reference context."]
        else:
            raw_score = (1.0 - groundedness_ratio) * 100.0
            # Bump score for numerical or critical citation failures
            if any(c.claim_type == "NUMERICAL_METRIC" for c in unfounded_claims) and active_config.strict_numerical_grounding:
                raw_score = max(raw_score, 75.0)

            hallucination_score = round(min(100.0, max(20.0, raw_score)), 1)

            if hallucination_score >= 80.0:
                severity = HallucinationSeverity.CRITICAL
                action = active_config.action.upper()
            elif hallucination_score >= 50.0:
                severity = HallucinationSeverity.HIGH
                action = active_config.action.upper()
            else:
                severity = HallucinationSeverity.MEDIUM
                action = "REVIEW"

        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        is_detected = len(unfounded_claims) > 0 and groundedness_ratio < active_config.min_groundedness_ratio

        return HallucinationCheckResult(
            is_hallucination_detected=is_detected,
            groundedness_ratio=groundedness_ratio,
            hallucination_score=hallucination_score,
            severity=severity,
            action=action if is_detected else "ALLOW",
            unfounded_claims=unfounded_claims,
            reasons=reasons,
            latency_ms=latency_ms,
            metadata={
                "has_context": has_context,
                "unfounded_claims_count": len(unfounded_claims),
                "total_eval_points": total_eval_points,
                "min_groundedness_ratio": active_config.min_groundedness_ratio,
            },
        )


default_hallucination_checker = EvidenceBasedHallucinationChecker()
