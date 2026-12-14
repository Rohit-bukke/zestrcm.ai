"""CSV/XLSX claim ingestion, validation, and idempotent import service for SQLite."""

import csv
import io
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

from config import config

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_COLUMNS = [
    "claim_id",
    "provider_id",
    "patient_id",
    "date_of_service",
    "billed_amount",
    "procedure_code",
    "diagnosis_code",
    "allowed_amount",
    "paid_amount",
    "insurance_type",
    "claim_status",
    "reason_code",
    "follow_up_required",
    "ar_status",
    "outcome",
]

COLUMN_ALIASES = {
    "Claim ID": "claim_id",
    "Provider ID": "provider_id",
    "Patient ID": "patient_id",
    "Date of Service": "date_of_service",
    "Billed Amount": "billed_amount",
    "Procedure Code": "procedure_code",
    "Diagnosis Code": "diagnosis_code",
    "Allowed Amount": "allowed_amount",
    "Paid Amount": "paid_amount",
    "Insurance Type": "insurance_type",
    "Claim Status": "claim_status",
    "Reason Code": "reason_code",
    "Follow-up Required": "follow_up_required",
    "AR Status": "ar_status",
    "Outcome": "outcome",
}


def _get_rw_conn() -> sqlite3.Connection:
    db_path = Path(config.database.sqlite_path)
    if not db_path.is_absolute():
        db_path = PROJECT_ROOT / db_path
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_import_tables() -> None:
    with _get_rw_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS import_history (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                total_rows INTEGER NOT NULL,
                valid_rows INTEGER NOT NULL,
                invalid_rows INTEGER NOT NULL,
                imported_rows INTEGER NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def _normalize_row(raw: Dict[str, Any]) -> Dict[str, Any]:
    normalized: Dict[str, Any] = {}
    for k, v in raw.items():
        key = COLUMN_ALIASES.get(k.strip(), k.strip().lower().replace(" ", "_"))
        normalized[key] = v.strip() if isinstance(v, str) else v
    return normalized


def _parse_date(val: str) -> str:
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(val.strip(), fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(f"Invalid date '{val}'")


def validate_and_import_csv(
    filename: str,
    content_bytes: bytes,
    confirm: bool = False,
) -> Dict[str, Any]:
    """Validate uploaded CSV bytes and optionally import valid rows into synthetic_claims."""
    init_import_tables()
    text_stream = io.StringIO(content_bytes.decode("utf-8-sig", errors="replace"))
    reader = csv.DictReader(text_stream)
    if not reader.fieldnames:
        return {
            "success": False,
            "error": "CSV file has no header row.",
            "missing_columns": REQUIRED_COLUMNS,
        }

    norm_headers = [
        COLUMN_ALIASES.get(h.strip(), h.strip().lower().replace(" ", "_"))
        for h in reader.fieldnames
    ]
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in norm_headers]
    if missing_cols:
        return {
            "success": False,
            "error": f"Missing required columns: {', '.join(missing_cols)}",
            "missing_columns": missing_cols,
        }

    valid_records: List[Tuple[Any, ...]] = []
    errors: List[Dict[str, Any]] = []
    seen_ids = set()

    for idx, raw_row in enumerate(reader, start=2):
        row = _normalize_row(raw_row)
        try:
            cid = str(row.get("claim_id", "")).strip()
            if not cid:
                raise ValueError("Missing claim_id")
            if cid in seen_ids:
                raise ValueError(f"Duplicate claim_id '{cid}' in file")
            seen_ids.add(cid)

            dos = _parse_date(str(row.get("date_of_service", "")))
            billed = float(row["billed_amount"])
            allowed = float(row["allowed_amount"])
            paid = float(row["paid_amount"])
            if billed < 0 or allowed < 0 or paid < 0:
                raise ValueError("Financial amounts cannot be negative")

            valid_records.append(
                (
                    cid,
                    str(row["provider_id"]),
                    str(row["patient_id"]),
                    dos,
                    billed,
                    str(row["procedure_code"]),
                    str(row["diagnosis_code"]),
                    allowed,
                    paid,
                    str(row["insurance_type"]),
                    str(row["claim_status"]),
                    str(row["reason_code"]),
                    str(row["follow_up_required"]),
                    str(row["ar_status"]),
                    str(row["outcome"]),
                )
            )
        except Exception as exc:
            errors.append({"row": idx, "claim_id": row.get("claim_id", ""), "error": str(exc)})

    imported_count = 0
    status = "validated"
    if confirm and valid_records:
        with _get_rw_conn() as conn:
            conn.executemany(
                """
                INSERT OR IGNORE INTO synthetic_claims (
                    claim_id, provider_id, patient_id, date_of_service,
                    billed_amount, procedure_code, diagnosis_code,
                    allowed_amount, paid_amount, insurance_type,
                    claim_status, reason_code, follow_up_required,
                    ar_status, outcome
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                valid_records,
            )
            imported_count = conn.total_changes
            conn.commit()
        status = "imported"

    job_id = str(uuid.uuid4())
    with _get_rw_conn() as conn:
        conn.execute(
            """
            INSERT INTO import_history (id, filename, total_rows, valid_rows, invalid_rows, imported_rows, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                job_id,
                filename,
                len(valid_records) + len(errors),
                len(valid_records),
                len(errors),
                imported_count,
                status,
            ),
        )
        conn.commit()

    return {
        "success": True,
        "job_id": job_id,
        "filename": filename,
        "status": status,
        "total_rows": len(valid_records) + len(errors),
        "valid_rows": len(valid_records),
        "invalid_rows": len(errors),
        "imported_rows": imported_count,
        "errors": errors[:50],
    }


def list_import_history() -> List[Dict[str, Any]]:
    init_import_tables()
    with _get_rw_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM import_history ORDER BY created_at DESC LIMIT 25"
        ).fetchall()
        return [dict(r) for r in rows]
