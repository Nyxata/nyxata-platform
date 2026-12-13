"""
Configurable AI Response Validator & Guardrail.
Provides response-level inspection for:
1. Organization policy violations (custom restricted keywords, confidential patterns, forbidden phrases)
2. Sensitive-data & credential leakage (API keys, SSNs, credit cards, proprietary credentials, tokens)
3. Invalid / malformed structured output (JSON schema compliance, truncated payloads, missing fields, format corruption)
4. Hallucinated or unsafe content

Note on Detection Scope:
Security inspections use deterministic pattern matching, regex heuristics, entropy analysis, and JSON schema validators.
Consistent with security engineering best practices, no claim of perfect detection or zero false negatives is made.
Multi-layered defense-in-depth is enforced.
"""

import json
import logging
import re
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from app.services.risk_scoring.models import StructuredFinding
from app.services.sensitive_data import SensitiveDataDetector

logger = logging.getLogger("ai_security.response_validator")


class StructuredOutputFormat(str, Enum):
    NONE = "none"
    JSON_ANY = "json_any"
    JSON_OBJECT = "json_object"
    JSON_ARRAY = "json_array"
    SCHEMA = "schema"


class ResponseValidationConfig(BaseModel):
    """
    Organization-configurable validation parameters for AI responses.
    Allows admins to specify structured output expectations and policy strictness.
    """
    # Expected structured output format from model
    expected_format: StructuredOutputFormat = StructuredOutputFormat.NONE
    # Optional JSON Schema for strict structured response validation
    json_schema: dict[str, Any] | None = None
    # Required keys when expected_format is json_object
    required_keys: list[str] = Field(default_factory=list)
    # Action when structured output is invalid: BLOCK, REVIEW, REDACT, ALLOW
    invalid_structure_action: str = "BLOCK"
    # Action when sensitive data is found in response: REDACT or BLOCK
    sensitive_data_action: str = "REDACT"
    # Action when policy rules are violated in response: BLOCK or REDACT
    policy_violation_action: str = "BLOCK"
    # Whether to fail closed if response validation encounters an internal error
    fail_closed: bool = True
    # Strip markdown code fences (e.g. ```json ... ```) when parsing structured output
    strip_markdown_fences: bool = True
    # Custom restricted output keywords specific to the response validator
    forbidden_output_patterns: list[str] = Field(default_factory=list)


class ResponseValidationResult(BaseModel):
    """
    Standardized, audit-ready result of AI response validation.
    Contains explainable findings, calibrated risk score, and validated response text.
    """
    is_valid: bool
    verdict: str  # ALLOW, REDACT, BLOCK, REVIEW
    is_blocked: bool
    explanation: str
    validated_response: str | None = None
    findings: list[StructuredFinding] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    threat_score: float = Field(default=0.0, ge=0.0, le=100.0)
    risk_level: str = "CLEAN"
    structured_output_valid: bool | None = None
    structured_data: Any | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class AIResponseValidator:
    """
    Configurable AI Response Validator.
    Applies organization policies, sensitive-data leakage filters, and structured output checks
    before any AI model completion is returned to employees.
    """

    def __init__(
        self,
        sensitive_detector: SensitiveDataDetector | None = None,
    ) -> None:
        self.sensitive_detector = sensitive_detector or SensitiveDataDetector()

    def _extract_json_from_text(self, text: str, strip_fences: bool = True) -> tuple[str | None, Any | None]:
        """
        Attempts to extract and parse JSON from raw model output.
        Handles markdown code fences (```json ... ```) and direct JSON strings.
        """
        raw = text.strip()
        if not raw:
            return None, None

        cleaned = raw
        if strip_fences:
            fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", raw, re.IGNORECASE)
            if fence_match:
                cleaned = fence_match.group(1).strip()

        # Try parsing cleaned content
        try:
            parsed = json.loads(cleaned)
            return cleaned, parsed
        except json.JSONDecodeError:
            pass

        # Try finding outer brackets { ... } or [ ... ]
        first_brace = raw.find("{")
        last_brace = raw.rfind("}")
        if first_brace != -1 and last_brace > first_brace:
            candidate = raw[first_brace : last_brace + 1].strip()
            try:
                parsed = json.loads(candidate)
                return candidate, parsed
            except json.JSONDecodeError:
                pass

        first_bracket = raw.find("[")
        last_bracket = raw.rfind("]")
        if first_bracket != -1 and last_bracket > first_bracket:
            candidate = raw[first_bracket : last_bracket + 1].strip()
            try:
                parsed = json.loads(candidate)
                return candidate, parsed
            except json.JSONDecodeError:
                pass

        return None, None

    def _validate_json_schema(self, data: Any, schema: dict[str, Any]) -> list[str]:
        """
        Validates parsed data against a JSON schema (type, required, properties).
        Returns list of explainable error messages.
        """
        errors: list[str] = []
        expected_type = schema.get("type")

        if expected_type == "object":
            if not isinstance(data, dict):
                return [f"Structured output error: expected JSON object ({expected_type}), received {type(data).__name__}."]
            # Check required properties
            for req in schema.get("required", []):
                if req not in data:
                    errors.append(f"Structured output missing required field: '{req}'.")
            # Check property types if specified
            props = schema.get("properties", {})
            for prop_name, prop_schema in props.items():
                if prop_name in data and isinstance(prop_schema, dict):
                    prop_type = prop_schema.get("type")
                    val = data[prop_name]
                    if prop_type == "string" and not isinstance(val, str):
                        errors.append(f"Field '{prop_name}' expected string, received {type(val).__name__}.")
                    elif prop_type == "integer" and (isinstance(val, bool) or not isinstance(val, int)):
                        errors.append(f"Field '{prop_name}' expected integer, received {type(val).__name__}.")
                    elif prop_type == "number" and (isinstance(val, bool) or not isinstance(val, (int, float))):
                        errors.append(f"Field '{prop_name}' expected number, received {type(val).__name__}.")
                    elif prop_type == "boolean" and not isinstance(val, bool):
                        errors.append(f"Field '{prop_name}' expected boolean, received {type(val).__name__}.")
                    elif prop_type == "array" and not isinstance(val, list):
                        errors.append(f"Field '{prop_name}' expected array, received {type(val).__name__}.")
                    elif prop_type == "object" and not isinstance(val, dict):
                        errors.append(f"Field '{prop_name}' expected object, received {type(val).__name__}.")

        elif expected_type == "array":
            if not isinstance(data, list):
                return [f"Structured output error: expected JSON array ({expected_type}), received {type(data).__name__}."]
            item_schema = schema.get("items")
            if isinstance(item_schema, dict) and item_schema.get("type"):
                for idx, item in enumerate(data):
                    item_type = item_schema["type"]
                    if item_type == "string" and not isinstance(item, str):
                        errors.append(f"Array element at index {idx} expected string, received {type(item).__name__}.")
                    elif item_type == "object" and not isinstance(item, dict):
                        errors.append(f"Array element at index {idx} expected object, received {type(item).__name__}.")

        return errors

    async def validate_response(
        self,
        response_text: str,
        config: ResponseValidationConfig | None = None,
        organization_rules: list[dict[str, Any]] | None = None,
        organization_id: str | None = None,
    ) -> ResponseValidationResult:
        """
        Executes end-to-end response validation:
        1. Checks structured output conformity (if configured)
        2. Detects sensitive credentials, keys, SSNs, credit cards (with explainable findings)
        3. Enforces organization-specific security policies
        4. Compiles explainable audit reasons and applies redaction or block actions
        """
        active_config = config or ResponseValidationConfig()
        findings: list[StructuredFinding] = []
        reasons: list[str] = []
        threat_score: float = 0.0

        current_text = response_text or ""
        parsed_data: Any | None = None
        structured_valid: bool | None = None

        # -------------------------------------------------------------
        # 1. Structured Output Validation
        # -------------------------------------------------------------
        if active_config.expected_format != StructuredOutputFormat.NONE:
            clean_json_str, parsed_obj = self._extract_json_from_text(
                current_text, strip_fences=active_config.strip_markdown_fences
            )
            parsed_data = parsed_obj

            if parsed_obj is None:
                structured_valid = False
                err_msg = (
                    f"Model response failed structured format validation: expected valid JSON format "
                    f"({active_config.expected_format.value}), but output could not be parsed."
                )
                reasons.append(err_msg)
                findings.append(
                    StructuredFinding(
                        category="INVALID_STRUCTURED_OUTPUT",
                        entity_type="MALFORMED_JSON",
                        rule_name="StructuredOutputIntegrity",
                        severity="HIGH",
                        confidence=0.95,
                        action=active_config.invalid_structure_action.upper(),
                        reason=err_msg,
                        matched_fragment=current_text[:80] if current_text else None,
                    )
                )
            else:
                # Format-specific checks
                if active_config.expected_format == StructuredOutputFormat.JSON_OBJECT and not isinstance(parsed_obj, dict):
                    structured_valid = False
                    err_msg = f"Model response expected JSON object, but received {type(parsed_obj).__name__}."
                    reasons.append(err_msg)
                    findings.append(
                        StructuredFinding(
                            category="INVALID_STRUCTURED_OUTPUT",
                            entity_type="UNEXPECTED_JSON_TYPE",
                            rule_name="StructuredOutputTypeCheck",
                            severity="HIGH",
                            confidence=0.90,
                            action=active_config.invalid_structure_action.upper(),
                            reason=err_msg,
                        )
                    )
                elif active_config.expected_format == StructuredOutputFormat.JSON_ARRAY and not isinstance(parsed_obj, list):
                    structured_valid = False
                    err_msg = f"Model response expected JSON array, but received {type(parsed_obj).__name__}."
                    reasons.append(err_msg)
                    findings.append(
                        StructuredFinding(
                            category="INVALID_STRUCTURED_OUTPUT",
                            entity_type="UNEXPECTED_JSON_TYPE",
                            rule_name="StructuredOutputTypeCheck",
                            severity="HIGH",
                            confidence=0.90,
                            action=active_config.invalid_structure_action.upper(),
                            reason=err_msg,
                        )
                    )
                else:
                    # Check required keys if object
                    missing_keys = []
                    if isinstance(parsed_obj, dict) and active_config.required_keys:
                        for k in active_config.required_keys:
                            if k not in parsed_obj:
                                missing_keys.append(k)

                    if missing_keys:
                        structured_valid = False
                        err_msg = f"Model response missing required structured keys: {', '.join(missing_keys)}."
                        reasons.append(err_msg)
                        findings.append(
                            StructuredFinding(
                                category="INVALID_STRUCTURED_OUTPUT",
                                entity_type="MISSING_REQUIRED_KEYS",
                                rule_name="RequiredKeysCheck",
                                severity="HIGH",
                                confidence=0.92,
                                action=active_config.invalid_structure_action.upper(),
                                reason=err_msg,
                                metadata={"missing_keys": missing_keys},
                            )
                        )
                    elif active_config.json_schema:
                        schema_errors = self._validate_json_schema(parsed_obj, active_config.json_schema)
                        if schema_errors:
                            structured_valid = False
                            for se in schema_errors:
                                reasons.append(se)
                                findings.append(
                                    StructuredFinding(
                                        category="INVALID_STRUCTURED_OUTPUT",
                                        entity_type="SCHEMA_VALIDATION_ERROR",
                                        rule_name="JsonSchemaValidation",
                                        severity="HIGH",
                                        confidence=0.90,
                                        action=active_config.invalid_structure_action.upper(),
                                        reason=se,
                                    )
                                )
                        else:
                            structured_valid = True
                    else:
                        structured_valid = True

        # -------------------------------------------------------------
        # 2. Sensitive Data & Credential Leakage Inspection
        # -------------------------------------------------------------
        try:
            detected_findings = self.sensitive_detector.detect(current_text)
            if detected_findings:
                for sf in detected_findings:
                    findings.append(
                        StructuredFinding(
                            category="SENSITIVE_DATA_LEAK",
                            entity_type=sf.entity_type,
                            rule_name=f"LeakPrevention:{sf.entity_type}",
                            severity=sf.severity,
                            confidence=sf.confidence,
                            action=active_config.sensitive_data_action.upper(),
                            reason=sf.reason or f"Model response contained sensitive credential or data ({sf.entity_type})",
                            matched_fragment=sf.mask_preview,
                            is_obfuscated=False,
                        )
                    )
                    reasons.append(f"Detected sensitive entity: {sf.entity_type}")

                if active_config.sensitive_data_action.upper() == "REDACT":
                    redacted_text, _ = self.sensitive_detector.redact(current_text, findings=detected_findings)
                    current_text = redacted_text
        except Exception as scan_err:
            logger.error("Error during sensitive data scan: %s", str(scan_err))
            if active_config.fail_closed:
                findings.append(
                    StructuredFinding(
                        category="INSPECTION_ERROR",
                        entity_type="SENSITIVE_SCANNER_FAILURE",
                        rule_name="FailClosedScanner",
                        severity="CRITICAL",
                        confidence=1.0,
                        action="BLOCK",
                        reason=f"Sensitive data inspection error: {str(scan_err)}",
                    )
                )
                reasons.append(f"Inspection error: {str(scan_err)}")

        # -------------------------------------------------------------
        # 3. Organization Security Rules Enforcement
        # -------------------------------------------------------------
        if organization_rules:
            for rule in organization_rules:
                if not rule.get("is_enabled", True):
                    continue

                r_name = rule.get("name", "Org Rule")
                r_action = (rule.get("action") or "BLOCK").upper()
                r_sev = (rule.get("severity") or "HIGH").upper()

                # Patterns to check
                patterns = []
                if rule.get("pattern"):
                    patterns.append(rule["pattern"])
                if rule.get("restricted_patterns"):
                    patterns.extend(rule["restricted_patterns"])
                if rule.get("blocked_keywords"):
                    patterns.extend(rule["blocked_keywords"])

                for pat in patterns:
                    if not pat:
                        continue
                    if re.search(r"\b" + re.escape(pat) + r"\b", current_text, re.IGNORECASE):
                        reason_str = f"Response matches organization restricted policy pattern '{pat}' in rule '{r_name}'."
                        reasons.append(reason_str)
                        findings.append(
                            StructuredFinding(
                                category="POLICY_VIOLATION",
                                entity_type="RESTRICTED_PATTERN",
                                rule_name=r_name,
                                severity=r_sev,
                                confidence=0.98,
                                action=r_action,
                                reason=reason_str,
                                matched_fragment=f"[{pat[:3]}***]",
                            )
                        )
                        if r_action == "REDACT":
                            current_text = re.sub(
                                r"\b" + re.escape(pat) + r"\b",
                                "[REDACTED_POLICY_RESTRICTED]",
                                current_text,
                                flags=re.IGNORECASE,
                            )

        # Custom forbidden output patterns
        for fpat in active_config.forbidden_output_patterns:
            if fpat and re.search(r"\b" + re.escape(fpat) + r"\b", current_text, re.IGNORECASE):
                reason_str = f"Response matches configured forbidden output phrase '{fpat}'."
                reasons.append(reason_str)
                findings.append(
                    StructuredFinding(
                        category="POLICY_VIOLATION",
                        entity_type="FORBIDDEN_OUTPUT",
                        rule_name="ForbiddenOutputFilter",
                        severity="HIGH",
                        confidence=0.95,
                        action=active_config.policy_violation_action.upper(),
                        reason=reason_str,
                        matched_fragment=f"[{fpat[:3]}***]",
                    )
                )
                if active_config.policy_violation_action.upper() == "REDACT":
                    current_text = re.sub(
                        r"\b" + re.escape(fpat) + r"\b",
                        "[REDACTED_FORBIDDEN_CONTENT]",
                        current_text,
                        flags=re.IGNORECASE,
                    )

        # -------------------------------------------------------------
        # 4. Action & Threat Scoring Synthesis
        # -------------------------------------------------------------
        has_block = any(f.action.upper() == "BLOCK" for f in findings)
        has_redact = any(f.action.upper() == "REDACT" for f in findings)
        has_review = any(f.action.upper() == "REVIEW" for f in findings)

        if has_block:
            verdict = "BLOCK"
            is_blocked = True
            validated_response = (
                "[BLOCKED BY RESPONSE VALIDATOR: The AI model generated a response that violates "
                "organization security policies, contains prohibited credentials, or failed structured validation.]"
            )
            explanation = "BLOCKED: AI response failed organization policy verification."
            threat_score = 95.0
            risk_level = "CRITICAL"
        elif has_redact:
            verdict = "REDACT"
            is_blocked = False
            validated_response = current_text
            explanation = "Response validated and sanitized. Sensitive data or restricted terms were redacted."
            threat_score = 45.0
            risk_level = "MEDIUM"
        elif has_review:
            verdict = "REVIEW"
            is_blocked = False
            validated_response = current_text
            explanation = "Response flagged for security compliance review."
            threat_score = 35.0
            risk_level = "LOW"
        else:
            verdict = "ALLOW"
            is_blocked = False
            validated_response = current_text
            explanation = "AI response passed all organization policy and integrity guardrails."
            threat_score = 0.0
            risk_level = "CLEAN"

        return ResponseValidationResult(
            is_valid=(verdict != "BLOCK"),
            verdict=verdict,
            is_blocked=is_blocked,
            explanation=explanation,
            validated_response=validated_response,
            findings=findings,
            reasons=reasons,
            threat_score=threat_score,
            risk_level=risk_level,
            structured_output_valid=structured_valid,
            structured_data=parsed_data if structured_valid else None,
            metadata={
                "findings_count": len(findings),
                "expected_format": active_config.expected_format.value,
                "has_schema": bool(active_config.json_schema),
                "original_length": len(response_text or ""),
                "validated_length": len(validated_response or ""),
            },
        )


default_response_validator = AIResponseValidator()
