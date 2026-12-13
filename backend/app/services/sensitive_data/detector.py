import logging
import re

from app.services.sensitive_data.models import (
    CustomSensitivePattern,
    SanitizationResult,
    SensitiveDataFinding,
)
from app.services.sensitive_data.patterns import (
    BUILTIN_PATTERNS,
    compute_secret_sha256,
    create_safe_preview,
)

logger = logging.getLogger("ai_security.sensitive_data")


class SensitiveDataDetector:
    """
    Production-grade detection, redaction, and policy enforcement for sensitive data.
    - Scans for credentials, API tokens, emails, PII, and custom organization patterns.
    - NEVER logs or outputs raw cleartext secrets.
    - Produces clean redactions without offset drift.
    - Evaluates policy decisions: ALLOW, REDACT, or BLOCK.
    """

    def __init__(self, include_builtins: bool = True):
        self.builtin_patterns = BUILTIN_PATTERNS if include_builtins else []

    def detect(
        self,
        text: str,
        custom_patterns: list[CustomSensitivePattern] | None = None,
    ) -> list[SensitiveDataFinding]:
        """
        Scans text and returns structured finding metadata.
        No raw secret strings are included in finding models.
        """
        if not text:
            return []

        raw_matches: list[dict] = []

        # 1. Scan built-in patterns
        for pdef in self.builtin_patterns:
            for match in pdef.pattern.finditer(text):
                # If regex has capture group 1 (e.g. for extracting password/token without prefix),
                # use group 1 span; otherwise use full match span.
                if match.lastindex and match.lastindex >= 1 and match.group(1):
                    start = match.start(1)
                    end = match.end(1)
                    matched_text = match.group(1)
                else:
                    start = match.start()
                    end = match.end()
                    matched_text = match.group(0)

                if not matched_text:
                    continue

                raw_matches.append(
                    {
                        "start": start,
                        "end": end,
                        "match_start": match.start(),
                        "match_end": match.end(),
                        "category": pdef.category,
                        "entity_type": pdef.entity_type,
                        "rule_name": pdef.name,
                        "action": pdef.default_action,
                        "confidence": pdef.confidence,
                        "mask_template": pdef.mask_template,
                        "matched_text": matched_text,
                        "severity": pdef.severity,
                        "description": pdef.description,
                    }
                )

        # 2. Scan custom patterns
        if custom_patterns:
            for cp in custom_patterns:
                try:
                    compiled = re.compile(cp.pattern)
                except re.error as e:
                    logger.warning(
                        "Skipping invalid custom regex pattern '%s': %s",
                        cp.name,
                        str(e),
                    )
                    continue

                for match in compiled.finditer(text):
                    if match.lastindex and match.lastindex >= 1 and match.group(1):
                        start = match.start(1)
                        end = match.end(1)
                        matched_text = match.group(1)
                    else:
                        start = match.start()
                        end = match.end()
                        matched_text = match.group(0)

                    if not matched_text:
                        continue

                    raw_matches.append(
                        {
                            "start": start,
                            "end": end,
                            "match_start": match.start(),
                            "match_end": match.end(),
                            "category": cp.category,
                            "entity_type": f"CUSTOM_{cp.name.upper().replace(' ', '_')}",
                            "rule_name": cp.name,
                            "action": cp.action.upper(),
                            "confidence": cp.confidence,
                            "mask_template": cp.mask,
                            "matched_text": matched_text,
                            "severity": cp.severity,
                            "description": f"Custom sensitive pattern match for '{cp.name}'",
                        }
                    )

        if not raw_matches:
            return []

        # 3. Resolve overlaps: sort by start ascending, then length descending.
        # Prefer longer or non-overlapping spans.
        raw_matches.sort(key=lambda m: (m["start"], -(m["end"] - m["start"])))

        resolved_matches: list[dict] = []
        for match in raw_matches:
            # Check overlap against all already resolved matches using both value span and full match span
            overlaps = False
            for existing in resolved_matches:
                # Two spans [s1, e1) and [s2, e2) overlap if max(s1, s2) < min(e1, e2)
                span_overlap = max(match["start"], existing["start"]) < min(match["end"], existing["end"])
                full_overlap = max(match["match_start"], existing["match_start"]) < min(
                    match["match_end"], existing["match_end"]
                )
                if span_overlap or full_overlap:
                    overlaps = True
                    break

            if not overlaps:
                resolved_matches.append(match)

        # 4. Construct sanitized findings with safe preview and hash only
        findings: list[SensitiveDataFinding] = []
        for m in resolved_matches:
            secret = m["matched_text"]
            preview = create_safe_preview(secret)
            sha256 = compute_secret_sha256(secret)

            findings.append(
                SensitiveDataFinding(
                    category=m["category"],
                    entity_type=m["entity_type"],
                    start_offset=m["start"],
                    end_offset=m["end"],
                    mask_preview=preview,
                    sha256_hash=sha256,
                    confidence=m["confidence"],
                    action=m["action"],
                    rule_name=m["rule_name"],
                    severity=m.get("severity", "HIGH"),
                    reason=m.get("description") or f"Detected sensitive {m['entity_type']}",
                )
            )

            # Structured audit logging with ZERO secret leak
            logger.info(
                "Sensitive entity detected: rule='%s', entity_type='%s', span=[%d:%d], preview='%s', fingerprint='%s'",
                m["rule_name"],
                m["entity_type"],
                m["start"],
                m["end"],
                preview,
                sha256[:12],
            )

        return findings

    def redact(
        self,
        text: str,
        custom_patterns: list[CustomSensitivePattern] | None = None,
        findings: list[SensitiveDataFinding] | None = None,
    ) -> tuple[str, list[SensitiveDataFinding]]:
        """
        Redacts sensitive data from text by replacing detected spans from end to start
        to avoid index shifting.
        """
        if not text:
            return text, []

        if findings is None:
            findings = self.detect(text, custom_patterns=custom_patterns)

        if not findings:
            return text, []

        # Find replacement templates map
        template_map = {}
        for pdef in self.builtin_patterns:
            template_map[pdef.entity_type] = pdef.mask_template

        if custom_patterns:
            for cp in custom_patterns:
                entity_key = f"CUSTOM_{cp.name.upper().replace(' ', '_')}"
                template_map[entity_key] = cp.mask

        # Apply redactions in reverse order of start_offset
        sorted_findings = sorted(findings, key=lambda f: f.start_offset, reverse=True)
        redacted_chars = list(text)

        for finding in sorted_findings:
            mask = template_map.get(finding.entity_type, f"[REDACTED_{finding.entity_type}]")
            redacted_chars[finding.start_offset : finding.end_offset] = list(mask)

        redacted_text = "".join(redacted_chars)
        return redacted_text, findings

    def evaluate(
        self,
        text: str,
        custom_patterns: list[CustomSensitivePattern] | None = None,
        default_action: str = "REDACT",
    ) -> SanitizationResult:
        """
        Evaluates input text against sensitive data policies.
        Determines whether the text should be ALLOWed, REDACTed, or BLOCKed.
        """
        findings = self.detect(text, custom_patterns=custom_patterns)

        if not findings:
            return SanitizationResult(
                decision="ALLOW",
                has_sensitive_data=False,
                findings_count=0,
                findings=[],
                sanitized_text=text,
                explanation="No sensitive credentials, API keys, or PII detected.",
            )

        # Check if any finding requires a BLOCK action
        has_block_action = any(f.action == "BLOCK" for f in findings)

        if has_block_action or default_action.upper() == "BLOCK":
            # Blocking decision
            entities = ", ".join(f"{f.entity_type} ({f.mask_preview})" for f in findings)
            explanation = (
                f"Blocked: Detected {len(findings)} sensitive item(s) requiring enforcement: {entities}."
            )
            return SanitizationResult(
                decision="BLOCK",
                has_sensitive_data=True,
                findings_count=len(findings),
                findings=findings,
                sanitized_text="",  # Never return or process content when blocked
                explanation=explanation,
                metadata={"blocking_entities": [f.entity_type for f in findings if f.action == "BLOCK"]},
            )

        # Redaction decision
        sanitized_text, _ = self.redact(text, custom_patterns=custom_patterns, findings=findings)
        entities = ", ".join(f"{f.entity_type} ({f.mask_preview})" for f in findings)
        explanation = (
            f"Redacted: Safe replacement applied to {len(findings)} sensitive item(s): {entities}."
        )

        return SanitizationResult(
            decision="REDACT",
            has_sensitive_data=True,
            findings_count=len(findings),
            findings=findings,
            sanitized_text=sanitized_text,
            explanation=explanation,
        )


# Singleton detector instance for shared use
default_detector = SensitiveDataDetector()
