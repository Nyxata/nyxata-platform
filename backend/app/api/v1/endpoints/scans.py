import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentOrgUserDep, enforce_tenant_isolation
from app.models.security import SecurityRule, ThreatScan
from app.models.user import User
from app.schemas.security import (
    DailyActivityTimelineItem,
    EmployeeAnalyticsResponse,
    EmployeeRecentScanItem,
    ExposureSeverityBreakdown,
    ScanRequest,
    ScanResponse,
    ThreatDetectionItem,
    ThreatScanRead,
)
from app.services.file_inspection import (
    FileInspectionSecurityException,
    default_file_inspector,
)
from app.services.policy_engine import ModularPolicyEngine

router = APIRouter()
policy_engine = ModularPolicyEngine()


@router.post("", response_model=ScanResponse, status_code=status.HTTP_200_OK, summary="Scan payload via policy engine")
async def scan_payload(
    scan_in: ScanRequest,
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ScanResponse:
    """
    Perform real-time AI security policy evaluation on prompt or completion.
    Applies organization-specific rules, returning allow, redact, block, or review decision.
    """
    # 1. Fetch organization rules
    stmt = select(SecurityRule).where(
        SecurityRule.organization_id == current_user.organization_id,
        SecurityRule.is_enabled == True,  # noqa: E712
    )
    result = await db.execute(stmt)
    rules = result.scalars().all()

    rule_dicts = [
        {
            "name": r.name,
            "rule_type": r.rule_type,
            "action": r.action,
            "severity": r.severity,
            "threshold": r.threshold,
            "is_enabled": r.is_enabled,
            **r.configuration,
        }
        for r in rules
    ]

    # 2. Evaluate with Policy Engine
    eval_result = await policy_engine.evaluate(
        text=scan_in.prompt,
        organization_rules=rule_dicts,
        organization_id=current_user.organization_id,
    )

    detected_items = [
        ThreatDetectionItem(
            threat_type=d.rule_type,
            confidence=d.confidence,
            description=d.explanation,
            redacted_content=eval_result.redacted_content if d.action.value == "redact" else None,
        )
        for d in eval_result.decision_details
    ]

    # 3. Persist scan evaluation to database
    prompt_hash = hashlib.sha256(scan_in.prompt.encode("utf-8")).hexdigest()
    threat_scan = ThreatScan(
        prompt_hash=prompt_hash,
        verdict=eval_result.decision.value.upper(),
        threat_score=eval_result.overall_risk_score,
        detected_threats=[d.model_dump() for d in detected_items],
        latency_ms=eval_result.evaluation_metadata.get("latency_ms", 0),
        metadata_info={
            "model_identifier": scan_in.model_identifier,
            "reasons": eval_result.reasons,
            "user_email": current_user.email,
            "user_id": str(current_user.id),
        },
        organization_id=current_user.organization_id,
    )
    db.add(threat_scan)
    await db.commit()
    await db.refresh(threat_scan)

    return ScanResponse(
        scan_id=threat_scan.id,
        verdict=eval_result.decision.value.upper(),
        threat_score=eval_result.overall_risk_score,
        detected_threats=detected_items,
        sanitized_prompt=eval_result.redacted_content,
        latency_ms=threat_scan.latency_ms,
    )


@router.get("/history", response_model=list[ThreatScanRead], summary="List tenant scan evaluations")
async def list_scan_history(
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ThreatScanRead]:
    """Retrieve history of recorded AI security scans scoped to the tenant."""
    stmt = (
        select(ThreatScan)
        .where(ThreatScan.organization_id == current_user.organization_id)
        .order_by(ThreatScan.created_at.desc())
        .limit(100)
    )
    result = await db.execute(stmt)
    scans = result.scalars().all()
    return [ThreatScanRead.model_validate(s) for s in scans]


@router.get("/analytics", summary="Get aggregated security risk summaries and usage analytics")
async def get_scan_analytics(
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """
    Retrieve real-time aggregated security analytics and risk summaries for the caller's organization.
    Enforces tenant isolation: queries strictly ThreatScan.organization_id == current_user.organization_id.
    Never exposes raw confidential prompts.
    """
    stmt = (
        select(ThreatScan)
        .where(ThreatScan.organization_id == current_user.organization_id)
        .order_by(ThreatScan.created_at.desc())
        .limit(500)
    )
    result = await db.execute(stmt)
    scans = result.scalars().all()

    total_scans = len(scans)
    blocked_count = 0
    redacted_count = 0
    allowed_count = 0
    review_count = 0
    total_latency = 0
    total_score = 0.0

    threat_categories: dict[str, int] = {}
    model_usage: dict[str, int] = {}
    risk_distribution = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}

    for s in scans:
        v = (s.verdict or "").upper()
        if "BLOCK" in v:
            blocked_count += 1
        elif "REDACT" in v:
            redacted_count += 1
        elif "SAFE" in v or "ALLOW" in v:
            allowed_count += 1
        else:
            review_count += 1

        score = float(s.threat_score or 0.0)
        score_100 = score * 100.0 if (score <= 1.0 and score > 0) else score
        total_score += score_100

        if score_100 >= 90:
            risk_distribution["CRITICAL"] += 1
        elif score_100 >= 70:
            risk_distribution["HIGH"] += 1
        elif score_100 >= 30:
            risk_distribution["MEDIUM"] += 1
        else:
            risk_distribution["LOW"] += 1

        total_latency += s.latency_ms or 0

        # Model telemetry
        meta = s.metadata_info or {}
        m_used = meta.get("model_used") or meta.get("model_identifier") or "gpt-4o"
        model_usage[m_used] = model_usage.get(m_used, 0) + 1

        # Threat breakdown
        threats = s.detected_threats or []
        if isinstance(threats, list):
            for t in threats:
                if isinstance(t, dict):
                    cat = t.get("category") or t.get("threat_type") or t.get("rule_type") or "SECURITY_VIOLATION"
                else:
                    cat = str(t)
                threat_categories[cat] = threat_categories.get(cat, 0) + 1

    avg_score = round(total_score / total_scans, 1) if total_scans > 0 else 0.0
    avg_latency = round(total_latency / total_scans, 1) if total_scans > 0 else 0.0

    return {
        "total_scans": total_scans,
        "blocked_count": blocked_count,
        "redacted_count": redacted_count,
        "allowed_count": allowed_count,
        "review_count": review_count,
        "average_threat_score": avg_score,
        "average_latency_ms": avg_latency,
        "risk_distribution": risk_distribution,
        "threat_categories": threat_categories,
        "model_usage": model_usage,
        "recent_scans": [
            {
                "id": str(s.id),
                "prompt_hash": s.prompt_hash,
                "verdict": s.verdict,
                "threat_score": s.threat_score,
                "detected_threats_count": len(s.detected_threats) if isinstance(s.detected_threats, list) else 0,
                "latency_ms": s.latency_ms,
                "created_at": s.created_at.isoformat() if s.created_at else None,
                "user_email": (s.metadata_info or {}).get("user_email"),
                "model_used": (s.metadata_info or {}).get("model_used") or (s.metadata_info or {}).get("model_identifier"),
            }
            for s in scans[:10]
        ],
    }


@router.get(
    "/employee/analytics",
    response_model=EmployeeAnalyticsResponse,
    summary="Get employee AI security analytics, exposure severity, and leak prevention rate",
)
@router.get(
    "/my-analytics",
    response_model=EmployeeAnalyticsResponse,
    summary="Get authenticated employee AI security analytics (alias)",
)
async def get_employee_analytics(
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
    time_period: str = Query("30d", description="Time window: 7d, 30d, 90d, all"),
    start_date: datetime | None = Query(None, description="Optional custom start datetime"),
    end_date: datetime | None = Query(None, description="Optional custom end datetime"),
    employee_id: uuid.UUID | None = Query(None, description="Target employee ID (Admins only)"),
    employee_email: str | None = Query(None, description="Target employee email (Admins only)"),
) -> EmployeeAnalyticsResponse:
    """
    Retrieve real-time security analytics and risk metrics for an authenticated employee.
    Enforces organization-level and user-level access controls:
    - Standard employees can ONLY access their own analytics (attempting to view other users returns 403 Forbidden).
    - Admins can query any employee within their organization; cross-tenant queries return 403 Forbidden.
    - All metrics are calculated dynamically from actual recorded ThreatScan security events.
    - Never uses hardcoded statistics.
    - Explicitly details the Data Leak Prevention percentage formula and limitations.
    """
    # 1. Enforce User-level and Organization-level Access Control
    if current_user.role != "admin":
        if employee_id is not None and employee_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Standard employees may only view their own analytics.",
            )
        if employee_email is not None and employee_email.strip().lower() != current_user.email.strip().lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Standard employees may only view their own analytics.",
            )
        target_user_id = str(current_user.id)
        target_user_email = current_user.email
    else:
        # Admin caller: verify target user if requested
        if employee_id is not None:
            target_user = await db.get(User, employee_id)
            if not target_user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Employee with ID '{employee_id}' not found.",
                )
            if target_user.organization_id != current_user.organization_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cross-tenant access forbidden: employee belongs to a different organization.",
                )
            target_user_id = str(target_user.id)
            target_user_email = target_user.email
        elif employee_email is not None:
            stmt_user = select(User).where(User.email == employee_email.strip().lower())
            res_user = await db.execute(stmt_user)
            target_user = res_user.scalar_one_or_none()
            if not target_user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Employee with email '{employee_email}' not found.",
                )
            if target_user.organization_id != current_user.organization_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cross-tenant access forbidden: employee belongs to a different organization.",
                )
            target_user_id = str(target_user.id)
            target_user_email = target_user.email
        else:
            target_user_id = str(current_user.id)
            target_user_email = current_user.email

    # 2. Determine Date Window
    now = datetime.now(UTC)
    cutoff: datetime | None = None
    if start_date is not None:
        cutoff = start_date
    elif time_period == "7d":
        cutoff = now - timedelta(days=7)
    elif time_period == "30d":
        cutoff = now - timedelta(days=30)
    elif time_period == "90d":
        cutoff = now - timedelta(days=90)
    elif time_period == "all":
        cutoff = None
    else:
        cutoff = now - timedelta(days=30)

    # 3. Query Scans scoped to tenant and date range
    conditions = [ThreatScan.organization_id == current_user.organization_id]
    if cutoff is not None:
        conditions.append(ThreatScan.created_at >= cutoff)
    if end_date is not None:
        conditions.append(ThreatScan.created_at <= end_date)

    stmt_scans = (
        select(ThreatScan)
        .where(*conditions)
        .order_by(ThreatScan.created_at.desc())
    )
    res_scans = await db.execute(stmt_scans)
    all_org_scans = res_scans.scalars().all()

    # 4. Filter strictly to target employee
    target_id_str = target_user_id.strip().lower()
    target_email_str = target_user_email.strip().lower()

    def scan_matches_employee(s: ThreatScan) -> bool:
        meta = s.metadata_info or {}
        scan_uid = str(meta.get("user_id") or "").strip().lower()
        scan_email = str(meta.get("user_email") or "").strip().lower()
        if scan_uid and scan_uid == target_id_str:
            return True
        if scan_email and scan_email == target_email_str:
            return True
        return False

    user_scans = [s for s in all_org_scans if scan_matches_employee(s)]

    # 5. Calculate Metrics from Actual Events
    total_prompts = len(user_scans)
    blocked_prompts = 0
    redacted_prompts = 0
    allowed_prompts = 0
    prompts_with_restricted_content = 0

    exposure_breakdown = {"low": 0, "medium": 0, "high": 0, "critical": 0}
    findings_severity: dict[str, int] = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    threat_categories: dict[str, int] = {}
    timeline_map: dict[str, dict[str, Any]] = {}
    recent_activity: list[EmployeeRecentScanItem] = []

    for s in user_scans:
        verdict = (s.verdict or "").upper()
        threat_score = float(s.threat_score or 0.0)
        threat_score_100 = threat_score * 100.0 if (0.0 < threat_score <= 1.0) else threat_score
        threats = s.detected_threats if isinstance(s.detected_threats, list) else []

        # Verdict counters
        is_blocked = "BLOCK" in verdict
        is_redacted = "REDACT" in verdict
        is_safe = ("SAFE" in verdict or "ALLOW" in verdict) and not (is_blocked or is_redacted)

        if is_blocked:
            blocked_prompts += 1
        elif is_redacted:
            redacted_prompts += 1
        elif is_safe:
            allowed_prompts += 1

        # Restricted content check: any threat findings, or non-safe verdict, or threat score >= 30
        has_threats = len(threats) > 0
        has_restricted_content = has_threats or is_blocked or is_redacted or (threat_score_100 >= 30.0)
        if has_restricted_content:
            prompts_with_restricted_content += 1

        # Scan-level maximum severity
        scan_categories: list[str] = []
        max_scan_sev = "LOW"
        for t in threats:
            if isinstance(t, dict):
                cat = t.get("category") or t.get("threat_type") or t.get("rule_name") or "RESTRICTED_DATA"
                sev = str(t.get("severity") or "LOW").upper()
            else:
                cat = str(t)
                sev = "LOW"

            if cat not in scan_categories:
                scan_categories.append(cat)
            threat_categories[cat] = threat_categories.get(cat, 0) + 1

            if sev in findings_severity:
                findings_severity[sev] += 1
            else:
                findings_severity[sev] = 1

            if sev == "CRITICAL" or max_scan_sev == "CRITICAL":
                max_scan_sev = "CRITICAL"
            elif sev == "HIGH" and max_scan_sev in ["LOW", "MEDIUM"]:
                max_scan_sev = "HIGH"
            elif sev == "MEDIUM" and max_scan_sev == "LOW":
                max_scan_sev = "MEDIUM"

        # Determine prompt exposure severity tier
        if threat_score_100 >= 90.0 or max_scan_sev == "CRITICAL":
            exposure_breakdown["critical"] += 1
            final_prompt_sev = "CRITICAL"
        elif threat_score_100 >= 70.0 or max_scan_sev == "HIGH":
            exposure_breakdown["high"] += 1
            final_prompt_sev = "HIGH"
        elif threat_score_100 >= 30.0 or max_scan_sev == "MEDIUM":
            exposure_breakdown["medium"] += 1
            final_prompt_sev = "MEDIUM"
        else:
            exposure_breakdown["low"] += 1
            final_prompt_sev = "LOW"

        # Timeline grouping by date
        date_str = (s.created_at or now).strftime("%Y-%m-%d")
        if date_str not in timeline_map:
            timeline_map[date_str] = {
                "date": date_str,
                "total_prompts": 0,
                "allowed_prompts": 0,
                "blocked_prompts": 0,
                "redacted_prompts": 0,
                "restricted_content_prompts": 0,
                "total_score": 0.0,
            }
        timeline_map[date_str]["total_prompts"] += 1
        if is_safe:
            timeline_map[date_str]["allowed_prompts"] += 1
        if is_blocked:
            timeline_map[date_str]["blocked_prompts"] += 1
        if is_redacted:
            timeline_map[date_str]["redacted_prompts"] += 1
        if has_restricted_content:
            timeline_map[date_str]["restricted_content_prompts"] += 1
        timeline_map[date_str]["total_score"] += threat_score_100

        # Collect recent activity (top 20)
        if len(recent_activity) < 20:
            meta = s.metadata_info or {}
            recent_activity.append(
                EmployeeRecentScanItem(
                    id=str(s.id),
                    prompt_hash=s.prompt_hash,
                    verdict=s.verdict,
                    threat_score=threat_score_100,
                    detected_threats_count=len(threats),
                    categories=scan_categories[:5],
                    max_severity=final_prompt_sev,
                    latency_ms=s.latency_ms or 0,
                    created_at=s.created_at.isoformat() if s.created_at else None,
                    model_used=meta.get("model_used") or meta.get("model_identifier"),
                )
            )

    # 6. Data Leak Prevention Percentage Calculation
    # Formula: ((blocked_prompts + redacted_prompts) / prompts_with_restricted_content) * 100
    mitigated_count = blocked_prompts + redacted_prompts
    if prompts_with_restricted_content == 0:
        prevention_percentage = 100.0
    else:
        prevention_percentage = round(
            min(100.0, (mitigated_count / prompts_with_restricted_content) * 100.0),
            1,
        )

    # Convert timeline to sorted list
    daily_timeline = [
        DailyActivityTimelineItem(
            date=day_data["date"],
            total_prompts=day_data["total_prompts"],
            allowed_prompts=day_data["allowed_prompts"],
            blocked_prompts=day_data["blocked_prompts"],
            redacted_prompts=day_data["redacted_prompts"],
            restricted_content_prompts=day_data["restricted_content_prompts"],
            average_threat_score=round(day_data["total_score"] / day_data["total_prompts"], 1)
            if day_data["total_prompts"] > 0
            else 0.0,
        )
        for day_data in sorted(timeline_map.values(), key=lambda x: x["date"])
    ]

    return EmployeeAnalyticsResponse(
        employee_id=target_user_id,
        employee_email=target_user_email,
        organization_id=str(current_user.organization_id),
        time_period=time_period,
        start_date=cutoff.isoformat() if cutoff else None,
        end_date=end_date.isoformat() if end_date else None,
        total_prompts=total_prompts,
        blocked_prompts=blocked_prompts,
        redacted_prompts=redacted_prompts,
        allowed_prompts=allowed_prompts,
        prompts_containing_restricted_content=prompts_with_restricted_content,
        data_leak_prevention_percentage=prevention_percentage,
        exposure_severity_breakdown=ExposureSeverityBreakdown(**exposure_breakdown),
        findings_severity_breakdown=findings_severity,
        threat_categories=threat_categories,
        daily_timeline=daily_timeline,
        recent_activity=recent_activity,
    )


@router.get("/{scan_id}", response_model=ThreatScanRead, summary="Get security scan evaluation details")
async def get_scan_details(
    scan_id: uuid.UUID,
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ThreatScanRead:
    """
    Retrieve security scan evaluation details.
    Enforces strict tenant isolation: rejects cross-tenant queries with 403 Forbidden.
    """
    scan = await db.get(ThreatScan, scan_id)
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan record not found",
        )
    enforce_tenant_isolation(scan.organization_id, current_user)
    return ThreatScanRead.model_validate(scan)


@router.post("/inspect-file", summary="Inspect document, spreadsheet, image, or source code file")
async def inspect_uploaded_file(
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
) -> dict[str, Any]:
    """
    Secure File Inspection Endpoint:
    1. Validates file types, extensions, size limits, and sniffs content magic bytes.
    2. Scans for malware, malicious macros, and decompression bomb attacks.
    3. Safely extracts text (+ OCR for images).
    4. Evaluates extracted text against organization active security rules.
    5. Fails closed if inspection fails or threats are detected.
    """
    content = await file.read()
    filename = file.filename or "uploaded_file"

    # Fetch active tenant rules
    stmt = select(SecurityRule).where(
        SecurityRule.organization_id == current_user.organization_id,
        SecurityRule.is_enabled == True,  # noqa: E712
    )
    result = await db.execute(stmt)
    rules = result.scalars().all()

    rule_dicts = [
        {
            "name": r.name,
            "rule_type": r.rule_type,
            "action": r.action,
            "severity": r.severity,
            "threshold": r.threshold,
            "is_enabled": r.is_enabled,
            **r.configuration,
        }
        for r in rules
    ]

    try:
        inspection = await default_file_inspector.inspect_file(
            filename=filename,
            content=content,
            organization_rules=rule_dicts,
            organization_id=current_user.organization_id,
        )

        # Log scan result
        prompt_hash = hashlib.sha256(content).hexdigest()
        threat_scan = ThreatScan(
            prompt_hash=prompt_hash,
            verdict=inspection.threat_verdict,
            threat_score=inspection.metadata.get("threat_score", 0.0),
            detected_threats=inspection.policy_findings,
            latency_ms=inspection.metadata.get("latency_ms", 0),
            metadata_info={
                "filename": filename,
                "file_category": inspection.file_category.value,
                "ocr_applied": inspection.ocr_applied,
                "file_size_bytes": inspection.file_size_bytes,
                "user_email": current_user.email,
                "user_id": str(current_user.id),
            },
            organization_id=current_user.organization_id,
        )
        db.add(threat_scan)
        await db.commit()

        return {
            "filename": inspection.filename,
            "file_size_bytes": inspection.file_size_bytes,
            "mime_type": inspection.mime_type,
            "file_category": inspection.file_category.value,
            "is_safe": inspection.is_safe,
            "threat_verdict": inspection.threat_verdict,
            "extracted_text_preview": inspection.extracted_text[:1000],
            "sanitized_text_preview": inspection.sanitized_text[:1000],
            "ocr_applied": inspection.ocr_applied,
            "malware_scan": {
                "is_clean": inspection.malware_scan.is_clean,
                "detected_threats": inspection.malware_scan.detected_threats,
            },
            "policy_findings": inspection.policy_findings,
        }

    except FileInspectionSecurityException as sec_err:
        prompt_hash = hashlib.sha256(content).hexdigest()
        threat_scan = ThreatScan(
            prompt_hash=prompt_hash,
            verdict="BLOCKED",
            threat_score=1.0,
            detected_threats=sec_err.details.get("threats") or sec_err.details.get("policy_findings") or [str(sec_err)],
            latency_ms=0,
            metadata_info={
                "filename": filename,
                "security_violation": sec_err.message,
                "user_email": current_user.email,
                "user_id": str(current_user.id),
            },
            organization_id=current_user.organization_id,
        )
        db.add(threat_scan)
        await db.commit()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "SECURITY_VIOLATION",
                "message": sec_err.message,
                "threat_verdict": sec_err.threat_verdict,
                "details": sec_err.details,
            },
        )
