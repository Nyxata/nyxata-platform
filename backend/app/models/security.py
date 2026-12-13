import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin


class SecurityRule(Base, UUIDMixin, TimestampMixin):
    """AI Security / Guardrail rule definition."""
    __tablename__ = "security_rules"

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    rule_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)  # PROMPT_INJECTION, PII_LEAK, JAILBREAK, TOXICITY
    action: Mapped[str] = mapped_column(String(30), default="BLOCK", nullable=False)  # BLOCK, REDACT, ALERT, LOG
    severity: Mapped[str] = mapped_column(String(20), default="HIGH", nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    threshold: Mapped[float] = mapped_column(Float, default=0.75, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    configuration: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    organization: Mapped["Organization"] = relationship("Organization", back_populates="security_rules")  # type: ignore # noqa: F821


class ThreatScan(Base, UUIDMixin, TimestampMixin):
    """Log and result of an AI inference security scan."""
    __tablename__ = "threat_scans"

    prompt_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    verdict: Mapped[str] = mapped_column(String(30), index=True, nullable=False)  # SAFE, BLOCKED, FLAGGED, REDACTED
    threat_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    detected_threats: Mapped[dict[str, Any]] = mapped_column(JSONB, default=list, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    metadata_info: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    organization: Mapped["Organization"] = relationship("Organization", back_populates="threat_scans")  # type: ignore # noqa: F821


class AuditLog(Base, UUIDMixin, TimestampMixin):
    """Immutable audit trail for compliance and security events."""
    __tablename__ = "audit_logs"

    event_type: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )


class PolicyVersion(Base, UUIDMixin, TimestampMixin):
    """Immutable/versioned snapshot of policy documents, extracted proposals, and active deployments."""
    __tablename__ = "policy_versions"

    version_number: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)  # csv, json, pdf, docx, manual
    status: Mapped[str] = mapped_column(String(50), default="PENDING_REVIEW", nullable=False, index=True)  # PENDING_REVIEW, APPROVED, ACTIVATED, REJECTED, SUPERSEDED
    proposed_rules: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    activated_rules_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    organization: Mapped["Organization"] = relationship("Organization", back_populates="policy_versions")  # type: ignore # noqa: F821
