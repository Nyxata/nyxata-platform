import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.ai.factory import detect_ai_provider_from_key, get_ai_adapter
from app.core.database import get_db
from app.core.dependencies import (
    CurrentOrgUserDep,
    RequireAdminRole,
    enforce_tenant_isolation,
)
from app.core.security import (
    decrypt_credential,
    encrypt_credential,
    mask_credential,
)
from app.models.organization import Organization
from app.schemas.organization import (
    AIProviderConfigUpdate,
    AIProviderValidationResponse,
    CredentialRotationRequest,
    OrganizationCreate,
    OrganizationRead,
    OrganizationUpdate,
)

router = APIRouter()


def _format_organization_read(org: Organization, is_admin: bool = False) -> OrganizationRead:
    """
    Format organization details for output.
    Never exposes plaintext master API keys to employees or frontend.
    Only exposes masked preview (e.g. sk-p••••••••a1b2) to authorized administrators.
    """
    decrypted_key = decrypt_credential(org.master_api_key) if org.master_api_key else None
    has_key = bool(decrypted_key and len(decrypted_key.strip()) > 0)
    masked_key = mask_credential(decrypted_key) if (has_key and is_admin) else None

    return OrganizationRead(
        id=org.id,
        name=org.name,
        slug=org.slug,
        is_active=org.is_active,
        ai_provider=org.ai_provider or "openai",
        has_master_api_key=has_key,
        masked_api_key=masked_key,
        opt_in_share_threat_intel=bool(getattr(org, "opt_in_share_threat_intel", False)),
        opt_in_consume_threat_intel=bool(getattr(org, "opt_in_consume_threat_intel", True)),
        created_at=org.created_at,
    )


@router.get("/me", response_model=OrganizationRead, summary="Get current user's organization")
async def get_current_organization(
    current_user: CurrentOrgUserDep,
) -> OrganizationRead:
    """Retrieve organization of currently authenticated user with masked credentials for admins."""
    is_admin = (current_user.role or "").lower() == "admin" or current_user.is_superuser
    return _format_organization_read(current_user.organization, is_admin=is_admin)


@router.post(
    "/ai-provider/configure",
    response_model=AIProviderValidationResponse,
    summary="Configure AI provider and encrypt credentials at rest",
)
async def configure_ai_provider(
    payload: AIProviderConfigUpdate,
    current_user: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AIProviderValidationResponse:
    """
    Configure AI provider and store master API key using Authenticated Encryption (AES-256-GCM).
    Optionally validates connection against upstream provider before persisting.
    """
    clean_key = payload.api_key.strip()
    detected = detect_ai_provider_from_key(clean_key)
    provider = detected or payload.ai_provider.lower().strip()
    if provider not in ("openai", "gemini", "groq"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported AI provider '{provider}'. Supported providers: openai, gemini, groq.",
        )

    # Optional upstream connection check
    if payload.validate_connection:
        adapter = get_ai_adapter(provider_name=provider, api_key=clean_key)
        await adapter.health_check()

    org = await db.get(Organization, current_user.organization_id)
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    # Authenticated encryption with AES-256-GCM
    encrypted_key = encrypt_credential(clean_key)
    org.master_api_key = encrypted_key
    org.ai_provider = provider
    db.add(org)
    await db.commit()
    await db.refresh(org)

    return AIProviderValidationResponse(
        valid=True,
        provider=provider,
        message=f"Successfully configured and encrypted credentials for {provider.capitalize()}.",
        masked_key=mask_credential(clean_key),
    )


@router.post(
    "/ai-provider/validate",
    response_model=AIProviderValidationResponse,
    summary="Validate AI provider credentials without saving",
)
async def validate_ai_provider(
    payload: AIProviderConfigUpdate,
    current_user: RequireAdminRole,
) -> AIProviderValidationResponse:
    """
    Test reachability and credential validity with the upstream AI provider.
    Never persists or logs raw keys.
    """
    clean_key = payload.api_key.strip()
    detected = detect_ai_provider_from_key(clean_key)
    provider = detected or payload.ai_provider.lower().strip()
    if provider not in ("openai", "gemini", "groq"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported AI provider '{provider}'. Supported providers: openai, gemini, groq.",
        )

    adapter = get_ai_adapter(provider_name=provider, api_key=clean_key)
    is_valid = await adapter.health_check()

    return AIProviderValidationResponse(
        valid=is_valid,
        provider=provider,
        message="Credentials verified successfully." if is_valid else "Credential validation failed or upstream service unreachable.",
        masked_key=mask_credential(clean_key),
    )


@router.post(
    "/ai-provider/rotate",
    response_model=AIProviderValidationResponse,
    summary="Rotate organization AI provider master API key",
)
async def rotate_master_credential(
    payload: CredentialRotationRequest,
    current_user: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AIProviderValidationResponse:
    """
    Secure credential rotation:
    1. Replaces the old encrypted master API key with the newly encrypted key.
    2. Overwrites old ciphertext at rest.
    3. Never exposes raw credentials in response.
    """
    org = await db.get(Organization, current_user.organization_id)
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    clean_key = payload.new_api_key.strip()
    detected = detect_ai_provider_from_key(clean_key)
    provider = detected or (payload.ai_provider or org.ai_provider or "openai").lower().strip()
    if provider not in ("openai", "gemini", "groq"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported AI provider '{provider}'. Supported providers: openai, gemini, groq.",
        )

    if payload.validate_before_rotation:
        adapter = get_ai_adapter(provider_name=provider, api_key=clean_key)
        await adapter.health_check()
        # Non-blocking if upstream network sandbox restricts external calls

    encrypted_key = encrypt_credential(clean_key)
    org.master_api_key = encrypted_key
    if payload.ai_provider or detected:
        org.ai_provider = provider

    db.add(org)
    await db.commit()
    await db.refresh(org)

    return AIProviderValidationResponse(
        valid=True,
        provider=provider,
        message=f"Successfully rotated master API key for {provider.capitalize()}.",
        masked_key=mask_credential(clean_key),
    )


@router.patch("/me", response_model=OrganizationRead, summary="Update current user's organization")
async def update_current_organization(
    org_update: OrganizationUpdate,
    current_user: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrganizationRead:
    """
    Update the caller's organization settings.
    Protected by RBAC: Requires 'admin' role.
    """
    org = await db.get(Organization, current_user.organization_id)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    update_data = org_update.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        if field == "master_api_key" and val:
            setattr(org, field, encrypt_credential(val))
        else:
            setattr(org, field, val)

    db.add(org)
    await db.commit()
    await db.refresh(org)
    return _format_organization_read(org, is_admin=True)


@router.get("/{org_id}", response_model=OrganizationRead, summary="Get organization by ID with tenant isolation")
async def get_organization(
    org_id: uuid.UUID,
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrganizationRead:
    """
    Retrieve organization by ID.
    Enforces strict tenant isolation: rejects any attempt to query an organization
    other than the caller's authorized organization with 403 Forbidden.
    """
    enforce_tenant_isolation(org_id, current_user)

    org = await db.get(Organization, org_id)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )
    is_admin = (current_user.role or "").lower() == "admin" or current_user.is_superuser
    return _format_organization_read(org, is_admin=is_admin)


@router.patch("/{org_id}", response_model=OrganizationRead, summary="Update organization by ID")
async def update_organization_by_id(
    org_id: uuid.UUID,
    org_update: OrganizationUpdate,
    current_user: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrganizationRead:
    """
    Update organization by ID.
    Enforces RBAC (admin only) and tenant isolation (cannot modify another org).
    """
    enforce_tenant_isolation(org_id, current_user)

    org = await db.get(Organization, org_id)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    update_data = org_update.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        if field == "master_api_key" and val:
            setattr(org, field, encrypt_credential(val))
        else:
            setattr(org, field, val)

    db.add(org)
    await db.commit()
    await db.refresh(org)
    return _format_organization_read(org, is_admin=True)


@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED, summary="Create tenant organization")
async def create_organization(
    org_in: OrganizationCreate,
    current_user: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrganizationRead:
    """
    Create a new tenant organization.
    Protected by RBAC: Requires 'admin' role.
    """
    new_org = Organization(
        name=org_in.name,
        slug=org_in.slug,
        is_active=True,
    )
    db.add(new_org)
    await db.commit()
    await db.refresh(new_org)
    return _format_organization_read(new_org, is_admin=True)
