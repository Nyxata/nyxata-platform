import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import RequireAdminRole
from app.schemas.security import AuditLogRead
from app.services.audit_service import AuditService

router = APIRouter()


@router.get("", response_model=list[AuditLogRead], summary="List tenant audit logs")
async def list_audit_logs(
    current_user: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[AuditLogRead]:
    """
    Retrieve immutable audit trails for compliance.
    Protected by RBAC: Requires 'admin' role.
    Strictly scoped to the calling administrator's tenant organization.
    """
    service = AuditService(db)
    logs = await service.list_events(
        organization_id=current_user.organization_id,
        limit=limit,
        offset=offset,
    )
    return [AuditLogRead.model_validate(log_entry) for log_entry in logs]


@router.get("/{log_id}", response_model=AuditLogRead, summary="Get audit log entry details")
async def get_audit_log(
    log_id: uuid.UUID,
    current_user: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AuditLogRead:
    """
    Retrieve audit log entry details.
    Protected by RBAC: Requires 'admin' role.
    Enforces strict tenant isolation: rejects cross-tenant audit queries with 404 or 403.
    """
    service = AuditService(db)
    log = await service.get_event(
        log_id=log_id,
        organization_id=current_user.organization_id,
    )
    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit log entry not found",
        )
    return AuditLogRead.model_validate(log)
