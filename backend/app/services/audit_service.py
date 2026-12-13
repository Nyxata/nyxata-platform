import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.security import AuditLog


class AuditService:
    """Security audit and compliance event logger."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def log_event(
        self,
        organization_id: uuid.UUID,
        event_type: str,
        description: str,
        actor_id: str | None = None,
        ip_address: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> AuditLog:
        """Create an immutable security audit event."""
        log = AuditLog(
            event_type=event_type,
            actor_id=actor_id,
            description=description,
            ip_address=ip_address,
            payload=payload or {},
            organization_id=organization_id,
        )
        self.db.add(log)
        await self.db.commit()
        await self.db.refresh(log)
        return log

    async def list_events(
        self,
        organization_id: uuid.UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditLog]:
        """List audit events scoped to tenant."""
        stmt = (
            select(AuditLog)
            .where(AuditLog.organization_id == organization_id)
            .order_by(AuditLog.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_event(
        self,
        log_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> AuditLog | None:
        """Retrieve a specific audit event with tenant boundary enforcement."""
        stmt = select(AuditLog).where(
            AuditLog.id == log_id,
            AuditLog.organization_id == organization_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
