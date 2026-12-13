import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ProposedRule(BaseModel):
    """
    Extracted rule candidate pending explicit administrator review and approval.
    """
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    name: str = Field(..., min_length=2, max_length=200)
    rule_type: str = Field(default="KEYWORD_FILTER", description="PROMPT_INJECTION, PII_LEAK, KEYWORD_FILTER, JAILBREAK, TOXICITY")
    action: str = Field(default="BLOCK", description="ALLOW, REDACT, BLOCK")
    severity: str = Field(default="HIGH", description="LOW, MEDIUM, HIGH, CRITICAL")
    threshold: float = Field(default=0.80, ge=0.0, le=1.0)
    restricted_patterns: list[str] = Field(default_factory=list, description="Regex or keyword prohibited expressions")
    sensitive_fields: list[str] = Field(default_factory=list, description="Target sensitive entities e.g. ssn, api_key, financial")
    description: str | None = Field(None, max_length=1000)
    source_clause: str | None = Field(None, max_length=2000, description="Original policy document text excerpt")
    status: str = Field(default="PENDING_REVIEW", description="PENDING_REVIEW, APPROVED, REJECTED")
    is_enabled: bool = True


class ProposedRuleUpdate(BaseModel):
    """Payload to modify an individual proposed rule during admin review."""
    name: str | None = Field(None, min_length=2, max_length=200)
    rule_type: str | None = None
    action: str | None = None
    severity: str | None = None
    threshold: float | None = Field(None, ge=0.0, le=1.0)
    restricted_patterns: list[str] | None = None
    sensitive_fields: list[str] | None = None
    description: str | None = None
    status: str | None = Field(None, description="PENDING_REVIEW, APPROVED, REJECTED")
    is_enabled: bool | None = None


class PolicyVersionRead(BaseModel):
    """Full representation of a policy version snapshot."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version_number: int
    name: str
    description: str | None = None
    source_filename: str
    source_type: str
    status: str
    proposed_rules: list[ProposedRule]
    activated_rules_count: int
    created_by_user_id: uuid.UUID | None = None
    organization_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    activated_at: datetime | None = None


class PolicyVersionSummary(BaseModel):
    """Compact summary of a policy version for history listings."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version_number: int
    name: str
    source_filename: str
    source_type: str
    status: str
    total_rules: int
    approved_rules: int
    rejected_rules: int
    activated_rules_count: int
    created_at: datetime
    activated_at: datetime | None = None


class PolicyActivationResponse(BaseModel):
    """Response returned after explicit administrator approval and activation."""
    version_id: uuid.UUID
    version_number: int
    status: str
    activated_rules_count: int
    active_rule_ids: list[uuid.UUID]
    message: str


class PolicyAuditLogItem(BaseModel):
    """Audit log entry capturing policy lifecycle changes."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_type: str
    actor_id: str | None = None
    description: str
    ip_address: str | None = None
    payload: dict[str, Any]
    created_at: datetime
