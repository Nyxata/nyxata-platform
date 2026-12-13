from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class SensitivityCategory(str, Enum):
    CREDENTIAL = "credential"
    API_KEY = "api_key"
    EMAIL = "email"
    PII = "pii"
    CUSTOM = "custom"


class SensitiveDataFinding(BaseModel):
    """
    Structured metadata representing a detected sensitive entity.
    IMPORTANT: NEVER contains raw secrets. Only stores safe preview and hash.
    """
    category: SensitivityCategory
    entity_type: str  # e.g., 'AWS_ACCESS_KEY', 'OPENAI_API_KEY', 'EMAIL', 'DB_PASSWORD'
    start_offset: int
    end_offset: int
    mask_preview: str  # Safe preview, e.g. 'AKIA...1234' or '***'
    sha256_hash: str  # Cryptographic fingerprint to correlate without storing raw cleartext
    confidence: float = 1.0
    action: str = "REDACT"  # REDACT or BLOCK
    rule_name: str
    severity: str = "HIGH"  # LOW, MEDIUM, HIGH, CRITICAL
    reason: str = ""

    def to_structured_finding(self) -> Any:
        from app.services.risk_scoring.models import StructuredFinding
        return StructuredFinding(
            category=self.category.value if hasattr(self.category, "value") else str(self.category),
            entity_type=self.entity_type,
            rule_name=self.rule_name,
            severity=self.severity,
            confidence=self.confidence,
            action=self.action,
            reason=self.reason or f"Detected sensitive {self.entity_type} ({self.mask_preview})",
            matched_fragment=self.mask_preview,
            start_offset=self.start_offset,
            end_offset=self.end_offset,
            metadata={"sha256_hash": self.sha256_hash},
        )


class CustomSensitivePattern(BaseModel):
    """Organization-configurable sensitive pattern definition."""
    name: str = Field(..., min_length=2, max_length=100)
    pattern: str = Field(..., min_length=1, description="Valid Python regular expression")
    category: SensitivityCategory = SensitivityCategory.CUSTOM
    mask: str = "[REDACTED_CUSTOM]"
    action: str = "REDACT"  # REDACT or BLOCK
    severity: str = "HIGH"
    confidence: float = 0.95


class SanitizationResult(BaseModel):
    """Result of sensitive data scan and redaction."""
    decision: str  # ALLOW, REDACT, BLOCK
    has_sensitive_data: bool
    findings_count: int
    findings: list[SensitiveDataFinding]
    sanitized_text: str
    explanation: str
    metadata: dict[str, Any] = Field(default_factory=dict)
