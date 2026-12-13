import logging
import time
import uuid
from typing import Any

from app.services.policy_engine.evaluators.base import BaseEvaluator
from app.services.policy_engine.evaluators.keyword_filter import KeywordFilterEvaluator
from app.services.policy_engine.evaluators.pii_detector import PIIDetectorEvaluator
from app.services.policy_engine.evaluators.prompt_injection import PromptInjectionEvaluator
from app.services.policy_engine.models import (
    DecisionReason,
    PolicyDecisionType,
    PolicyEvaluationResult,
)
from app.services.risk_scoring import (
    RiskScoringConfig,
    RiskScoringEngine,
    StructuredFinding,
    default_risk_engine,
)

logger = logging.getLogger(__name__)


class ModularPolicyEngine:
    """
    Modular AI Security Policy Engine.
    Evaluates inputs across security rules, returning structured allow, redact, block, or review decisions.
    Enforces organization-specific policies and defaults to BLOCK when mandatory checks fail.
    Integrates with the 0–100 risk scoring engine for calibrated risk assessment.
    """

    def __init__(
        self,
        evaluators: list[BaseEvaluator] | None = None,
        risk_engine: RiskScoringEngine | None = None,
    ) -> None:
        self.evaluators: list[BaseEvaluator] = evaluators or [
            PromptInjectionEvaluator(),
            PIIDetectorEvaluator(),
            KeywordFilterEvaluator(),
        ]
        self.risk_engine: RiskScoringEngine = risk_engine or default_risk_engine

    def register_evaluator(self, evaluator: BaseEvaluator) -> None:
        """Register an additional modular security evaluator."""
        self.evaluators.append(evaluator)

    async def evaluate(
        self,
        text: str,
        organization_rules: list[dict[str, Any]] | None = None,
        organization_id: uuid.UUID | str | None = None,
    ) -> PolicyEvaluationResult:
        """
        Evaluate text against active security evaluators and organization-specific rules.
        """
        start_time = time.perf_counter()

        # Build rule config map by rule_type from organization rules
        rules_by_type: dict[str, dict[str, Any]] = {}
        if organization_rules:
            for rule in organization_rules:
                rtype = rule.get("rule_type")
                if rtype:
                    rules_by_type[rtype] = rule
                    # Map rule aliases to engine evaluator types
                    if rtype in ("RESTRICTED_KEYWORD", "KEYWORD", "RESTRICTED_PATTERN"):
                        if "KEYWORD_FILTER" in rules_by_type:
                            existing = rules_by_type["KEYWORD_FILTER"]
                            merged_patterns = list(existing.get("restricted_patterns") or [])
                            if existing.get("pattern"):
                                merged_patterns.append(existing["pattern"])
                            if rule.get("pattern"):
                                merged_patterns.append(rule["pattern"])
                            if rule.get("restricted_patterns"):
                                merged_patterns.extend(rule["restricted_patterns"])
                            if rule.get("blocked_keywords"):
                                merged_patterns.extend(rule["blocked_keywords"])
                            rules_by_type["KEYWORD_FILTER"] = {
                                **existing,
                                **rule,
                                "restricted_patterns": merged_patterns,
                            }
                        else:
                            rules_by_type["KEYWORD_FILTER"] = rule
                    elif rtype in ("PII", "SENSITIVE_DATA", "DLP"):
                        rules_by_type["PII_LEAK"] = rule
                    elif rtype in ("PROMPT_INJECTION", "JAILBREAK", "INJECTION"):
                        rules_by_type["PROMPT_INJECTION"] = rule

        triggered_reasons: list[DecisionReason] = []
        redacted_content: str | None = None
        current_text = text
        mandatory_failure_occurred = False
        mandatory_failure_reasons: list[str] = []

        for evaluator in self.evaluators:
            # Check for organization-specific override or use evaluator defaults
            org_rule_config = rules_by_type.get(evaluator.rule_type, {})

            # Respect rule disabled state
            if org_rule_config.get("is_enabled") is False:
                continue

            is_mandatory = bool(org_rule_config.get("is_mandatory", True))

            try:
                reason, redacted_text = await evaluator.evaluate(current_text, org_rule_config)
                if reason:
                    triggered_reasons.append(reason)
                if redacted_text:
                    redacted_content = redacted_text
                    current_text = redacted_text

            except Exception as exc:
                logger.error(
                    "Error executing evaluator %s: %s", evaluator.name, str(exc), exc_info=True
                )
                if is_mandatory:
                    mandatory_failure_occurred = True
                    fail_msg = (
                        f"FAIL-CLOSED: Mandatory security evaluator '{evaluator.name}' encountered an error: {str(exc)}. "
                        "Defaulting to BLOCK to prevent uninspected execution."
                    )
                    mandatory_failure_reasons.append(fail_msg)

        latency_ms = int((time.perf_counter() - start_time) * 1000)

        # ---------------------------------------------------------------------
        # Structured Findings & 0–100 Risk Scoring Integration
        # ---------------------------------------------------------------------
        all_findings: list[StructuredFinding] = []
        for tr in triggered_reasons:
            if hasattr(tr, "findings") and tr.findings:
                for f in tr.findings:
                    if isinstance(f, StructuredFinding):
                        all_findings.append(f)
                    elif hasattr(f, "to_structured_finding"):
                        all_findings.append(f.to_structured_finding())
                    elif isinstance(f, dict):
                        all_findings.append(StructuredFinding(**f))
            else:
                all_findings.append(
                    StructuredFinding(
                        category=tr.rule_type,
                        entity_type=tr.rule_type,
                        rule_name=tr.rule_name,
                        severity=tr.severity,
                        confidence=tr.confidence,
                        action=tr.action.value.upper(),
                        reason=tr.explanation,
                        matched_fragment=tr.matched_pattern,
                    )
                )

        # Build custom risk configuration if organization configured risk parameters
        custom_risk_config: RiskScoringConfig | None = None
        if organization_rules:
            for rule in organization_rules:
                if "risk_scoring" in rule and isinstance(rule["risk_scoring"], dict):
                    rc = rule["risk_scoring"]
                    custom_risk_config = RiskScoringConfig(
                        block_threshold=float(rc.get("block_threshold", 75.0)),
                        review_threshold=float(rc.get("review_threshold", 50.0)),
                        redact_threshold=float(rc.get("redact_threshold", 35.0)),
                        category_weights=rc.get("category_weights") or RiskScoringConfig().category_weights,
                        severity_scores=rc.get("severity_scores") or RiskScoringConfig().severity_scores,
                    )
                    break

        risk_assessment = self.risk_engine.calculate_risk(all_findings, config=custom_risk_config)

        # ---------------------------------------------------------------------
        # Decision Synthesis & Fail-Closed Hierarchy
        # Priority: BLOCK (fail-closed) > BLOCK (rule/threshold) > REDACT > REVIEW > ALLOW
        # ---------------------------------------------------------------------

        # 1. Fail-closed: Mandatory check error or failure defaults to BLOCK
        if mandatory_failure_occurred:
            return PolicyEvaluationResult(
                decision=PolicyDecisionType.BLOCK,
                reasons=mandatory_failure_reasons,
                decision_details=[
                    DecisionReason(
                        rule_name="Mandatory Check Fail-Closed",
                        rule_type="SECURITY_ERROR",
                        action=PolicyDecisionType.BLOCK,
                        explanation=r,
                        confidence=1.0,
                        severity="CRITICAL",
                        is_mandatory=True,
                    )
                    for r in mandatory_failure_reasons
                ],
                redacted_content=None,
                triggered_rules=["MANDATORY_FAIL_CLOSED"],
                overall_risk_score=1.0,
                risk_score_100=100.0,
                risk_level="CRITICAL",
                severity="CRITICAL",
                confidence=1.0,
                structured_findings=[],
                organization_id=str(organization_id) if organization_id else None,
                evaluation_metadata={"latency_ms": latency_ms, "fail_closed": True},
            )

        # 2. Rule-driven Decision Priority (Configured evaluator rules take precedence)
        has_block = any(r.action == PolicyDecisionType.BLOCK for r in triggered_reasons)
        has_redact = any(r.action == PolicyDecisionType.REDACT for r in triggered_reasons)
        has_review = any(r.action == PolicyDecisionType.REVIEW for r in triggered_reasons)

        if has_block:
            final_decision = PolicyDecisionType.BLOCK
            redacted_content = None  # Dropped when blocked
        elif has_redact:
            final_decision = PolicyDecisionType.REDACT
        elif has_review:
            final_decision = PolicyDecisionType.REVIEW
        elif risk_assessment.recommended_action == "BLOCK":
            final_decision = PolicyDecisionType.BLOCK
            redacted_content = None
        elif risk_assessment.recommended_action == "REVIEW":
            final_decision = PolicyDecisionType.REVIEW
        else:
            final_decision = PolicyDecisionType.ALLOW

        # Explainable reasons
        if triggered_reasons:
            reasons = [r.explanation for r in triggered_reasons]
            triggered_rule_names = [r.rule_name for r in triggered_reasons]
            peak_conf = max((r.confidence for r in triggered_reasons), default=0.0)
            overall_risk = max(risk_assessment.normalized_score, peak_conf)
            final_score_100 = max(risk_assessment.score, round(overall_risk * 100.0, 2))
        else:
            final_decision = PolicyDecisionType.ALLOW
            reasons = ["All mandatory security checks passed. Request allowed for inference."]
            triggered_rule_names = []
            overall_risk = 0.0
            final_score_100 = 0.0

        return PolicyEvaluationResult(
            decision=final_decision,
            reasons=reasons,
            decision_details=triggered_reasons,
            redacted_content=redacted_content,
            triggered_rules=triggered_rule_names,
            overall_risk_score=overall_risk,
            risk_score_100=final_score_100,
            risk_level=risk_assessment.risk_level.value,
            severity=risk_assessment.severity,
            confidence=risk_assessment.confidence,
            structured_findings=all_findings,
            organization_id=str(organization_id) if organization_id else None,
            evaluation_metadata={
                "latency_ms": latency_ms,
                "evaluators_run": len(self.evaluators),
                "risk_scoring": risk_assessment.model_dump(),
            },
        )
