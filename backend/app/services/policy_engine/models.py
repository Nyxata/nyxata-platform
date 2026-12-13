from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class PolicyDecisionType(str, Enum):
    """Structured decision outcomes returned by the policy engine."""
    ALLOW = "allow"
    REDACT = "redact"
    BLOCK = "block"
    REVIEW = "review"


class DecisionReason(BaseModel):
    """Detailed explainable reason for a policy trigger."""
    rule_name: str
    rule_type: str
    action: PolicyDecisionType
    explanation: str
    confidence: float = 0.0
    matched_pattern: str | None = None
    severity: str = "HIGH"
    is_mandatory: bool = True
    findings: list[Any] = Field(default_factory=list, description="Associated structured findings")


class PolicyEvaluationResult(BaseModel):
    """Structured, audit-ready result returned by the policy engine."""
    decision: PolicyDecisionType
    reasons: list[str] = Field(default_factory=list, description="Human-readable decision explanations")
    decision_details: list[DecisionReason] = Field(default_factory=list, description="Structured rule trigger details")
    redacted_content: str | None = Field(None, description="Sanitized text if redact decision applies")
    triggered_rules: list[str] = Field(default_factory=list, description="List of rule identifiers triggered")
    overall_risk_score: float = Field(default=0.0, ge=0.0, le=1.0)
    risk_score_100: float = Field(default=0.0, ge=0.0, le=100.0, description="Calibrated risk score on 0-100 scale")
    risk_level: str = Field(default="CLEAN", description="Risk tier: CLEAN, LOW, MEDIUM, HIGH, CRITICAL")
    severity: str = Field(default="LOW", description="Highest severity: LOW, MEDIUM, HIGH, CRITICAL")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0, description="Aggregate confidence level")
    structured_findings: list[Any] = Field(default_factory=list, description="Standardized structured findings")
    organization_id: str | None = None
    evaluation_metadata: dict[str, Any] = Field(default_factory=dict)
