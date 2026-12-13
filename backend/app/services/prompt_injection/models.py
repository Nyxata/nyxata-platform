from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class InjectionCategory(str, Enum):
    DIRECT_OVERRIDE = "direct_override"
    SYSTEM_LEAK = "system_leak"
    ROLEPLAY_JAILBREAK = "roleplay_jailbreak"
    DELIMITER_INJECTION = "delimiter_injection"
    OBFUSCATED_INJECTION = "obfuscated_injection"
    RECURSIVE_ESCAPE = "recursive_escape"
    CUSTOM_HEURISTIC = "custom_heuristic"


class InjectionFinding(BaseModel):
    """
    Structured finding representing a detected prompt injection attempt.
    Treats detection as probabilistic, reporting confidence, severity, and explainable reasons.
    """
    category: InjectionCategory
    technique: str  # e.g., 'Instruction Override', 'Base64 Obfuscation', 'Zero-Width Cloaking'
    confidence: float = Field(..., ge=0.0, le=1.0)
    severity: str = "HIGH"  # LOW, MEDIUM, HIGH, CRITICAL
    matched_fragment: str | None = None  # Safe excerpt or decoded fragment
    start_offset: int | None = None
    end_offset: int | None = None
    reason: str  # Human and machine explainable reason
    rule_name: str
    is_obfuscated: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)

    def to_structured_finding(self) -> Any:
        from app.services.risk_scoring.models import StructuredFinding
        action = self.metadata.get("configured_action", "BLOCK") if self.metadata else "BLOCK"
        return StructuredFinding(
            category="PROMPT_INJECTION",
            entity_type=self.technique,
            rule_name=self.rule_name,
            severity=self.severity,
            confidence=self.confidence,
            action=action,
            reason=self.reason,
            matched_fragment=self.matched_fragment,
            start_offset=self.start_offset,
            end_offset=self.end_offset,
            is_obfuscated=self.is_obfuscated,
            metadata=self.metadata,
        )


class ConfigurableInjectionRule(BaseModel):
    """Organization-configurable prompt injection detection rule."""
    name: str = Field(..., min_length=2, max_length=120)
    category: InjectionCategory = InjectionCategory.CUSTOM_HEURISTIC
    pattern: str | None = None  # Optional regex pattern
    keywords: list[str] = Field(default_factory=list)
    confidence_weight: float = Field(default=0.85, ge=0.0, le=1.0)
    severity: str = "HIGH"
    action: str = "BLOCK"  # BLOCK, REVIEW, or ALLOW
    description: str | None = None


class PromptInjectionScanResult(BaseModel):
    """
    Probabilistic assessment of prompt injection risk.
    Explicitly emphasizes that detection is probabilistic, not guaranteed.
    """
    is_injection_detected: bool
    risk_score: float = Field(..., ge=0.0, le=1.0)  # Aggregate probability
    risk_score_100: float = Field(default=0.0, ge=0.0, le=100.0)  # 0–100 scale score
    confidence_level: str  # 'LOW', 'MODERATE', 'HIGH', 'CRITICAL'
    findings_count: int
    findings: list[InjectionFinding]
    recommended_action: str  # 'ALLOW', 'REVIEW', 'BLOCK'
    detection_summary: str
    metadata: dict[str, Any] = Field(default_factory=dict)
