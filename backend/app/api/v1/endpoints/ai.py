from typing import Any

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.ai.base import (
    AICompletionRequest,
    AICompletionResponse,
    AIMessage,
    AITokenUsage,
    BaseAIAdapter,
)
from app.adapters.ai.exceptions import (
    AIAuthenticationError,
    AIProviderUnavailableError,
    AIRateLimitError,
    AIResponseParsingError,
    AITimeoutError,
)
from app.adapters.ai.factory import get_ai_adapter
from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import CurrentOrgUserDep
from app.services.gateway import (
    GatewayRequest,
    GatewayResponse,
    SecureAIGateway,
)
from app.services.policy_engine import ModularPolicyEngine

AIChatMessage = AIMessage
router = APIRouter()
policy_engine = ModularPolicyEngine()


class SecureChatRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    messages: list[dict[str, str]] | None = None  # Conversation history
    model: str | None = "gpt-4o"
    temperature: float = 0.7
    api_key: str | None = None  # Optional user-provided or sandbox API key
    response_validation: dict[str, Any] | None = None  # Optional expected format, required keys, json schema


class GuardrailFindingItem(BaseModel):
    category: str
    rule_name: str
    confidence: float
    severity: str
    reason: str
    is_obfuscated: bool = False


class SecureChatResponse(BaseModel):
    verdict: str  # ALLOW, REDACT, BLOCK, REVIEW
    is_blocked: bool
    explanation: str
    findings: list[GuardrailFindingItem]
    sanitized_prompt: str | None = None
    ai_response: str | None = None
    model_used: str
    latency_ms: int
    structured_data: Any | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


def get_adapter() -> BaseAIAdapter:
    """Dependency injecting default adapter."""
    return get_ai_adapter()


@router.get("/providers", summary="List supported AI providers")
async def list_providers(
    current_user: CurrentOrgUserDep,
) -> dict[str, Any]:
    return {
        "active_provider": current_user.organization.ai_provider or settings.DEFAULT_AI_PROVIDER,
        "supported_providers": ["openai", "gemini", "groq"],
        "default_model": settings.OPENAI_DEFAULT_MODEL,
        "timeout_seconds": settings.AI_REQUEST_TIMEOUT_SECONDS,
    }


@router.post(
    "/chat",
    response_model=SecureChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Secure conversational AI chat inspected by Organization Policies & Guardrails",
)
async def secure_employee_chat(
    payload: SecureChatRequest,
    current_user: CurrentOrgUserDep,
    db: AsyncSession = Depends(get_db),
    x_ai_api_key: str | None = Header(None, alias="X-AI-API-Key"),
) -> SecureChatResponse:
    """
    Employee Conversational Endpoint powered by Secure AI Gateway:
    1. Verifies user and organization active membership.
    2. Inspects submitted prompt and conversation history against active tenant policies.
    3. Fails closed and blocks prohibited requests before invoking the provider.
    4. Forwards sanitized prompt to the configured AI provider using decrypted master key or user key.
    5. Inspects generated AI response for safety and credential leakage (output guardrail).
    6. Persists audit log and returns permitted result.
    """
    effective_api_key = (payload.api_key or "").strip() or (x_ai_api_key or "").strip() or None
    gateway = SecureAIGateway(db=db, adapter_factory=get_ai_adapter)
    gw_resp = await gateway.process_request(
        user=current_user,
        request=GatewayRequest(
            prompt=payload.prompt,
            messages=payload.messages,
            model=payload.model,
            temperature=payload.temperature,
            api_key=effective_api_key,
            response_validation=payload.response_validation,
        ),
    )

    all_findings = gw_resp.input_findings + gw_resp.output_findings
    return SecureChatResponse(
        verdict=gw_resp.verdict,
        is_blocked=gw_resp.is_blocked,
        explanation=gw_resp.explanation,
        findings=[
            GuardrailFindingItem(
                category=f.category,
                rule_name=f.rule_name,
                confidence=f.confidence,
                severity=f.severity,
                reason=f.reason,
                is_obfuscated=f.is_obfuscated,
            )
            for f in all_findings
        ],
        sanitized_prompt=gw_resp.sanitized_prompt,
        ai_response=gw_resp.ai_response,
        model_used=gw_resp.model_used,
        latency_ms=gw_resp.latency_ms,
        structured_data=gw_resp.structured_data,
        metadata={"risk_score": gw_resp.threat_score, **gw_resp.metadata},
    )


@router.post(
    "/chat/with-attachment",
    response_model=SecureChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Secure conversational AI chat with inspected document, spreadsheet, image, or code attachment",
)
async def secure_chat_with_attachment(
    current_user: CurrentOrgUserDep,
    db: AsyncSession = Depends(get_db),
    prompt: str = Form(..., min_length=1),
    file: UploadFile = File(...),
    model: str | None = Form("gpt-4o"),
    temperature: float = Form(0.7),
    api_key: str | None = Form(None),
    x_ai_api_key: str | None = Header(None, alias="X-AI-API-Key"),
) -> SecureChatResponse:
    """
    Employee Chat with File Attachment powered by Secure AI Gateway:
    1. Validates file format, size, and magic bytes.
    2. Scans for malware, malicious macros, and decompression bomb threats.
    3. Safely extracts text (+ OCR for images).
    4. Evaluates extracted text against organization security rules.
    5. FAILS CLOSED if mandatory inspection fails or file is rejected.
    6. Forwards sanitized content to upstream AI provider only if approved.
    7. Evaluates AI response for sensitive data and policy compliance.
    """
    effective_api_key = (api_key or "").strip() or (x_ai_api_key or "").strip() or None
    content = await file.read()
    gateway = SecureAIGateway(db=db, adapter_factory=get_ai_adapter)
    gw_resp = await gateway.process_request(
        user=current_user,
        request=GatewayRequest(
            prompt=prompt,
            attachment_filename=file.filename or "attachment",
            attachment_content=content,
            model=model,
            temperature=temperature,
            api_key=effective_api_key,
        ),
    )

    all_findings = gw_resp.input_findings + gw_resp.output_findings
    return SecureChatResponse(
        verdict=gw_resp.verdict,
        is_blocked=gw_resp.is_blocked,
        explanation=gw_resp.explanation,
        findings=[
            GuardrailFindingItem(
                category=f.category,
                rule_name=f.rule_name,
                confidence=f.confidence,
                severity=f.severity,
                reason=f.reason,
                is_obfuscated=f.is_obfuscated,
            )
            for f in all_findings
        ],
        sanitized_prompt=gw_resp.sanitized_prompt,
        ai_response=gw_resp.ai_response,
        model_used=gw_resp.model_used,
        latency_ms=gw_resp.latency_ms,
        metadata={"risk_score": gw_resp.threat_score, **gw_resp.metadata},
    )


@router.post(
    "/gateway",
    response_model=GatewayResponse,
    status_code=status.HTTP_200_OK,
    summary="Unified Secure AI Gateway with full bidirectional guardrail telemetry",
)
async def gateway_inference(
    payload: GatewayRequest,
    current_user: CurrentOrgUserDep,
    db: AsyncSession = Depends(get_db),
) -> GatewayResponse:
    """
    Direct Secure AI Gateway endpoint:
    - Verifies organization access.
    - Inspects full input content and attachments.
    - Enforces policy decisions with fail-closed guarantee.
    - Calls only configured provider with authenticated keys.
    - Inspects model output against policies before returning.
    """
    gateway = SecureAIGateway(db=db, adapter_factory=get_ai_adapter)
    return await gateway.process_request(user=current_user, request=payload)


# Completions endpoint routed through SecureAIGateway to prevent inspection bypasses
@router.post(
    "/completions",
    response_model=AICompletionResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute AI text completion through secure gateway",
)
async def generate_completion(
    request: AICompletionRequest,
    current_user: CurrentOrgUserDep,
    db: AsyncSession = Depends(get_db),
    adapter: BaseAIAdapter = Depends(get_adapter),
) -> AICompletionResponse:
    """
    Direct completions endpoint protected by Secure AI Gateway:
    - Inspects prompt and history messages before calling adapter.
    - Rejects prohibited requests without provider invocation.
    - Inspects model output for sensitive data and compliance.
    """
    user_prompt = ""
    messages_dicts = []
    for m in request.messages:
        messages_dicts.append({"role": m.role, "content": m.content})
        if m.role == "user":
            user_prompt = m.content

    gateway = SecureAIGateway(db=db, adapter=adapter, adapter_factory=get_ai_adapter)

    try:
        gw_resp = await gateway.process_request(
            user=current_user,
            request=GatewayRequest(
                prompt=user_prompt or (request.messages[-1].content if request.messages else ""),
                messages=messages_dicts,
                model=request.model or settings.OPENAI_DEFAULT_MODEL,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
            ),
        )
    except AITimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=f"AI Provider gateway timeout: {exc.message}",
        ) from exc
    except AIRateLimitError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=f"Rate limit: {exc.message}") from exc
    except AIAuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Auth error: {exc.message}") from exc
    except (AIProviderUnavailableError, AIResponseParsingError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Provider error: {exc.message}") from exc

    if gw_resp.is_blocked:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Request blocked by AI security policy: {gw_resp.explanation}",
        )

    raw_usage = gw_resp.metadata.get("usage")
    if isinstance(raw_usage, dict):
        usage = AITokenUsage(**raw_usage)
    elif isinstance(raw_usage, AITokenUsage):
        usage = raw_usage
    else:
        usage = AITokenUsage()

    return AICompletionResponse(
        content=gw_resp.ai_response or "",
        model=gw_resp.model_used,
        provider=gw_resp.provider_used,
        finish_reason="stop",
        latency_ms=gw_resp.latency_ms,
        usage=usage,
    )


@router.post("/validate-connection", summary="Validate AI provider connection (alias)")
async def ai_validate_connection(
    payload: dict[str, Any],
    current_user: CurrentOrgUserDep,
):
    from app.api.v1.endpoints.organizations import validate_ai_provider
    from app.schemas.organization import AIProviderConfigUpdate
    # Normalize payload keys: support provider/ai_provider and api_key/master_api_key
    normalized = {
        "ai_provider": payload.get("ai_provider") or payload.get("provider") or "gemini",
        "api_key": payload.get("api_key") or payload.get("master_api_key"),
        "validate_connection": payload.get("validate_connection", True),
    }
    config_update = AIProviderConfigUpdate.model_validate(normalized)
    return await validate_ai_provider(payload=config_update, current_user=current_user)
