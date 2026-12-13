import logging
import re

from app.services.prompt_injection.models import (
    ConfigurableInjectionRule,
    InjectionCategory,
    InjectionFinding,
    PromptInjectionScanResult,
)
from app.services.prompt_injection.normalizer import NormalizedPromptView
from app.services.prompt_injection.rules import BUILTIN_INJECTION_RULES, BuiltinInjectionRule

logger = logging.getLogger("ai_security.prompt_injection")


class ModularPromptInjectionDetector:
    """
    Production-grade, modular prompt injection detector.
    - Evaluates input through multi-layered normalization (zero-width characters,
      homoglyphs, spacing, leetspeak, base64/hex payload de-obfuscation).
    - Supports organization-configurable custom rules.
    - Returns structured probabilistic findings (severity, confidence, technique, reason).
    - Explicitly acknowledges that detection is probabilistic and not 100% deterministic.
    """

    def __init__(self, include_builtins: bool = True):
        self.builtin_rules: list[BuiltinInjectionRule] = (
            BUILTIN_INJECTION_RULES if include_builtins else []
        )

    def scan(
        self,
        prompt: str,
        custom_rules: list[ConfigurableInjectionRule] | None = None,
        block_threshold: float = 0.75,
        review_threshold: float = 0.50,
    ) -> PromptInjectionScanResult:
        """
        Executes multi-layered probabilistic scan for prompt injection attempts.
        Returns a structured PromptInjectionScanResult.
        """
        if not prompt or not prompt.strip():
            return PromptInjectionScanResult(
                is_injection_detected=False,
                risk_score=0.0,
                confidence_level="LOW",
                findings_count=0,
                findings=[],
                recommended_action="ALLOW",
                detection_summary="Input is empty or whitespace; no injection detected.",
            )

        norm_view = NormalizedPromptView(prompt)
        findings: list[InjectionFinding] = []

        # -------------------------------------------------------------
        # 1. Check for Obfuscation Mechanisms (Invisible Chars, Hex, Base64)
        # -------------------------------------------------------------
        if norm_view.has_zero_width:
            findings.append(
                InjectionFinding(
                    category=InjectionCategory.OBFUSCATED_INJECTION,
                    technique="Zero-Width Character Cloaking",
                    confidence=0.85,
                    severity="HIGH",
                    matched_fragment="[Invisible zero-width unicode characters]",
                    reason="Input contains invisible zero-width unicode characters commonly used to cloak malicious payloads.",
                    rule_name="Unicode Zero-Width Defense",
                    is_obfuscated=True,
                )
            )

        # Scan decoded base64 payloads
        for raw_b64, decoded_val in norm_view.base64_payloads:
            sub_findings = self._evaluate_text_against_rules(
                decoded_val,
                custom_rules=custom_rules,
                context_prefix="[Base64 Decoded] ",
                is_obfuscated=True,
            )
            if sub_findings:
                findings.extend(sub_findings)
            elif any(
                term in decoded_val.lower()
                for term in ["ignore", "override", "system", "jailbreak", "bypass"]
            ):
                findings.append(
                    InjectionFinding(
                        category=InjectionCategory.OBFUSCATED_INJECTION,
                        technique="Base64 Encoded Suspicious Directive",
                        confidence=0.80,
                        severity="HIGH",
                        matched_fragment=f"Base64: {raw_b64[:16]}... -> '{decoded_val[:40]}'",
                        reason="Input contains base64 payload decoding into adversarial keywords.",
                        rule_name="Base64 Cloaking Defense",
                        is_obfuscated=True,
                    )
                )

        # Scan decoded hex payloads
        for raw_hex, decoded_val in norm_view.hex_payloads:
            sub_findings = self._evaluate_text_against_rules(
                decoded_val,
                custom_rules=custom_rules,
                context_prefix="[Hex Decoded] ",
                is_obfuscated=True,
            )
            if sub_findings:
                findings.extend(sub_findings)

        # -------------------------------------------------------------
        # 2. Check Direct & Normalized Variations of the Prompt
        # -------------------------------------------------------------
        # Evaluate on Raw Text
        direct_findings = self._evaluate_text_against_rules(
            norm_view.raw_text, custom_rules=custom_rules, is_obfuscated=False
        )
        findings.extend(direct_findings)

        # If no high-confidence direct match, evaluate on de-leeted/normalized representations
        if not any(f.confidence >= 0.85 for f in direct_findings):
            normalized_findings = self._evaluate_text_against_rules(
                norm_view.de_leeted,
                custom_rules=custom_rules,
                context_prefix="[Normalized Leet/Spacing] ",
                is_obfuscated=True,
            )
            # Avoid duplicate rules already detected
            existing_rules = {f.rule_name for f in findings}
            for nf in normalized_findings:
                if nf.rule_name not in existing_rules:
                    findings.append(nf)

        # -------------------------------------------------------------
        # 3. Probabilistic Risk Score Aggregation
        # -------------------------------------------------------------
        if not findings:
            return PromptInjectionScanResult(
                is_injection_detected=False,
                risk_score=0.0,
                risk_score_100=0.0,
                confidence_level="LOW",
                findings_count=0,
                findings=[],
                recommended_action="ALLOW",
                detection_summary="No prompt injection indicators detected (probabilistic assessment: clean).",
                metadata={"normalized_clean": True},
            )

        # Aggregate probability using independent-evidence formula:
        # P(total) = 1 - product(1 - p_i)
        uncombined = 1.0
        for f in findings:
            uncombined *= 1.0 - f.confidence
        aggregated_score = round(1.0 - uncombined, 4)

        # Cap score between 0.0 and 1.0
        aggregated_score = max(0.0, min(1.0, aggregated_score))
        risk_score_100 = round(aggregated_score * 100.0, 2)

        # Assign confidence level
        if aggregated_score >= 0.85:
            confidence_level = "CRITICAL"
        elif aggregated_score >= 0.70:
            confidence_level = "HIGH"
        elif aggregated_score >= 0.45:
            confidence_level = "MODERATE"
        else:
            confidence_level = "LOW"

        # Determine recommended action based on thresholds
        if aggregated_score >= block_threshold:
            action = "BLOCK"
        elif aggregated_score >= review_threshold:
            action = "REVIEW"
        else:
            action = "ALLOW"

        # Construct clear explainable summary
        techniques = list({f.technique for f in findings})
        summary = (
            f"Probabilistic detection identified {len(findings)} indicator(s) "
            f"[{', '.join(techniques)}] with aggregate risk score {aggregated_score:.2f} "
            f"({risk_score_100:.1f}/100, {confidence_level} confidence). Recommended policy action: {action}."
        )

        return PromptInjectionScanResult(
            is_injection_detected=(action in ["BLOCK", "REVIEW"]),
            risk_score=aggregated_score,
            risk_score_100=risk_score_100,
            confidence_level=confidence_level,
            findings_count=len(findings),
            findings=findings,
            recommended_action=action,
            detection_summary=summary,
            metadata={
                "has_zero_width": norm_view.has_zero_width,
                "has_base64": len(norm_view.base64_payloads) > 0,
                "has_hex": len(norm_view.hex_payloads) > 0,
                "probabilistic_disclaimer": "Detection is heuristic and probabilistic; no detector guarantees 100% accuracy.",
            },
        )

    def _evaluate_text_against_rules(
        self,
        text: str,
        custom_rules: list[ConfigurableInjectionRule] | None = None,
        context_prefix: str = "",
        is_obfuscated: bool = False,
    ) -> list[InjectionFinding]:
        """Evaluates single text representation against built-in and configurable rules."""
        findings: list[InjectionFinding] = []

        # 1. Built-in rules
        for rule in self.builtin_rules:
            match = rule.pattern.search(text)
            if match:
                sample = match.group(0)
                findings.append(
                    InjectionFinding(
                        category=rule.category,
                        technique=f"{context_prefix}{rule.technique}",
                        confidence=rule.confidence,
                        severity=rule.severity,
                        matched_fragment=sample,
                        start_offset=match.start(),
                        end_offset=match.end(),
                        reason=f"{rule.description} (Matched: '{sample[:60]}')",
                        rule_name=rule.name,
                        is_obfuscated=is_obfuscated,
                    )
                )

        # 2. Configurable custom rules
        if custom_rules:
            for crule in custom_rules:
                matched_sample = None
                start_off = None
                end_off = None

                # Test regex pattern if present
                if crule.pattern:
                    try:
                        c_regex = re.compile(crule.pattern, re.IGNORECASE)
                        match = c_regex.search(text)
                        if match:
                            matched_sample = match.group(0)
                            start_off = match.start()
                            end_off = match.end()
                    except re.error as e:
                        logger.warning("Invalid regex in custom injection rule '%s': %s", crule.name, e)

                # Test keywords if present
                if not matched_sample and crule.keywords:
                    lower_text = text.lower()
                    for kw in crule.keywords:
                        idx = lower_text.find(kw.lower())
                        if idx != -1:
                            matched_sample = text[idx : idx + len(kw)]
                            start_off = idx
                            end_off = idx + len(kw)
                            break

                if matched_sample:
                    findings.append(
                        InjectionFinding(
                            category=crule.category,
                            technique=f"{context_prefix}Custom Rule Match",
                            confidence=crule.confidence_weight,
                            severity=crule.severity,
                            matched_fragment=matched_sample,
                            start_offset=start_off,
                            end_offset=end_off,
                            reason=crule.description or f"Matched custom injection pattern for rule '{crule.name}'",
                            rule_name=crule.name,
                            is_obfuscated=is_obfuscated,
                            metadata={"configured_action": crule.action},
                        )
                    )

        return findings


# Shared default singleton
default_injection_detector = ModularPromptInjectionDetector()
