import uuid
from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_supabase_test_token
from app.models.organization import Organization
from app.models.security import SecurityRule
from app.models.user import User


@pytest.fixture
async def setup_tenants_and_users(db_session: AsyncSession):
    """
    Fixture setting up two isolated organizations with users of varying roles.
    Org A: Admin User and Member User
    Org B: Admin User
    """
    # Organization A
    org_a = Organization(
        name="Tenant Alpha",
        slug=f"tenant-alpha-{uuid.uuid4().hex[:6]}",
        is_active=True,
    )
    db_session.add(org_a)
    await db_session.flush()

    user_a_admin = User(
        email=f"admin-alpha-{uuid.uuid4().hex[:6]}@alpha.com",
        supabase_uid=f"sub_alpha_admin_{uuid.uuid4().hex[:8]}",
        full_name="Alpha Admin",
        role="admin",
        is_active=True,
        organization_id=org_a.id,
    )
    user_a_member = User(
        email=f"member-alpha-{uuid.uuid4().hex[:6]}@alpha.com",
        supabase_uid=f"sub_alpha_member_{uuid.uuid4().hex[:8]}",
        full_name="Alpha Member",
        role="member",
        is_active=True,
        organization_id=org_a.id,
    )
    db_session.add_all([user_a_admin, user_a_member])

    # Organization B
    org_b = Organization(
        name="Tenant Beta",
        slug=f"tenant-beta-{uuid.uuid4().hex[:6]}",
        is_active=True,
    )
    db_session.add(org_b)
    await db_session.flush()

    user_b_admin = User(
        email=f"admin-beta-{uuid.uuid4().hex[:6]}@beta.com",
        supabase_uid=f"sub_beta_admin_{uuid.uuid4().hex[:8]}",
        full_name="Beta Admin",
        role="admin",
        is_active=True,
        organization_id=org_b.id,
    )
    db_session.add(user_b_admin)

    # Inactive User
    user_inactive = User(
        email=f"inactive-{uuid.uuid4().hex[:6]}@alpha.com",
        supabase_uid=f"sub_inactive_{uuid.uuid4().hex[:8]}",
        full_name="Inactive User",
        role="member",
        is_active=False,
        organization_id=org_a.id,
    )
    db_session.add(user_inactive)

    # Org A Security Rule
    rule_a = SecurityRule(
        name="Alpha Direct Injection Rule",
        rule_type="PROMPT_INJECTION",
        action="BLOCK",
        severity="CRITICAL",
        threshold=0.85,
        is_enabled=True,
        configuration={},
        organization_id=org_a.id,
    )
    # Org B Security Rule
    rule_b = SecurityRule(
        name="Beta PII Leak Rule",
        rule_type="PII_LEAK",
        action="REDACT",
        severity="HIGH",
        threshold=0.9,
        is_enabled=True,
        configuration={},
        organization_id=org_b.id,
    )
    db_session.add_all([rule_a, rule_b])
    await db_session.commit()

    return {
        "org_a": org_a,
        "org_b": org_b,
        "user_a_admin": user_a_admin,
        "user_a_member": user_a_member,
        "user_b_admin": user_b_admin,
        "user_inactive": user_inactive,
        "rule_a": rule_a,
        "rule_b": rule_b,
    }


# =====================================================================
# 1. Unauthorized Access Tests
# =====================================================================

@pytest.mark.asyncio
async def test_missing_auth_token_rejected(client: AsyncClient):
    """Requests to protected endpoints without Authorization header must be rejected."""
    res = await client.get("/api/v1/auth/me")
    assert res.status_code in (401, 403)


@pytest.mark.asyncio
async def test_invalid_signature_token_rejected(client: AsyncClient):
    """Tokens signed with wrong secret must be rejected."""
    fake_token = create_supabase_test_token(
        sub="fake_sub",
        email="fake@test.com",
        secret_key="completely-wrong-secret-key-32-chars-long",
    )
    res = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {fake_token}"},
    )
    assert res.status_code == 401
    assert "could not validate credentials" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_expired_token_rejected(client: AsyncClient):
    """Expired Supabase tokens must be rejected."""
    expired_token = create_supabase_test_token(
        sub="expired_sub",
        email="expired@test.com",
        expires_delta=timedelta(seconds=-10),
    )
    res = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert res.status_code == 401
    assert "expired" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_unregistered_supabase_user_rejected(client: AsyncClient):
    """A valid Supabase token for an email not registered in DB must be rejected."""
    unregistered_token = create_supabase_test_token(
        sub="stranger_sub_123",
        email="stranger@example.com",
    )
    res = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {unregistered_token}"},
    )
    assert res.status_code == 401
    assert "not associated" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_inactive_user_rejected(client: AsyncClient, setup_tenants_and_users):
    """Deactivated users must be rejected with 403."""
    user = setup_tenants_and_users["user_inactive"]
    token = create_supabase_test_token(sub=user.supabase_uid, email=user.email)

    res = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 403
    assert "deactivated" in res.json()["detail"].lower()


# =====================================================================
# 2. Authentication & Profile Retrieval Tests
# =====================================================================

@pytest.mark.asyncio
async def test_valid_user_can_access_profile(client: AsyncClient, setup_tenants_and_users):
    """Valid user with Supabase token can access /auth/me and see their organization."""
    user = setup_tenants_and_users["user_a_admin"]
    token = create_supabase_test_token(sub=user.supabase_uid, email=user.email)

    res = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["email"] == user.email
    assert data["role"] == "admin"
    assert data["organization_id"] == str(user.organization_id)


# =====================================================================
# 3. Role-Based Authorization (RBAC) Tests
# =====================================================================

@pytest.mark.asyncio
async def test_admin_can_create_security_rule(client: AsyncClient, setup_tenants_and_users):
    """Admin role can create a security guardrail rule."""
    admin = setup_tenants_and_users["user_a_admin"]
    token = create_supabase_test_token(sub=admin.supabase_uid, email=admin.email)

    payload = {
        "name": "New Alpha Admin Rule",
        "rule_type": "JAILBREAK",
        "action": "BLOCK",
        "severity": "HIGH",
        "threshold": 0.8,
        "is_enabled": True,
        "configuration": {"max_tokens": 500},
    }

    res = await client.post(
        "/api/v1/rules",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
    )
    assert res.status_code == 201
    data = res.json()
    assert data["name"] == "New Alpha Admin Rule"
    assert data["organization_id"] == str(admin.organization_id)


@pytest.mark.asyncio
async def test_member_cannot_create_security_rule(client: AsyncClient, setup_tenants_and_users):
    """Member role attempting to create a security rule must be forbidden (403)."""
    member = setup_tenants_and_users["user_a_member"]
    token = create_supabase_test_token(sub=member.supabase_uid, email=member.email)

    payload = {
        "name": "Unauthorized Member Rule",
        "rule_type": "TOXICITY",
        "action": "ALERT",
        "severity": "LOW",
        "threshold": 0.5,
        "is_enabled": True,
    }

    res = await client.post(
        "/api/v1/rules",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
    )
    assert res.status_code == 403
    assert "requires one of the following roles: admin" in res.json()["detail"].lower()


# =====================================================================
# 4. Tenant Isolation & Cross-Tenant Access Tests
# =====================================================================

@pytest.mark.asyncio
async def test_tenant_rule_listing_isolation(client: AsyncClient, setup_tenants_and_users):
    """User in Tenant A must only see Tenant A's rules and never Tenant B's."""
    user_a = setup_tenants_and_users["user_a_member"]
    token_a = create_supabase_test_token(sub=user_a.supabase_uid, email=user_a.email)

    res = await client.get(
        "/api/v1/rules",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res.status_code == 200
    rules = res.json()

    # Must contain Alpha rules and no Beta rules
    org_ids = {r["organization_id"] for r in rules}
    assert str(setup_tenants_and_users["org_a"].id) in org_ids
    assert str(setup_tenants_and_users["org_b"].id) not in org_ids


@pytest.mark.asyncio
async def test_cross_tenant_organization_access_forbidden(client: AsyncClient, setup_tenants_and_users):
    """User from Tenant A requesting Tenant B's organization ID directly must receive 403."""
    user_a = setup_tenants_and_users["user_a_admin"]
    org_b = setup_tenants_and_users["org_b"]
    token_a = create_supabase_test_token(sub=user_a.supabase_uid, email=user_a.email)

    res = await client.get(
        f"/api/v1/organizations/{org_b.id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res.status_code == 403
    assert "cross-tenant access prohibited" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_cross_tenant_rule_access_forbidden(client: AsyncClient, setup_tenants_and_users):
    """User from Tenant A requesting a rule belonging to Tenant B must receive 403."""
    user_a = setup_tenants_and_users["user_a_admin"]
    rule_b = setup_tenants_and_users["rule_b"]
    token_a = create_supabase_test_token(sub=user_a.supabase_uid, email=user_a.email)

    res = await client.get(
        f"/api/v1/rules/{rule_b.id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res.status_code == 403
    assert "cross-tenant access prohibited" in res.json()["detail"].lower()


# =====================================================================
# 5. Unauthorized Admin Operations & Cross-Tenant Modification Tests
# =====================================================================

@pytest.mark.asyncio
async def test_employee_cannot_perform_admin_rule_modification(client: AsyncClient, setup_tenants_and_users):
    """An employee (member role) cannot modify or delete security rules."""
    member = setup_tenants_and_users["user_a_member"]
    rule_a = setup_tenants_and_users["rule_a"]
    token = create_supabase_test_token(sub=member.supabase_uid, email=member.email)

    # 1. Member cannot update a rule
    put_res = await client.put(
        f"/api/v1/rules/{rule_a.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Hacked Rule Name", "action": "ALERT"},
    )
    assert put_res.status_code == 403
    assert "requires one of the following roles: admin" in put_res.json()["detail"].lower()

    # 2. Member cannot delete a rule
    del_res = await client.delete(
        f"/api/v1/rules/{rule_a.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert del_res.status_code == 403
    assert "requires one of the following roles: admin" in del_res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_employee_cannot_upload_policies_or_configure_master_key(client: AsyncClient, setup_tenants_and_users):
    """Employees cannot access admin endpoints for policy uploads or master API key setup."""
    member = setup_tenants_and_users["user_a_member"]
    token = create_supabase_test_token(sub=member.supabase_uid, email=member.email)

    # Member cannot upload policies
    policy_res = await client.post(
        "/api/v1/auth/admin/upload-policy",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("test.txt", b"Company secret policy", "text/plain")},
    )
    assert policy_res.status_code == 403
    assert "requires one of the following roles: admin" in policy_res.json()["detail"].lower()

    # Member cannot configure master key
    key_res = await client.post(
        "/api/v1/auth/admin/configure-master-key",
        headers={"Authorization": f"Bearer {token}"},
        data={"master_api_key": "sk-proj-stolen-key", "ai_provider": "openai"},
    )
    assert key_res.status_code == 403
    assert "requires one of the following roles: admin" in key_res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_cross_tenant_rule_modification_forbidden(client: AsyncClient, setup_tenants_and_users):
    """Admin from Tenant A cannot modify or delete Tenant B's security rules."""
    admin_a = setup_tenants_and_users["user_a_admin"]
    rule_b = setup_tenants_and_users["rule_b"]
    token_a = create_supabase_test_token(sub=admin_a.supabase_uid, email=admin_a.email)

    # Admin A attempts to update Admin B's rule
    put_res = await client.put(
        f"/api/v1/rules/{rule_b.id}",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"name": "Hostile Rule Overwrite"},
    )
    assert put_res.status_code == 403
    assert "cross-tenant access prohibited" in put_res.json()["detail"].lower()

    # Admin A attempts to delete Admin B's rule
    del_res = await client.delete(
        f"/api/v1/rules/{rule_b.id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert del_res.status_code == 403
    assert "cross-tenant access prohibited" in del_res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_cross_tenant_organization_update_forbidden(client: AsyncClient, setup_tenants_and_users):
    """Admin from Tenant A cannot alter Tenant B's organization metadata."""
    admin_a = setup_tenants_and_users["user_a_admin"]
    org_b = setup_tenants_and_users["org_b"]
    token_a = create_supabase_test_token(sub=admin_a.supabase_uid, email=admin_a.email)

    patch_res = await client.patch(
        f"/api/v1/organizations/{org_b.id}",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"name": "Tampered Org Name"},
    )
    assert patch_res.status_code == 403
    assert "cross-tenant access prohibited" in patch_res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_user_without_organization_rejected(client: AsyncClient, db_session: AsyncSession):
    """User without an organization assignment is rejected with 403 from tenant endpoints."""
    uid = uuid.uuid4().hex[:6]
    orphan_user = User(
        email=f"orphan.{uid}@unassigned.com",
        supabase_uid=f"sub_orphan_{uid}",
        full_name="Orphan User",
        role="member",
        is_active=True,
        organization_id=None,  # No organization
    )
    db_session.add(orphan_user)
    await db_session.commit()

    token = create_supabase_test_token(sub=orphan_user.supabase_uid, email=orphan_user.email)

    res = await client.get(
        "/api/v1/organizations/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 403
    assert "not assigned to an organization" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_passwords_never_stored_in_plaintext(client: AsyncClient, db_session: AsyncSession):
    """Verify passwords are strictly stored as bcrypt/argon hashes and never plaintext."""
    uid = uuid.uuid4().hex[:6]
    secret_pw = "VerySecretPassword999!"
    email = f"ciso.{uid}@cyber-secure.net"

    reg_res = await client.post(
        "/api/v1/auth/admin/register",
        json={
            "email": email,
            "password": secret_pw,
            "full_name": "Chief InfoSec Officer",
            "organization_name": f"CyberSecure {uid}",
            "master_api_key": f"sk-proj-testkey-{uid}",
        },
    )
    assert reg_res.status_code == 201

    # Query DB directly to inspect stored password
    from sqlalchemy import select
    user = await db_session.scalar(select(User).where(User.email == email))
    assert user is not None
    assert user.hashed_password is not None
    # Must NOT equal plain password
    assert user.hashed_password != secret_pw
    # Must be valid bcrypt hash starting with $2b$ or $2a$
    assert user.hashed_password.startswith("$2")
