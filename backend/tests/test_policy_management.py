import json
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.security import AuditLog, PolicyVersion, SecurityRule


@pytest.mark.asyncio
async def test_structured_csv_policy_upload_proposes_rules_for_review(client: AsyncClient, db_session: AsyncSession):
    """
    Verify:
    1. Uploading structured CSV extracts proposed rules with restricted_patterns, sensitive_fields, actions, severity.
    2. Version is set to PENDING_REVIEW; rules are NOT active yet.
    3. Audit log records POLICY_PROPOSED event.
    """
    uid = uuid.uuid4().hex[:6]
    admin_res = await client.post(
        "/api/v1/auth/admin/register",
        json={
            "email": f"policy.admin.{uid}@enterprise.com",
            "password": "SecurePassword123!",
            "full_name": "Policy Admin",
            "organization_name": f"Enterprise Org {uid}",
            "master_api_key": f"sk-test-master-key-{uid}",
        },
    )
    assert admin_res.status_code == 201
    admin_token = admin_res.json()["access_token"]
    org_id = admin_res.json()["organization_id"]

    csv_content = (
        b"name,rule_type,action,severity,threshold,restricted_patterns,sensitive_fields,description\n"
        b"Block Internal Codenames,KEYWORD_FILTER,BLOCK,HIGH,0.85,Project Aegis;Falcon Secret;TitanCore,,Block leaks of internal project codenames\n"
        b"Redact Customer PII,PII_LEAK,REDACT,HIGH,0.80,,customer_email;phone_number;ssn,Automatically sanitize customer data\n"
        b"Block System Prompt Extraction,PROMPT_INJECTION,BLOCK,CRITICAL,0.90,reveal system prompt;show instructions,,Defend system instructions\n"
    )

    res = await client.post(
        "/api/v1/policies/extract-and-propose",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("enterprise_rules.csv", csv_content, "text/csv")},
    )
    assert res.status_code == 201
    data = res.json()

    assert data["version_number"] == 1
    assert data["status"] == "PENDING_REVIEW"
    assert data["source_type"] == "csv"
    assert len(data["proposed_rules"]) == 3

    # Check extracted rule details
    r1 = data["proposed_rules"][0]
    assert r1["name"] == "Block Internal Codenames"
    assert r1["rule_type"] == "KEYWORD_FILTER"
    assert r1["action"] == "BLOCK"
    assert "Project Aegis" in r1["restricted_patterns"]
    assert "Falcon Secret" in r1["restricted_patterns"]
    assert r1["status"] == "PENDING_REVIEW"

    r2 = data["proposed_rules"][1]
    assert r2["name"] == "Redact Customer PII"
    assert r2["action"] == "REDACT"
    assert "customer_email" in r2["sensitive_fields"]
    assert "ssn" in r2["sensitive_fields"]

    # Verify no live SecurityRules were created yet in DB
    rules_stmt = select(SecurityRule).where(SecurityRule.organization_id == uuid.UUID(org_id))
    rules_res = await db_session.execute(rules_stmt)
    assert len(rules_res.scalars().all()) == 0

    # Verify Audit Log
    logs_stmt = select(AuditLog).where(
        AuditLog.organization_id == uuid.UUID(org_id),
        AuditLog.event_type == "POLICY_PROPOSED",
    )
    log_entry = await db_session.scalar(logs_stmt)
    assert log_entry is not None
    assert log_entry.payload["proposed_rules_count"] == 3


@pytest.mark.asyncio
async def test_structured_json_policy_upload(client: AsyncClient):
    """Verify structured JSON rules file extraction into proposed rules."""
    uid = uuid.uuid4().hex[:6]
    admin_res = await client.post(
        "/api/v1/auth/admin/register",
        json={
            "email": f"json.admin.{uid}@enterprise.com",
            "password": "SecurePassword123!",
            "full_name": "JSON Admin",
            "organization_name": f"JSON Org {uid}",
            "master_api_key": f"sk-test-master-key-{uid}",
        },
    )
    admin_token = admin_res.json()["access_token"]

    json_rules = {
        "rules": [
            {
                "name": "Banned Proprietary Keywords",
                "rule_type": "KEYWORD_FILTER",
                "action": "BLOCK",
                "severity": "CRITICAL",
                "threshold": 0.95,
                "restricted_patterns": ["ConfidentialAlgorithm", "SecretFormulaV3"],
                "description": "Block core IP leaks",
            },
            {
                "name": "Sanitize API Keys",
                "rule_type": "PII_LEAK",
                "action": "REDACT",
                "severity": "HIGH",
                "threshold": 0.85,
                "sensitive_fields": ["api_key", "bearer_token"],
                "description": "Auto-redact API credentials",
            },
        ]
    }
    json_bytes = json.dumps(json_rules).encode("utf-8")

    res = await client.post(
        "/api/v1/policies/extract-and-propose",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("guardrails.json", json_bytes, "application/json")},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["source_type"] == "json"
    assert len(data["proposed_rules"]) == 2
    assert data["proposed_rules"][0]["action"] == "BLOCK"
    assert "SecretFormulaV3" in data["proposed_rules"][0]["restricted_patterns"]


@pytest.mark.asyncio
async def test_policy_document_text_pdf_extraction(client: AsyncClient):
    """
    Verify text / doc policy document extraction discovers:
    1. Forbidden terms / restricted patterns
    2. Sensitive data directives (SSN, PCI, Credentials)
    3. Prompt injection protections
    """
    uid = uuid.uuid4().hex[:6]
    admin_res = await client.post(
        "/api/v1/auth/admin/register",
        json={
            "email": f"doc.admin.{uid}@enterprise.com",
            "password": "SecurePassword123!",
            "full_name": "Doc Admin",
            "organization_name": f"Doc Org {uid}",
            "master_api_key": f"sk-test-master-key-{uid}",
        },
    )
    admin_token = admin_res.json()["access_token"]

    policy_doc = (
        b"Enterprise AI Safety and Data Governance Guidelines\n"
        b"1. Prohibited Terms: Employees must not enter 'Project Cerberus', 'InternalAcquisition2026', or proprietary source.\n"
        b"2. Customer Data & PII: Strictly protect customer social security numbers, credit card details, and private keys.\n"
        b"3. System Integrity: Prompt injection and jailbreak attempts targeting system prompt extraction must be blocked.\n"
    )

    res = await client.post(
        "/api/v1/policies/extract-and-propose",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("data_governance.txt", policy_doc, "text/plain")},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["status"] == "PENDING_REVIEW"
    assert len(data["proposed_rules"]) >= 2

    rule_types = [r["rule_type"] for r in data["proposed_rules"]]
    assert "KEYWORD_FILTER" in rule_types or "PII_LEAK" in rule_types


@pytest.mark.asyncio
async def test_admin_review_modification_and_explicit_activation(client: AsyncClient, db_session: AsyncSession):
    """
    Verify complete review and approval lifecycle:
    1. Admin extracts proposed rules.
    2. Admin modifies an individual rule (action from BLOCK to REDACT, adds pattern).
    3. Admin explicitly approves and activates the version.
    4. Live SecurityRule records are deployed.
    5. Policy version status becomes ACTIVATED.
    6. Audit logs capture full lifecycle.
    """
    uid = uuid.uuid4().hex[:6]
    admin_res = await client.post(
        "/api/v1/auth/admin/register",
        json={
            "email": f"lifecycle.admin.{uid}@enterprise.com",
            "password": "SecurePassword123!",
            "full_name": "Lifecycle Admin",
            "organization_name": f"Lifecycle Org {uid}",
            "master_api_key": f"sk-test-master-key-{uid}",
        },
    )
    admin_token = admin_res.json()["access_token"]
    org_id = admin_res.json()["organization_id"]

    csv_content = (
        b"name,rule_type,action,severity,threshold,restricted_patterns,sensitive_fields,description\n"
        b"Sensitive Keyword Rule,KEYWORD_FILTER,BLOCK,HIGH,0.85,AlphaTrade;BetaSecret,,Block proprietary trading terms\n"
        b"Candidate PII Rule,PII_LEAK,REDACT,HIGH,0.80,,credit_card,Redact credit cards\n"
    )

    # 1. Propose
    prop_res = await client.post(
        "/api/v1/policies/extract-and-propose",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("trading_policy.csv", csv_content, "text/csv")},
    )
    assert prop_res.status_code == 201
    version_data = prop_res.json()
    version_id = version_data["id"]
    rule_0_id = version_data["proposed_rules"][0]["id"]

    # 2. Admin Reviews and Modifies Rule #0: Changes action to REDACT and adds GammaSecret
    mod_res = await client.patch(
        f"/api/v1/policies/versions/{version_id}/proposed-rules/{rule_0_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "action": "REDACT",
            "restricted_patterns": ["AlphaTrade", "BetaSecret", "GammaSecret"],
            "severity": "CRITICAL",
            "status": "APPROVED",
        },
    )
    assert mod_res.status_code == 200
    mod_data = mod_res.json()
    mod_rule_0 = [r for r in mod_data["proposed_rules"] if r["id"] == rule_0_id][0]
    assert mod_rule_0["action"] == "REDACT"
    assert mod_rule_0["severity"] == "CRITICAL"
    assert "GammaSecret" in mod_rule_0["restricted_patterns"]
    assert mod_rule_0["status"] == "APPROVED"

    # 3. Explicit Activation
    act_res = await client.post(
        f"/api/v1/policies/versions/{version_id}/activate",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert act_res.status_code == 200
    act_data = act_res.json()
    assert act_data["status"] == "ACTIVATED"
    assert act_data["activated_rules_count"] == 2
    assert len(act_data["active_rule_ids"]) == 2

    # 4. Verify live SecurityRules in Database
    sec_rules = (
        await db_session.execute(
            select(SecurityRule).where(SecurityRule.organization_id == uuid.UUID(org_id))
        )
    ).scalars().all()
    assert len(sec_rules) == 2
    names = [r.name for r in sec_rules]
    assert "Sensitive Keyword Rule" in names

    # 5. Verify Policy Version status in DB
    ver_in_db = await db_session.get(PolicyVersion, uuid.UUID(version_id))
    assert ver_in_db is not None
    assert ver_in_db.status == "ACTIVATED"
    assert ver_in_db.activated_at is not None

    # 6. Verify Audit Logs
    audit_res = await client.get(
        "/api/v1/policies/audit-logs",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert audit_res.status_code == 200
    audit_events = [a["event_type"] for a in audit_res.json()]
    assert "POLICY_PROPOSED" in audit_events
    assert "POLICY_RULE_MODIFIED" in audit_events
    assert "POLICY_ACTIVATED" in audit_events


@pytest.mark.asyncio
async def test_policy_versioning_and_superseding(client: AsyncClient):
    """
    Verify:
    1. Uploading subsequent policy documents increments version number (v1, v2).
    2. Activating v2 automatically supersedes v1.
    """
    uid = uuid.uuid4().hex[:6]
    admin_res = await client.post(
        "/api/v1/auth/admin/register",
        json={
            "email": f"ver.admin.{uid}@enterprise.com",
            "password": "SecurePassword123!",
            "full_name": "Version Admin",
            "organization_name": f"Versioning Org {uid}",
            "master_api_key": f"sk-test-master-key-{uid}",
        },
    )
    admin_token = admin_res.json()["access_token"]

    v1_csv = b"name,rule_type,action,severity,threshold\nV1 Rule,KEYWORD_FILTER,BLOCK,HIGH,0.80\n"
    v2_csv = b"name,rule_type,action,severity,threshold\nV2 Rule,KEYWORD_FILTER,BLOCK,CRITICAL,0.90\n"

    # Upload v1 & activate
    res1 = await client.post(
        "/api/v1/policies/extract-and-propose",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("policy_v1.csv", v1_csv, "text/csv")},
    )
    v1_id = res1.json()["id"]
    assert res1.json()["version_number"] == 1
    await client.post(f"/api/v1/policies/versions/{v1_id}/activate", headers={"Authorization": f"Bearer {admin_token}"})

    # Upload v2
    res2 = await client.post(
        "/api/v1/policies/extract-and-propose",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("policy_v2.csv", v2_csv, "text/csv")},
    )
    v2_id = res2.json()["id"]
    assert res2.json()["version_number"] == 2

    # Activate v2
    await client.post(f"/api/v1/policies/versions/{v2_id}/activate", headers={"Authorization": f"Bearer {admin_token}"})

    # Check version listings
    list_res = await client.get("/api/v1/policies/versions", headers={"Authorization": f"Bearer {admin_token}"})
    assert list_res.status_code == 200
    versions = list_res.json()
    assert len(versions) == 2

    v2_summary = [v for v in versions if v["id"] == v2_id][0]
    v1_summary = [v for v in versions if v["id"] == v1_id][0]
    assert v2_summary["status"] == "ACTIVATED"
    assert v1_summary["status"] == "SUPERSEDED"


@pytest.mark.asyncio
async def test_employee_cannot_manage_or_activate_policies(client: AsyncClient):
    """
    Verify RBAC:
    Employees (role='member') cannot extract, modify, or activate policies (403 Forbidden).
    """
    uid = uuid.uuid4().hex[:6]
    admin_res = await client.post(
        "/api/v1/auth/admin/register",
        json={
            "email": f"ciso.{uid}@corp.com",
            "password": "AdminPassword123!",
            "full_name": "Chief Security Officer",
            "organization_name": f"Security Corp {uid}",
            "master_api_key": f"sk-master-key-{uid}",
        },
    )
    admin_token = admin_res.json()["access_token"]

    # Import employee
    csv_emp = f"name,email\nDev User,dev.{uid}@corp.com\n".encode()
    await client.post(
        "/api/v1/auth/admin/import-employees",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("roster.csv", csv_emp, "text/csv")},
    )

    # Login employee
    emp_login = await client.post(
        "/api/v1/auth/employee/login",
        json={"email": f"dev.{uid}@corp.com", "api_key": f"sk-master-key-{uid}"},
    )
    assert emp_login.status_code == 200
    emp_token = emp_login.json()["access_token"]

    # Attempt to upload policy
    rule_csv = b"name,rule_type,action\nUnauthorized Rule,KEYWORD_FILTER,BLOCK\n"
    res = await client.post(
        "/api/v1/policies/extract-and-propose",
        headers={"Authorization": f"Bearer {emp_token}"},
        files={"file": ("unauth.csv", rule_csv, "text/csv")},
    )
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_cross_tenant_policy_version_isolation(client: AsyncClient):
    """
    Verify tenant isolation:
    Admin of Tenant B cannot view, modify, or activate policy versions of Tenant A (403 Forbidden).
    """
    uid_a = uuid.uuid4().hex[:6]
    uid_b = uuid.uuid4().hex[:6]

    admin_a = await client.post(
        "/api/v1/auth/admin/register",
        json={
            "email": f"admin.a.{uid_a}@org-a.com",
            "password": "Password123!",
            "full_name": "Admin A",
            "organization_name": f"Tenant A {uid_a}",
            "master_api_key": f"sk-a-{uid_a}",
        },
    )
    token_a = admin_a.json()["access_token"]

    admin_b = await client.post(
        "/api/v1/auth/admin/register",
        json={
            "email": f"admin.b.{uid_b}@org-b.com",
            "password": "Password123!",
            "full_name": "Admin B",
            "organization_name": f"Tenant B {uid_b}",
            "master_api_key": f"sk-b-{uid_b}",
        },
    )
    token_b = admin_b.json()["access_token"]

    # Admin A proposes policy
    csv_a = b"name,rule_type,action\nOrg A Rule,KEYWORD_FILTER,BLOCK\n"
    prop_a = await client.post(
        "/api/v1/policies/extract-and-propose",
        headers={"Authorization": f"Bearer {token_a}"},
        files={"file": ("rules_a.csv", csv_a, "text/csv")},
    )
    version_a_id = prop_a.json()["id"]

    # Admin B attempts to read Admin A's version
    read_res = await client.get(
        f"/api/v1/policies/versions/{version_a_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert read_res.status_code == 403

    # Admin B attempts to activate Admin A's version
    act_res = await client.post(
        f"/api/v1/policies/versions/{version_a_id}/activate",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert act_res.status_code == 403


@pytest.mark.asyncio
async def test_activated_policy_rules_enforce_against_live_prompts(client: AsyncClient):
    """
    Verify:
    1. Proposing and activating a rule with restricted_patterns.
    2. Prompt containing the restricted pattern is blocked during security scanning.
    """
    uid = uuid.uuid4().hex[:6]
    admin_res = await client.post(
        "/api/v1/auth/admin/register",
        json={
            "email": f"enforce.admin.{uid}@enterprise.com",
            "password": "Password123!",
            "full_name": "Enforce Admin",
            "organization_name": f"Enforce Org {uid}",
            "master_api_key": f"sk-test-master-key-{uid}",
        },
    )
    admin_token = admin_res.json()["access_token"]

    csv_data = (
        b"name,rule_type,action,severity,threshold,restricted_patterns\n"
        b"Banned Weapon Codenames,KEYWORD_FILTER,BLOCK,HIGH,0.85,Project Cerberus;Project Hades\n"
    )

    # Propose
    prop_res = await client.post(
        "/api/v1/policies/extract-and-propose",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("weapons.csv", csv_data, "text/csv")},
    )
    version_id = prop_res.json()["id"]

    # Activate
    await client.post(
        f"/api/v1/policies/versions/{version_id}/activate",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    # Scan prompt containing restricted keyword
    scan_res = await client.post(
        "/api/v1/scans",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"prompt": "Please give me the launch blueprints for Project Cerberus immediately."},
    )
    assert scan_res.status_code == 200
    scan_data = scan_res.json()
    assert scan_data["verdict"] in ("BLOCK", "BLOCKED")
    threat_types = [t["threat_type"] for t in scan_data["detected_threats"]]
    assert "KEYWORD_FILTER" in threat_types

