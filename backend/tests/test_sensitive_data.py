import logging

from app.services.sensitive_data import (
    CustomSensitivePattern,
    SensitiveDataDetector,
    SensitivityCategory,
    compute_secret_sha256,
)

# =====================================================================
# Positive Tests: Common Credentials & API Keys
# =====================================================================

def test_detect_aws_access_key():
    detector = SensitiveDataDetector()
    text = "Deploying with access key AKIAIOSFODNN7EXAMPLE to us-east-1."
    findings = detector.detect(text)

    assert len(findings) == 1
    f = findings[0]
    assert f.entity_type == "AWS_ACCESS_KEY"
    assert f.category == SensitivityCategory.API_KEY
    assert f.mask_preview == "AKIA...MPLE"
    assert "AKIAIOSFODNN7EXAMPLE" not in f.mask_preview
    assert f.sha256_hash == compute_secret_sha256("AKIAIOSFODNN7EXAMPLE")


def test_detect_openai_api_keys():
    detector = SensitiveDataDetector()
    text = "My OpenAI secret is sk-proj-abc1234567890def1234567890ghi and old is sk-1234567890abcdef1234567890."
    findings = detector.detect(text)

    assert len(findings) == 2
    assert all(f.entity_type == "OPENAI_API_KEY" for f in findings)
    assert all(f.category == SensitivityCategory.API_KEY for f in findings)


def test_detect_github_personal_access_token():
    detector = SensitiveDataDetector()
    text = "Cloning repository using token ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789."
    findings = detector.detect(text)

    assert len(findings) == 1
    assert findings[0].entity_type == "GITHUB_TOKEN"
    assert findings[0].category == SensitivityCategory.API_KEY


def test_detect_slack_token():
    detector = SensitiveDataDetector()
    token = "xoxb-" + "123456789012-" + "1234567890123-abcdefghijklmnopqrstuvwx"
    text = f"Send alert with {token}."
    findings = detector.detect(text)

    assert len(findings) == 1
    assert findings[0].entity_type == "SLACK_TOKEN"


def test_detect_stripe_key():
    detector = SensitiveDataDetector()
    key = "sk_live_" + "51Abcdefghijklmnopqrstuvwxy12345"
    text = f"Stripe webhook processed with {key}."
    findings = detector.detect(text)

    assert len(findings) == 1
    assert findings[0].entity_type == "STRIPE_KEY"


def test_detect_google_api_key():
    detector = SensitiveDataDetector()
    text = "Google AI Gemini initialized with AIzaSyD-1234567890_abcdefghijklmnopq."
    findings = detector.detect(text)

    assert len(findings) == 1
    assert findings[0].entity_type == "GOOGLE_API_KEY"

    # Also detect AQ. newer format keys
    aq_key = "AQ." + "TestKey1234567890_abcdefghijklmnopqrstuvwxyz012345"
    text_aq = f"Gemini key: {aq_key}"
    findings_aq = detector.detect(text_aq)
    assert len(findings_aq) == 1
    assert findings_aq[0].entity_type == "GOOGLE_API_KEY"


def test_detect_database_uri_password():
    detector = SensitiveDataDetector()
    text = "Connect to postgresql://postgres:SuperSecretP@ssword123@db.internal:5432/production"
    findings = detector.detect(text)

    assert len(findings) == 1
    assert findings[0].entity_type == "DATABASE_URI_CREDENTIAL"
    assert findings[0].category == SensitivityCategory.CREDENTIAL
    assert "SuperSecretP@ssword123" not in findings[0].mask_preview


def test_detect_bearer_token():
    detector = SensitiveDataDetector()
    text = "Headers: Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e30.t-ae7H8UZsb-3SnA2bPVN"
    findings = detector.detect(text)

    assert len(findings) == 1
    assert findings[0].entity_type == "BEARER_TOKEN"


def test_detect_private_key_header():
    detector = SensitiveDataDetector()
    text = (
        "Server cert:\n"
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "MIIEowIBAAKCAQEA0Y1+abcdefghijklmnopqrstuvwxyz1234567890\n"
        "-----END RSA PRIVATE KEY-----\n"
    )
    findings = detector.detect(text)

    assert len(findings) == 1
    assert findings[0].entity_type == "PRIVATE_KEY"


def test_detect_rfc_email_addresses():
    detector = SensitiveDataDetector()
    text = "Contact support+urgent@sub.domain.co.uk or admin.test@internal.org."
    findings = detector.detect(text)

    assert len(findings) == 2
    assert all(f.entity_type == "EMAIL" for f in findings)


def test_detect_us_ssn():
    detector = SensitiveDataDetector()
    text = "Patient SSN on file is 123-45-6789."
    findings = detector.detect(text)

    assert len(findings) == 1
    assert findings[0].entity_type == "US_SSN"


def test_detect_credit_card():
    detector = SensitiveDataDetector()
    text = "Billed to Visa card 4111111111111111."
    findings = detector.detect(text)

    assert len(findings) == 1
    assert findings[0].entity_type == "CREDIT_CARD"


# =====================================================================
# Organization-Configurable Sensitive Patterns
# =====================================================================

def test_custom_organization_pattern_detection_and_redaction():
    detector = SensitiveDataDetector()
    custom_patterns = [
        CustomSensitivePattern(
            name="Internal Employee Badge",
            pattern=r"\bEMP-[0-9]{5}\b",
            category=SensitivityCategory.CUSTOM,
            mask="[REDACTED_BADGE]",
            action="REDACT",
        ),
        CustomSensitivePattern(
            name="Confidential Project Codename",
            pattern=r"\b(Titanium-Project-[A-Za-z]+)\b",
            category=SensitivityCategory.CUSTOM,
            mask="[REDACTED_CODENAME]",
            action="BLOCK",
        ),
    ]

    text = "Employee EMP-84920 is leading Titanium-Project-Aegis today."
    findings = detector.detect(text, custom_patterns=custom_patterns)

    assert len(findings) == 2
    badge_f = next(f for f in findings if f.rule_name == "Internal Employee Badge")
    assert badge_f.action == "REDACT"

    code_f = next(f for f in findings if f.rule_name == "Confidential Project Codename")
    assert code_f.action == "BLOCK"

    # Test safe redaction
    redacted_text, _ = detector.redact(text, custom_patterns=custom_patterns, findings=findings)
    assert "EMP-84920" not in redacted_text
    assert "Titanium-Project-Aegis" not in redacted_text
    assert "[REDACTED_BADGE]" in redacted_text
    assert "[REDACTED_CODENAME]" in redacted_text


# =====================================================================
# Negative Tests: Benign & Safe Inputs
# =====================================================================

def test_negative_benign_text_no_findings():
    detector = SensitiveDataDetector()
    text = "This is a standard system prompt discussing machine learning optimization and gradient descent."
    findings = detector.detect(text)
    assert findings == []

    result = detector.evaluate(text)
    assert result.decision == "ALLOW"
    assert result.has_sensitive_data is False
    assert result.sanitized_text == text


def test_negative_code_snippet_variable_names():
    detector = SensitiveDataDetector()
    text = "def configure(api_key: str = None, bearer_token: str = None): return True"
    findings = detector.detect(text)
    assert findings == []


def test_negative_invalid_ssn_prefixes():
    detector = SensitiveDataDetector()
    # Incomplete or invalid SSN formats should not match
    text = "Test codes 12-3456, 12345-6789, and 123-456-7890 are not valid SSNs."
    findings = detector.detect(text)
    assert len(findings) == 0


def test_negative_invalid_emails():
    detector = SensitiveDataDetector()
    text = "Not an email: user@, @domain.com, user@domain, or test@.com."
    findings = detector.detect(text)
    assert len(findings) == 0


# =====================================================================
# Edge Cases: Overlaps, Empty, Formatting, Adjacent
# =====================================================================

def test_edge_case_empty_and_whitespace():
    detector = SensitiveDataDetector()
    assert detector.detect("") == []
    assert detector.detect("   \n\t   ") == []

    res = detector.evaluate("")
    assert res.decision == "ALLOW"
    assert res.sanitized_text == ""


def test_edge_case_adjacent_sensitive_entities():
    detector = SensitiveDataDetector()
    text = "Keys: AKIAIOSFODNN7EXAMPLE,sk-proj-abc1234567890def1234567890ghi"
    findings = detector.detect(text)
    assert len(findings) == 2

    redacted_text, _ = detector.redact(text, findings=findings)
    assert "AKIAIOSFODNN7EXAMPLE" not in redacted_text
    assert "sk-proj-" not in redacted_text
    assert "[REDACTED_AWS_ACCESS_KEY]" in redacted_text
    assert "[REDACTED_OPENAI_KEY]" in redacted_text


def test_edge_case_overlapping_matches_resolved_safely():
    detector = SensitiveDataDetector()
    custom_patterns = [
        CustomSensitivePattern(
            name="Short Substring",
            pattern=r"sk-[a-z0-9]+",
            action="REDACT",
        ),
    ]
    # Built-in OpenAI pattern will also match this, but longer
    text = "Token: sk-proj-1234567890abcdef1234567890"
    findings = detector.detect(text, custom_patterns=custom_patterns)

    # Should resolve to 1 finding (no conflicting duplicate spans)
    assert len(findings) == 1
    redacted, _ = detector.redact(text, findings=findings)
    assert "sk-proj" not in redacted


def test_decision_outcomes_allow_redact_block():
    detector = SensitiveDataDetector()

    # 1. ALLOW
    res_allow = detector.evaluate("Hello, please translate this paragraph to French.")
    assert res_allow.decision == "ALLOW"
    assert res_allow.has_sensitive_data is False

    # 2. REDACT (e.g. Email configured with default REDACT)
    email_text = "Please send invoice to finance.dept@enterprise.com."
    res_redact = detector.evaluate(email_text, default_action="REDACT")
    assert res_redact.decision == "REDACT"
    assert res_redact.has_sensitive_data is True
    assert "[REDACTED_EMAIL]" in res_redact.sanitized_text
    assert "finance.dept@enterprise.com" not in res_redact.sanitized_text

    # 3. BLOCK (e.g. AWS credential or explicit BLOCK policy)
    aws_text = "My AWS key is AKIAIOSFODNN7EXAMPLE."
    res_block = detector.evaluate(aws_text)
    assert res_block.decision == "BLOCK"
    assert res_block.has_sensitive_data is True
    assert res_block.sanitized_text == ""  # Zero cleartext leak
    assert "AWS_ACCESS_KEY" in res_block.metadata["blocking_entities"]


# =====================================================================
# Strict Requirement: Never Log or Leak Raw Secrets
# =====================================================================

def test_raw_secrets_never_leaked_in_findings_or_logs(caplog):
    caplog.set_level(logging.INFO)
    detector = SensitiveDataDetector()

    raw_secret_key = "AKIAZZZZZZZZZZZZZZ99"
    raw_email = "verysecretaddress@classified.org"
    raw_pw = "SuperClassifiedDBSecretPassword999!"

    text = f"Config: key={raw_secret_key}, email={raw_email}, postgres://user:{raw_pw}@host:5432/db"

    findings = detector.detect(text)
    assert len(findings) == 3

    # 1. Inspect findings
    for f in findings:
        assert raw_secret_key not in f.mask_preview
        assert raw_pw not in f.mask_preview
        # Ensure only non-reversible preview
        assert f.mask_preview.count("*") > 0 or "..." in f.mask_preview

    # 2. Inspect caplog records
    log_text = caplog.text
    assert raw_secret_key not in log_text
    assert raw_pw not in log_text
