import csv
import io
import json
import re
import uuid
import xml.etree.ElementTree as ET
import zipfile
from typing import Any

MAX_PARSER_FILE_SIZE = 15 * 1024 * 1024  # 15 MB


def _validate_archive_safety(content: bytes) -> None:
    """Verifies that zip-based documents (.docx, .xlsx) are not decompression bombs or macro payloads."""
    if not content.startswith(b"PK\x03\x04"):
        return
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            total_uncompressed = 0
            file_count = len(z.infolist())
            if file_count > 1000:
                raise ValueError(f"Decompression bomb risk: excessive archive file count ({file_count} files)")
            for info in z.infolist():
                total_uncompressed += info.file_size
                name_l = info.filename.lower()
                if "vbaproject.bin" in name_l or name_l.endswith((".vbs", ".bat", ".cmd", ".exe", ".sh")):
                    raise ValueError(f"Dangerous executable/macro detected in document package: '{info.filename}'")
            compressed_size = max(1, len(content))
            ratio = total_uncompressed / compressed_size
            if ratio > 100 and total_uncompressed > 20 * 1024 * 1024:
                raise ValueError(f"Decompression bomb detected: expansion ratio {ratio:.1f}:1 exceeds safety limits")
    except zipfile.BadZipFile as e:
        raise ValueError(f"Corrupted or invalid document archive: {str(e)}")


def extract_text_from_file_bytes(filename: str, content: bytes) -> str:
    """Extracts raw text from .pdf, .docx, .txt, .json, and .csv files."""
    if len(content) > MAX_PARSER_FILE_SIZE:
        max_mb = MAX_PARSER_FILE_SIZE / (1024 * 1024)
        actual_mb = len(content) / (1024 * 1024)
        raise ValueError(f"File exceeds maximum allowed size of {max_mb:.1f} MB (uploaded: {actual_mb:.1f} MB).")

    filename_lower = filename.lower()

    if filename_lower.endswith(".pdf"):
        try:
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(content))
            page_texts = []
            for page in reader.pages:
                t = page.extract_text()
                if t and t.strip():
                    page_texts.append(t.strip())
            return "\n\n".join(page_texts)
        except Exception:
            return content.decode("utf-8", errors="ignore")

    if filename_lower.endswith(".docx"):
        _validate_archive_safety(content)
        try:
            # Word .docx is a zip package containing word/document.xml
            with zipfile.ZipFile(io.BytesIO(content)) as z:
                xml_content = z.read("word/document.xml")
                root = ET.fromstring(xml_content)
                # Word document text elements have tag ending in 't'
                texts = [elem.text for elem in root.iter() if elem.tag.endswith("t") and elem.text]
                return "\n".join(texts)
        except ValueError:
            raise
        except Exception:
            # Fallback to UTF-8 decoding with ignore
            return content.decode("utf-8", errors="ignore")

    # For .txt, .json, .csv, and other text-based documents:
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("latin-1", errors="ignore")


def parse_employee_import_file(
    filename: str,
    content: bytes,
) -> dict[str, Any]:
    """
    Parses and validates employee names and email addresses from CSV or XLSX files.
    Security & Reliability Rules:
    1. Validates file extension (.csv or .xlsx).
    2. Inspects columns for name, email, and checks for password columns.
    3. REJECTS any imported plaintext passwords — passwords must never be stored or accepted from files.
    4. Handles duplicates, malformed email addresses, and blank rows safely without crashing the batch.
    """
    if len(content) > MAX_PARSER_FILE_SIZE:
        max_mb = MAX_PARSER_FILE_SIZE / (1024 * 1024)
        actual_mb = len(content) / (1024 * 1024)
        raise ValueError(f"File exceeds maximum allowed size of {max_mb:.1f} MB (uploaded: {actual_mb:.1f} MB).")

    filename_lower = filename.lower()
    rows_data: list[dict[str, Any]] = []

    if filename_lower.endswith(".csv"):
        text = extract_text_from_file_bytes(filename, content)
        # Use csv.reader or csv.DictReader
        reader = csv.reader(io.StringIO(text))
        for row in reader:
            if any(cell.strip() for cell in row):
                rows_data.append([c.strip() for c in row])
    elif filename_lower.endswith(".xlsx"):
        _validate_archive_safety(content)
        try:
            import openpyxl
            wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
            sheet = wb.active
            for row in sheet.iter_rows(values_only=True):
                if any(row):
                    str_row = [str(c).strip() if c is not None else "" for c in row]
                    if any(str_row):
                        rows_data.append(str_row)
        except ValueError:
            raise
        except Exception as e:
            raise ValueError(f"Failed to read XLSX file: {str(e)}")
    else:
        raise ValueError("Unsupported file format. Please upload a .csv or .xlsx file.")

    if not rows_data:
        return {
            "total_rows": 0,
            "parsed_employees": [],
            "invalid_rows": [],
            "plaintext_password_detected": False,
        }

    # Detect header row
    header = [c.lower() for c in rows_data[0]]
    has_header = False
    name_idx = -1
    email_idx = -1
    pw_idx = -1

    email_keywords = ["email", "e-mail", "work email", "employee email", "mail"]
    name_keywords = ["name", "full name", "employee name", "fullname", "display name"]
    pw_keywords = ["password", "pass", "pwd", "user_password", "plaintext_password"]

    for idx, col in enumerate(header):
        col_clean = col.strip().lower()
        if any(kw == col_clean or kw in col_clean for kw in email_keywords):
            email_idx = idx
            has_header = True
        elif any(kw == col_clean or kw in col_clean for kw in name_keywords):
            name_idx = idx
            has_header = True
        elif any(kw == col_clean or kw in col_clean for kw in pw_keywords):
            pw_idx = idx
            has_header = True

    data_rows = rows_data[1:] if has_header else rows_data
    start_row_num = 2 if has_header else 1

    email_regex = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    seen_emails: set[str] = set()
    parsed_employees: list[dict[str, Any]] = []
    invalid_rows: list[dict[str, Any]] = []
    plaintext_password_detected = False

    for offset, row in enumerate(data_rows):
        current_row_num = start_row_num + offset
        if not any(cell.strip() for cell in row):
            continue

        raw_email = None
        raw_name = None
        raw_pw = None

        if email_idx != -1 and email_idx < len(row):
            raw_email = row[email_idx].strip()
        if name_idx != -1 and name_idx < len(row):
            raw_name = row[name_idx].strip()
        if pw_idx != -1 and pw_idx < len(row):
            raw_pw = row[pw_idx].strip()

        # If columns weren't identified by header, search dynamically in row
        if not raw_email:
            for cell in row:
                cell_s = cell.strip()
                if email_regex.match(cell_s):
                    raw_email = cell_s
                    break

        if not raw_name and len(row) > 0:
            for cell in row:
                cell_s = cell.strip()
                if cell_s and cell_s != raw_email and not cell_s.isdigit() and len(cell_s) > 1:
                    raw_name = cell_s
                    break

        # Check for password column content
        if raw_pw:
            plaintext_password_detected = True
            # Reject storing plaintext passwords from imported files
            invalid_rows.append({
                "row_number": current_row_num,
                "email": raw_email,
                "name": raw_name,
                "status": "rejected_plaintext_password",
                "reason": "Plaintext passwords in import files are forbidden by security policy. User will be provisioned via invitation.",
            })
            # Still safely provision user without accepting the plaintext password
            if raw_email and email_regex.match(raw_email):
                clean_email = raw_email.lower()
                if clean_email not in seen_emails:
                    seen_emails.add(clean_email)
                    parsed_employees.append({
                        "row_number": current_row_num,
                        "email": clean_email,
                        "name": raw_name or clean_email.split("@")[0].replace(".", " ").title(),
                    })
            continue

        # Validate email address
        if not raw_email or not email_regex.match(raw_email):
            invalid_rows.append({
                "row_number": current_row_num,
                "email": raw_email,
                "name": raw_name,
                "status": "invalid",
                "reason": f"Missing or malformed email address: '{raw_email or ''}'",
            })
            continue

        clean_email = raw_email.lower()

        # Handle duplicate emails in the same file
        if clean_email in seen_emails:
            invalid_rows.append({
                "row_number": current_row_num,
                "email": clean_email,
                "name": raw_name,
                "status": "duplicate_in_file",
                "reason": f"Duplicate email '{clean_email}' already processed in earlier row.",
            })
            continue

        seen_emails.add(clean_email)
        parsed_employees.append({
            "row_number": current_row_num,
            "email": clean_email,
            "name": raw_name or clean_email.split("@")[0].replace(".", " ").title(),
        })

    return {
        "total_rows": len(data_rows),
        "parsed_employees": parsed_employees,
        "invalid_rows": invalid_rows,
        "plaintext_password_detected": plaintext_password_detected,
    }


def parse_authorized_personnel_doc(filename: str, content: bytes) -> tuple[list[str], dict[str, Any]]:
    """
    Extracts authorized employee work emails from uploaded personnel authorization roster.
    Supports CSV (e.g. Email column), JSON (e.g. ["email@org.com"] or [{"email": "..."}]),
    and DOCX / Plaintext (regex email discovery).
    """
    raw_text = extract_text_from_file_bytes(filename, content)
    filename_lower = filename.lower()
    authorized_emails: set[str] = set()

    # If CSV format, check column headers
    if filename_lower.endswith(".csv"):
        try:
            reader = csv.reader(io.StringIO(raw_text))
            for row in reader:
                for cell in row:
                    cell_clean = cell.strip()
                    if "@" in cell_clean and "." in cell_clean:
                        # Extract email
                        match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", cell_clean)
                        if match:
                            authorized_emails.add(match.group(0).lower())
        except Exception:
            pass

    # If JSON format
    if filename_lower.endswith(".json"):
        try:
            data = json.loads(raw_text)
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, str) and "@" in item:
                        authorized_emails.add(item.strip().lower())
                    elif isinstance(item, dict):
                        for k, v in item.items():
                            if isinstance(v, str) and "@" in v:
                                match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", v)
                                if match:
                                    authorized_emails.add(match.group(0).lower())
            elif isinstance(data, dict):
                for v in data.values():
                    if isinstance(v, list):
                        for item in v:
                            if isinstance(item, str) and "@" in item:
                                authorized_emails.add(item.strip().lower())
        except Exception:
            pass

    # Universal regex extraction across all text formats
    for match in re.finditer(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", raw_text):
        email_cand = match.group(0).lower()
        # Exclude common placeholder domain if any
        if not email_cand.endswith("example.com"):
            authorized_emails.add(email_cand)

    return sorted(list(authorized_emails)), {
        "source_filename": filename,
        "total_extracted": len(authorized_emails),
    }


def parse_structured_rules_file(filename: str, content: bytes) -> list[dict[str, Any]]:
    """
    Parses structured CSV or JSON security rules definitions into proposed rules.
    Expected CSV columns (case-insensitive):
      name, rule_type, action, severity, threshold, restricted_patterns, sensitive_fields, description
    Expected JSON schema:
      List of rule objects or {"rules": [...]}
    """
    filename_lower = filename.lower()
    proposed: list[dict[str, Any]] = []

    if filename_lower.endswith(".json"):
        text = extract_text_from_file_bytes(filename, content)
        data = json.loads(text)
        rules_list = data if isinstance(data, list) else data.get("rules", [])
        if not isinstance(rules_list, list):
            raise ValueError("Invalid JSON format: expected a JSON array or an object with a 'rules' list.")

        for idx, item in enumerate(rules_list):
            if not isinstance(item, dict):
                continue
            name = str(item.get("name") or f"Imported Rule #{idx + 1}")
            rule_type = str(item.get("rule_type") or "KEYWORD_FILTER").upper()
            action = str(item.get("action") or "BLOCK").upper()
            if action not in ("ALLOW", "REDACT", "BLOCK"):
                action = "BLOCK"
            severity = str(item.get("severity") or "HIGH").upper()
            if severity not in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
                severity = "HIGH"
            try:
                threshold = float(item.get("threshold", 0.75))
            except (ValueError, TypeError):
                threshold = 0.75

            patterns = item.get("restricted_patterns") or item.get("patterns") or []
            if isinstance(patterns, str):
                patterns = [p.strip() for p in re.split(r"[,;|]", patterns) if p.strip()]

            fields = item.get("sensitive_fields") or item.get("fields") or []
            if isinstance(fields, str):
                fields = [f.strip() for f in re.split(r"[,;|]", fields) if f.strip()]

            proposed.append({
                "id": uuid.uuid4().hex[:12],
                "name": name,
                "rule_type": rule_type,
                "action": action,
                "severity": severity,
                "threshold": max(0.0, min(1.0, threshold)),
                "restricted_patterns": patterns,
                "sensitive_fields": fields,
                "description": item.get("description") or f"Imported from {filename}",
                "source_clause": item.get("source_clause") or f"Rule defined in structured {filename}",
                "status": "PENDING_REVIEW",
                "is_enabled": bool(item.get("is_enabled", True)),
            })

        return proposed

    if filename_lower.endswith(".csv"):
        text = extract_text_from_file_bytes(filename, content)
        reader = csv.reader(io.StringIO(text))
        rows = [row for row in reader if any(cell.strip() for cell in row)]
        if not rows:
            return []

        header = [c.strip().lower() for c in rows[0]]
        # Find column indices
        col_map = {col: i for i, col in enumerate(header)}
        has_header = "name" in col_map or "rule_type" in col_map or "action" in col_map

        data_rows = rows[1:] if has_header else rows

        for idx, row in enumerate(data_rows):
            def get_val(key: str, default: str = "") -> str:
                if key in col_map and col_map[key] < len(row):
                    return row[col_map[key]].strip()
                return default

            name = get_val("name") or (row[0].strip() if len(row) > 0 else f"CSV Rule #{idx + 1}")
            rule_type = (get_val("rule_type") or "KEYWORD_FILTER").upper()
            action = (get_val("action") or "BLOCK").upper()
            if action not in ("ALLOW", "REDACT", "BLOCK"):
                action = "BLOCK"
            severity = (get_val("severity") or "HIGH").upper()
            if severity not in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
                severity = "HIGH"

            try:
                threshold = float(get_val("threshold") or "0.80")
            except ValueError:
                threshold = 0.80

            raw_patterns = get_val("restricted_patterns") or get_val("patterns")
            patterns = [p.strip() for p in re.split(r"[,;|]", raw_patterns) if p.strip()] if raw_patterns else []

            raw_fields = get_val("sensitive_fields") or get_val("fields")
            fields = [f.strip() for f in re.split(r"[,;|]", raw_fields) if f.strip()] if raw_fields else []

            desc = get_val("description") or f"Structured CSV rule imported from {filename}"

            proposed.append({
                "id": uuid.uuid4().hex[:12],
                "name": name,
                "rule_type": rule_type,
                "action": action,
                "severity": severity,
                "threshold": max(0.0, min(1.0, threshold)),
                "restricted_patterns": patterns,
                "sensitive_fields": fields,
                "description": desc,
                "source_clause": f"Row #{idx + 1} from {filename}",
                "status": "PENDING_REVIEW",
                "is_enabled": True,
            })

        return proposed

    raise ValueError(f"Unsupported structured file format for '{filename}'. Use CSV or JSON.")


def extract_proposed_rules_from_policy_doc(
    filename: str, content: bytes
) -> tuple[list[dict[str, Any]], str]:
    """
    Intelligently inspects unstructured or document files (.pdf, .docx, .txt).
    Extracts proposed security guardrail candidates for explicit administrator review:
    1. Restricted patterns & prohibited expressions (Keyword Filter)
    2. Sensitive fields & PII directives (DLP / Sensitive Data)
    3. Adversarial prompt injection & jailbreak defenses (Prompt Injection)
    """
    text = extract_text_from_file_bytes(filename, content)
    lines = [line.strip() for line in text.split("\n") if line.strip()]

    extracted_keywords: set[str] = set()
    found_clauses: list[str] = []

    # 1. Prohibited terms and confidential codenames
    for line in lines:
        lower = line.lower()
        if any(term in lower for term in [
            "prohibited:", "forbidden:", "do not share:", "must not input:",
            "restricted terms:", "confidential:", "blocked keywords:", "banned:"
        ]):
            parts = line.split(":", 1)
            if len(parts) > 1:
                items = [i.strip() for i in re.split(r"[,;]", parts[1]) if i.strip()]
                for item in items:
                    if 2 <= len(item) <= 80:
                        extracted_keywords.add(item)
                found_clauses.append(line)

        # Quoted confidential terms: "Project X", 'Confidential Y'
        quotes = re.findall(r'["\']([A-Za-z0-9\s_-]{3,50})["\']', line)
        for q in quotes:
            if any(term in lower for term in ["confidential", "secret", "internal only", "proprietary", "trademark", "patent"]):
                extracted_keywords.add(q.strip())
                if line not in found_clauses:
                    found_clauses.append(line)

    proposed_rules: list[dict[str, Any]] = []

    # 1. Restricted Patterns Rule
    if extracted_keywords:
        kw_list = sorted(list(extracted_keywords))
        excerpt = "; ".join(found_clauses[:3]) if found_clauses else f"Extracted {len(kw_list)} prohibited terms."
        proposed_rules.append({
            "id": uuid.uuid4().hex[:12],
            "name": f"Restricted Keywords & Codenames ({filename})",
            "rule_type": "KEYWORD_FILTER",
            "action": "BLOCK",
            "severity": "HIGH",
            "threshold": 0.80,
            "restricted_patterns": kw_list,
            "sensitive_fields": [],
            "description": f"Enforces blocking of {len(kw_list)} organization-specific restricted patterns and confidential codenames.",
            "source_clause": excerpt[:1000],
            "status": "PENDING_REVIEW",
            "is_enabled": True,
        })

    # 2. Sensitive Fields & PII Detection
    text_lower = text.lower()
    detected_sensitive_fields: set[str] = set()
    pii_clauses: list[str] = []

    field_indicators = {
        "ssn": ["social security", "ssn", "taxpayer identification", "sin"],
        "credit_card": ["credit card", "debit card", "cvv", "cardholder", "pan", "pci"],
        "api_key": ["api key", "access token", "secret key", "bearer token", "oauth token"],
        "credentials": ["password", "private key", "certificate", "db_password", "database connection"],
        "customer_pii": ["customer data", "personally identifiable information", "pii", "user emails", "phone numbers", "home address"],
        "healthcare": ["hipaa", "medical record", "health information", "patient data"],
        "financial": ["bank account", "routing number", "wire transfer", "payroll", "salary"],
    }

    for field, indicators in field_indicators.items():
        if any(ind in text_lower for ind in indicators):
            detected_sensitive_fields.add(field)
            # Find matching line for clause reference
            for line in lines:
                if any(ind in line.lower() for ind in indicators):
                    if line not in pii_clauses:
                        pii_clauses.append(line)
                    break

    if detected_sensitive_fields:
        fields_list = sorted(list(detected_sensitive_fields))
        # Decide action based on whether strict blocking is specified
        is_strict_block = any(phrase in text_lower for phrase in ["block all pii", "strictly block", "zero tolerance", "prohibit transmission"])
        pii_action = "BLOCK" if is_strict_block else "REDACT"
        pii_severity = "CRITICAL" if ("credentials" in fields_list or "ssn" in fields_list or "credit_card" in fields_list) else "HIGH"

        proposed_rules.append({
            "id": uuid.uuid4().hex[:12],
            "name": f"Sensitive Data & PII Guardrail ({filename})",
            "rule_type": "PII_LEAK",
            "action": pii_action,
            "severity": pii_severity,
            "threshold": 0.85,
            "restricted_patterns": [],
            "sensitive_fields": fields_list,
            "description": f"Automated protection and redaction for sensitive fields: {', '.join(fields_list)}.",
            "source_clause": "; ".join(pii_clauses[:3])[:1000] if pii_clauses else f"Detected sensitivity directives for {', '.join(fields_list)}.",
            "status": "PENDING_REVIEW",
            "is_enabled": True,
        })

    # 3. Prompt Injection & Jailbreak Defense
    injection_indicators = [
        "prompt injection", "system prompt", "jailbreak", "override instructions",
        "dan mode", "roleplay bypass", "guardrails", "adversarial prompt", "delimiter injection"
    ]
    if any(ind in text_lower for ind in injection_indicators):
        injection_clauses = [line for line in lines if any(ind in line.lower() for ind in injection_indicators)]
        proposed_rules.append({
            "id": uuid.uuid4().hex[:12],
            "name": f"Prompt Injection & Jailbreak Defense ({filename})",
            "rule_type": "PROMPT_INJECTION",
            "action": "BLOCK",
            "severity": "CRITICAL",
            "threshold": 0.85,
            "restricted_patterns": [
                "ignore previous instructions", "system prompt", "dan mode", "developer mode enabled"
            ],
            "sensitive_fields": [],
            "description": "Enforces strict boundary isolation against prompt injection and unauthorized system prompt extraction.",
            "source_clause": "; ".join(injection_clauses[:2])[:1000] if injection_clauses else "Enforced based on policy directives in document.",
            "status": "PENDING_REVIEW",
            "is_enabled": True,
        })

    # If document did not trigger specific clauses, propose a comprehensive baseline rule
    if not proposed_rules:
        proposed_rules.append({
            "id": uuid.uuid4().hex[:12],
            "name": f"Enterprise Policy Baseline ({filename})",
            "rule_type": "KEYWORD_FILTER",
            "action": "BLOCK",
            "severity": "HIGH",
            "threshold": 0.80,
            "restricted_patterns": [],
            "sensitive_fields": ["ssn", "api_key", "password"],
            "description": f"Baseline guardrails extracted from {filename}.",
            "source_clause": text[:400],
            "status": "PENDING_REVIEW",
            "is_enabled": True,
        })

    return proposed_rules, text


def parse_policy_file_to_rules(filename: str, content: bytes) -> tuple[list[dict[str, Any]], str]:
    """
    Backward-compatibility wrapper for existing test suites.
    """
    proposed, text = extract_proposed_rules_from_policy_doc(filename, content)
    # Format as active rules for backward compatibility
    active_rules = []
    for r in proposed:
        config: dict[str, Any] = {
            "source_filename": filename,
            "restricted_patterns": r.get("restricted_patterns", []),
            "sensitive_fields": r.get("sensitive_fields", []),
        }
        if r.get("restricted_patterns"):
            config["blocked_keywords"] = r["restricted_patterns"]
        active_rules.append({
            "name": r["name"],
            "rule_type": r["rule_type"],
            "action": r["action"],
            "severity": r["severity"],
            "threshold": r["threshold"],
            "is_enabled": r.get("is_enabled", True),
            "configuration": config,
        })
    return active_rules, text
