import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.dependencies import RequireAdminRole, get_current_user
from app.core.security import (
    create_access_token,
    create_invitation_token,
    decrypt_credential,
    encrypt_credential,
    get_password_hash,
    verify_password,
)
from app.models.organization import Organization
from app.models.security import SecurityRule
from app.models.user import User
from app.schemas.auth import (
    AdminRegisterRequest,
    AuthTokenResponse,
    EmployeeApiKeyLoginRequest,
    EmployeeImportRowResult,
    EmployeeImportSummary,
    EmployeeListItem,
    Token,
    UserCreate,
    UserLogin,
    UserRead,
)
from app.services.policy_engine.document_parser import (
    parse_authorized_personnel_doc,
    parse_employee_import_file,
    parse_policy_file_to_rules,
)

router = APIRouter()


# -----------------------------------------------------------------------------
# Admin Registration & Authentication
# -----------------------------------------------------------------------------

@router.post(
    "/admin/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new Organization Admin",
)
async def register_admin(
    payload: AdminRegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AuthTokenResponse:
    """
    Registers a new tenant organization and its primary administrator account.
    Stores the optional master AI API key (OpenAI/Gemini) for the organization.
    """
    # Check if admin email already exists
    existing_user = await db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists.",
        )

    # Create Organization
    slug_base = payload.organization_name.lower().replace(" ", "-")
    org_slug = f"{slug_base}-{uuid.uuid4().hex[:6]}"

    encrypted_master_key = (
        encrypt_credential(payload.master_api_key) if payload.master_api_key else None
    )

    org = Organization(
        name=payload.organization_name,
        slug=org_slug,
        is_active=True,
        master_api_key=encrypted_master_key,
        ai_provider=payload.ai_provider or "openai",
    )
    db.add(org)
    await db.flush()

    # Create Admin User
    hashed_pw = get_password_hash(payload.password)
    admin_user = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        hashed_password=hashed_pw,
        role="admin",
        is_active=True,
        organization_id=org.id,
    )
    db.add(admin_user)
    await db.commit()
    await db.refresh(admin_user)
    await db.refresh(org)

    token = create_access_token(subject=str(admin_user.id))
    return AuthTokenResponse(
        access_token=token,
        token_type="bearer",
        role=admin_user.role,
        email=admin_user.email,
        full_name=admin_user.full_name,
        organization_id=str(org.id),
        organization_name=org.name,
    )


@router.post(
    "/admin/login",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Sign in as Organization Admin",
)
async def login_admin(
    credentials: UserLogin,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AuthTokenResponse:
    """
    Authenticates organization administrator using work email and password.
    """
    stmt = (
        select(User)
        .options(selectinload(User.organization))
        .where(User.email == credentials.email.lower(), User.role == "admin")
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password for organization administrator.",
        )

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin account is disabled.")

    org_name = user.organization.name if user.organization else "Default Organization"
    token = create_access_token(subject=str(user.id))

    return AuthTokenResponse(
        access_token=token,
        token_type="bearer",
        role=user.role,
        email=user.email,
        full_name=user.full_name,
        organization_id=str(user.organization_id),
        organization_name=org_name,
    )


# -----------------------------------------------------------------------------
# Employee Authentication via Admin-Matching API Key
# -----------------------------------------------------------------------------

@router.post(
    "/employee/login",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Sign in as Employee with Work Email and API Key",
)
async def login_employee(
    payload: EmployeeApiKeyLoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AuthTokenResponse:
    """
    Employee signs in with work email and API key (OpenAI, Gemini, or enterprise key).
    The system verifies:
    1. The employee's work email is registered or authorized under the organization.
    2. The API key supplied matches the respective admin's master API key.
    """
    emp_email = payload.email.lower()
    supplied_key = payload.api_key.strip()

    # Find the employee user
    stmt = select(User).options(selectinload(User.organization)).where(User.email == emp_email)
    user = await db.scalar(stmt)

    if not user or not user.organization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Email '{emp_email}' is not authorized by any organization administrator. Please contact your admin.",
        )

    # Check whether the API key matches the organization's master API key
    org = user.organization
    decrypted_master_key = decrypt_credential(org.master_api_key) if org.master_api_key else None
    if not decrypted_master_key or decrypted_master_key.strip() != supplied_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Provided API key does not match the organization administrator's master API key.",
        )

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Employee account is deactivated.")

    token = create_access_token(subject=str(user.id))
    return AuthTokenResponse(
        access_token=token,
        token_type="bearer",
        role="member",
        email=user.email,
        full_name=user.full_name or "Employee User",
        organization_id=str(org.id),
        organization_name=org.name,
    )


# -----------------------------------------------------------------------------
# Admin Document & Master Key Upload Management
# -----------------------------------------------------------------------------

@router.post(
    "/admin/upload-policy",
    summary="Upload policy file to configure AI guardrails",
)
async def upload_policy_file(
    current_admin: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
) -> dict[str, Any]:
    """
    Admin uploads a policy document (.txt, .docx, .csv, .json).
    The content is extracted and translated into tenant security rules that are
    automatically enforced against employee prompts.
    """
    file_bytes = await file.read()
    rules, text_content = parse_policy_file_to_rules(file.filename or "policy.txt", file_bytes)

    created_rule_records = []
    for r in rules:
        new_rule = SecurityRule(
            name=r["name"],
            rule_type=r["rule_type"],
            action=r["action"],
            severity=r["severity"],
            threshold=r["threshold"],
            is_enabled=r["is_enabled"],
            configuration=r["configuration"],
            organization_id=current_admin.organization_id,
        )
        db.add(new_rule)
        created_rule_records.append(new_rule)

    await db.commit()
    return {
        "filename": file.filename,
        "rules_created": len(created_rule_records),
        "message": f"Successfully parsed and activated {len(created_rule_records)} security guardrail rules from {file.filename}.",
        "excerpt": text_content[:200],
    }


@router.post(
    "/admin/configure-master-key",
    summary="Configure master API key and upload authorized personnel roster",
)
async def configure_master_key_and_personnel(
    current_admin: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
    master_api_key: str = Form(...),
    ai_provider: str = Form("openai"),
    file: UploadFile | None = File(None),
) -> dict[str, Any]:
    """
    Admin uploads/updates master API key (e.g. OpenAI or Gemini) and optionally
    uploads a document of authorized employee emails (.txt, .docx, .csv, .json).
    Authorized employees are granted access to use the AI model with the matching API key.
    """
    org = await db.get(Organization, current_admin.organization_id)
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    org.master_api_key = encrypt_credential(master_api_key.strip())
    org.ai_provider = ai_provider
    db.add(org)

    provisioned_users = []
    if file:
        file_bytes = await file.read()
        emails, metadata = parse_authorized_personnel_doc(file.filename or "personnel.txt", file_bytes)

        for email in emails:
            # Check if user already exists
            existing = await db.scalar(select(User).where(User.email == email))
            if not existing:
                new_emp = User(
                    email=email,
                    full_name=email.split("@")[0].replace(".", " ").title(),
                    role="member",
                    is_active=True,
                    organization_id=org.id,
                )
                db.add(new_emp)
                provisioned_users.append(email)
            elif existing.organization_id is None:
                # Assign to this organization only if previously unassigned
                existing.organization_id = org.id
                db.add(existing)
                provisioned_users.append(email)
            # If existing.organization_id is already set to another organization, do NOT hijack

    await db.commit()
    return {
        "status": "success",
        "ai_provider": org.ai_provider,
        "master_key_configured": True,
        "newly_authorized_employees": provisioned_users,
        "message": f"Master API key saved. Authorized {len(provisioned_users)} employee(s) for organization {org.name}.",
    }


# -----------------------------------------------------------------------------
# Admin Employee Import & Invitation Management (CSV / XLSX)
# -----------------------------------------------------------------------------

@router.post(
    "/admin/import-employees",
    response_model=EmployeeImportSummary,
    summary="Import employee roster from CSV or XLSX file and provision accounts via invitation",
)
async def import_employees_roster(
    current_admin: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
) -> EmployeeImportSummary:
    """
    Import employee names and email addresses from validated CSV or XLSX files.
    - Associates employees directly with the calling admin's organization.
    - Provisions accounts through secure invitation tokens (no plaintext passwords accepted or stored).
    - Safely handles duplicates, invalid rows, and partial failures without crashing the batch.
    - Flags security violations if import file attempts to supply plaintext passwords.
    """
    filename = file.filename or "roster.csv"
    file_bytes = await file.read()

    try:
        parsed = parse_employee_import_file(filename, file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    org_id = current_admin.organization_id
    provisioned_count = 0
    existing_count = 0
    results: list[EmployeeImportRowResult] = []

    # Record any invalid or rejected rows discovered during file parsing
    for inv in parsed["invalid_rows"]:
        results.append(
            EmployeeImportRowResult(
                row_number=inv["row_number"],
                name=inv.get("name"),
                email=inv.get("email"),
                status=inv["status"],
                reason=inv.get("reason"),
            )
        )

    # Process valid candidate employees
    for emp in parsed["parsed_employees"]:
        email = emp["email"].lower()
        name = emp["name"]
        row_num = emp["row_number"]

        existing_user = await db.scalar(select(User).where(User.email == email))

        if existing_user:
            if existing_user.organization_id == org_id:
                existing_count += 1
                # Generate invitation token if they need to set up or verify account
                inv_token = create_invitation_token(email=email, organization_id=str(org_id))
                results.append(
                    EmployeeImportRowResult(
                        row_number=row_num,
                        name=existing_user.full_name or name,
                        email=email,
                        status="already_member",
                        reason=f"Employee '{email}' is already an active member of this organization.",
                        invitation_token=inv_token,
                    )
                )
            elif existing_user.organization_id is None:
                # Reassign unassigned user to this admin's organization
                existing_user.organization_id = org_id
                if not existing_user.full_name and name:
                    existing_user.full_name = name
                db.add(existing_user)
                provisioned_count += 1
                inv_token = create_invitation_token(email=email, organization_id=str(org_id))
                results.append(
                    EmployeeImportRowResult(
                        row_number=row_num,
                        name=existing_user.full_name or name,
                        email=email,
                        status="reassigned",
                        reason=f"Associated existing unassigned user '{email}' with organization.",
                        invitation_token=inv_token,
                    )
                )
            else:
                # User belongs to another organization: prevent cross-tenant collision
                results.append(
                    EmployeeImportRowResult(
                        row_number=row_num,
                        name=name,
                        email=email,
                        status="invalid",
                        reason=f"Account with email '{email}' is already registered under a different organization.",
                    )
                )
        else:
            # Provision new employee account in organization without plaintext password
            new_emp = User(
                email=email,
                full_name=name,
                role="member",
                is_active=True,
                organization_id=org_id,
                hashed_password=None,  # No plaintext password stored; completed via invitation
            )
            db.add(new_emp)
            provisioned_count += 1
            inv_token = create_invitation_token(email=email, organization_id=str(org_id))
            results.append(
                EmployeeImportRowResult(
                    row_number=row_num,
                    name=name,
                    email=email,
                    status="provisioned",
                    reason=f"Provisioned new employee account for '{email}'.",
                    invitation_token=inv_token,
                )
            )

    await db.commit()

    # Sort results by row_number
    results.sort(key=lambda r: r.row_number)

    security_notice = "Zero-plaintext password policy enforced. Accounts provisioned via secure invitation tokens."
    if parsed["plaintext_password_detected"]:
        security_notice += " WARNING: Plaintext passwords detected in file were discarded for safety."

    return EmployeeImportSummary(
        filename=filename,
        total_rows=parsed["total_rows"],
        provisioned_count=provisioned_count,
        existing_count=existing_count,
        invalid_count=len(parsed["invalid_rows"]),
        plaintext_password_detected=parsed["plaintext_password_detected"],
        security_notice=security_notice,
        results=results,
    )


@router.get(
    "/admin/employees",
    response_model=list[EmployeeListItem],
    summary="List all employees in admin's organization",
)
async def list_organization_employees(
    current_admin: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[EmployeeListItem]:
    """Retrieve all employee accounts associated with the calling administrator's organization."""
    stmt = (
        select(User)
        .where(User.organization_id == current_admin.organization_id)
        .order_by(User.created_at.desc())
    )
    result = await db.execute(stmt)
    users = result.scalars().all()
    return [
        EmployeeListItem(
            id=u.id,
            email=u.email,
            full_name=u.full_name,
            role=u.role,
            is_active=u.is_active,
            created_at=u.created_at,
            organization_id=u.organization_id,
        )
        for u in users
    ]


class EmployeeStatusUpdate(BaseModel):
    is_active: bool | None = None
    role: str | None = None
    full_name: str | None = None


@router.patch(
    "/admin/employees/{employee_id}",
    response_model=EmployeeListItem,
    summary="Update employee status or role with tenant isolation",
)
async def update_employee_status(
    employee_id: uuid.UUID,
    payload: EmployeeStatusUpdate,
    current_admin: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> EmployeeListItem:
    """
    Update employee account status (activate/deactivate) or role.
    Strictly enforces tenant isolation: cannot modify employees outside admin's organization.
    """
    user = await db.get(User, employee_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    if user.organization_id != current_admin.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Cannot modify an employee belonging to another organization.",
        )

    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.role is not None:
        user.role = payload.role
    if payload.full_name is not None:
        user.full_name = payload.full_name

    db.add(user)
    await db.commit()
    await db.refresh(user)

    return EmployeeListItem(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
        organization_id=user.organization_id,
    )


# -----------------------------------------------------------------------------
# Compatibility / User Profile Endpoints
# -----------------------------------------------------------------------------

@router.get("/me", response_model=UserRead, summary="Get current authenticated user profile")
async def get_current_user_profile(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserRead:
    return UserRead.model_validate(current_user)


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register_skeleton(user_in: UserCreate) -> UserRead:
    """Supabase skeleton stub maintained for backward compatibility."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Registration is managed via /api/v1/auth/admin/register or Supabase Auth.",
    )


@router.post("/login", response_model=Token)
async def login_skeleton(credentials: UserLogin) -> Token:
    """Supabase skeleton stub maintained for backward compatibility."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Login feature is not implemented locally (use /api/v1/auth/admin/login or /api/v1/auth/employee/login).",
    )


# -----------------------------------------------------------------------------
# Organization AI Provider Aliases for Dashboard Client
# -----------------------------------------------------------------------------

@router.post("/organization/ai-provider", summary="Configure organization AI provider (alias)")
async def auth_configure_ai_provider(
    payload: dict[str, Any],
    current_user: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    from app.api.v1.endpoints.organizations import configure_ai_provider
    from app.schemas.organization import AIProviderConfigUpdate
    config_update = AIProviderConfigUpdate.model_validate(payload)
    return await configure_ai_provider(payload=config_update, current_user=current_user, db=db)


@router.post("/organization/rotate-key", summary="Rotate organization AI provider key (alias)")
async def auth_rotate_key(
    payload: dict[str, Any],
    current_user: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    from app.api.v1.endpoints.organizations import rotate_master_credential
    from app.schemas.organization import CredentialRotationRequest
    rotation_req = CredentialRotationRequest.model_validate(payload)
    return await rotate_master_credential(payload=rotation_req, current_user=current_user, db=db)
