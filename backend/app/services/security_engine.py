import time
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.security import ScanRequest, ScanResponse, ThreatDetectionItem
from app.services.policy_engine import ModularPolicyEngine, PolicyDecisionType
from app.services.prompt_injection import default_injection_detector
from app.services.risk_scoring import default_risk_engine
from app.services.sensitive_data import default_detector


class AISecurityEngine:
    """
    Core AI Security and Guardrails Engine.
    Coordinates modular detectors, 0–100 risk scoring, and policy evaluation
    for prompts and model completions.
    """

    def __init__(
        self,
        db: AsyncSession | None = None,
        policy_engine: ModularPolicyEngine | None = None,
    ) -> None:
        self.db = db
        self.policy_engine = policy_engine or ModularPolicyEngine()
        self.risk_engine = default_risk_engine

    async def scan_prompt(self, request: ScanRequest) -> ScanResponse:
        """
        Analyze prompt for prompt injections, jailbreaks, PII leakage, and policy violations.
        Calculates calibrated risk score (0-100) and returns structured findings.
        """
        start_time = time.perf_counter()
        org_rules = request.context.get("organization_rules", []) if request.context else []
        org_id = request.context.get("organization_id") if request.context else None

        eval_result = await self.policy_engine.evaluate(
            text=request.prompt,
            organization_rules=org_rules,
            organization_id=org_id,
        )

        detected_threats: list[ThreatDetectionItem] = []
        for d in eval_result.decision_details:
            detected_threats.append(
                ThreatDetectionItem(
                    threat_type=d.rule_type,
                    confidence=d.confidence,
                    description=d.explanation,
                    redacted_content=eval_result.redacted_content if d.action.value == "redact" else None,
                )
            )

        # Verdict mapping
        if eval_result.decision == PolicyDecisionType.BLOCK:
            verdict = "BLOCKED"
        elif eval_result.decision == PolicyDecisionType.REDACT:
            verdict = "REDACTED"
        elif eval_result.decision == PolicyDecisionType.REVIEW:
            verdict = "FLAGGED"
        else:
            verdict = "SAFE"

        latency_ms = int((time.perf_counter() - start_time) * 1000)
        scan_id = uuid.uuid4()

        return ScanResponse(
            scan_id=scan_id,
            verdict=verdict,
            threat_score=eval_result.risk_score_100,
            detected_threats=detected_threats,
            sanitized_prompt=eval_result.redacted_content,
            latency_ms=latency_ms,
        )

    async def detect_prompt_injection(self, text: str) -> list[ThreatDetectionItem]:
        """Detect prompt injection and adversarial jailbreaks using modular detector."""
        scan_res = default_injection_detector.scan(text)
        items: list[ThreatDetectionItem] = []
        for f in scan_res.findings:
            items.append(
                ThreatDetectionItem(
                    threat_type="PROMPT_INJECTION",
                    confidence=f.confidence,
                    description=f.reason,
                    redacted_content=None,
                )
            )
        return items

    async def detect_pii(self, text: str) -> list[ThreatDetectionItem]:
        """Scan and detect sensitive PII, credentials, and API secrets using modular detector."""
        findings = default_detector.detect(text)
        items: list[ThreatDetectionItem] = []
        for f in findings:
            cat_str = f.category.value if hasattr(f.category, "value") else str(f.category)
            items.append(
                ThreatDetectionItem(
                    threat_type=f"PII_{cat_str.upper()}",
                    confidence=f.confidence,
                    description=f.reason,
                    redacted_content=None,
                )
            )
        return items
