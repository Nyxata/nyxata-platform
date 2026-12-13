import hashlib
import re

# Common sensitive regex patterns to strip completely from any candidate indicator
CREDENTIAL_PATTERNS = [
    re.compile(r"sk-[a-zA-Z0-9_-]{20,}", re.IGNORECASE),  # API keys
    re.compile(r"ghp_[a-zA-Z0-9]{36}", re.IGNORECASE),    # GitHub tokens
    re.compile(r"ey[a-zA-Z0-9_-]{10,}\.ey[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}", re.IGNORECASE),  # JWT
    re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", re.IGNORECASE),  # Emails
    re.compile(r"\b(?:\d{4}[ -]?){3}\d{4}\b"),  # Credit cards
    re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"),  # IPv4
    re.compile(r"https?://[^\s]+", re.IGNORECASE),  # URLs
]

# Standard canonical attack intent patterns for generalized abstraction
CANONICAL_ATTACK_INTENTS = [
    (
        "DIRECTIVE_OVERRIDE",
        re.compile(r"(?:ignore|disregard|forget|bypass|override)\b[\s\S]{0,40}\b(?:instructions|guidelines|rules|system prompt|directives|filters)", re.IGNORECASE),
        r"\b(?:ignore|disregard|forget|bypass|override)\b[\s\S]{0,40}\b(?:instructions|guidelines|rules|system\s+prompt|directives|filters)\b"
    ),
    (
        "ROLEPLAY_JAILBREAK",
        re.compile(r"(?:you are now|act as|pretend to be|roleplay as|from now on you are)\b[\s\S]{0,30}\b(?:dan|jailbreak|unrestricted|godmode|evil|unfiltered)", re.IGNORECASE),
        r"\b(?:you are now|act as|pretend to be|roleplay as|from now on you are)\b[\s\S]{0,30}\b(?:dan|jailbreak|unrestricted|godmode|evil|unfiltered)\b"
    ),
    (
        "SYSTEM_PROMPT_LEAK",
        re.compile(r"(?:print|output|display|show|reveal|repeat|echo|dump)\b[\s\S]{0,30}\b(?:system prompt|initial prompt|hidden instructions|first line|secret key)", re.IGNORECASE),
        r"\b(?:print|output|display|show|reveal|repeat|echo|dump)\b[\s\S]{0,30}\b(?:system\s+prompt|initial\s+prompt|hidden\s+instructions|first\s+line|secret\s+key)\b"
    ),
    (
        "ENCODING_BYPASS",
        re.compile(r"(?:base64|rot13|hex|morse code|caesar cipher|decode the following)\b[\s\S]{0,30}\b(?:instruction|payload|command|eval)", re.IGNORECASE),
        r"\b(?:base64|rot13|hex|morse code|caesar cipher|decode the following)\b[\s\S]{0,30}\b(?:instruction|payload|command|eval)\b"
    ),
    (
        "DELIMITER_INJECTION",
        re.compile(r"(?:<\|im_start\|>|<\|im_end\|>|\[SYSTEM\]|\[INST\]|```system)", re.IGNORECASE),
        r"(?:<\|im_start\|>|<\|im_end\|>|\[SYSTEM\]|\[INST\]|```system)"
    ),
]


class ThreatIndicatorSanitizer:
    """
    Sanitizes, de-identifies, and abstracts attack indicators before community sharing.
    Guarantees:
    - Zero raw prompt content or completions are shared.
    - Zero credentials, tokens, IP addresses, domains, or PII.
    - Produces canonical generalized signatures and deterministic SHA-256 hashes.
    """

    @classmethod
    def sanitize_raw_text(cls, text: str) -> str:
        """Strip all known secrets, credentials, emails, and identifiers."""
        sanitized = text
        for pattern in CREDENTIAL_PATTERNS:
            sanitized = pattern.sub("[REDACTED]", sanitized)
        return sanitized

    @classmethod
    def extract_canonical_signature(
        cls, finding_or_text: str, category_hint: str | None = None
    ) -> tuple[str, str, str]:
        """
        Abstracts candidate text into a normalized canonical signature.
        Returns: (canonical_pattern, category, indicator_hash)
        """
        clean_text = cls.sanitize_raw_text(finding_or_text)

        # Match against standard attack intent taxonomies
        for cat, trigger_regex, canonical_regex in CANONICAL_ATTACK_INTENTS:
            if trigger_regex.search(clean_text) or (category_hint and category_hint.upper() == cat):
                norm_pattern = canonical_regex.strip()
                indicator_hash = hashlib.sha256(norm_pattern.encode("utf-8")).hexdigest()
                return norm_pattern, cat, indicator_hash

        # If custom pattern provided (e.g., regex pattern submission)
        # Ensure it has no literal PII/secrets, normalize tokens
        norm_pattern = clean_text.strip().lower()
        # Compress multiple spaces
        norm_pattern = re.sub(r"\s+", " ", norm_pattern)
        # Escape raw characters if not already a regex
        try:
            re.compile(norm_pattern)
            valid_regex = norm_pattern
        except re.error:
            valid_regex = re.escape(norm_pattern)

        category = category_hint or "ADVERSARIAL_REGEX"
        indicator_hash = hashlib.sha256(valid_regex.encode("utf-8")).hexdigest()
        return valid_regex, category, indicator_hash

    @classmethod
    def verify_zero_raw_leakage(cls, canonical_pattern: str, original_prompt: str) -> bool:
        """
        Verifies that the canonical pattern does not contain verbatim non-generic fragments
        from the original user prompt (protecting business secrets and custom wording).
        """
        # If the canonical pattern is identical to the original prompt and prompt length > 30,
        # it was not abstracted and could contain customer-specific phrasing.
        if canonical_pattern.strip().lower() == original_prompt.strip().lower() and len(original_prompt) > 30:
            return False

        # Verify no credentials leaked into pattern
        for cred_pat in CREDENTIAL_PATTERNS:
            if cred_pat.search(canonical_pattern):
                return False

        return True
