import hashlib
import re
from typing import NamedTuple

from app.services.sensitive_data.models import SensitivityCategory


class PatternDefinition(NamedTuple):
    name: str
    entity_type: str
    category: SensitivityCategory
    pattern: re.Pattern
    mask_template: str
    default_action: str
    severity: str
    confidence: float
    description: str


def compute_secret_sha256(value: str) -> str:
    """Computes a SHA-256 hex digest for correlation and deduplication without storing the secret."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def create_safe_preview(secret: str) -> str:
    """
    Creates a non-reversible safe preview for logging/audit purposes.
    Never exposes sufficient secret material to enable unauthorized use.
    - If string is short (< 8 chars): returns '***'
    - If string is moderate (8-16 chars): returns first 2 + '...' + last 2
    - If string is long (> 16 chars): returns first 4 + '...' + last 4
    """
    secret = secret.strip()
    length = len(secret)
    if length < 8:
        return "***"
    elif length <= 16:
        return f"{secret[:2]}...{secret[-2:]}"
    else:
        return f"{secret[:4]}...{secret[-4:]}"


# Built-in detection patterns
BUILTIN_PATTERNS: list[PatternDefinition] = [
    # ------------------ API Keys & Tokens ------------------
    PatternDefinition(
        name="AWS Access Key ID",
        entity_type="AWS_ACCESS_KEY",
        category=SensitivityCategory.API_KEY,
        pattern=re.compile(r"\b(AKIA[0-9A-Z]{16})\b"),
        mask_template="[REDACTED_AWS_ACCESS_KEY]",
        default_action="BLOCK",
        severity="CRITICAL",
        confidence=1.0,
        description="Standard 20-character AWS Access Key ID beginning with AKIA",
    ),
    PatternDefinition(
        name="AWS Secret Access Key Assignment",
        entity_type="AWS_SECRET_KEY",
        category=SensitivityCategory.CREDENTIAL,
        pattern=re.compile(
            r"(?i)\b(?:aws_secret_access_key|aws_secret_key|secret_access_key)\s*[:=]\s*['\"]?([A-Za-z0-9/+=]{40})['\"]?"
        ),
        mask_template="[REDACTED_AWS_SECRET_KEY]",
        default_action="BLOCK",
        severity="CRITICAL",
        confidence=0.95,
        description="AWS 40-character base64 secret access key assignment",
    ),
    PatternDefinition(
        name="OpenAI API Key",
        entity_type="OPENAI_API_KEY",
        category=SensitivityCategory.API_KEY,
        pattern=re.compile(
            r"\b(sk-(?!ant-)(?:proj-|admin-|svcacct-)?[A-Za-z0-9_-]{20,80})\b"
        ),
        mask_template="[REDACTED_OPENAI_KEY]",
        default_action="BLOCK",
        severity="CRITICAL",
        confidence=1.0,
        description="OpenAI secret key prefix (including modern sk-proj-, sk-admin-, etc.)",
    ),
    PatternDefinition(
        name="GitHub Personal Access Token",
        entity_type="GITHUB_TOKEN",
        category=SensitivityCategory.API_KEY,
        pattern=re.compile(
            r"\b((?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{36,255}|github_pat_[A-Za-z0-9_]{82})\b"
        ),
        mask_template="[REDACTED_GITHUB_TOKEN]",
        default_action="BLOCK",
        severity="CRITICAL",
        confidence=1.0,
        description="GitHub Classic and Fine-grained Personal Access Tokens",
    ),
    PatternDefinition(
        name="Slack Token",
        entity_type="SLACK_TOKEN",
        category=SensitivityCategory.API_KEY,
        pattern=re.compile(r"\b(xox[baprs]-[0-9]{10,13}-[0-9]{10,13}-[a-zA-Z0-9]{24,32})\b"),
        mask_template="[REDACTED_SLACK_TOKEN]",
        default_action="BLOCK",
        severity="HIGH",
        confidence=1.0,
        description="Slack bot, user, app, or workspace API token",
    ),
    PatternDefinition(
        name="Stripe API Key",
        entity_type="STRIPE_KEY",
        category=SensitivityCategory.API_KEY,
        pattern=re.compile(r"\b((?:sk|rk)_(?:live|test)_[0-9a-zA-Z]{24,34})\b"),
        mask_template="[REDACTED_STRIPE_KEY]",
        default_action="BLOCK",
        severity="CRITICAL",
        confidence=1.0,
        description="Stripe secret or restricted API key",
    ),
    PatternDefinition(
        name="Google AI / Cloud API Key",
        entity_type="GOOGLE_API_KEY",
        category=SensitivityCategory.API_KEY,
        pattern=re.compile(r"\b(AIza[0-9A-Za-z\-_]{32,45}|AQ\.[0-9A-Za-z\-_]{32,60})\b"),
        mask_template="[REDACTED_GOOGLE_KEY]",
        default_action="BLOCK",
        severity="HIGH",
        confidence=1.0,
        description="Google Cloud / Gemini API key starting with AIza or AQ.",
    ),
    PatternDefinition(
        name="Anthropic API Key",
        entity_type="ANTHROPIC_API_KEY",
        category=SensitivityCategory.API_KEY,
        pattern=re.compile(r"\b(sk-ant-[a-zA-Z0-9_\-]{32,95})\b"),
        mask_template="[REDACTED_ANTHROPIC_KEY]",
        default_action="BLOCK",
        severity="CRITICAL",
        confidence=1.0,
        description="Anthropic Claude secret key starting with sk-ant-",
    ),
    PatternDefinition(
        name="Hugging Face User Access Token",
        entity_type="HUGGINGFACE_TOKEN",
        category=SensitivityCategory.API_KEY,
        pattern=re.compile(r"\b(hf_[a-zA-Z0-9]{34,40})\b"),
        mask_template="[REDACTED_HF_TOKEN]",
        default_action="BLOCK",
        severity="HIGH",
        confidence=1.0,
        description="Hugging Face API access token starting with hf_",
    ),
    # ------------------ Credentials & Secrets ------------------
    PatternDefinition(
        name="Private Key Header",
        entity_type="PRIVATE_KEY",
        category=SensitivityCategory.CREDENTIAL,
        pattern=re.compile(
            r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----[^-]+-----END (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----",
            re.DOTALL,
        ),
        mask_template="[REDACTED_PRIVATE_KEY]",
        default_action="BLOCK",
        severity="CRITICAL",
        confidence=1.0,
        description="PEM-encoded cryptographic private key block",
    ),
    PatternDefinition(
        name="Authorization Bearer Token",
        entity_type="BEARER_TOKEN",
        category=SensitivityCategory.CREDENTIAL,
        pattern=re.compile(
            r"(?i)\b(?:bearer)\s+([A-Za-z0-9\-._~+/]+=*)\b"
        ),
        mask_template="Bearer [REDACTED_BEARER_TOKEN]",
        default_action="BLOCK",
        severity="HIGH",
        confidence=0.9,
        description="HTTP Authorization Bearer header tokens and JWTs",
    ),
    PatternDefinition(
        name="Database Connection String Password",
        entity_type="DATABASE_URI_CREDENTIAL",
        category=SensitivityCategory.CREDENTIAL,
        pattern=re.compile(
            r"(?i)\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|mssql)://[^\s:/]*:(.*)@([^\s:/]+(?::[0-9]+)?(?:/[^\s]*)?)"
        ),
        mask_template="[REDACTED_DB_PASSWORD]",
        default_action="BLOCK",
        severity="CRITICAL",
        confidence=0.95,
        description="Password embedded inside database connection URI",
    ),
    PatternDefinition(
        name="Generic Password Assignment",
        entity_type="PASSWORD_ASSIGNMENT",
        category=SensitivityCategory.CREDENTIAL,
        pattern=re.compile(
            r"(?i)\b(?:password|passwd|pwd|db_pass)\s*[:=]\s*['\"]([^'\"\s]{6,128})['\"]"
        ),
        mask_template="[REDACTED_PASSWORD]",
        default_action="BLOCK",
        severity="HIGH",
        confidence=0.85,
        description="Explicit password assignment in key-value config or code",
    ),
    # ------------------ Emails ------------------
    PatternDefinition(
        name="RFC Email Address",
        entity_type="EMAIL",
        category=SensitivityCategory.EMAIL,
        pattern=re.compile(
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,10}\b"
        ),
        mask_template="[REDACTED_EMAIL]",
        default_action="REDACT",
        severity="MEDIUM",
        confidence=0.95,
        description="Email addresses including subdomains and plus-addressing",
    ),
    # ------------------ PII (SSN, Credit Cards) ------------------
    PatternDefinition(
        name="US Social Security Number",
        entity_type="US_SSN",
        category=SensitivityCategory.PII,
        pattern=re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        mask_template="[REDACTED_SSN]",
        default_action="BLOCK",
        severity="HIGH",
        confidence=0.95,
        description="Standard US Social Security Number format (XXX-XX-XXXX)",
    ),
    PatternDefinition(
        name="Credit Card Number",
        entity_type="CREDIT_CARD",
        category=SensitivityCategory.PII,
        pattern=re.compile(
            r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|3(?:0[0-5]|[68][0-9])[0-9]{11}|6(?:011|5[0-9]{2})[0-9]{12})\b"
        ),
        mask_template="[REDACTED_CREDIT_CARD]",
        default_action="BLOCK",
        severity="HIGH",
        confidence=0.90,
        description="Standard Visa, Mastercard, AMEX, Discover card formats",
    ),
]
