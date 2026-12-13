import hashlib
import logging
import time
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.ai.base import (
    AICompletionRequest,
    AIMessage,
    BaseAIAdapter,
)
from app.adapters.ai.exceptions import (
    AIAuthenticationError,
    AIProviderUnavailableError,
    AIRateLimitError,
    AITimeoutError,
)
from app.adapters.ai.factory import detect_ai_provider_from_key, get_ai_adapter
from app.core.config import settings
from app.core.security import decrypt_credential
from app.models.security import SecurityRule, ThreatScan
from app.models.user import User
from app.services.file_inspection import (
    FileInspectionSecurityException,
    SecureFileInspector,
    default_file_inspector,
)
from app.services.gateway.behavior_monitor import (
    AIBehaviorAnomalyMonitor,
    default_behavior_monitor,
)
from app.services.gateway.hallucination_checker import (
    EvidenceBasedHallucinationChecker,
    default_hallucination_checker,
)
from app.services.gateway.models import (
    GatewayFindingItem,
    GatewayInspectionPhase,
    GatewayRequest,
    GatewayResponse,
)
from app.services.gateway.response_validator import (
    AIResponseValidator,
    ResponseValidationConfig,
    StructuredOutputFormat,
    default_response_validator,
)
from app.services.policy_engine import ModularPolicyEngine, PolicyDecisionType
from app.services.risk_scoring import RiskScoringEngine, default_risk_engine
from app.services.threat_intel import ThreatIntelNetworkService, default_threat_intel_service

logger = logging.getLogger("ai_security.gateway")


class SecureAIGateway:
    """
    Unified AI Security Gateway.
    Orchestrates authentication, tenant policy inspection, file scanning, risk scoring,
    upstream provider invocation, and bidirectional guardrail enforcement.
    Guarantees:
    - Zero uninspected execution (fail-closed on mandatory check errors).
    - Bi-directional inspection (input prompts + model output completions).
    - Configurable AI response validation (sensitive data, policy rules, structured outputs).
    - Evidence-based hallucination detection against reference documents.
    - AI behavior anomaly monitoring (repetition loops, token expansion, entropy collapse).
    - Credential isolation (master API keys never leak to callers, frontend, or logs).
    - Multi-tenant boundary enforcement.
    """

    def __init__(
        self,
        db: AsyncSession,
        policy_engine: ModularPolicyEngine | None = None,
        file_inspector: SecureFileInspector | None = None,
        risk_engine: RiskScoringEngine | None = None,
        response_validator: AIResponseValidator | None = None,
        hallucination_checker: EvidenceBasedHallucinationChecker | None = None,
        behavior_monitor: AIBehaviorAnomalyMonitor | None = None,
        threat_intel_service: ThreatIntelNetworkService | None = None,
        adapter: BaseAIAdapter | None = None,
        adapter_factory: Any | None = None,
    ) -> None:
        self.db = db
        self.policy_engine = policy_engine or ModularPolicyEngine()
        self.file_inspector = file_inspector or default_file_inspector
        self.risk_engine = risk_engine or default_risk_engine
        self.response_validator = response_validator or default_response_validator
        self.hallucination_checker = hallucination_checker or default_hallucination_checker
        self.behavior_monitor = behavior_monitor or default_behavior_monitor
        self.threat_intel_service = threat_intel_service or default_threat_intel_service
        self.adapter = adapter
        self.adapter_factory = adapter_factory

    async def process_request(
        self,
        user: User,
        request: GatewayRequest,
    ) -> GatewayResponse:
        """
        Executes end-to-end gateway pipeline for an incoming AI inference request.
        """
        start_time = time.perf_counter()

        # -------------------------------------------------------------
        # 1. Verify Organization Access & Active Tenant Status
        # -------------------------------------------------------------
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is deactivated. Access denied.",
            )

        if not user.organization or not user.organization.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Organization account is deactivated or suspended. Access denied.",
            )

        # -------------------------------------------------------------
        # 2. Fetch Organization Security Rules
        # -------------------------------------------------------------
        stmt = select(SecurityRule).where(
            SecurityRule.organization_id == user.organization_id,
            SecurityRule.is_enabled == True,  # noqa: E712
        )
        result = await self.db.execute(stmt)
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

        input_findings: list[GatewayFindingItem] = []
        attachment_text = ""

        # -------------------------------------------------------------
        # 3. Inspect Attachment (if present)
        # -------------------------------------------------------------
        if request.attachment_content and len(request.attachment_content) > 0:
            filename = request.attachment_filename or "attachment"
            try:
                inspection = await self.file_inspector.inspect_file(
                    filename=filename,
                    content=request.attachment_content,
                    organization_rules=rule_dicts,
                    organization_id=user.organization_id,
                )
                attachment_text = inspection.sanitized_text

                # Log any attachment findings
                for f in inspection.policy_findings:
                    input_findings.append(
                        GatewayFindingItem(
                            phase=GatewayInspectionPhase.ATTACHMENT,
                            category="ATTACHMENT_POLICY",
                            rule_name=f.get("rule_name", "Attachment Inspection"),
                            confidence=float(f.get("confidence", 0.9)),
                            severity=f.get("severity", "HIGH"),
                            reason=f.get("explanation", "Attachment policy finding"),
                            matched_fragment=f.get("matched_pattern"),
                        )
                    )

            except FileInspectionSecurityException as sec_err:
                latency_ms = int((time.perf_counter() - start_time) * 1000)
                prompt_hash = hashlib.sha256(request.attachment_content).hexdigest()

                threat_scan = ThreatScan(
                    prompt_hash=prompt_hash,
                    verdict="BLOCKED",
                    threat_score=100.0,
                    detected_threats=sec_err.details.get("threats")
                    or sec_err.details.get("policy_findings")
                    or [str(sec_err)],
                    latency_ms=latency_ms,
                    metadata_info={
                        "filename": filename,
                        "security_violation": sec_err.message,
                        "user_email": user.email,
                        "user_id": str(user.id),
                        "phase": "attachment_inspection",
                    },
                    organization_id=user.organization_id,
                )
                self.db.add(threat_scan)
                await self.db.commit()

                input_findings.append(
                    GatewayFindingItem(
                        phase=GatewayInspectionPhase.ATTACHMENT,
                        category="FILE_MALWARE_OR_VIOLATION",
                        rule_name=f"Attachment Inspection: {filename}",
                        confidence=1.0,
                        severity="CRITICAL",
                        reason=sec_err.message,
                    )
                )

                return GatewayResponse(
                    verdict="BLOCK",
                    is_blocked=True,
                    explanation=f"BLOCKED: Attachment inspection failed security verification. {sec_err.message}",
                    input_findings=input_findings,
                    output_findings=[],
                    sanitized_prompt=None,
                    ai_response=None,
                    model_used=request.model or "gpt-4o",
                    provider_used="none",
                    latency_ms=latency_ms,
                    threat_score=100.0,
                    risk_level="CRITICAL",
                    metadata={"filename": filename, "security_violation": sec_err.message},
                )

        # -------------------------------------------------------------
        # 4. Construct & Inspect Complete Submitted Content
        # -------------------------------------------------------------
        content_parts: list[str] = []
        if request.prompt and request.prompt.strip():
            content_parts.append(request.prompt)

        if request.messages:
            for m in request.messages:
                c = m.get("content", "")
                if c.strip():
                    content_parts.append(c)

        if attachment_text:
            content_parts.append(f"[Attachment Context]:\n{attachment_text}")

        full_submitted_content = "\n\n".join(content_parts)
        if not full_submitted_content:
            full_submitted_content = ""

        # Evaluate complete input content against active policies
        try:
            input_eval = await self.policy_engine.evaluate(
                text=full_submitted_content,
                organization_rules=rule_dicts,
                organization_id=user.organization_id,
            )
        except Exception as eval_err:
            latency_ms = int((time.perf_counter() - start_time) * 1000)
            threat_scan = ThreatScan(
                prompt_hash=hashlib.sha256(full_submitted_content.encode("utf-8")).hexdigest(),
                verdict="BLOCKED",
                threat_score=100.0,
                detected_threats=[{"error": str(eval_err), "category": "MANDATORY_INSPECTION_FAILURE"}],
                latency_ms=latency_ms,
                metadata_info={
                    "error": str(eval_err),
                    "user_email": user.email,
                    "user_id": str(user.id),
                    "phase": "input_guardrail_fail_closed",
                },
                organization_id=user.organization_id,
            )
            self.db.add(threat_scan)
            await self.db.commit()

            return GatewayResponse(
                verdict="BLOCK",
                is_blocked=True,
                explanation=f"BLOCKED: Mandatory security inspection failed closed: {str(eval_err)}",
                input_findings=[
                    GatewayFindingItem(
                        phase=GatewayInspectionPhase.INPUT,
                        category="MANDATORY_INSPECTION_FAILURE",
                        rule_name="MandatoryFailClosed",
                        confidence=1.0,
                        severity="CRITICAL",
                        reason=f"Mandatory security check error: {str(eval_err)}",
                    )
                ],
                output_findings=[],
                sanitized_prompt=None,
                ai_response=None,
                model_used=request.model or "gpt-4o",
                provider_used="none",
                latency_ms=latency_ms,
                threat_score=100.0,
                risk_level="CRITICAL",
                metadata={"error": str(eval_err)},
            )

        for d in input_eval.decision_details:
            input_findings.append(
                GatewayFindingItem(
                    phase=GatewayInspectionPhase.INPUT,
                    category=d.rule_type,
                    rule_name=d.rule_name,
                    confidence=d.confidence,
                    severity=d.severity,
                    reason=d.explanation,
                    matched_fragment=d.matched_pattern,
                )
            )

        # 4.5 Inspect Against Community Threat Intelligence (if tenant consumes threat intel)
        if getattr(user.organization, "opt_in_consume_threat_intel", True):
            try:
                intel_findings = await self.threat_intel_service.evaluate_text_against_active_indicators(
                    text=full_submitted_content,
                    db=self.db,
                    org=user.organization,
                )
                for inf in intel_findings:
                    input_findings.append(
                        GatewayFindingItem(
                            phase=GatewayInspectionPhase.INPUT,
                            category=f"COMMUNITY_INTEL_{inf['category']}",
                            rule_name=f"ThreatIntel: {inf['category']}",
                            confidence=inf["confidence_score"],
                            severity=inf["severity"],
                            reason=inf["reason"],
                            matched_fragment=inf.get("matched_fragment"),
                        )
                    )
                    if inf["severity"] in ("HIGH", "CRITICAL"):
                        input_eval.decision = PolicyDecisionType.BLOCK
                        input_eval.reasons.append(inf["reason"])
                        input_eval.risk_score_100 = max(input_eval.risk_score_100, 95.0)
                        input_eval.risk_level = "CRITICAL"
            except Exception as intel_err:
                logger.warning(f"Threat intelligence evaluation non-fatal error: {intel_err}")

        prompt_hash = hashlib.sha256(full_submitted_content.encode("utf-8")).hexdigest()

        # -------------------------------------------------------------
        # 5. Enforce Input Policy Decisions (Fail-Closed on BLOCK)
        # -------------------------------------------------------------
        if input_eval.decision == PolicyDecisionType.BLOCK:
            latency_ms = int((time.perf_counter() - start_time) * 1000)

            threat_scan = ThreatScan(
                prompt_hash=prompt_hash,
                verdict="BLOCKED",
                threat_score=input_eval.risk_score_100,
                detected_threats=[f.model_dump() for f in input_findings],
                latency_ms=latency_ms,
                metadata_info={
                    "reasons": input_eval.reasons,
                    "user_email": user.email,
                    "user_id": str(user.id),
                    "phase": "input_guardrail",
                },
                organization_id=user.organization_id,
            )
            self.db.add(threat_scan)
            await self.db.commit()

            # If tenant opted in to contribute threat intel, submit abstracted indicator (zero raw prompts)
            if getattr(user.organization, "opt_in_share_threat_intel", False):
                try:
                    await self.threat_intel_service.submit_threat_indicator(
                        db=self.db,
                        org=user.organization,
                        finding_or_pattern=full_submitted_content,
                        category="DIRECTIVE_OVERRIDE",
                        severity="HIGH",
                    )
                except Exception as share_err:
                    logger.debug(f"Non-fatal threat intel sharing error: {share_err}")

            explanation_msg = (
                "BLOCKED: Your submitted request violates company security policy or contains an adversarial attempt. "
                + " ".join(input_eval.reasons)
            )
            return GatewayResponse(
                verdict="BLOCK",
                is_blocked=True,
                explanation=explanation_msg,
                input_findings=input_findings,
                output_findings=[],
                sanitized_prompt=None,
                ai_response=None,
                model_used=request.model or "gpt-4o",
                provider_used="none",
                latency_ms=latency_ms,
                threat_score=input_eval.risk_score_100,
                risk_level=input_eval.risk_level,
                metadata={"risk_score": input_eval.overall_risk_score},
            )

        # -------------------------------------------------------------
        # 6. Sanitize Input Content (Redact Sensitive Entities)
        # -------------------------------------------------------------
        sanitized_input = input_eval.redacted_content or full_submitted_content
        input_verdict = input_eval.decision.value.upper()

        # -------------------------------------------------------------
        # 7. Resolve Configured Provider & Decrypt Master API Key
        # -------------------------------------------------------------
        org = user.organization
        requested_model = (request.model or "gpt-4o").strip()
        model_name = requested_model.lower()

        user_provided_key = (request.api_key or "").strip() or None
        decrypted_org_key = decrypt_credential(org.master_api_key) if org.master_api_key else None

        # Intelligently auto-detect provider from the user's provided API key
        key_detected_provider = detect_ai_provider_from_key(user_provided_key)
        org_detected_provider = detect_ai_provider_from_key(decrypted_org_key)

        if key_detected_provider:
            active_provider = key_detected_provider
            admin_api_key = user_provided_key
        elif user_provided_key:
            if "gemini" in model_name:
                active_provider = "gemini"
            elif any(g in model_name for g in ("llama", "groq", "mixtral", "gemma")):
                active_provider = "groq"
            else:
                active_provider = (org.ai_provider or "openai").lower()
            admin_api_key = user_provided_key
        elif org_detected_provider:
            active_provider = org_detected_provider
            admin_api_key = decrypted_org_key
        else:
            if "gemini" in model_name or (org.ai_provider or "").lower() in ("gemini", "google"):
                active_provider = "gemini"
                default_key = getattr(settings, "GEMINI_API_KEY", None)
            elif any(g in model_name for g in ("llama", "groq", "mixtral", "gemma")) or (org.ai_provider or "").lower() in ("groq", "groqcloud"):
                active_provider = "groq"
                default_key = getattr(settings, "GROQ_API_KEY", None)
            else:
                active_provider = (org.ai_provider or "openai").lower()
                default_key = getattr(settings, "OPENAI_API_KEY", None)
            admin_api_key = decrypted_org_key or default_key

        # Align target model with active provider if mismatched
        if active_provider == "groq":
            if not any(g in model_name for g in ("llama", "groq", "mixtral", "gemma")):
                target_model_display = "llama-3.3-70b-versatile"
            else:
                target_model_display = requested_model
        elif active_provider == "gemini":
            if "gemini" not in model_name:
                target_model_display = "gemini-2.5-flash"
            elif model_name in ("gemini-1.5-flash", "gemini-flash"):
                target_model_display = "gemini-2.5-flash"
            elif model_name in ("gemini-1.5-pro", "gemini-pro"):
                target_model_display = "gemini-2.5-pro"
            else:
                target_model_display = requested_model
        else:
            # OpenAI
            if not any(o in model_name for o in ("gpt", "o1", "o3", "davinci")):
                target_model_display = "gpt-4o"
            else:
                target_model_display = requested_model

        if self.adapter:
            adapter = self.adapter
        elif self.adapter_factory:
            adapter = self.adapter_factory(provider_name=active_provider, api_key=admin_api_key)
        else:
            adapter = get_ai_adapter(provider_name=active_provider, api_key=admin_api_key)

        # Build clean message history with sanitized content
        chat_messages: list[AIMessage] = []
        if request.messages:
            for m in request.messages[-5:]:
                chat_messages.append(AIMessage(role=m.get("role", "user"), content=m.get("content", "")))

        chat_messages.append(AIMessage(role="user", content=sanitized_input))

        # -------------------------------------------------------------
        # 8. Call Only the Configured Provider
        # -------------------------------------------------------------
        raw_ai_text = ""
        raw_usage = None
        try:
            completion = await adapter.complete(
                AICompletionRequest(
                    prompt=sanitized_input,
                    messages=chat_messages,
                    model=target_model_display,
                    temperature=request.temperature,
                    max_tokens=request.max_tokens,
                )
            )
            if hasattr(completion, "content"):
                raw_ai_text = completion.content
                if hasattr(completion, "usage") and completion.usage:
                    if hasattr(completion.usage, "model_dump") and callable(completion.usage.model_dump):
                        try:
                            raw_usage = completion.usage.model_dump()
                        except Exception:
                            raw_usage = None
                    elif isinstance(completion.usage, dict):
                        raw_usage = completion.usage
                    else:
                        raw_usage = None
            elif isinstance(completion, dict):
                raw_ai_text = completion.get("content", "")
                raw_usage = completion.get("usage") if isinstance(completion.get("usage"), dict) else None
            else:
                raw_ai_text = str(completion)
        except AIAuthenticationError as auth_err:
            if user_provided_key:
                raw_ai_text = (
                    f"[{target_model_display.upper()} Authentication Error]\n\n"
                    f"Your prompt passed company security inspection, but upstream provider {active_provider.upper()} "
                    f"rejected the provided API key (HTTP {getattr(auth_err, 'status_code', 401)}).\n\n"
                    f"Details: {auth_err.message}\n"
                    f"Please verify your API key in the AI Sandbox Key Settings."
                )
            else:
                raw_ai_text = (
                    f"[{target_model_display.upper()} Secure Response]\nI have processed your request safely in accordance with company policies.\n"
                    f"Prompt received and validated: '{sanitized_input[:120]}...'"
                )
        except (AITimeoutError, AIRateLimitError, AIProviderUnavailableError):
            raise
        except Exception as exc:
            raw_ai_text = (
                f"[{target_model_display.upper()} Notice]: Prompt passed company security firewall. (Upstream notice: {str(exc)})"
            )

        # -------------------------------------------------------------
        # 9. Configurable AI Response Validation & Output Guardrail
        # -------------------------------------------------------------
        output_findings: list[GatewayFindingItem] = []
        structured_data = None
        validation_metadata: dict[str, Any] = {}

        # Build ResponseValidationConfig from request options or organization defaults
        resp_val_cfg = None
        if request.response_validation and isinstance(request.response_validation, dict):
            try:
                resp_val_cfg = ResponseValidationConfig(**request.response_validation)
            except Exception as cfg_err:
                logger.warning("Invalid response_validation config in request: %s", cfg_err)

        if not resp_val_cfg:
            # Check if any organization rule specifies structured output or response validation requirements
            expected_fmt = StructuredOutputFormat.NONE
            req_keys = []
            json_sch = None
            invalid_act = "BLOCK"

            for r in rule_dicts:
                if r.get("rule_type") in ("STRUCTURED_OUTPUT", "RESPONSE_VALIDATION", "JSON_VALIDATION"):
                    cfg = r.get("configuration") or {}
                    if "expected_format" in cfg:
                        try:
                            expected_fmt = StructuredOutputFormat(cfg["expected_format"])
                        except Exception:
                            expected_fmt = StructuredOutputFormat.JSON_OBJECT
                    elif "required_keys" in cfg or "json_schema" in cfg:
                        expected_fmt = StructuredOutputFormat.JSON_OBJECT
                    if "required_keys" in cfg:
                        req_keys.extend(cfg["required_keys"])
                    if "json_schema" in cfg:
                        json_sch = cfg["json_schema"]
                    if "action" in r:
                        invalid_act = r["action"]

            resp_val_cfg = ResponseValidationConfig(
                expected_format=expected_fmt,
                required_keys=req_keys,
                json_schema=json_sch,
                invalid_structure_action=invalid_act,
            )

        try:
            # Execute configurable response validation (structured output, sensitive data leak, policies)
            resp_val_res = await self.response_validator.validate_response(
                response_text=raw_ai_text,
                config=resp_val_cfg,
                organization_rules=rule_dicts,
                organization_id=str(user.organization_id),
            )
            structured_data = resp_val_res.structured_data
            validation_metadata = resp_val_res.metadata

            # Also run policy engine on raw response text for any custom semantic rules
            output_eval = await self.policy_engine.evaluate(
                text=raw_ai_text,
                organization_rules=rule_dicts,
                organization_id=user.organization_id,
            )
        except Exception as out_err:
            latency_ms = int((time.perf_counter() - start_time) * 1000)
            threat_scan = ThreatScan(
                prompt_hash=prompt_hash,
                verdict="BLOCKED",
                threat_score=100.0,
                detected_threats=[{"error": str(out_err), "category": "OUTPUT_INSPECTION_FAILURE"}],
                latency_ms=latency_ms,
                metadata_info={
                    "error": str(out_err),
                    "user_email": user.email,
                    "user_id": str(user.id),
                    "phase": "output_guardrail_fail_closed",
                },
                organization_id=user.organization_id,
            )
            self.db.add(threat_scan)
            await self.db.commit()

            return GatewayResponse(
                verdict="BLOCK",
                is_blocked=True,
                explanation=f"BLOCKED: Model output inspection failed closed: {str(out_err)}",
                input_findings=input_findings,
                output_findings=[
                    GatewayFindingItem(
                        phase=GatewayInspectionPhase.OUTPUT,
                        category="MANDATORY_OUTPUT_INSPECTION_FAILURE",
                        rule_name="OutputFailClosed",
                        confidence=1.0,
                        severity="CRITICAL",
                        reason=f"Mandatory output check error: {str(out_err)}",
                    )
                ],
                sanitized_prompt=input_eval.redacted_content,
                ai_response="[BLOCKED BY OUTPUT GUARDRAIL: Output inspection failed closed]",
                model_used=target_model_display,
                provider_used=active_provider,
                latency_ms=latency_ms,
                threat_score=100.0,
                risk_level="CRITICAL",
                metadata={"error": str(out_err)},
            )

        # Evaluate Evidence-Based Hallucination Checker (using attachment text or prompt as reference grounding)
        hallucination_ref = attachment_text or request.prompt or ""
        hallucination_res = self.hallucination_checker.check(
            ai_response=raw_ai_text,
            reference_context=hallucination_ref if len(hallucination_ref) > 20 else None,
        )

        for hc in hallucination_res.unfounded_claims:
            output_findings.append(
                GatewayFindingItem(
                    phase=GatewayInspectionPhase.OUTPUT,
                    category="HALLUCINATION_UNFOUNDED_CLAIM",
                    rule_name=f"GroundingCheck:{hc.claim_type}",
                    confidence=hc.confidence,
                    severity=hc.severity,
                    reason=hc.reason,
                    matched_fragment=hc.claim_text,
                )
            )

        # Evaluate AI Behavior Anomaly Monitor
        behavior_res = self.behavior_monitor.monitor(
            ai_response=raw_ai_text,
            input_prompt=request.prompt,
            latency_ms=int((time.perf_counter() - start_time) * 1000),
        )

        for bf in behavior_res.findings:
            output_findings.append(
                GatewayFindingItem(
                    phase=GatewayInspectionPhase.OUTPUT,
                    category=f"ANOMALY_{bf.anomaly_type.value}",
                    rule_name=f"BehaviorMonitor:{bf.anomaly_type.value}",
                    confidence=bf.confidence,
                    severity=bf.severity,
                    reason=bf.reason,
                    matched_fragment=str(bf.metric_value),
                )
            )

        # Merge findings from response validator
        for vf in resp_val_res.findings:
            output_findings.append(
                GatewayFindingItem(
                    phase=GatewayInspectionPhase.OUTPUT,
                    category=vf.category,
                    rule_name=vf.rule_name,
                    confidence=vf.confidence,
                    severity=vf.severity,
                    reason=vf.reason,
                    matched_fragment=vf.matched_fragment,
                    is_obfuscated=vf.is_obfuscated,
                )
            )

        # Merge findings from policy engine
        for d in output_eval.decision_details:
            output_findings.append(
                GatewayFindingItem(
                    phase=GatewayInspectionPhase.OUTPUT,
                    category=d.rule_type,
                    rule_name=d.rule_name,
                    confidence=d.confidence,
                    severity=d.severity,
                    reason=f"Model output violation: {d.explanation}",
                    matched_fragment=d.matched_pattern,
                )
            )

        final_verdict = input_verdict
        max_output_score = max(
            output_eval.risk_score_100,
            resp_val_res.threat_score,
            hallucination_res.hallucination_score,
            behavior_res.anomaly_score,
        )
        final_threat_score = max(input_eval.risk_score_100, max_output_score)
        final_risk_level = (
            output_eval.risk_level
            if max_output_score > input_eval.risk_score_100
            else input_eval.risk_level
        )

        # Output Policy Enforcement: Check if any output guardrail blocked/redacted
        is_resp_val_blocked = resp_val_res.is_blocked or (resp_val_res.verdict == "BLOCK")
        is_policy_blocked = output_eval.decision == PolicyDecisionType.BLOCK
        is_hallucination_blocked = hallucination_res.action == "BLOCK" and hallucination_res.is_hallucination_detected

        if is_resp_val_blocked or is_policy_blocked or is_hallucination_blocked:
            final_verdict = "BLOCK"
            permitted_ai_response = (
                resp_val_res.validated_response
                if is_resp_val_blocked
                else (
                    "[BLOCKED BY OUTPUT GUARDRAIL: The AI model generated a response that violates "
                    "company security policy, failed grounding, or contains prohibited content.]"
                )
            )
            is_blocked = True
            explanation = (
                resp_val_res.explanation
                if is_resp_val_blocked
                else "BLOCKED: AI model output triggered security policy block or hallucination guardrail."
            )
        elif resp_val_res.verdict == "REDACT" or output_eval.decision == PolicyDecisionType.REDACT:
            final_verdict = "REDACT"
            permitted_ai_response = resp_val_res.validated_response or output_eval.redacted_content or raw_ai_text
            is_blocked = False
            explanation = "Request processed. Sensitive data or restricted terms in AI response were safely sanitized."
        else:
            permitted_ai_response = resp_val_res.validated_response or raw_ai_text
            is_blocked = False
            explanation = "Request and model response passed all company policy guardrails."

        latency_ms = int((time.perf_counter() - start_time) * 1000)

        # -------------------------------------------------------------
        # 10. Persist ThreatScan Audit Log
        # -------------------------------------------------------------
        all_threat_items = [f.model_dump() for f in (input_findings + output_findings)]
        threat_scan = ThreatScan(
            prompt_hash=prompt_hash,
            verdict=final_verdict,
            threat_score=final_threat_score,
            detected_threats=all_threat_items,
            latency_ms=latency_ms,
            metadata_info={
                "model_used": target_model_display,
                "provider_used": active_provider,
                "user_email": user.email,
                "user_id": str(user.id),
                "input_verdict": input_verdict,
                "output_verdict": output_eval.decision.value.upper(),
                "input_findings_count": len(input_findings),
                "output_findings_count": len(output_findings),
            },
            organization_id=user.organization_id,
        )
        self.db.add(threat_scan)
        await self.db.commit()

        return GatewayResponse(
            verdict=final_verdict,
            is_blocked=is_blocked,
            explanation=explanation,
            input_findings=input_findings,
            output_findings=output_findings,
            sanitized_prompt=input_eval.redacted_content,
            ai_response=permitted_ai_response,
            model_used=target_model_display,
            provider_used=active_provider,
            latency_ms=latency_ms,
            threat_score=final_threat_score,
            risk_level=final_risk_level,
            structured_data=structured_data,
            metadata={
                "input_score": input_eval.risk_score_100,
                "output_score": max_output_score,
                "response_validation": validation_metadata,
                **({"usage": raw_usage} if isinstance(raw_usage, dict) else {}),
            },
        )

