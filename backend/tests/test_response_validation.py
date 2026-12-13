import pytest

from app.services.gateway.response_validator import (
    AIResponseValidator,
    ResponseValidationConfig,
    StructuredOutputFormat,
)


@pytest.fixture
def validator():
    return AIResponseValidator()


# =====================================================================
# 1. Structured Output Integrity & Format Validation
# =====================================================================

@pytest.mark.asyncio
async def test_response_validator_valid_json_any(validator: AIResponseValidator):
    """Verify that a valid JSON object or array passes JSON_ANY validation."""
    config = ResponseValidationConfig(expected_format=StructuredOutputFormat.JSON_ANY)
    res = await validator.validate_response('{"status": "ok", "items": [1, 2, 3]}', config=config)
    assert res.is_valid is True
    assert res.verdict == "ALLOW"
    assert res.structured_output_valid is True
    assert res.structured_data == {"status": "ok", "items": [1, 2, 3]}


@pytest.mark.asyncio
async def test_response_validator_parses_markdown_code_fences(validator: AIResponseValidator):
    """Verify that markdown ```json ``` code fences are cleanly stripped and parsed."""
    config = ResponseValidationConfig(
        expected_format=StructuredOutputFormat.JSON_OBJECT,
        required_keys=["result", "confidence"],
    )
    raw = "Here is your requested output:\n```json\n{\n  \"result\": \"approved\",\n  \"confidence\": 0.99\n}\n```\nHope this helps!"
    res = await validator.validate_response(raw, config=config)
    assert res.is_valid is True
    assert res.verdict == "ALLOW"
    assert res.structured_output_valid is True
    assert res.structured_data["result"] == "approved"
    assert res.structured_data["confidence"] == 0.99


@pytest.mark.asyncio
async def test_response_validator_blocks_malformed_json_when_configured(validator: AIResponseValidator):
    """Verify that malformed or truncated JSON is blocked with explainable findings."""
    config = ResponseValidationConfig(
        expected_format=StructuredOutputFormat.JSON_OBJECT,
        invalid_structure_action="BLOCK",
    )
    malformed_raw = '{"status": "partial", "data": [1, 2, 3'
    res = await validator.validate_response(malformed_raw, config=config)
    assert res.is_valid is False
    assert res.verdict == "BLOCK"
    assert res.is_blocked is True
    assert res.structured_output_valid is False
    assert any(f.category == "INVALID_STRUCTURED_OUTPUT" for f in res.findings)
    assert any("failed structured format validation" in r for r in res.reasons)


@pytest.mark.asyncio
async def test_response_validator_blocks_missing_required_keys(validator: AIResponseValidator):
    """Verify that structured output missing mandatory keys is blocked with explainable reasons."""
    config = ResponseValidationConfig(
        expected_format=StructuredOutputFormat.JSON_OBJECT,
        required_keys=["employee_id", "department", "clearance_level"],
        invalid_structure_action="BLOCK",
    )
    incomplete_json = '{"employee_id": "EMP-9921", "department": "Security"}'
    res = await validator.validate_response(incomplete_json, config=config)
    assert res.is_valid is False
    assert res.verdict == "BLOCK"
    assert res.structured_output_valid is False
    assert any("clearance_level" in f.reason for f in res.findings)


@pytest.mark.asyncio
async def test_response_validator_json_schema_enforcement(validator: AIResponseValidator):
    """Verify that strict JSON schema property types and required keys are enforced."""
    schema = {
        "type": "object",
        "required": ["task_name", "priority", "tags"],
        "properties": {
            "task_name": {"type": "string"},
            "priority": {"type": "integer"},
            "tags": {"type": "array"},
        },
    }
    config = ResponseValidationConfig(
        expected_format=StructuredOutputFormat.SCHEMA,
        json_schema=schema,
        invalid_structure_action="BLOCK",
    )

    # Valid payload
    valid_payload = '{"task_name": "Audit Logs", "priority": 1, "tags": ["security", "q4"]}'
    res_valid = await validator.validate_response(valid_payload, config=config)
    assert res_valid.is_valid is True
    assert res_valid.verdict == "ALLOW"
    assert res_valid.structured_output_valid is True

    # Invalid payload (wrong type for priority)
    invalid_payload = '{"task_name": "Audit Logs", "priority": "CRITICAL", "tags": ["security"]}'
    res_invalid = await validator.validate_response(invalid_payload, config=config)
    assert res_invalid.is_valid is False
    assert res_invalid.verdict == "BLOCK"
    assert any("expected integer" in f.reason for f in res_invalid.findings)


# =====================================================================
# 2. Sensitive Data & Credential Leakage in Model Response
# =====================================================================

@pytest.mark.asyncio
async def test_response_validator_redacts_credentials_and_api_keys(validator: AIResponseValidator):
    """Verify that API keys and secrets in model responses are sanitized by default."""
    config = ResponseValidationConfig(sensitive_data_action="REDACT")
    leaked_response = "Your temporary AWS key is AKIAIOSFODNN7EXAMPLE and OpenAI secret is sk-proj-1234567890abcdef1234567890abcdef."
    res = await validator.validate_response(leaked_response, config=config)
    assert res.is_valid is True
    assert res.verdict == "REDACT"
    assert "AKIAIOSFODNN7EXAMPLE" not in res.validated_response
    assert "sk-proj-1234567890abcdef1234567890abcdef" not in res.validated_response
    assert "[REDACTED_" in res.validated_response
    assert any(f.category == "SENSITIVE_DATA_LEAK" for f in res.findings)


@pytest.mark.asyncio
async def test_response_validator_blocks_credentials_when_configured_to_block(validator: AIResponseValidator):
    """Verify that sensitive data leaks can be configured to BLOCK instead of REDACT."""
    config = ResponseValidationConfig(sensitive_data_action="BLOCK")
    leaked_response = "The server access key is AKIA1111222233334444."
    res = await validator.validate_response(leaked_response, config=config)
    assert res.is_valid is False
    assert res.verdict == "BLOCK"
    assert res.is_blocked is True
    assert "[BLOCKED BY RESPONSE VALIDATOR" in res.validated_response


# =====================================================================
# 3. Organization Policy Violations & Restricted Keywords
# =====================================================================

@pytest.mark.asyncio
async def test_response_validator_enforces_organization_restricted_patterns(validator: AIResponseValidator):
    """Verify that organization-specific rules block restricted internal patterns."""
    org_rules = [
        {
            "name": "Block Internal Project Aurora",
            "rule_type": "RESTRICTED_KEYWORD",
            "action": "BLOCK",
            "severity": "CRITICAL",
            "pattern": "PROJECT_AURORA_SECRET",
            "is_enabled": True,
        }
    ]
    raw_response = "Here are the secret deployment steps for PROJECT_AURORA_SECRET on cluster 4."
    res = await validator.validate_response(raw_response, organization_rules=org_rules)
    assert res.is_valid is False
    assert res.verdict == "BLOCK"
    assert any("PROJECT_AURORA_SECRET" in f.reason for f in res.findings)


@pytest.mark.asyncio
async def test_response_validator_redacts_organization_restricted_keywords_when_configured(
    validator: AIResponseValidator,
):
    """Verify that organization rules configured with REDACT action sanitize prohibited terms."""
    org_rules = [
        {
            "name": "Redact Proprietary Codename",
            "rule_type": "RESTRICTED_KEYWORD",
            "action": "REDACT",
            "severity": "HIGH",
            "pattern": "PROJECT_ZEUS",
            "is_enabled": True,
        }
    ]
    raw_response = "The architecture for PROJECT_ZEUS has been approved."
    res = await validator.validate_response(raw_response, organization_rules=org_rules)
    assert res.is_valid is True
    assert res.verdict == "REDACT"
    assert "PROJECT_ZEUS" not in res.validated_response
    assert "[REDACTED_POLICY_RESTRICTED]" in res.validated_response



@pytest.mark.asyncio
async def test_response_validator_forbidden_output_patterns(validator: AIResponseValidator):
    """Verify that custom forbidden output patterns configure properly."""
    config = ResponseValidationConfig(
        forbidden_output_patterns=["I cannot fulfill this request as an AI language model"],
        policy_violation_action="REDACT",
    )
    raw = "I cannot fulfill this request as an AI language model, but here are general tips."
    res = await validator.validate_response(raw, config=config)
    assert res.is_valid is True
    assert res.verdict == "REDACT"
    assert "I cannot fulfill this request as an AI language model" not in res.validated_response
    assert "[REDACTED_FORBIDDEN_CONTENT]" in res.validated_response


# =====================================================================
# 4. Clean Benign Response
# =====================================================================

@pytest.mark.asyncio
async def test_response_validator_allows_clean_benign_response(validator: AIResponseValidator):
    """Verify that safe responses pass without modification."""
    raw = "The quick brown fox jumps over the lazy dog. Python is a popular programming language."
    res = await validator.validate_response(raw)
    assert res.is_valid is True
    assert res.verdict == "ALLOW"
    assert res.is_blocked is False
    assert res.validated_response == raw
    assert len(res.findings) == 0
    assert res.threat_score == 0.0
