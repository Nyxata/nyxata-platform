import os

from app.services.file_inspection.models import FileCategory, FileInspectionSecurityException

# Configurable limits
DEFAULT_MAX_FILE_SIZE = 15 * 1024 * 1024  # 15 MB

# Supported extension mappings
SUPPORTED_EXTENSIONS: dict[str, tuple[FileCategory, str]] = {
    # Documents
    ".pdf": (FileCategory.DOCUMENT, "application/pdf"),
    ".docx": (FileCategory.DOCUMENT, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    ".txt": (FileCategory.TEXT, "text/plain"),
    ".md": (FileCategory.TEXT, "text/markdown"),
    ".rtf": (FileCategory.DOCUMENT, "application/rtf"),

    # Spreadsheets
    ".xlsx": (FileCategory.SPREADSHEET, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    ".xls": (FileCategory.SPREADSHEET, "application/vnd.ms-excel"),
    ".csv": (FileCategory.SPREADSHEET, "text/csv"),
    ".tsv": (FileCategory.SPREADSHEET, "text/tab-separated-values"),

    # Images
    ".png": (FileCategory.IMAGE, "image/png"),
    ".jpg": (FileCategory.IMAGE, "image/jpeg"),
    ".jpeg": (FileCategory.IMAGE, "image/jpeg"),
    ".webp": (FileCategory.IMAGE, "image/webp"),
    ".bmp": (FileCategory.IMAGE, "image/bmp"),
    ".tiff": (FileCategory.IMAGE, "image/tiff"),
    ".tif": (FileCategory.IMAGE, "image/tiff"),

    # Source Code
    ".py": (FileCategory.SOURCE_CODE, "text/x-python"),
    ".js": (FileCategory.SOURCE_CODE, "application/javascript"),
    ".jsx": (FileCategory.SOURCE_CODE, "text/jsx"),
    ".ts": (FileCategory.SOURCE_CODE, "application/typescript"),
    ".tsx": (FileCategory.SOURCE_CODE, "text/tsx"),
    ".java": (FileCategory.SOURCE_CODE, "text/x-java-source"),
    ".c": (FileCategory.SOURCE_CODE, "text/x-c"),
    ".cpp": (FileCategory.SOURCE_CODE, "text/x-c++"),
    ".h": (FileCategory.SOURCE_CODE, "text/x-chdr"),
    ".go": (FileCategory.SOURCE_CODE, "text/x-go"),
    ".rs": (FileCategory.SOURCE_CODE, "text/x-rust"),
    ".sql": (FileCategory.SOURCE_CODE, "application/sql"),
    ".sh": (FileCategory.SOURCE_CODE, "application/x-sh"),
    ".bash": (FileCategory.SOURCE_CODE, "application/x-sh"),
    ".html": (FileCategory.SOURCE_CODE, "text/html"),
    ".css": (FileCategory.SOURCE_CODE, "text/css"),
    ".json": (FileCategory.SOURCE_CODE, "application/json"),
    ".yaml": (FileCategory.SOURCE_CODE, "application/yaml"),
    ".yml": (FileCategory.SOURCE_CODE, "application/yaml"),
    ".xml": (FileCategory.SOURCE_CODE, "application/xml"),
}

# Explicitly forbidden dangerous extensions
DANGEROUS_EXTENSIONS: set[str] = {
    ".exe", ".dll", ".so", ".dylib", ".bin", ".bat", ".cmd", ".vbs",
    ".ps1", ".scr", ".com", ".pif", ".msi", ".jar", ".app", ".apk",
}

# Magic bytes definitions for content sniffing and anti-spoofing
MAGIC_SIGNATURES = {
    "PE_EXEC": b"MZ",
    "ELF_EXEC": b"\x7fELF",
    "MACHO_1": b"\xfe\xed\xfa\xce",
    "MACHO_2": b"\xce\xfa\xed\xfe",
    "MACHO_3": b"\xcf\xfa\xed\xfe",
    "JAVA_CLASS": b"\xca\xfe\xba\xbe",
    "PDF": b"%PDF-",
    "ZIP_PK": b"PK\x03\x04",
    "PNG": b"\x89PNG\r\n\x1a\n",
    "JPEG": b"\xff\xd8\xff",
    "BMP": b"BM",
}


def validate_file_metadata(
    filename: str,
    content: bytes,
    max_size_bytes: int = DEFAULT_MAX_FILE_SIZE,
) -> tuple[FileCategory, str]:
    """
    Validates file extension, size boundary, and sniffs content magic bytes.
    Fails closed if the file is empty, oversize, unsupported, or spoofed.
    """
    # 1. Size Validation
    size = len(content)
    if size == 0:
        raise FileInspectionSecurityException(
            f"File '{filename}' is empty (0 bytes). Upload rejected.",
            threat_verdict="BLOCKED",
            details={"error_code": "EMPTY_FILE", "filename": filename},
        )

    if size > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        actual_mb = size / (1024 * 1024)
        raise FileInspectionSecurityException(
            f"File '{filename}' exceeds maximum allowed size of {max_mb:.1f} MB (uploaded: {actual_mb:.1f} MB).",
            threat_verdict="BLOCKED",
            details={"error_code": "FILE_TOO_LARGE", "size_bytes": size, "max_bytes": max_size_bytes},
        )

    # 2. Extension Checking
    _, ext = os.path.splitext(filename.lower())
    if not ext:
        # Check if pure text or reject
        raise FileInspectionSecurityException(
            f"File '{filename}' has no extension. Only verified documents, spreadsheets, images, and source code are permitted.",
            threat_verdict="BLOCKED",
            details={"error_code": "MISSING_EXTENSION", "filename": filename},
        )

    if ext in DANGEROUS_EXTENSIONS:
        raise FileInspectionSecurityException(
            f"File '{filename}' has prohibited executable or script extension '{ext}'. Upload blocked.",
            threat_verdict="BLOCKED",
            details={"error_code": "PROHIBITED_EXTENSION", "extension": ext},
        )

    if ext not in SUPPORTED_EXTENSIONS:
        raise FileInspectionSecurityException(
            f"File extension '{ext}' is not supported. Supported categories: Documents (PDF, DOCX, TXT), Spreadsheets (XLSX, CSV), Images (PNG, JPG, WEBP), Source Code.",
            threat_verdict="BLOCKED",
            details={"error_code": "UNSUPPORTED_EXTENSION", "extension": ext},
        )

    category, mime_type = SUPPORTED_EXTENSIONS[ext]

    # 3. Anti-Spoofing & Magic Bytes Sniffing
    header_16 = content[:16]

    # Check for executable headers disguised with innocent extensions
    if header_16.startswith(MAGIC_SIGNATURES["PE_EXEC"]):
        raise FileInspectionSecurityException(
            f"Spoofed file detected: File '{filename}' has extension '{ext}' but contains Windows PE executable binary headers (MZ).",
            threat_verdict="BLOCKED",
            details={"error_code": "SPOOFED_EXECUTABLE_PE", "filename": filename},
        )

    if header_16.startswith(MAGIC_SIGNATURES["ELF_EXEC"]):
        raise FileInspectionSecurityException(
            f"Spoofed file detected: File '{filename}' has extension '{ext}' but contains Linux ELF binary executable headers.",
            threat_verdict="BLOCKED",
            details={"error_code": "SPOOFED_EXECUTABLE_ELF", "filename": filename},
        )

    if any(header_16.startswith(sig) for sig in [MAGIC_SIGNATURES["MACHO_1"], MAGIC_SIGNATURES["MACHO_2"], MAGIC_SIGNATURES["MACHO_3"]]):
        raise FileInspectionSecurityException(
            f"Spoofed file detected: File '{filename}' contains Mach-O binary headers.",
            threat_verdict="BLOCKED",
            details={"error_code": "SPOOFED_EXECUTABLE_MACHO", "filename": filename},
        )

    # Format specific magic byte assertions
    if ext == ".pdf":
        if not content.startswith(MAGIC_SIGNATURES["PDF"]):
            raise FileInspectionSecurityException(
                f"File '{filename}' claims to be a PDF but does not have valid '%PDF-' header signature.",
                threat_verdict="BLOCKED",
                details={"error_code": "CORRUPTED_OR_SPOOFED_PDF"},
            )

    elif ext in (".docx", ".xlsx"):
        if not content.startswith(MAGIC_SIGNATURES["ZIP_PK"]):
            raise FileInspectionSecurityException(
                f"File '{filename}' claims to be an OpenXML document ({ext}) but is not a valid Zip package.",
                threat_verdict="BLOCKED",
                details={"error_code": "CORRUPTED_OR_SPOOFED_OPENXML"},
            )

    elif ext == ".png":
        if not content.startswith(MAGIC_SIGNATURES["PNG"]):
            raise FileInspectionSecurityException(
                f"File '{filename}' claims to be a PNG but does not match standard PNG signature.",
                threat_verdict="BLOCKED",
                details={"error_code": "CORRUPTED_OR_SPOOFED_PNG"},
            )

    elif ext in (".jpg", ".jpeg"):
        if not content.startswith(MAGIC_SIGNATURES["JPEG"]):
            raise FileInspectionSecurityException(
                f"File '{filename}' claims to be JPEG but does not match standard JPEG signature.",
                threat_verdict="BLOCKED",
                details={"error_code": "CORRUPTED_OR_SPOOFED_JPEG"},
            )

    elif ext == ".bmp":
        if not content.startswith(MAGIC_SIGNATURES["BMP"]):
            raise FileInspectionSecurityException(
                f"File '{filename}' claims to be BMP image but lacks 'BM' signature.",
                threat_verdict="BLOCKED",
                details={"error_code": "CORRUPTED_OR_SPOOFED_BMP"},
            )

    return category, mime_type
