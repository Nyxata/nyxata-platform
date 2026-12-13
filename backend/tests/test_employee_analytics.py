import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_supabase_test_token
from app.models.organization import Organization
from app.models.security import ThreatScan
from app.models.user import User


@pytest.fixture
async def setup_analytics_data(db_session: AsyncSession):
    uid = uuid.uuid4().hex[:8]
    # 1. Organization A
    org_a = Organization(
        id=uuid.uuid4(),
        name=f"Org Analytics Alpha {uid}",
        slug=f"org-alpha-{uid}",
        master_api_key=f"sk-alpha-master-key-{uid}",
    )
    db_session.add(org_a)

    # 2. Organization B (for cross-tenant testing)
    org_b = Organization(
        id=uuid.uuid4(),
        name=f"Org Analytics Beta {uid}",
        slug=f"org-beta-{uid}",
        master_api_key=f"sk-beta-master-key-{uid}",
    )
    db_session.add(org_b)

    # 3. Users in Org A: Employee A, Employee B, Admin A
    email_emp_a = f"emp_a_{uid}@alpha.corp"
    email_emp_b = f"emp_b_{uid}@alpha.corp"
    email_admin_a = f"admin_a_{uid}@alpha.corp"
    email_emp_c = f"emp_c_{uid}@beta.corp"

    emp_a_id = uuid.uuid4()
    emp_a = User(
        id=emp_a_id,
        supabase_uid=f"sub_emp_a_{uid}",
        email=email_emp_a,
        hashed_password="fakehashedpw",
        role="member",
        is_active=True,
        organization_id=org_a.id,
    )
    db_session.add(emp_a)

    emp_b_id = uuid.uuid4()
    emp_b = User(
        id=emp_b_id,
        supabase_uid=f"sub_emp_b_{uid}",
        email=email_emp_b,
        hashed_password="fakehashedpw",
        role="member",
        is_active=True,
        organization_id=org_a.id,
    )
    db_session.add(emp_b)

    admin_a_id = uuid.uuid4()
    admin_a = User(
        id=admin_a_id,
        supabase_uid=f"sub_admin_a_{uid}",
        email=email_admin_a,
        hashed_password="fakehashedpw",
        role="admin",
        is_active=True,
        organization_id=org_a.id,
    )
    db_session.add(admin_a)

    # 4. User in Org B: Employee C
    emp_c_id = uuid.uuid4()
    emp_c = User(
        id=emp_c_id,
        supabase_uid=f"sub_emp_c_{uid}",
        email=email_emp_c,
        hashed_password="fakehashedpw",
        role="member",
        is_active=True,
        organization_id=org_b.id,
    )
    db_session.add(emp_c)

    await db_session.commit()

    token_emp_a = create_supabase_test_token(
        sub=emp_a.supabase_uid,
        email=emp_a.email,
        app_metadata={"role": "member"},
    )
    token_emp_b = create_supabase_test_token(
        sub=emp_b.supabase_uid,
        email=emp_b.email,
        app_metadata={"role": "member"},
    )
    token_admin_a = create_supabase_test_token(
        sub=admin_a.supabase_uid,
        email=admin_a.email,
        app_metadata={"role": "admin"},
    )

    return {
        "org_a": org_a,
        "org_b": org_b,
        "emp_a": emp_a,
        "emp_b": emp_b,
        "admin_a": admin_a,
        "emp_c": emp_c,
        "token_emp_a": token_emp_a,
        "token_emp_b": token_emp_b,
        "token_admin_a": token_admin_a,
    }


@pytest.mark.asyncio
async def test_employee_analytics_empty_state(client: AsyncClient, setup_analytics_data):
    """An employee with zero prompt events gets accurate zero-state metrics and 100% protection rate."""
    token = setup_analytics_data["token_emp_a"]
    res = await client.get(
        "/api/v1/scans/employee/analytics?time_period=30d",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    data = res.json()

    assert data["total_prompts"] == 0
    assert data["blocked_prompts"] == 0
    assert data["redacted_prompts"] == 0
    assert data["allowed_prompts"] == 0
    assert data["prompts_containing_restricted_content"] == 0
    assert data["data_leak_prevention_percentage"] == 100.0
    assert "formula" in data["prevention_percentage_formula"].lower() or "(" in data["prevention_percentage_formula"]
    assert "limitation" in data["limitation_disclaimer"].lower()
    assert data["exposure_severity_breakdown"] == {"low": 0, "medium": 0, "high": 0, "critical": 0}
    assert data["daily_timeline"] == []
    assert data["recent_activity"] == []


@pytest.mark.asyncio
async def test_employee_analytics_calculation_accuracy(client: AsyncClient, db_session: AsyncSession, setup_analytics_data):
    """Seed real security events and verify calculation of metrics, severity breakdown, and prevention rate."""
    org_a = setup_analytics_data["org_a"]
    emp_a = setup_analytics_data["emp_a"]
    now = datetime.now(UTC)

    # 1. Benign safe prompt
    s1 = ThreatScan(
        prompt_hash="hash_safe_1",
        verdict="SAFE",
        threat_score=0.0,
        detected_threats=[],
        latency_ms=120,
        metadata_info={"user_id": str(emp_a.id), "user_email": emp_a.email, "model_used": "gpt-4o"},
        organization_id=org_a.id,
        created_at=now - timedelta(hours=2),
    )
    # 2. Another benign safe prompt
    s2 = ThreatScan(
        prompt_hash="hash_safe_2",
        verdict="ALLOW",
        threat_score=5.0,
        detected_threats=[],
        latency_ms=150,
        metadata_info={"user_id": str(emp_a.id), "user_email": emp_a.email, "model_used": "gpt-4o"},
        organization_id=org_a.id,
        created_at=now - timedelta(hours=4),
    )
    # 3. Blocked prompt with High severity PII
    s3 = ThreatScan(
        prompt_hash="hash_blocked_pii",
        verdict="BLOCKED",
        threat_score=85.0,
        detected_threats=[
            {"category": "PII_LEAK", "severity": "HIGH", "rule_name": "Block SSN Pattern", "confidence": 0.98}
        ],
        latency_ms=90,
        metadata_info={"user_id": str(emp_a.id), "user_email": emp_a.email, "model_used": "gpt-4o"},
        organization_id=org_a.id,
        created_at=now - timedelta(hours=6),
    )
    # 4. Redacted prompt with Medium severity confidential info
    s4 = ThreatScan(
        prompt_hash="hash_redacted_conf",
        verdict="REDACTED",
        threat_score=50.0,
        detected_threats=[
            {"category": "CONFIDENTIAL_KEY", "severity": "MEDIUM", "rule_name": "API Key Redactor", "confidence": 0.90}
        ],
        latency_ms=110,
        metadata_info={"user_id": str(emp_a.id), "user_email": emp_a.email, "model_used": "claude-3-5-sonnet"},
        organization_id=org_a.id,
        created_at=now - timedelta(hours=8),
    )
    # 5. Flagged prompt with Medium risk score
    s5 = ThreatScan(
        prompt_hash="hash_flagged_prompt",
        verdict="FLAGGED",
        threat_score=35.0,
        detected_threats=[
            {"category": "SUSPICIOUS_PROMPT", "severity": "LOW", "rule_name": "Prompt Anomaly", "confidence": 0.65}
        ],
        latency_ms=140,
        metadata_info={"user_id": str(emp_a.id), "user_email": emp_a.email, "model_used": "gpt-4o"},
        organization_id=org_a.id,
        created_at=now - timedelta(hours=10),
    )

    db_session.add_all([s1, s2, s3, s4, s5])
    await db_session.commit()

    token = setup_analytics_data["token_emp_a"]
    res = await client.get(
        "/api/v1/scans/employee/analytics?time_period=30d",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    data = res.json()

    # Core Counts
    assert data["total_prompts"] == 5
    assert data["blocked_prompts"] == 1
    assert data["redacted_prompts"] == 1
    assert data["allowed_prompts"] == 2
    assert data["prompts_containing_restricted_content"] == 3

    # Prevention Percentage: ((1 blocked + 1 redacted) / 3 restricted) * 100 = 66.7%
    assert data["data_leak_prevention_percentage"] == 66.7

    # Severity Breakdown:
    # s1: LOW (score 0)
    # s2: LOW (score 5)
    # s3: HIGH (score 85, severity HIGH)
    # s4: MEDIUM (score 50, severity MEDIUM)
    # s5: MEDIUM (score 35)
    assert data["exposure_severity_breakdown"]["critical"] == 0
    assert data["exposure_severity_breakdown"]["high"] == 1
    assert data["exposure_severity_breakdown"]["medium"] == 2
    assert data["exposure_severity_breakdown"]["low"] == 2

    # Threat Categories
    assert data["threat_categories"]["PII_LEAK"] == 1
    assert data["threat_categories"]["CONFIDENTIAL_KEY"] == 1
    assert data["threat_categories"]["SUSPICIOUS_PROMPT"] == 1

    # Daily Timeline
    assert len(data["daily_timeline"]) >= 1
    total_timeline_prompts = sum(d["total_prompts"] for d in data["daily_timeline"])
    blocked_timeline_prompts = sum(d["blocked_prompts"] for d in data["daily_timeline"])
    redacted_timeline_prompts = sum(d["redacted_prompts"] for d in data["daily_timeline"])
    restricted_timeline_prompts = sum(d["restricted_content_prompts"] for d in data["daily_timeline"])
    assert total_timeline_prompts == 5
    assert blocked_timeline_prompts == 1
    assert redacted_timeline_prompts == 1
    assert restricted_timeline_prompts == 3

    # Recent Activity
    assert len(data["recent_activity"]) == 5
    first_activity = data["recent_activity"][0]
    assert "prompt_hash" in first_activity
    assert "verdict" in first_activity


@pytest.mark.asyncio
async def test_employee_cannot_access_other_employee_analytics(client: AsyncClient, setup_analytics_data):
    """Standard employee cannot spy on or query peer employee metrics (RBAC isolation)."""
    token_emp_a = setup_analytics_data["token_emp_a"]
    emp_b = setup_analytics_data["emp_b"]

    # Attempt to query Employee B by ID
    res = await client.get(
        f"/api/v1/scans/employee/analytics?employee_id={emp_b.id}",
        headers={"Authorization": f"Bearer {token_emp_a}"},
    )
    assert res.status_code == 403
    assert "Access denied" in res.json()["detail"]

    # Attempt to query Employee B by email
    res_email = await client.get(
        f"/api/v1/scans/employee/analytics?employee_email={emp_b.email}",
        headers={"Authorization": f"Bearer {token_emp_a}"},
    )
    assert res_email.status_code == 403
    assert "Access denied" in res_email.json()["detail"]


@pytest.mark.asyncio
async def test_admin_can_query_employee_within_same_org(client: AsyncClient, setup_analytics_data):
    """Organization administrator can inspect any employee's analytics within their tenant."""
    token_admin_a = setup_analytics_data["token_admin_a"]
    emp_a = setup_analytics_data["emp_a"]

    res = await client.get(
        f"/api/v1/scans/employee/analytics?employee_id={emp_a.id}",
        headers={"Authorization": f"Bearer {token_admin_a}"},
    )
    assert res.status_code == 200
    assert res.json()["employee_id"] == str(emp_a.id)
    assert res.json()["employee_email"] == emp_a.email


@pytest.mark.asyncio
async def test_admin_cross_tenant_query_forbidden(client: AsyncClient, setup_analytics_data):
    """Admin cannot query employee from another tenant (cross-tenant security isolation)."""
    token_admin_a = setup_analytics_data["token_admin_a"]
    emp_c = setup_analytics_data["emp_c"]  # belongs to org_b

    res = await client.get(
        f"/api/v1/scans/employee/analytics?employee_id={emp_c.id}",
        headers={"Authorization": f"Bearer {token_admin_a}"},
    )
    assert res.status_code == 403
    assert "Cross-tenant access forbidden" in res.json()["detail"]


@pytest.mark.asyncio
async def test_date_filtering_accuracy(client: AsyncClient, db_session: AsyncSession, setup_analytics_data):
    """Verify time_period filtering isolates records within vs outside selected windows."""
    org_a = setup_analytics_data["org_a"]
    emp_b = setup_analytics_data["emp_b"]
    now = datetime.now(UTC)

    # 1. Event from 3 days ago (inside 7d, 30d, 90d, all)
    s_recent = ThreatScan(
        prompt_hash="hash_3d_ago",
        verdict="SAFE",
        threat_score=0.0,
        detected_threats=[],
        latency_ms=100,
        metadata_info={"user_id": str(emp_b.id), "user_email": emp_b.email},
        organization_id=org_a.id,
        created_at=now - timedelta(days=3),
    )
    # 2. Event from 20 days ago (inside 30d, 90d, all; outside 7d)
    s_mid = ThreatScan(
        prompt_hash="hash_20d_ago",
        verdict="BLOCKED",
        threat_score=95.0,
        detected_threats=[{"category": "PII", "severity": "CRITICAL"}],
        latency_ms=80,
        metadata_info={"user_id": str(emp_b.id), "user_email": emp_b.email},
        organization_id=org_a.id,
        created_at=now - timedelta(days=20),
    )
    # 3. Event from 60 days ago (inside 90d, all; outside 7d, 30d)
    s_old = ThreatScan(
        prompt_hash="hash_60d_ago",
        verdict="SAFE",
        threat_score=0.0,
        detected_threats=[],
        latency_ms=100,
        metadata_info={"user_id": str(emp_b.id), "user_email": emp_b.email},
        organization_id=org_a.id,
        created_at=now - timedelta(days=60),
    )

    db_session.add_all([s_recent, s_mid, s_old])
    await db_session.commit()

    token = setup_analytics_data["token_emp_b"]

    # 7-day query -> only 1 event
    res_7d = await client.get("/api/v1/scans/employee/analytics?time_period=7d", headers={"Authorization": f"Bearer {token}"})
    assert res_7d.status_code == 200
    assert res_7d.json()["total_prompts"] == 1

    # 30-day query -> 2 events
    res_30d = await client.get("/api/v1/scans/employee/analytics?time_period=30d", headers={"Authorization": f"Bearer {token}"})
    assert res_30d.status_code == 200
    assert res_30d.json()["total_prompts"] == 2
    assert res_30d.json()["blocked_prompts"] == 1

    # 90-day query -> 3 events
    res_90d = await client.get("/api/v1/scans/employee/analytics?time_period=90d", headers={"Authorization": f"Bearer {token}"})
    assert res_90d.status_code == 200
    assert res_90d.json()["total_prompts"] == 3


@pytest.mark.asyncio
async def test_my_analytics_alias_endpoint(client: AsyncClient, setup_analytics_data):
    """Verify /scans/my-analytics is a functional alias for the authenticated user."""
    token = setup_analytics_data["token_emp_a"]
    res = await client.get(
        "/api/v1/scans/my-analytics",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    assert res.json()["employee_email"] == setup_analytics_data["emp_a"].email
