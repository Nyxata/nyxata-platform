import io
import uuid
import zipfile

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_supabase_test_token, encrypt_credential
from app.models.organization import Organization
from app.models.security import ThreatScan
from app.models.user import User
from app.services.audit_service import AuditService
from app.services.policy_engine.document_parser import (
    MAX_PARSER_FILE_SIZE,
    _validate_archive_safety,
    extract_text_from_file_bytes,
)


@pytest.fixture
async def audit_test_setup(db_session: AsyncSession):
    """Creates two isolated test organizations and users for security testing."""
    uid1 = uuid.uuid4().hex[:6]
    uid2 = uuid.uuid4().hex[:6]

    org1 = Organization(
        name=f"Audit Org 1 {uid1}",
        slug=f"audit-org1-{uid1}",
        ai_provider="openai",
        master_api_key=encrypt_credential("sk-org1-master-key"),
        is_active=True,
    )
    org2 = Organization(
        name=f"Audit Org 2 {uid2}",
        slug=f"audit-org2-{uid2}",
        ai_provider="openai",
        master_api_key=encrypt_credential("sk-org2-master-key"),
        is_active=True,
    )
    db_session.add_all([org1, org2])
    await db_session.flush()

    # Org 1 Admin
    admin1 = User(
        email=f"admin.{uid1}@org1.com",
        supabase_uid=f"sub_admin1_{uid1}",
        full_name="Org 1 Admin",
        role="admin",
        is_active=True,
        organization_id=org1.id,
    )
    # Org 1 Employee
    emp1 = User(
        email=f"emp.{uid1}@org1.com",
        supabase_uid=f"sub_emp1_{uid1}",
        full_name="Org 1 Employee",
        role="member",
        is_active=True,
        organization_id=org1.id,
    )
    # Org 2 Admin
    admin2 = User(
        email=f"admin.{uid2}@org2.com",
        supabase_uid=f"sub_admin2_{uid2}",
        full_name="Org 2 Admin",
        role="admin",
        is_active=True,
        organization_id=org2.id,
    )

    db_session.add_all([admin1, emp1, admin2])
    await db_session.commit()

    return {
        "org1": org1,
        "org2": org2,
        "admin1": admin1,
        "emp1": emp1,
        "admin2": admin2,
    }


# =====================================================================
# 1. Privilege Escalation via User Metadata Defense
# =====================================================================

@pytest.mark.asyncio
async def test_user_metadata_role_escalation_blocked(client: AsyncClient, audit_test_setup):
    """
    Verify that an untrusted token containing user_metadata={'role': 'admin'}
    cannot escalate an employee account to admin role.
    """
    emp1 = audit_test_setup["emp1"]

    # Attacker crafts Supabase JWT with client-controlled user_metadata attempting privilege escalation
    malicious_token = create_supabase_test_token(
        sub=emp1.supabase_uid,
        email=emp1.email,
        user_metadata={"role": "admin"},  # Malicious user-controlled claim
        app_metadata={"provider": "email"},  # No server-signed role
    )

    # Attempt an admin-only endpoint: list audit logs
    res = await client.get(
        "/api/v1/audit-logs",
        headers={"Authorization": f"Bearer {malicious_token}"},
    )

    # Must be rejected with 403 Forbidden!
    assert res.status_code == 403
    assert "Operation requires one of the following roles: admin" in res.json()["detail"]


@pytest.mark.asyncio
async def test_app_metadata_role_is_respected(client: AsyncClient, audit_test_setup):
    """
    Verify that server-signed app_metadata={'role': 'admin'} is accepted for authorized admins.
    """
    admin1 = audit_test_setup["admin1"]

    valid_admin_token = create_supabase_test_token(
        sub=admin1.supabase_uid,
        email=admin1.email,
        app_metadata={"role": "admin"},  # Server-signed claim
    )

    res = await client.get(
        "/api/v1/audit-logs",
        headers={"Authorization": f"Bearer {valid_admin_token}"},
    )
    assert res.status_code == 200
    assert isinstance(res.json(), list)


# =====================================================================
# 2. Cross-Tenant User Account Hijacking Defense
# =====================================================================

@pytest.mark.asyncio
async def test_cross_tenant_user_reassignment_blocked(client: AsyncClient, db_session: AsyncSession, audit_test_setup):
    """
    Verify that an admin of Org 2 uploading a roster containing an employee email
    already belonging to Org 1 CANNOT steal or reassign that user.
    """
    admin2 = audit_test_setup["admin2"]
    emp1 = audit_test_setup["emp1"]
    org1 = audit_test_setup["org1"]

    admin2_token = create_supabase_test_token(sub=admin2.supabase_uid, email=admin2.email)

    new_email = f"new.emp.{uuid.uuid4().hex[:6]}@org2.com"
    roster_csv = f"email,name\n{emp1.email},Stolen Employee Name\n{new_email},Legit Org2 Emp".encode()

    res = await client.post(
        "/api/v1/auth/admin/configure-master-key",
        headers={"Authorization": f"Bearer {admin2_token}"},
        data={"master_api_key": "sk-new-org2-master-key", "ai_provider": "openai"},
        files={"file": ("personnel.csv", roster_csv, "text/csv")},
    )

    assert res.status_code == 200
    data = res.json()
    # Stolen employee email must NOT be in newly authorized list
    assert emp1.email not in data["newly_authorized_employees"]
    assert new_email in data["newly_authorized_employees"]

    # Verify in DB that emp1's organization_id was NOT modified
    await db_session.refresh(emp1)
    assert emp1.organization_id == org1.id


# =====================================================================
# 3. File Size & Decompression Bomb (Zip-Bomb) Defense
# =====================================================================

def test_oversized_file_rejected_by_document_parser():
    """Verify that files exceeding the maximum size limit are rejected immediately."""
    fake_huge_content = b"A" * (MAX_PARSER_FILE_SIZE + 1024)
    with pytest.raises(ValueError) as exc:
        extract_text_from_file_bytes("large_policy.txt", fake_huge_content)
    assert "exceeds maximum allowed size" in str(exc.value)


def test_zip_bomb_detected_and_rejected():
    """Verify that a synthetic zip bomb with excessive expansion ratio is rejected."""
    # Create an in-memory zip archive with a highly compressed payload (e.g. 50MB of zeroes compressed into few KB)
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as z:
        # 25 MB uncompressed zero bytes
        z.writestr("word/document.xml", b"\x00" * (25 * 1024 * 1024))

    zip_bytes = zip_buffer.getvalue()

    with pytest.raises(ValueError) as exc:
        _validate_archive_safety(zip_bytes)
    assert "Decompression bomb detected" in str(exc.value)


# =====================================================================
# 4. Audit Log Service & Tenant Boundary Isolation
# =====================================================================

@pytest.mark.asyncio
async def test_audit_log_tenant_isolation(client: AsyncClient, db_session: AsyncSession, audit_test_setup):
    """Verify that admins can only access audit logs belonging to their own organization."""
    admin1 = audit_test_setup["admin1"]
    admin2 = audit_test_setup["admin2"]
    org1 = audit_test_setup["org1"]
    org2 = audit_test_setup["org2"]

    audit_service = AuditService(db_session)
    # Log an event for Org 1
    log1 = await audit_service.log_event(
        organization_id=org1.id,
        event_type="SECURITY_TEST_EVENT",
        description="Confidential Org 1 Audit Entry",
        actor_id=admin1.email,
    )
    # Log an event for Org 2
    log2 = await audit_service.log_event(
        organization_id=org2.id,
        event_type="SECURITY_TEST_EVENT",
        description="Confidential Org 2 Audit Entry",
        actor_id=admin2.email,
    )

    admin1_token = create_supabase_test_token(sub=admin1.supabase_uid, email=admin1.email)
    admin2_token = create_supabase_test_token(sub=admin2.supabase_uid, email=admin2.email)

    # Admin 1 lists logs: should see log1, NEVER log2
    res1 = await client.get(
        "/api/v1/audit-logs",
        headers={"Authorization": f"Bearer {admin1_token}"},
    )
    assert res1.status_code == 200
    ids1 = [item["id"] for item in res1.json()]
    assert str(log1.id) in ids1
    assert str(log2.id) not in ids1

    # Admin 2 lists logs: should see log2, NEVER log1
    res2 = await client.get(
        "/api/v1/audit-logs",
        headers={"Authorization": f"Bearer {admin2_token}"},
    )
    assert res2.status_code == 200
    ids2 = [item["id"] for item in res2.json()]
    assert str(log2.id) in ids2
    assert str(log1.id) not in ids2

    # Admin 1 attempts to fetch Org 2's log directly by ID: must be 404 Not Found (tenant-isolated)
    res_cross = await client.get(
        f"/api/v1/audit-logs/{log2.id}",
        headers={"Authorization": f"Bearer {admin1_token}"},
    )
    assert res_cross.status_code == 404


# =====================================================================
# 5. Security Scan Details Endpoint & Tenant Boundary Isolation
# =====================================================================

@pytest.mark.asyncio
async def test_scan_details_tenant_isolation(client: AsyncClient, db_session: AsyncSession, audit_test_setup):
    """Verify that GET /api/v1/scans/{scan_id} rejects cross-tenant access with 403 Forbidden."""
    admin1 = audit_test_setup["admin1"]
    admin2 = audit_test_setup["admin2"]
    org1 = audit_test_setup["org1"]

    # Create a scan under Org 1
    scan = ThreatScan(
        prompt_hash="112233445566778899aabbccddeeff00112233445566778899aabbccddeeff00",
        verdict="BLOCKED",
        threat_score=95.0,
        detected_threats=[{"category": "PROMPT_INJECTION"}],
        latency_ms=12,
        metadata_info={"prompt_preview": "Confidential internal prompt"},
        organization_id=org1.id,
    )
    db_session.add(scan)
    await db_session.commit()
    await db_session.refresh(scan)

    admin1_token = create_supabase_test_token(sub=admin1.supabase_uid, email=admin1.email)
    admin2_token = create_supabase_test_token(sub=admin2.supabase_uid, email=admin2.email)

    # Admin 1 queries own scan: 200 OK
    res_own = await client.get(
        f"/api/v1/scans/{scan.id}",
        headers={"Authorization": f"Bearer {admin1_token}"},
    )
    assert res_own.status_code == 200
    assert res_own.json()["id"] == str(scan.id)

    # Admin 2 queries Org 1's scan: 403 Forbidden (cross-tenant prohibited)
    res_cross = await client.get(
        f"/api/v1/scans/{scan.id}",
        headers={"Authorization": f"Bearer {admin2_token}"},
    )
    assert res_cross.status_code == 403
    assert "Cross-tenant access prohibited" in res_cross.json()["detail"]
