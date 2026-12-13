import uuid
from typing import Any

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin


class SharedThreatIndicator(Base, UUIDMixin, TimestampMixin):
    """
    Globally shared, privacy-preserving threat intelligence indicator.
    Guarantees:
    - Never stores raw prompt texts, customer filenames, or sensitive payloads.
    - Stores generalized, normalized signatures (canonical AST / regex / token templates).
    - Tracks corroboration count and verification status across independent tenants.
    """
    __tablename__ = "shared_threat_indicators"

    indicator_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # PROMPT_INJECTION_SYNTAX, JAILBREAK_PATTERN, ADVERSARIAL_REGEX, EVASION_TECHNIQUE
    pattern_signature: Mapped[str] = mapped_column(
        Text, nullable=False
    )  # Abstracted, de-identified regex pattern or canonical token structure
    indicator_hash: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )  # Canonical SHA-256 hash of normalized signature
    category: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # DIRECTIVE_OVERRIDE, ROLEPLAY_JAILBREAK, SYSTEM_PROMPT_LEAK, ENCODING_BYPASS, EXFILTRATION_PROBE
    severity: Mapped[str] = mapped_column(
        String(20), default="HIGH", nullable=False
    )  # LOW, MEDIUM, HIGH, CRITICAL
    confidence_score: Mapped[float] = mapped_column(
        Float, default=0.5, nullable=False
    )  # 0.0 - 1.0 confidence score
    corroboration_count: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False
    )  # Number of distinct tenant organizations reporting this indicator
    status: Mapped[str] = mapped_column(
        String(30), default="PENDING_VALIDATION", nullable=False, index=True
    )  # PENDING_VALIDATION, ACTIVE, QUARANTINED, DEPRECATED
    metadata_info: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, nullable=False
    )

    submissions: Mapped[list["ThreatIndicatorSubmission"]] = relationship(
        "ThreatIndicatorSubmission", back_populates="indicator", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return (
            f"<SharedThreatIndicator(id={self.id}, type={self.indicator_type}, "
            f"category={self.category}, status={self.status}, corroboration={self.corroboration_count})>"
        )


class ThreatIndicatorSubmission(Base, UUIDMixin, TimestampMixin):
    """
    Pseudonymized contributor submission record.
    Used to track consensus and prevent a single organization from artificially inflating
    indicator corroboration count (Sybil attack defense), without exposing tenant identities.
    """
    __tablename__ = "threat_indicator_submissions"

    indicator_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("shared_threat_indicators.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    pseudonym_org_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )  # HMAC-SHA256(tenant_id, network_salt) - irreversible, ensures k-anonymity
    observed_severity: Mapped[str] = mapped_column(
        String(20), default="HIGH", nullable=False
    )

    indicator: Mapped["SharedThreatIndicator"] = relationship(
        "SharedThreatIndicator", back_populates="submissions"
    )

    def __repr__(self) -> str:
        return f"<ThreatIndicatorSubmission(indicator_id={self.indicator_id}, org_hash={self.pseudonym_org_hash[:8]}...)>"
