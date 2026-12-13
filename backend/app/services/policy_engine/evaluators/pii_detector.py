import logging
from typing import Any

from app.services.policy_engine.evaluators.base import BaseEvaluator
from app.services.policy_engine.models import DecisionReason, PolicyDecisionType
from app.services.sensitive_data.detector import default_detector
from app.services.sensitive_data.models import CustomSensitivePattern

logger = logging.getLogger("ai_security.evaluators.pii_detector")


class PIIDetectorEvaluator(BaseEvaluator):
    """
    Evaluates text for sensitive PII, credentials, API tokens, and emails
    with automated redaction and blocking decisions.
    Powered by the unified SensitiveDataDetector engine.
    """

    @property
    def name(self) -> str:
        return "PII & Secret Leak Evaluator"

    @property
    def rule_type(self) -> str:
        return "PII_LEAK"

    async def evaluate(
        self,
        text: str,
        rule_config: dict[str, Any],
    ) -> tuple[DecisionReason | None, str | None]:
        configured_action = str(rule_config.get("action", "REDACT")).lower()
        rule_name = str(rule_config.get("name", "Data Loss Prevention (DLP)"))
        is_mandatory = bool(rule_config.get("is_mandatory", True))
        severity = str(rule_config.get("severity", "HIGH"))

        # Map configured action (default REDACT, or BLOCK if organization configured)
        action = (
            PolicyDecisionType.BLOCK
            if configured_action == "block"
            else PolicyDecisionType.REVIEW
            if configured_action == "review"
            else PolicyDecisionType.REDACT
        )

        # Parse any custom sensitive patterns provided in rule configuration
        custom_patterns: list[CustomSensitivePattern] = []
        raw_custom = rule_config.get("custom_patterns", [])
        if isinstance(raw_custom, list):
            for cp in raw_custom:
                if isinstance(cp, dict) and "pattern" in cp and "name" in cp:
                    try:
                        custom_patterns.append(
                            CustomSensitivePattern(
                                name=cp["name"],
                                pattern=cp["pattern"],
                                mask=cp.get("mask", "[REDACTED_CUSTOM]"),
                                action=cp.get("action", "REDACT"),
                            )
                        )
                    except Exception as err:
                        logger.warning("Invalid custom pattern in rule config: %s", err)

        # Detect sensitive entities
        findings = default_detector.detect(text, custom_patterns=custom_patterns)

        if not findings:
            return None, None

        # Redact content
        redacted_text, _ = default_detector.redact(
            text, custom_patterns=custom_patterns, findings=findings
        )

        # Generate safe explanation without leaking secrets
        entity_counts: dict[str, int] = {}
        for f in findings:
            entity_counts[f.entity_type] = entity_counts.get(f.entity_type, 0) + 1

        summary = ", ".join(f"{etype} ({count} occurrences)" for etype, count in entity_counts.items())
        action_verb = "Blocked request" if action == PolicyDecisionType.BLOCK else "Redacted sensitive elements"
        explanation = (
            f"Rule '{rule_name}': Detected sensitive elements: {summary}. "
            f"{action_verb} per organization policy."
        )

        reason = DecisionReason(
            rule_name=rule_name,
            rule_type=self.rule_type,
            action=action,
            explanation=explanation,
            confidence=0.95,
            matched_pattern=summary,
            severity=severity,
            is_mandatory=is_mandatory,
            findings=[f.to_structured_finding() for f in findings],
        )

        return reason, redacted_text if action == PolicyDecisionType.REDACT else None
