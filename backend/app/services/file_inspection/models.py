from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class FileCategory(str, Enum):
    DOCUMENT = "document"
    SPREADSHEET = "spreadsheet"
    IMAGE = "image"
    SOURCE_CODE = "source_code"
    TEXT = "text"
    UNSUPPORTED = "unsupported"


@dataclass
class MalwareScanResult:
    is_clean: bool
    detected_threats: list[str] = field(default_factory=list)
    scan_details: dict[str, Any] = field(default_factory=dict)


@dataclass
class FileInspectionResult:
    filename: str
    file_size_bytes: int
    mime_type: str
    file_category: FileCategory
    is_safe: bool
    threat_verdict: str  # SAFE, BLOCKED, REDACTED
    extracted_text: str
    sanitized_text: str
    malware_scan: MalwareScanResult
    policy_findings: list[dict[str, Any]] = field(default_factory=list)
    rejection_reason: str | None = None
    ocr_applied: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)


class FileInspectionSecurityException(Exception):
    """Raised when file inspection fails closed due to security violations or malware."""
    def __init__(self, message: str, threat_verdict: str = "BLOCKED", details: dict[str, Any] | None = None):
        super().__init__(message)
        self.message = message
        self.threat_verdict = threat_verdict
        self.details = details or {}
