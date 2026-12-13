from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.security import PolicyVersion, SecurityRule, ThreatScan
    from app.models.user import ApiKey, User


class Organization(Base, UUIDMixin, TimestampMixin):
    """Organization / Tenant entity representing a SaaS customer."""
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    master_api_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    ai_provider: Mapped[str | None] = mapped_column(String(50), default="openai", nullable=True)
    opt_in_share_threat_intel: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    opt_in_consume_threat_intel: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships (lazy-loaded by default in SQLAlchemy 2.0)
    users: Mapped[list["User"]] = relationship(
        "User", back_populates="organization", cascade="all, delete-orphan"
    )
    api_keys: Mapped[list["ApiKey"]] = relationship(
        "ApiKey", back_populates="organization", cascade="all, delete-orphan"
    )
    security_rules: Mapped[list["SecurityRule"]] = relationship(
        "SecurityRule", back_populates="organization"
    )
    threat_scans: Mapped[list["ThreatScan"]] = relationship(
        "ThreatScan", back_populates="organization"
    )
    policy_versions: Mapped[list["PolicyVersion"]] = relationship(
        "PolicyVersion", back_populates="organization", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Organization(id={self.id}, name={self.name}, slug={self.slug}, is_active={self.is_active})>"
