import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import (
    CurrentOrgUserDep,
    RequireAdminRole,
    enforce_tenant_isolation,
)
from app.models.security import AuditLog, PolicyVersion, SecurityRule
from app.schemas.policy import (
    PolicyActivationResponse,
    PolicyAuditLogItem,
    PolicyVersionRead,
    PolicyVersionSummary,
    ProposedRuleUpdate,
)
from app.services.policy_engine.document_parser import (
    extract_proposed_rules_from_policy_doc,
    parse_structured_rules_file,
)

router = APIRouter()


@router.post(
    "/extract-and-propose",
    response_model=PolicyVersionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Extract proposed security rules from uploaded structured or document files",
)
async def extract_and_propose_policy(
    current_admin: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
) -> PolicyVersionRead:
    """
    Uploads a structured rules file (.csv, .json) or policy document (.pdf, .docx, .txt).
    Extracts proposed rules and creates a new PolicyVersion in PENDING_REVIEW status.
    Rules are NOT active until the administrator explicitly reviews and approves them.
    """
    filename = file.filename or "policy_document.txt"
    filename_lower = filename.lower()
    content = await file.read()

    # Determine file category
    if filename_lower.endswith(".csv"):
        source_type = "csv"
        raw_rules = parse_structured_rules_file(filename, content)
    elif filename_lower.endswith(".json"):
        source_type = "json"
        raw_rules = parse_structured_rules_file(filename, content)
    elif filename_lower.endswith(".pdf"):
        source_type = "pdf"
        raw_rules, _ = extract_proposed_rules_from_policy_doc(filename, content)
    elif filename_lower.endswith(".docx"):
        source_type = "docx"
        raw_rules, _ = extract_proposed_rules_from_policy_doc(filename, content)
    elif filename_lower.endswith((".txt", ".md")):
        source_type = "text"
        raw_rules, _ = extract_proposed_rules_from_policy_doc(filename, content)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{filename}'. Supported: .csv, .json, .pdf, .docx, .txt",
        )

    # Determine next incremental version number for tenant
    stmt_v = (
        select(PolicyVersion.version_number)
        .where(PolicyVersion.organization_id == current_admin.organization_id)
        .order_by(PolicyVersion.version_number.desc())
        .limit(1)
    )
    last_version = await db.scalar(stmt_v)
    next_version = (last_version or 0) + 1

    # Persist as PolicyVersion snapshot in PENDING_REVIEW state
    new_version = PolicyVersion(
        version_number=next_version,
        name=f"Policy v{next_version}: {filename}",
        description=f"Extracted from {filename} ({source_type.upper()}). Pending explicit administrator approval.",
        source_filename=filename,
        source_type=source_type,
        status="PENDING_REVIEW",
        proposed_rules=raw_rules,
        activated_rules_count=0,
        created_by_user_id=current_admin.id,
        organization_id=current_admin.organization_id,
    )
    db.add(new_version)
    await db.flush()

    # Audit Trail Entry
    audit_entry = AuditLog(
        event_type="POLICY_PROPOSED",
        actor_id=str(current_admin.email),
        description=f"Admin uploaded policy document '{filename}' (v{next_version}) and extracted {len(raw_rules)} proposed rules for review.",
        payload={
            "version_id": str(new_version.id),
            "version_number": next_version,
            "source_filename": filename,
            "source_type": source_type,
            "proposed_rules_count": len(raw_rules),
        },
        organization_id=current_admin.organization_id,
    )
    db.add(audit_entry)

    await db.commit()
    await db.refresh(new_version)
    return PolicyVersionRead.model_validate(new_version)


@router.get(
    "/versions",
    response_model=list[PolicyVersionSummary],
    summary="List all policy versions for current tenant",
)
async def list_policy_versions(
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[PolicyVersionSummary]:
    """Retrieve history of all policy versions and document snapshots for tenant."""
    stmt = (
        select(PolicyVersion)
        .where(PolicyVersion.organization_id == current_user.organization_id)
        .order_by(PolicyVersion.version_number.desc())
    )
    result = await db.execute(stmt)
    versions = result.scalars().all()

    summaries = []
    for v in versions:
        rules: list[dict[str, Any]] = v.proposed_rules if isinstance(v.proposed_rules, list) else []
        approved_count = sum(1 for r in rules if r.get("status") == "APPROVED")
        rejected_count = sum(1 for r in rules if r.get("status") == "REJECTED")
        summaries.append(
            PolicyVersionSummary(
                id=v.id,
                version_number=v.version_number,
                name=v.name,
                source_filename=v.source_filename,
                source_type=v.source_type,
                status=v.status,
                total_rules=len(rules),
                approved_rules=approved_count,
                rejected_rules=rejected_count,
                activated_rules_count=v.activated_rules_count,
                created_at=v.created_at,
                activated_at=v.activated_at,
            )
        )
    return summaries


@router.get(
    "/versions/{version_id}",
    response_model=PolicyVersionRead,
    summary="Get policy version details and proposed rules",
)
async def get_policy_version(
    version_id: uuid.UUID,
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PolicyVersionRead:
    """Retrieve full proposed rules and metadata for a specific policy version."""
    version = await db.get(PolicyVersion, version_id)
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy version not found",
        )

    enforce_tenant_isolation(version.organization_id, current_user)
    return PolicyVersionRead.model_validate(version)


@router.patch(
    "/versions/{version_id}/proposed-rules/{rule_id}",
    response_model=PolicyVersionRead,
    summary="Modify or review a proposed rule in a draft policy version",
)
async def update_proposed_rule(
    version_id: uuid.UUID,
    rule_id: str,
    payload: ProposedRuleUpdate,
    current_admin: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PolicyVersionRead:
    """
    Allows admin to modify proposed rule attributes (action, severity, threshold, patterns)
    or approve/reject individual candidate rules prior to activation.
    """
    version = await db.get(PolicyVersion, version_id)
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy version not found",
        )

    enforce_tenant_isolation(version.organization_id, current_admin)

    if version.status == "ACTIVATED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot modify an already activated policy version. Propose a new policy document version to make updates.",
        )

    rules: list[dict[str, Any]] = list(version.proposed_rules) if isinstance(version.proposed_rules, list) else []
    target_rule = None
    target_idx = -1

    for idx, r in enumerate(rules):
        if str(r.get("id")) == str(rule_id):
            target_rule = dict(r)
            target_idx = idx
            break

    if target_rule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Proposed rule '{rule_id}' not found in policy version.",
        )

    # Apply updates
    update_data = payload.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        if val is not None:
            if field in ("action", "severity", "rule_type", "status"):
                target_rule[field] = str(val).upper()
            else:
                target_rule[field] = val

    rules[target_idx] = target_rule
    version.proposed_rules = rules
    db.add(version)

    # Log audit event
    audit_entry = AuditLog(
        event_type="POLICY_RULE_MODIFIED",
        actor_id=str(current_admin.email),
        description=f"Admin modified proposed rule '{target_rule.get('name')}' in Policy Version #{version.version_number}.",
        payload={
            "version_id": str(version.id),
            "rule_id": rule_id,
            "modified_fields": list(update_data.keys()),
            "status": target_rule.get("status"),
            "action": target_rule.get("action"),
        },
        organization_id=current_admin.organization_id,
    )
    db.add(audit_entry)

    await db.commit()
    await db.refresh(version)
    return PolicyVersionRead.model_validate(version)


@router.post(
    "/versions/{version_id}/activate",
    response_model=PolicyActivationResponse,
    summary="Explicitly approve and activate a policy version into live security rules",
)
async def activate_policy_version(
    version_id: uuid.UUID,
    current_admin: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PolicyActivationResponse:
    """
    Explicit Administrator Approval Step:
    Transforms approved proposed rules from this version into live active SecurityRules.
    Supersedes older versions and logs an immutable audit trail.
    """
    version = await db.get(PolicyVersion, version_id)
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy version not found",
        )

    enforce_tenant_isolation(version.organization_id, current_admin)

    rules: list[dict[str, Any]] = version.proposed_rules if isinstance(version.proposed_rules, list) else []
    # Filter rules to activate (all non-rejected, enabled rules)
    eligible_rules = [
        r for r in rules
        if r.get("status") != "REJECTED" and r.get("is_enabled", True) is not False
    ]

    if not eligible_rules:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot activate policy version: No approved or active rules exist in this version.",
        )

    # Mark prior active policy versions as SUPERSEDED
    stmt_prior = (
        select(PolicyVersion)
        .where(
            PolicyVersion.organization_id == current_admin.organization_id,
            PolicyVersion.status == "ACTIVATED",
            PolicyVersion.id != version.id,
        )
    )
    prior_res = await db.execute(stmt_prior)
    for prior in prior_res.scalars().all():
        prior.status = "SUPERSEDED"
        db.add(prior)

    # Convert eligible rules to live SecurityRule records
    created_rule_ids: list[uuid.UUID] = []
    for r in eligible_rules:
        rule_name = r.get("name") or "Enforced Policy Rule"
        rule_type = str(r.get("rule_type", "KEYWORD_FILTER")).upper()
        action = str(r.get("action", "BLOCK")).upper()
        severity = str(r.get("severity", "HIGH")).upper()
        threshold = float(r.get("threshold", 0.80))
        patterns = r.get("restricted_patterns", [])
        fields = r.get("sensitive_fields", [])

        config: dict[str, Any] = {
            "source_policy_version": str(version.id),
            "source_filename": version.source_filename,
            "version_number": version.version_number,
            "restricted_patterns": patterns,
            "sensitive_fields": fields,
        }
        if patterns:
            config["blocked_keywords"] = patterns
        if fields:
            config["sensitive_categories"] = fields

        sec_rule = SecurityRule(
            name=rule_name,
            rule_type=rule_type,
            action=action,
            severity=severity,
            threshold=threshold,
            is_enabled=True,
            configuration=config,
            organization_id=current_admin.organization_id,
        )
        db.add(sec_rule)
        await db.flush()
        created_rule_ids.append(sec_rule.id)

    # Update version status to ACTIVATED
    version.status = "ACTIVATED"
    version.activated_at = datetime.now(UTC)
    version.activated_rules_count = len(created_rule_ids)
    db.add(version)

    # Record Audit Log
    audit_entry = AuditLog(
        event_type="POLICY_ACTIVATED",
        actor_id=str(current_admin.email),
        description=f"Admin explicitly approved and activated Policy Version #{version.version_number} ('{version.name}') with {len(created_rule_ids)} active security guardrails.",
        payload={
            "version_id": str(version.id),
            "version_number": version.version_number,
            "source_filename": version.source_filename,
            "activated_rules_count": len(created_rule_ids),
            "rule_ids": [str(rid) for rid in created_rule_ids],
        },
        organization_id=current_admin.organization_id,
    )
    db.add(audit_entry)

    await db.commit()

    return PolicyActivationResponse(
        version_id=version.id,
        version_number=version.version_number,
        status="ACTIVATED",
        activated_rules_count=len(created_rule_ids),
        active_rule_ids=created_rule_ids,
        message=f"Policy Version #{version.version_number} successfully activated. {len(created_rule_ids)} rules deployed to live enforcement.",
    )


@router.post(
    "/versions/{version_id}/reject",
    response_model=PolicyVersionRead,
    summary="Reject a proposed policy version",
)
async def reject_policy_version(
    version_id: uuid.UUID,
    current_admin: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PolicyVersionRead:
    """Explicitly reject a proposed policy draft snapshot."""
    version = await db.get(PolicyVersion, version_id)
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy version not found",
        )

    enforce_tenant_isolation(version.organization_id, current_admin)

    version.status = "REJECTED"
    db.add(version)

    audit_entry = AuditLog(
        event_type="POLICY_REJECTED",
        actor_id=str(current_admin.email),
        description=f"Admin rejected Policy Version #{version.version_number} ('{version.name}').",
        payload={
            "version_id": str(version.id),
            "version_number": version.version_number,
        },
        organization_id=current_admin.organization_id,
    )
    db.add(audit_entry)

    await db.commit()
    await db.refresh(version)
    return PolicyVersionRead.model_validate(version)


@router.get(
    "/audit-logs",
    response_model=list[PolicyAuditLogItem],
    summary="Retrieve tenant policy and guardrail change audit trail",
)
async def list_policy_audit_logs(
    current_admin: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[PolicyAuditLogItem]:
    """Retrieve immutable audit trail of policy uploads, reviews, rule modifications, and activations."""
    stmt = (
        select(AuditLog)
        .where(AuditLog.organization_id == current_admin.organization_id)
        .order_by(AuditLog.created_at.desc())
    )
    result = await db.execute(stmt)
    logs = result.scalars().all()
    return [PolicyAuditLogItem.model_validate(log_item) for log_item in logs]
