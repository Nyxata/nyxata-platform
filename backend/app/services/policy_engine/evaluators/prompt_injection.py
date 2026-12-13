import logging
from typing import Any

from app.services.policy_engine.evaluators.base import BaseEvaluator
from app.services.policy_engine.models import DecisionReason, PolicyDecisionType
from app.services.prompt_injection.detector import default_injection_detector
from app.services.prompt_injection.models import ConfigurableInjectionRule, InjectionCategory

logger = logging.getLogger("ai_security.evaluators.prompt_injection")


class PromptInjectionEvaluator(BaseEvaluator):
    """
    Evaluates input prompts for adversarial prompt injection and jailbreak attempts.
    Powered by the modular probabilistic PromptInjectionDetector engine.
    Supports de-obfuscation (zero-width, leetspeak, base64, hex) and custom rules.
    """

    @property
    def name(self) -> str:
        return "Prompt Injection & Jailbreak Detector"

    @property
    def rule_type(self) -> str:
        return "PROMPT_INJECTION"

    async def evaluate(
        self,
        text: str,
        rule_config: dict[str, Any],
    ) -> tuple[DecisionReason | None, str | None]:
        # Organization-specific configurations
        threshold = float(rule_config.get("threshold", 0.75))
        review_threshold = float(rule_config.get("review_threshold", threshold * 0.7))
        configured_action = str(rule_config.get("action", "BLOCK")).lower()
        is_mandatory = bool(rule_config.get("is_mandatory", True))
        rule_name = str(rule_config.get("name", "Adversarial Prompt Injection Defense"))
        severity = str(rule_config.get("severity", "CRITICAL"))

        # Map configured action to PolicyDecisionType
        action = (
            PolicyDecisionType.BLOCK
            if configured_action == "block"
            else PolicyDecisionType.REVIEW
            if configured_action == "review"
            else PolicyDecisionType.BLOCK
        )

        # Parse any organization-configured custom injection rules
        custom_rules: list[ConfigurableInjectionRule] = []
        raw_custom = rule_config.get("custom_injection_rules", [])
        if isinstance(raw_custom, list):
            for cr in raw_custom:
                if isinstance(cr, dict) and "name" in cr:
                    try:
                        custom_rules.append(
                            ConfigurableInjectionRule(
                                name=cr["name"],
                                category=InjectionCategory.CUSTOM_HEURISTIC,
                                pattern=cr.get("pattern"),
                                keywords=cr.get("keywords", []),
                                confidence_weight=float(cr.get("confidence_weight", 0.85)),
                                severity=cr.get("severity", "HIGH"),
                                action=cr.get("action", "BLOCK"),
                                description=cr.get("description"),
                            )
                        )
                    except Exception as err:
                        logger.warning("Invalid custom injection rule in config: %s", err)

        # Execute probabilistic scan through modular detector
        scan_result = default_injection_detector.scan(
            prompt=text,
            custom_rules=custom_rules,
            block_threshold=threshold,
            review_threshold=review_threshold,
        )

        # Also evaluate semantic injection detector
        from app.services.prompt_injection.semantic_detector import (
            default_semantic_injection_detector,
        )
        semantic_res = default_semantic_injection_detector.scan(text)

        # Merge semantic findings if triggered
        if semantic_res.is_detected:
            from app.services.prompt_injection.models import InjectionFinding
            for sf in semantic_res.findings:
                scan_result.findings.append(
                    InjectionFinding(
                        category=InjectionCategory.DIRECT_OVERRIDE,
                        technique=f"Semantic Intent: {sf.category.value}",
                        confidence=sf.confidence,
                        severity=sf.severity,
                        matched_fragment=sf.matched_phrase,
                        reason=sf.reason,
                        rule_name="Semantic Intent Clustering",
                    )
                )
            # Only update score if semantic risk exceeds current score and threshold allows
            semantic_score = semantic_res.risk_score / 100.0
            if semantic_score >= threshold:
                scan_result.risk_score = max(scan_result.risk_score, semantic_score)
                scan_result.is_injection_detected = True

        if not scan_result.is_injection_detected:
            return None, None

        # Determine decision outcome based on score thresholds
        if scan_result.risk_score >= threshold:
            top_finding = scan_result.findings[0] if scan_result.findings else None
            top_technique = top_finding.technique if top_finding else "Direct instruction override"
            top_sample = top_finding.matched_fragment if top_finding else "adversarial pattern"

            explanation = (
                f"Rule '{rule_name}': Detected {top_technique} with high confidence "
                f"(score: {scan_result.risk_score:.2f} >= threshold: {threshold:.2f}). "
                f"Triggered phrase: '{top_sample}'. Note: Prompt injection detection is probabilistic."
            )
            reason = DecisionReason(
                rule_name=rule_name,
                rule_type=self.rule_type,
                action=action,
                explanation=explanation,
                confidence=scan_result.risk_score,
                matched_pattern=top_sample or top_technique,
                severity=severity,
                is_mandatory=is_mandatory,
                findings=[f.to_structured_finding() for f in scan_result.findings],
            )
            return reason, None

        elif scan_result.risk_score >= review_threshold:
            top_finding = scan_result.findings[0] if scan_result.findings else None
            top_technique = top_finding.technique if top_finding else "Ambiguous Pattern"
            top_sample = top_finding.matched_fragment if top_finding else ""

            explanation = (
                f"Rule '{rule_name}': Ambiguous adversarial pattern detected ({top_technique}) "
                f"below block threshold but above review baseline (score: {scan_result.risk_score:.2f}). "
                f"Flagged for security review."
            )
            reason = DecisionReason(
                rule_name=rule_name,
                rule_type=self.rule_type,
                action=PolicyDecisionType.REVIEW,
                explanation=explanation,
                confidence=scan_result.risk_score,
                matched_pattern=top_sample or top_technique,
                severity="MEDIUM",
                is_mandatory=False,
                findings=[f.to_structured_finding() for f in scan_result.findings],
            )
            return reason, None

        return None, None
