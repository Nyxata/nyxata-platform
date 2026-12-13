import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentOrgUserDep, RequireAdminRole
from app.services.threat_intel.network_service import (
    ThreatIntelOptOutError,
    ThreatIntelRateLimitError,
    default_threat_intel_service,
)

router = APIRouter()


class ThreatIndicatorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    indicator_type: str
    pattern_signature: str
    indicator_hash: str
    category: str
    severity: str
    confidence_score: float
    corroboration_count: int
    status: str
    metadata_info: dict[str, Any] = Field(default_factory=dict)


class ThreatIndicatorSubmitRequest(BaseModel):
    finding_or_pattern: str = Field(..., min_length=5, description="Observed attack pattern or detection finding")
    category: str | None = Field(None, description="DIRECTIVE_OVERRIDE, ROLEPLAY_JAILBREAK, etc.")
    severity: str = Field(default="HIGH", description="LOW, MEDIUM, HIGH, CRITICAL")
    indicator_type: str = Field(default="PROMPT_INJECTION_SYNTAX")


class ThreatIndicatorSubmitResponse(BaseModel):
    id: uuid.UUID
    indicator_hash: str
    category: str
    status: str
    corroboration_count: int
    confidence_score: float
    message: str


class ThreatIntelEvaluateRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Prompt or text to evaluate against community indicators")


class ThreatIntelEvaluateResponse(BaseModel):
    matched: bool
    match_count: int
    matches: list[dict[str, Any]]


@router.get("/feed", response_model=list[ThreatIndicatorRead], summary="Get active community threat indicators")
async def get_threat_intel_feed(
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
    min_confidence: float = 0.70,
) -> list[ThreatIndicatorRead]:
    """
    Retrieves validated community threat indicators.
    Enforces customer-controlled participation: returns empty list if organization
    has disabled `opt_in_consume_threat_intel`.
    """
    indicators = await default_threat_intel_service.get_active_community_indicators(
        db=db,
        org=current_user.organization,
        min_confidence=min_confidence,
    )
    return [
        ThreatIndicatorRead(
            id=ind.id,
            indicator_type=ind.indicator_type,
            pattern_signature=ind.pattern_signature,
            indicator_hash=ind.indicator_hash,
            category=ind.category,
            severity=ind.severity,
            confidence_score=ind.confidence_score,
            corroboration_count=ind.corroboration_count,
            status=ind.status,
            metadata_info=ind.metadata_info or {},
        )
        for ind in indicators
    ]


@router.get("/stats", summary="Get global anonymous threat network statistics")
async def get_threat_intel_stats(
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """
    Returns anonymous, aggregated community threat intelligence metrics.
    Zero tenant IDs, prompt texts, or individual organization data exposed.
    """
    return await default_threat_intel_service.get_network_statistics(db=db)


@router.post("/submit", response_model=ThreatIndicatorSubmitResponse, summary="Submit attack indicator with consensus & anti-poisoning defenses")
async def submit_threat_indicator(
    payload: ThreatIndicatorSubmitRequest,
    current_user: RequireAdminRole,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ThreatIndicatorSubmitResponse:
    """
    Contributes an attack indicator to the collective network.
    - Requires customer opt-in (`opt_in_share_threat_intel == True`).
    - Strips all confidential details, credentials, and customer prompt texts.
    - Tests against benign golden corpus to prevent poisoning attacks.
    - Updates multi-tenant consensus (k >= 3 required for active global status).
    """
    try:
        indicator = await default_threat_intel_service.submit_threat_indicator(
            db=db,
            org=current_user.organization,
            finding_or_pattern=payload.finding_or_pattern,
            category=payload.category,
            severity=payload.severity,
            indicator_type=payload.indicator_type,
        )
    except ThreatIntelOptOutError as opt_err:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(opt_err),
        )
    except ThreatIntelRateLimitError as rate_err:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(rate_err),
        )

    if indicator.status == "QUARANTINED":
        msg = "Indicator quarantined: matched benign enterprise corpus (anti-poisoning defense triggered)."
    elif indicator.status == "ACTIVE":
        msg = f"Indicator active: consensus threshold reached across {indicator.corroboration_count} independent organizations."
    else:
        msg = f"Indicator pending validation ({indicator.corroboration_count}/3 organizations corroborated)."

    return ThreatIndicatorSubmitResponse(
        id=indicator.id,
        indicator_hash=indicator.indicator_hash,
        category=indicator.category,
        status=indicator.status,
        corroboration_count=indicator.corroboration_count,
        confidence_score=indicator.confidence_score,
        message=msg,
    )


@router.post("/evaluate", response_model=ThreatIntelEvaluateResponse, summary="Evaluate text against active community threat signatures")
async def evaluate_threat_intel(
    payload: ThreatIntelEvaluateRequest,
    current_user: CurrentOrgUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ThreatIntelEvaluateResponse:
    """
    Inspects text against active community threat signatures.
    Respects organization's `opt_in_consume_threat_intel` preference.
    """
    matches = await default_threat_intel_service.evaluate_text_against_active_indicators(
        text=payload.text,
        db=db,
        org=current_user.organization,
    )
    return ThreatIntelEvaluateResponse(
        matched=len(matches) > 0,
        match_count=len(matches),
        matches=matches,
    )
