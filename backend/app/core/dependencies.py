import uuid
from typing import Annotated, Any

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import decode_supabase_token
from app.models.user import User

# HTTPBearer extracts Authorization: Bearer <token>
http_bearer = HTTPBearer(auto_error=True)


async def get_current_supabase_payload(
    credentials: Annotated[HTTPAuthorizationCredentials, Security(http_bearer)],
) -> dict[str, Any]:
    """Validate Supabase access token server-side and return its payload."""
    token = credentials.credentials
    try:
        payload = decode_supabase_token(token)
        if "sub" not in payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token is missing required subject claim",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return payload
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    payload: Annotated[dict[str, Any], Depends(get_current_supabase_payload)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Retrieve and verify the authenticated user from the database."""
    supabase_uid = payload["sub"]
    email = payload.get("email")

    conditions = [(User.supabase_uid == supabase_uid)]
    if email:
        conditions.append(User.email == email.lower())

    # If sub is a valid UUID, also check User.id
    try:
        user_uuid = uuid.UUID(supabase_uid)
        conditions.append(User.id == user_uuid)
    except (ValueError, AttributeError):
        pass

    stmt = (
        select(User)
        .options(selectinload(User.organization))
        .where(or_(*conditions))
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated identity not associated with any organization account",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Link supabase_uid if not yet set
    needs_commit = False
    if user.supabase_uid != supabase_uid:
        user.supabase_uid = supabase_uid
        needs_commit = True

    # Security: Only sync role if server-controlled app_metadata specifies an explicit role.
    # user_metadata is user-editable and must NEVER be trusted for authorization/roles.
    app_meta = payload.get("app_metadata") or {}
    user_meta = payload.get("user_metadata") or {}
    token_role = app_meta.get("role")
    if token_role and token_role.lower() in ("admin", "member", "viewer") and user.role != token_role.lower():
        user.role = token_role.lower()
        needs_commit = True

    # Sync full name from metadata if not populated
    token_name = user_meta.get("full_name") or user_meta.get("name")
    if token_name and not user.full_name:
        user.full_name = token_name
        needs_commit = True

    if needs_commit:
        db.add(user)
        await db.commit()
        await db.refresh(user)

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated",
        )

    return user


async def get_current_active_org_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """
    Enforce tenant membership: verifies the user belongs to an active tenant organization.
    """
    if not current_user.organization_id or not current_user.organization:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not assigned to an organization",
        )

    if not current_user.organization.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Organization account is suspended or inactive",
        )

    return current_user


class RoleChecker:
    """Role-based authorization dependency guard."""

    def __init__(self, allowed_roles: list[str]) -> None:
        self.allowed_roles = [r.lower() for r in allowed_roles]

    async def __call__(
        self,
        current_user: Annotated[User, Depends(get_current_active_org_user)],
    ) -> User:
        user_role = (current_user.role or "").lower()
        # Superusers bypass role checks
        if current_user.is_superuser or user_role in self.allowed_roles:
            return current_user

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Operation requires one of the following roles: {', '.join(self.allowed_roles)}",
        )


def enforce_tenant_isolation(
    requested_org_id: uuid.UUID,
    current_user: User,
) -> None:
    """
    Prevent cross-tenant access. Ensures that users can only access resources
    within their own organization.
    """
    if current_user.is_superuser:
        return

    if current_user.organization_id != requested_org_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-tenant access prohibited. You cannot access another organization's resources.",
        )


# Type aliases for clean FastAPI dependency injection
DatabaseDep = Annotated[AsyncSession, Depends(get_db)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]
CurrentOrgUserDep = Annotated[User, Depends(get_current_active_org_user)]
RequireAdminRole = Annotated[User, Depends(RoleChecker(["admin"]))]
RequireMemberRole = Annotated[User, Depends(RoleChecker(["admin", "member"]))]
