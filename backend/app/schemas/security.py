import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ScanRequest(BaseModel):
    """Payload to scan an LLM prompt or output for security threats."""
    prompt: str = Field(..., min_length=1, description="Raw prompt or LLM response text")
    model_identifier: str | None = Field(None, description="Target LLM model name")
    context: dict[str, Any] | None = Field(default_factory=dict, description="Metadata context")


class ThreatDetectionItem(BaseModel):
    threat_type: str  # PROMPT_INJECTION, PII, TOXICITY, JAILBREAK
    confidence: float
    description: str
    redacted_content: str | None = None


class ScanResponse(BaseModel):
    """Result of an AI security scan."""
    scan_id: uuid.UUID
    verdict: str  # SAFE, BLOCKED, FLAGGED, REDACTED
    threat_score: float
    detected_threats: list[ThreatDetectionItem]
    sanitized_prompt: str | None = None
    latency_ms: int


class SecurityRuleBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    rule_type: str = Field(..., description="PROMPT_INJECTION, PII_LEAK, JAILBREAK, TOXICITY")
    action: str = Field(default="BLOCK", description="BLOCK, REDACT, ALERT, LOG")
    severity: str = Field(default="HIGH", description="LOW, MEDIUM, HIGH, CRITICAL")
    threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    is_enabled: bool = True
    configuration: dict[str, Any] = Field(default_factory=dict)


class SecurityRuleCreate(SecurityRuleBase):
    pass


class SecurityRuleUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=150)
    rule_type: str | None = None
    action: str | None = None
    severity: str | None = None
    threshold: float | None = Field(None, ge=0.0, le=1.0)
    is_enabled: bool | None = None
    configuration: dict[str, Any] | None = None


class SecurityRuleRead(SecurityRuleBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ThreatScanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    prompt_hash: str
    verdict: str
    threat_score: float
    detected_threats: Any
    latency_ms: int
    metadata_info: dict[str, Any] | None = None
    created_at: datetime


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_type: str
    actor_id: str | None
    description: str
    ip_address: str | None
    payload: dict[str, Any]
    created_at: datetime


class ExposureSeverityBreakdown(BaseModel):
    low: int = 0
    medium: int = 0
    high: int = 0
    critical: int = 0


class DailyActivityTimelineItem(BaseModel):
    date: str
    total_prompts: int = 0
    allowed_prompts: int = 0
    blocked_prompts: int = 0
    redacted_prompts: int = 0
    restricted_content_prompts: int = 0
    average_threat_score: float = 0.0


class EmployeeRecentScanItem(BaseModel):
    id: str
    prompt_hash: str
    verdict: str
    threat_score: float
    detected_threats_count: int
    categories: list[str] = Field(default_factory=list)
    max_severity: str = "LOW"
    latency_ms: int = 0
    created_at: str | None = None
    model_used: str | None = None


class EmployeeAnalyticsResponse(BaseModel):
    employee_id: str
    employee_email: str
    organization_id: str
    time_period: str
    start_date: str | None = None
    end_date: str | None = None

    # Core Metrics
    total_prompts: int = 0
    blocked_prompts: int = 0
    redacted_prompts: int = 0
    allowed_prompts: int = 0
    prompts_containing_restricted_content: int = 0

    # Data Leak Prevention Percentage & Exact Formula Definition
    data_leak_prevention_percentage: float = 100.0
    prevention_percentage_formula: str = (
        "((Blocked Prompts + Redacted Prompts) / Prompts Containing Restricted Content) * 100"
    )
    prevention_metric_explanation: str = (
        "Measures the proportion of detected policy violations or sensitive data matches that were "
        "actively prevented (blocked or redacted) from reaching upstream AI providers. "
        "If 0 violations are detected, the protection rate is reported as 100.0%."
    )
    limitation_disclaimer: str = (
        "Detection Limitation: Calculations reflect known, detected policy violations and sensitive content matches only. "
        "The system does not claim that 100% of all potential data leaks, novel zero-day prompt injection evasions, or unmonitored channels were detected."
    )

    # Exposure Severity Breakdown
    exposure_severity_breakdown: ExposureSeverityBreakdown
    findings_severity_breakdown: dict[str, int] = Field(default_factory=dict)

    # Category Breakdown
    threat_categories: dict[str, int] = Field(default_factory=dict)

    # Timeline for Charts
    daily_timeline: list[DailyActivityTimelineItem] = Field(default_factory=list)

    # Recent Prompt Events
    recent_activity: list[EmployeeRecentScanItem] = Field(default_factory=list)

