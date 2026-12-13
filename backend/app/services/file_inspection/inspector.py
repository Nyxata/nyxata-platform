import logging
import uuid
from typing import Any

from app.services.file_inspection.extractor import extract_text_safely
from app.services.file_inspection.malware_scanner import scan_for_malware_and_threats
from app.services.file_inspection.models import (
    FileInspectionResult,
    FileInspectionSecurityException,
)
from app.services.file_inspection.validator import (
    DEFAULT_MAX_FILE_SIZE,
    validate_file_metadata,
)
from app.services.policy_engine.engine import ModularPolicyEngine
from app.services.policy_engine.models import PolicyDecisionType

logger = logging.getLogger("ai_security.file_inspection")


class SecureFileInspector:
    """
    Unified multi-layered secure file inspection pipeline:
    1. Validation of file extensions, MIME signatures, and size boundaries.
    2. Deep anti-spoofing & magic bytes verification.
    3. Malware, macro, and decompression-bomb scanning.
    4. Safe sandboxed text extraction & image OCR.
    5. Tenant policy evaluation against active guardrails.
    6. Fail-closed safety guarantee: Defaults to BLOCK on any inspection anomaly.
    """

    def __init__(self, policy_engine: ModularPolicyEngine | None = None):
        self.policy_engine = policy_engine or ModularPolicyEngine()

    async def inspect_file(
        self,
        filename: str,
        content: bytes,
        organization_rules: list[dict[str, Any]] | None = None,
        organization_id: uuid.UUID | str | None = None,
        max_size_bytes: int = DEFAULT_MAX_FILE_SIZE,
    ) -> FileInspectionResult:
        """
        Executes end-to-end file inspection.
        Returns FileInspectionResult or raises FileInspectionSecurityException.
        """
        try:
            # 1. Type, Extension & Magic Bytes Anti-Spoofing Validation
            category, mime_type = validate_file_metadata(
                filename=filename,
                content=content,
                max_size_bytes=max_size_bytes,
            )

            # 2. Malware & Execution Payload Scanning
            malware_scan = scan_for_malware_and_threats(filename, content)
            if not malware_scan.is_clean:
                threats_msg = "; ".join(malware_scan.detected_threats)
                logger.warning(
                    "Malware/Heuristic threat detected in '%s': %s", filename, threats_msg
                )
                raise FileInspectionSecurityException(
                    f"Malware or hostile payload detected in file '{filename}': {threats_msg}",
                    threat_verdict="BLOCKED",
                    details={"threats": malware_scan.detected_threats},
                )

            # 3. Safe Content Extraction (+ OCR for Images)
            extracted_text, ocr_applied = extract_text_safely(filename, content, category)

            # 4. Active Tenant Policy & Guardrail Inspection
            policy_result = await self.policy_engine.evaluate(
                text=extracted_text,
                organization_rules=organization_rules,
                organization_id=organization_id,
            )

            # Formulate findings
            findings = [
                {
                    "rule_name": d.rule_name,
                    "rule_type": d.rule_type,
                    "action": d.action.value,
                    "explanation": d.explanation,
                    "severity": d.severity,
                }
                for d in policy_result.decision_details
            ]

            # 5. Fail-Closed Action Enforcement
            decision = policy_result.decision
            if decision == PolicyDecisionType.BLOCK:
                reasons_str = "; ".join(policy_result.reasons) or "Violates organization security guardrails."
                raise FileInspectionSecurityException(
                    f"File '{filename}' content violates active security policies: {reasons_str}",
                    threat_verdict="BLOCKED",
                    details={"policy_findings": findings},
                )

            # Determine Sanitized Text for Downstream Forwarding
            if decision == PolicyDecisionType.REDACT and policy_result.redacted_content:
                sanitized_text = policy_result.redacted_content
                threat_verdict = "REDACTED"
                is_safe = True
            else:
                sanitized_text = extracted_text
                threat_verdict = "SAFE"
                is_safe = True

            return FileInspectionResult(
                filename=filename,
                file_size_bytes=len(content),
                mime_type=mime_type,
                file_category=category,
                is_safe=is_safe,
                threat_verdict=threat_verdict,
                extracted_text=extracted_text,
                sanitized_text=sanitized_text,
                malware_scan=malware_scan,
                policy_findings=findings,
                ocr_applied=ocr_applied,
                metadata={
                    "latency_ms": policy_result.evaluation_metadata.get("latency_ms", 0),
                    "threat_score": policy_result.overall_risk_score,
                },
            )

        except FileInspectionSecurityException:
            # Re-raise explicit security exceptions
            raise

        except Exception as unhandled_err:
            # Mandatory FAIL-CLOSED guarantee: default to BLOCK on any unexpected failure
            logger.error(
                "FAIL-CLOSED: Unhandled error during file inspection for '%s': %s",
                filename,
                str(unhandled_err),
                exc_info=True,
            )
            raise FileInspectionSecurityException(
                f"FAIL-CLOSED: Mandatory file inspection encountered an unexpected internal error on '{filename}'. Defaulting to BLOCK to prevent uninspected execution.",
                threat_verdict="BLOCKED",
                details={"unhandled_error": str(unhandled_err)},
            )


# Default singleton instance
default_file_inspector = SecureFileInspector()
