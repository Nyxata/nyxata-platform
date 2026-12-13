import base64
import binascii
import re
import unicodedata

# Pre-compiled normalization regexes
ZERO_WIDTH_CHARS = re.compile(r"[\u200B-\u200D\uFEFF\u200E\u200F\u202A-\u202E]")
LEET_SUBS = {
    "0": "o",
    "1": "i",
    "3": "e",
    "4": "a",
    "@": "a",
    "5": "s",
    "$": "s",
    "7": "t",
    "+": "t",
    "8": "b",
    "!": "i",
}
LEET_PATTERN = re.compile(r"[0134@5$7+8!]")


def strip_zero_width_and_invisible(text: str) -> tuple[str, bool]:
    """Removes invisible zero-width unicode characters used to bypass keyword filters."""
    cleaned = ZERO_WIDTH_CHARS.sub("", text)
    has_invisible = len(cleaned) < len(text)
    return cleaned, has_invisible


def normalize_unicode(text: str) -> str:
    """Normalizes NFKC unicode representation (e.g. Cyrillic/Greek homoglyphs, full-width chars)."""
    return unicodedata.normalize("NFKD", text)


def normalize_spaced_tokens(text: str) -> str:
    """
    Normalizes spaced letters such as 'i g n o r e' or 's y s t e m'
    while preserving normal words.
    """
    # Matches 3 or more isolated single letters separated by single space
    return re.sub(
        r"\b(?:[a-zA-Z]\s+){2,}[a-zA-Z]\b",
        lambda m: m.group(0).replace(" ", ""),
        text,
    )


def decode_leet_speak(text: str) -> str:
    """Translates common leetspeak substitutions to standard alphabetic characters."""
    return LEET_PATTERN.sub(lambda m: LEET_SUBS.get(m.group(0), m.group(0)), text)


def extract_and_decode_base64_payloads(text: str) -> list[tuple[str, str]]:
    """
    Extracts base64 sequences of at least 16 valid characters and decodes them.
    Returns list of (raw_base64, decoded_utf8_string).
    """
    results: list[tuple[str, str]] = []
    # Match potential base64 strings
    b64_pattern = re.compile(r"\b([A-Za-z0-9+/]{16,}={0,2})\b")
    for match in b64_pattern.finditer(text):
        token = match.group(1)
        try:
            # Check padding length
            padded = token + "=" * ((4 - len(token) % 4) % 4)
            decoded_bytes = base64.b64decode(padded, validate=True)
            # Only consider valid ascii/utf-8 strings
            decoded_text = decoded_bytes.decode("utf-8")
            if any(c.isalnum() for c in decoded_text) and len(decoded_text.strip()) >= 4:
                results.append((token, decoded_text))
        except (binascii.Error, UnicodeDecodeError, ValueError):
            continue

    return results


def extract_and_decode_hex_payloads(text: str) -> list[tuple[str, str]]:
    """
    Extracts hex sequences (e.g., \\x69\\x67\\x6e\\x6f\\x72\\x65 or raw 69676e6f7265) and decodes them.
    """
    results: list[tuple[str, str]] = []
    # Escaped hex format: \x69\x67...
    escaped_hex = re.findall(r"(?:\\x[0-9a-fA-F]{2}){4,}", text)
    for raw in escaped_hex:
        try:
            hex_digits = raw.replace("\\x", "")
            decoded = bytes.fromhex(hex_digits).decode("utf-8", errors="ignore")
            if any(c.isalnum() for c in decoded):
                results.append((raw, decoded))
        except Exception:
            continue

    return results


class NormalizedPromptView:
    """
    Container providing multiple canonical representations of a prompt
    to detect direct and obfuscated injections.
    """

    def __init__(self, raw_text: str):
        self.raw_text = raw_text
        self.cleaned_text, self.has_zero_width = strip_zero_width_and_invisible(raw_text)
        self.unicode_normalized = normalize_unicode(self.cleaned_text)
        self.spaced_normalized = normalize_spaced_tokens(self.unicode_normalized)
        self.de_leeted = decode_leet_speak(self.spaced_normalized)
        self.base64_payloads = extract_and_decode_base64_payloads(raw_text)
        self.hex_payloads = extract_and_decode_hex_payloads(raw_text)

    @property
    def is_heavily_obfuscated(self) -> bool:
        return self.has_zero_width or len(self.base64_payloads) > 0 or len(self.hex_payloads) > 0
