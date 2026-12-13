from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class RiskSeverity(str, Enum):
    CLEAN = "CLEAN"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class RiskLevel(str, Enum):
    CLEAN = "CLEAN"        # 0 - 19
    LOW = "LOW"            # 20 - 39
    MEDIUM = "MEDIUM"      # 40 - 69
    HIGH = "HIGH"          # 70 - 89
    CRITICAL = "CRITICAL"  # 90 - 100


class StructuredFinding(BaseModel):
    """
    Standardized, audit-ready structured finding returned by any security detector.
    Never exposes raw unredacted secret cleartext.
    """
    category: str  # e.g., 'PROMPT_INJECTION', 'CREDENTIAL', 'API_KEY', 'PII', 'KEYWORD_FILTER'
    entity_type: str  # e.g., 'AWS_ACCESS_KEY', 'DIRECT_INSTRUCTION_OVERRIDE', 'SSN'
    rule_name: str
    severity: str = "HIGH"  # LOW, MEDIUM, HIGH, CRITICAL
    confidence: float = Field(..., ge=0.0, le=1.0)
    action: str = "BLOCK"  # ALLOW, REDACT, REVIEW, BLOCK
    reason: str  # Clear, explainable explanation
    matched_fragment: str | None = None  # Safe masked preview or non-secret excerpt
    start_offset: int | None = None
    end_offset: int | None = None
    is_obfuscated: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)


class CategoryRiskBreakdown(BaseModel):
    """Per-category sub-score and diagnostics for explainability."""
    category: str
    score: float = Field(..., ge=0.0, le=100.0)
    findings_count: int
    highest_severity: str
    max_confidence: float


class RiskScoringConfig(BaseModel):
    """
    Configurable parameters for the 0–100 risk scoring engine.
    Supports organization-specific fine-tuning of thresholds and category weights.
    """
    # Base weight by category (0.0 - 1.0)
    category_weights: dict[str, float] = Field(
        default_factory=lambda: {
            "PROMPT_INJECTION": 1.0,
            "CREDENTIAL": 1.0,
            "API_KEY": 0.95,
            "PII": 0.85,
            "KEYWORD_FILTER": 0.75,
            "CUSTOM": 0.80,
            "CUSTOM_POLICY": 0.80,
            "MALWARE": 1.0,
            "UNKNOWN": 0.50,
        }
    )

    # Base points associated with each severity level (out of 100)
    severity_scores: dict[str, float] = Field(
        default_factory=lambda: {
            "CRITICAL": 95.0,
            "HIGH": 75.0,
            "MEDIUM": 45.0,
            "LOW": 20.0,
            "CLEAN": 0.0,
        }
    )

    # Action thresholds (0-100 scale)
    block_threshold: float = Field(default=75.0, ge=0.0, le=100.0)
    review_threshold: float = Field(default=50.0, ge=0.0, le=100.0)
    redact_threshold: float = Field(default=35.0, ge=0.0, le=100.0)

    # Multi-finding compounding dampener to prevent non-linear overflow
    compounding_factor: float = Field(default=0.85, ge=0.1, le=1.0)


class RiskScoringResult(BaseModel):
    """
    Comprehensive result from the 0–100 risk scoring engine.
    Exposes granular metrics, explainable reasons, severity, and recommended actions.
    """
    score: float = Field(..., ge=0.0, le=100.0, description="Risk score on a 0–100 scale")
    normalized_score: float = Field(..., ge=0.0, le=1.0, description="Risk score normalized to 0.0–1.0")
    risk_level: RiskLevel
    severity: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    reasons: list[str]
    recommended_action: str  # ALLOW, REDACT, REVIEW, BLOCK
    category_breakdown: dict[str, CategoryRiskBreakdown]
    findings: list[StructuredFinding]
    metadata: dict[str, Any] = Field(default_factory=dict)
