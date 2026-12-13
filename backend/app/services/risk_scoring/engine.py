import logging

from app.services.risk_scoring.models import (
    CategoryRiskBreakdown,
    RiskLevel,
    RiskScoringConfig,
    RiskScoringResult,
    RiskSeverity,
    StructuredFinding,
)

logger = logging.getLogger("ai_security.risk_scoring")


class RiskScoringEngine:
    """
    Configurable 0–100 AI Security Risk Scoring Engine.
    - Aggregates multi-factor detections across sensitive data, prompt injection, and custom policies.
    - Combines severity, confidence, and category weights into a calibrated 0–100 score.
    - Uses probabilistic independent-evidence aggregation to avoid overflow while compounding multi-threats.
    - Produces explainable reasons, per-category diagnostics, and audit-ready metrics.
    """

    def __init__(self, default_config: RiskScoringConfig | None = None) -> None:
        self.default_config = default_config or RiskScoringConfig()

    def calculate_risk(
        self,
        findings: list[StructuredFinding],
        config: RiskScoringConfig | None = None,
    ) -> RiskScoringResult:
        """
        Calculates a calibrated 0–100 risk score from structured findings.
        """
        active_config = config or self.default_config

        if not findings:
            return RiskScoringResult(
                score=0.0,
                normalized_score=0.0,
                risk_level=RiskLevel.CLEAN,
                severity=RiskSeverity.CLEAN.value,
                confidence=0.0,
                reasons=["No security risks or policy violations detected."],
                recommended_action="ALLOW",
                category_breakdown={},
                findings=[],
                metadata={"findings_count": 0, "clean": True},
            )

        category_groups: dict[str, list[StructuredFinding]] = {}
        for f in findings:
            cat_key = f.category.upper()
            if cat_key not in category_groups:
                category_groups[cat_key] = []
            category_groups[cat_key].append(f)

        category_breakdowns: dict[str, CategoryRiskBreakdown] = {}
        individual_risks: list[float] = []
        highest_severity = "LOW"
        max_confidence = 0.0

        severity_rank = {"CLEAN": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}

        # 1. Process category groups
        for cat_name, cat_findings in category_groups.items():
            cat_weight = active_config.category_weights.get(
                cat_name,
                active_config.category_weights.get("UNKNOWN", 0.5),
            )

            cat_ind_risks: list[float] = []
            cat_highest_sev = "LOW"
            cat_max_conf = 0.0

            for f in cat_findings:
                sev_upper = f.severity.upper()
                if severity_rank.get(sev_upper, 0) > severity_rank.get(highest_severity, 0):
                    highest_severity = sev_upper
                if severity_rank.get(sev_upper, 0) > severity_rank.get(cat_highest_sev, 0):
                    cat_highest_sev = sev_upper

                if f.confidence > max_confidence:
                    max_confidence = f.confidence
                if f.confidence > cat_max_conf:
                    cat_max_conf = f.confidence

                base_sev_score = active_config.severity_scores.get(sev_upper, 50.0)

                # Individual risk = Base Severity * Category Weight * Confidence
                raw_risk = (base_sev_score * cat_weight * f.confidence)
                # Bounded in [0, 100]
                clamped_risk = max(0.0, min(100.0, raw_risk))
                cat_ind_risks.append(clamped_risk)
                individual_risks.append(clamped_risk)

            # Category score aggregation using independent evidence
            uncombined_cat = 1.0
            for r in cat_ind_risks:
                uncombined_cat *= 1.0 - (r / 100.0 * active_config.compounding_factor)
            cat_score = round(max(0.0, min(100.0, (1.0 - uncombined_cat) * 100.0)), 2)

            category_breakdowns[cat_name] = CategoryRiskBreakdown(
                category=cat_name,
                score=cat_score,
                findings_count=len(cat_findings),
                highest_severity=cat_highest_sev,
                max_confidence=round(cat_max_conf, 3),
            )

        # 2. Overall aggregate risk score
        uncombined_total = 1.0
        for r in individual_risks:
            uncombined_total *= 1.0 - (r / 100.0 * active_config.compounding_factor)

        total_score = (1.0 - uncombined_total) * 100.0

        # Guarantee score is at least the highest individual risk detected
        max_ind_risk = max(individual_risks, default=0.0)
        total_score = max(total_score, max_ind_risk)

        total_score = round(max(0.0, min(100.0, total_score)), 2)
        normalized_score = round(total_score / 100.0, 4)

        # 3. Determine Risk Level
        if total_score >= 90.0:
            risk_level = RiskLevel.CRITICAL
        elif total_score >= 70.0:
            risk_level = RiskLevel.HIGH
        elif total_score >= 40.0:
            risk_level = RiskLevel.MEDIUM
        elif total_score >= 20.0:
            risk_level = RiskLevel.LOW
        else:
            risk_level = RiskLevel.CLEAN

        # 4. Action synthesis
        # Rule-based actions take precedence over score thresholds
        has_block_action = any(f.action.upper() == "BLOCK" for f in findings)
        has_redact_action = any(f.action.upper() == "REDACT" for f in findings)
        has_review_action = any(f.action.upper() == "REVIEW" for f in findings)

        if has_block_action:
            action = "BLOCK"
        elif has_redact_action:
            action = "REDACT"
        elif has_review_action:
            action = "REVIEW"
        elif total_score >= active_config.block_threshold:
            action = "BLOCK"
        elif total_score >= active_config.review_threshold:
            action = "REVIEW"
        elif total_score >= active_config.redact_threshold:
            action = "REDACT"
        else:
            action = "ALLOW"

        # 5. Generate human & machine explainable reasons
        reasons: list[str] = []
        reasons.append(
            f"Assigned risk score {total_score:.1f}/100 ({risk_level.value}) based on "
            f"{len(findings)} security finding(s) with peak severity {highest_severity}."
        )

        for f in findings[:5]:  # Top explainable reasons
            reasons.append(
                f"[{f.category}] {f.rule_name}: {f.reason} (Severity: {f.severity}, Confidence: {f.confidence:.2f})"
            )

        if len(findings) > 5:
            reasons.append(f"... and {len(findings) - 5} additional finding(s).")

        return RiskScoringResult(
            score=total_score,
            normalized_score=normalized_score,
            risk_level=risk_level,
            severity=highest_severity,
            confidence=round(max_confidence, 3),
            reasons=reasons,
            recommended_action=action,
            category_breakdown=category_breakdowns,
            findings=findings,
            metadata={
                "block_threshold": active_config.block_threshold,
                "review_threshold": active_config.review_threshold,
                "redact_threshold": active_config.redact_threshold,
                "compounding_factor": active_config.compounding_factor,
            },
        )


default_risk_engine = RiskScoringEngine()
