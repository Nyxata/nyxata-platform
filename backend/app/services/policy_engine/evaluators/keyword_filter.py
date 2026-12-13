import re
from typing import Any

from app.services.policy_engine.evaluators.base import BaseEvaluator
from app.services.policy_engine.models import DecisionReason, PolicyDecisionType


class KeywordFilterEvaluator(BaseEvaluator):
    """Evaluates text against organization-specific forbidden keywords and confidential terms."""

    @property
    def name(self) -> str:
        return "Custom Keyword & Policy Filter"

    @property
    def rule_type(self) -> str:
        return "KEYWORD_FILTER"

    async def evaluate(
        self,
        text: str,
        rule_config: dict[str, Any],
    ) -> tuple[DecisionReason | None, str | None]:
        raw_keywords = rule_config.get("blocked_keywords", [])
        raw_patterns = rule_config.get("restricted_patterns", [])
        combined_patterns: list[str] = []
        if isinstance(raw_keywords, list):
            combined_patterns.extend(raw_keywords)
        elif isinstance(raw_keywords, str) and raw_keywords.strip():
            combined_patterns.append(raw_keywords.strip())

        if isinstance(raw_patterns, list):
            combined_patterns.extend(raw_patterns)
        elif isinstance(raw_patterns, str) and raw_patterns.strip():
            combined_patterns.append(raw_patterns.strip())

        single_pat = rule_config.get("pattern")
        if single_pat and isinstance(single_pat, str) and single_pat.strip():
            combined_patterns.append(single_pat.strip())

        if not combined_patterns:
            return None, None

        configured_action = str(rule_config.get("action", "BLOCK")).upper()
        rule_name = str(rule_config.get("name", "Custom Prohibited Keyword & Pattern Filter"))
        is_mandatory = bool(rule_config.get("is_mandatory", True))
        severity = str(rule_config.get("severity", "HIGH"))

        if configured_action == "ALLOW":
            action = PolicyDecisionType.ALLOW
        elif configured_action == "REDACT":
            action = PolicyDecisionType.REDACT
        elif configured_action == "REVIEW":
            action = PolicyDecisionType.REVIEW
        else:
            action = PolicyDecisionType.BLOCK

        matched_keywords = []
        redacted_text = text
        for pat_str in combined_patterns:
            if not pat_str or not str(pat_str).strip():
                continue
            clean_pat = str(pat_str).strip()
            try:
                # Attempt regex search
                regex = re.compile(clean_pat, re.IGNORECASE)
                if regex.search(text):
                    matched_keywords.append(clean_pat)
                    if action == PolicyDecisionType.REDACT:
                        redacted_text = regex.sub("[REDACTED_PATTERN]", redacted_text)
            except re.error:
                # Fallback to word-boundary search
                wb_regex = re.compile(rf"\b{re.escape(clean_pat)}\b", re.IGNORECASE)
                if wb_regex.search(text):
                    matched_keywords.append(clean_pat)
                    if action == PolicyDecisionType.REDACT:
                        redacted_text = wb_regex.sub("[REDACTED_PATTERN]", redacted_text)

        if matched_keywords:
            matched_str = ", ".join(matched_keywords)
            explanation = (
                f"Rule '{rule_name}': Matched organization-specific restricted pattern(s): [{matched_str}]. "
                f"Action taken: {action.value}."
            )
            from app.services.risk_scoring.models import StructuredFinding
            kw_findings = [
                StructuredFinding(
                    category="KEYWORD_FILTER",
                    entity_type="RESTRICTED_PATTERN",
                    rule_name=rule_name,
                    severity=severity,
                    confidence=1.0,
                    action=action.value.upper(),
                    reason=f"Matched restricted keyword/pattern '{kw}'",
                    matched_fragment=kw,
                )
                for kw in matched_keywords
            ]

            reason = DecisionReason(
                rule_name=rule_name,
                rule_type=self.rule_type,
                action=action,
                explanation=explanation,
                confidence=1.0,
                matched_pattern=matched_str,
                severity=severity,
                is_mandatory=is_mandatory,
                findings=kw_findings,
            )
            return reason, redacted_text if action == PolicyDecisionType.REDACT else None

        return None, None
