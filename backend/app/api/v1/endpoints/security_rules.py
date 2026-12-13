import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import (
    CurrentOrgUserDep,
    RequireAdminRole,
    enforce_tenant_isolation,
)
from app.models.security import SecurityRule
from app.schemas.security import (
    SecurityRuleCreate,
    SecurityRuleRead,
    SecurityRuleUpdate,
)

router = APIRouter()


@router.get("", response_model=list[SecurityRuleRead], summary="List tenant security rules")
async def list_security_rules(
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[SecurityRuleRead]:
    """
    List security guardrails scoped strictly to the caller's tenant organization.
    Cross-tenant leaks are prevented at query level.
    """
    stmt = (
        select(SecurityRule)
        .where(SecurityRule.organization_id == current_user.organization_id)
        .order_by(SecurityRule.created_at.desc())
    )
    result = await db.execute(stmt)
    rules = result.scalars().all()
    return [SecurityRuleRead.model_validate(r) for r in rules]


@router.post("", response_model=SecurityRuleRead, status_code=status.HTTP_201_CREATED, summary="Create tenant security rule")
async def create_security_rule(
    rule_in: SecurityRuleCreate,
    current_user: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SecurityRuleRead:
    """
    Create a new security guardrail rule.
    Protected by RBAC: Requires 'admin' role. Automatically bound to current tenant.
    """
    new_rule = SecurityRule(
        name=rule_in.name,
        rule_type=rule_in.rule_type,
        action=rule_in.action,
        severity=rule_in.severity,
        threshold=rule_in.threshold,
        is_enabled=rule_in.is_enabled,
        configuration=rule_in.configuration,
        organization_id=current_user.organization_id,  # Bound to caller's tenant
    )
    db.add(new_rule)
    await db.commit()
    await db.refresh(new_rule)
    return SecurityRuleRead.model_validate(new_rule)


@router.get("/{rule_id}", response_model=SecurityRuleRead, summary="Get security rule by ID")
async def get_security_rule(
    rule_id: uuid.UUID,
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SecurityRuleRead:
    """
    Retrieve rule details with strict tenant isolation.
    If the rule belongs to another organization, cross-tenant access is rejected with 403.
    """
    rule = await db.get(SecurityRule, rule_id)
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Security rule not found",
        )

    enforce_tenant_isolation(rule.organization_id, current_user)
    return SecurityRuleRead.model_validate(rule)


@router.put("/{rule_id}", response_model=SecurityRuleRead, summary="Update security rule")
async def update_security_rule(
    rule_id: uuid.UUID,
    rule_update: SecurityRuleUpdate,
    current_user: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SecurityRuleRead:
    """
    Update a security rule.
    Protected by RBAC: Requires 'admin' role.
    Enforces tenant isolation: Cannot modify another organization's rules.
    """
    rule = await db.get(SecurityRule, rule_id)
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Security rule not found",
        )

    enforce_tenant_isolation(rule.organization_id, current_user)

    update_data = rule_update.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        setattr(rule, field, val)

    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return SecurityRuleRead.model_validate(rule)


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete security rule")
async def delete_security_rule(
    rule_id: uuid.UUID,
    current_user: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """
    Delete a security rule.
    Protected by RBAC: Requires 'admin' role.
    Enforces tenant isolation: Cannot delete another organization's rules.
    """
    rule = await db.get(SecurityRule, rule_id)
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Security rule not found",
        )

    enforce_tenant_isolation(rule.organization_id, current_user)

    await db.delete(rule)
    await db.commit()
