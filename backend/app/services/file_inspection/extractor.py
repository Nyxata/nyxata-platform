import csv
import io
import re
import xml.etree.ElementTree as ET
import zipfile

from app.services.file_inspection.models import FileCategory, FileInspectionSecurityException


def extract_text_safely(
    filename: str,
    content: bytes,
    category: FileCategory,
) -> tuple[str, bool]:
    """
    Safely extracts human-readable text from documents, spreadsheets, images, and source code.
    Performs OCR for images using Tesseract or EXIF/chunk metadata analysis.
    Returns (extracted_text, ocr_applied).
    """
    filename_lower = filename.lower()
    ocr_applied = False

    # -------------------------------------------------------------------------
    # 1. Images & OCR
    # -------------------------------------------------------------------------
    if category == FileCategory.IMAGE:
        ocr_text = ""
        try:
            import pytesseract
            from PIL import Image

            img = Image.open(io.BytesIO(content))
            # Verify image integrity
            img.verify()
            # Reopen after verify for reading
            img = Image.open(io.BytesIO(content))

            # Run Tesseract OCR
            raw_ocr = pytesseract.image_to_string(img)
            if raw_ocr and raw_ocr.strip():
                ocr_text = raw_ocr.strip()
                ocr_applied = True

            # Also inspect metadata text chunks (PNG text, EXIF)
            metadata_strings = []
            if hasattr(img, "text") and isinstance(img.text, dict):
                for k, v in img.text.items():
                    if isinstance(v, str) and v.strip():
                        metadata_strings.append(f"[{k}]: {v.strip()}")

            if metadata_strings:
                meta_combined = "\n".join(metadata_strings)
                ocr_text = f"{ocr_text}\n\n[Image Metadata]:\n{meta_combined}".strip()
                ocr_applied = True

        except Exception as ocr_err:
            # Fallback if tesseract engine encounters an image format issue
            ocr_text = f"[Image: {filename}] (OCR extraction encountered: {str(ocr_err)})"

        if not ocr_text:
            ocr_text = f"[Image: {filename} containing no detectable text]"

        return ocr_text, ocr_applied

    # -------------------------------------------------------------------------
    # 2. Documents (PDF, DOCX, TXT, MD, RTF)
    # -------------------------------------------------------------------------
    if category in (FileCategory.DOCUMENT, FileCategory.TEXT):
        if filename_lower.endswith(".pdf"):
            try:
                import pypdf
                reader = pypdf.PdfReader(io.BytesIO(content))
                pages = []
                for p_num, page in enumerate(reader.pages):
                    t = page.extract_text()
                    if t and t.strip():
                        pages.append(t.strip())
                return "\n\n".join(pages), False
            except Exception as e:
                raise FileInspectionSecurityException(
                    f"Corrupted or invalid PDF document '{filename}': {str(e)}",
                    threat_verdict="BLOCKED",
                )

        if filename_lower.endswith(".docx"):
            try:
                with zipfile.ZipFile(io.BytesIO(content)) as z:
                    xml_content = z.read("word/document.xml")
                    # Safe parse without external entities
                    parser = ET.XMLParser()
                    root = ET.fromstring(xml_content, parser=parser)
                    texts = [elem.text for elem in root.iter() if elem.tag.endswith("t") and elem.text]
                    return "\n".join(texts), False
            except Exception as e:
                raise FileInspectionSecurityException(
                    f"Corrupted or unreadable Word DOCX file '{filename}': {str(e)}",
                    threat_verdict="BLOCKED",
                )

        # Plaintext, Markdown, RTF
        try:
            raw = content.decode("utf-8")
        except UnicodeDecodeError:
            raw = content.decode("latin-1", errors="ignore")
        # Strip non-printable null bytes
        clean = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", raw)
        return clean, False

    # -------------------------------------------------------------------------
    # 3. Spreadsheets (XLSX, XLS, CSV, TSV)
    # -------------------------------------------------------------------------
    if category == FileCategory.SPREADSHEET:
        if filename_lower.endswith((".xlsx", ".xls")):
            try:
                import openpyxl
                wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
                sheet_texts = []
                for sheet_name in wb.sheetnames:
                    sheet = wb[sheet_name]
                    rows_out = []
                    for row in sheet.iter_rows(values_only=True):
                        if any(row):
                            line = " | ".join(str(cell).strip() if cell is not None else "" for cell in row)
                            rows_out.append(line)
                    if rows_out:
                        sheet_texts.append(f"--- Sheet: {sheet_name} ---\n" + "\n".join(rows_out))
                return "\n\n".join(sheet_texts), False
            except Exception as e:
                raise FileInspectionSecurityException(
                    f"Corrupted or unreadable Excel spreadsheet '{filename}': {str(e)}",
                    threat_verdict="BLOCKED",
                )

        if filename_lower.endswith((".csv", ".tsv")):
            delimiter = "\t" if filename_lower.endswith(".tsv") else ","
            try:
                text_content = content.decode("utf-8", errors="ignore")
                reader = csv.reader(io.StringIO(text_content), delimiter=delimiter)
                lines = []
                for row in reader:
                    if any(c.strip() for c in row):
                        lines.append(" | ".join(c.strip() for c in row))
                return "\n".join(lines), False
            except Exception as e:
                raise FileInspectionSecurityException(
                    f"Failed to read CSV/TSV data '{filename}': {str(e)}",
                    threat_verdict="BLOCKED",
                )

    # -------------------------------------------------------------------------
    # 4. Source Code
    # -------------------------------------------------------------------------
    if category == FileCategory.SOURCE_CODE:
        try:
            raw_code = content.decode("utf-8")
        except UnicodeDecodeError:
            raw_code = content.decode("latin-1", errors="ignore")
        clean_code = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", raw_code)
        return clean_code, False

    raise FileInspectionSecurityException(
        f"Unable to extract text from category '{category.value}'.",
        threat_verdict="BLOCKED",
    )
