from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class GatewayInspectionPhase(str, Enum):
    INPUT = "input"
    ATTACHMENT = "attachment"
    OUTPUT = "output"


class GatewayFindingItem(BaseModel):
    phase: GatewayInspectionPhase = GatewayInspectionPhase.INPUT
    category: str
    rule_name: str
    confidence: float
    severity: str
    reason: str
    is_obfuscated: bool = False
    matched_fragment: str | None = None


class GatewayRequest(BaseModel):
    """Unified request model for AI Gateway."""
    prompt: str | None = None
    messages: list[dict[str, str]] | None = None
    model: str | None = "gpt-4o"
    temperature: float = 0.7
    max_tokens: int | None = 1024
    api_key: str | None = None  # Optional API key override (BYOK / Sandbox key)
    attachment_filename: str | None = None
    attachment_content: bytes | None = None
    # Optional response validation settings for this request
    response_validation: dict[str, Any] | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class GatewayResponse(BaseModel):
    """Standardized audit-ready response returned by Secure AI Gateway."""
    verdict: str  # ALLOW, REDACT, BLOCK, REVIEW
    is_blocked: bool
    explanation: str
    input_findings: list[GatewayFindingItem] = Field(default_factory=list)
    output_findings: list[GatewayFindingItem] = Field(default_factory=list)
    sanitized_prompt: str | None = None
    ai_response: str | None = None
    model_used: str
    provider_used: str
    latency_ms: int
    threat_score: float = Field(..., ge=0.0, le=100.0, description="Risk score on 0-100 scale")
    risk_level: str = "CLEAN"
    structured_data: Any | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
