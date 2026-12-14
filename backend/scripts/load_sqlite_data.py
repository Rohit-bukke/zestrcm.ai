"""Download the Kaggle synthetic healthcare claims dataset and load it into sqlite.db."""

import csv
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
import sys

import kagglehub

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import config

DATASET_SLUG = "abuthahir1998/synthetic-healthcare-claims-dataset"
CSV_FILENAME = "claim_data.csv"
DATA_DIR = PROJECT_ROOT / "data"
SCHEMA_PATH = PROJECT_ROOT / "database" / "sqlite_schema.sql"


def normalize_date(raw_date: str) -> str:
    """Convert MM/DD/YYYY date string to ISO YYYY-MM-DD for SQLite date filtering."""
    return datetime.strptime(raw_date.strip(), "%m/%d/%Y").strftime("%Y-%m-%d")


def download_dataset() -> Path:
    """Download the Kaggle dataset and copy claim_data.csv into data/."""
    dataset_dir = Path(kagglehub.dataset_download(DATASET_SLUG))
    source_csv = dataset_dir / CSV_FILENAME
    if not source_csv.exists():
        raise FileNotFoundError(f"Expected CSV not found at {source_csv}")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dest_csv = DATA_DIR / CSV_FILENAME
    shutil.copy2(source_csv, dest_csv)
    print(f"Downloaded dataset to: {dataset_dir}")
    print(f"Copied CSV to: {dest_csv}")
    return dest_csv


def load_into_sqlite(csv_path: Path, db_path: Path) -> int:
    """Create the synthetic_claims table in sqlite.db and load all rows."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    with sqlite3.connect(db_path) as conn:
        conn.executescript(schema_sql)
        conn.execute("DELETE FROM synthetic_claims")

        with csv_path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            rows = [
                (
                    row["Claim ID"].strip(),
                    row["Provider ID"].strip(),
                    row["Patient ID"].strip(),
                    normalize_date(row["Date of Service"]),
                    float(row["Billed Amount"]),
                    row["Procedure Code"].strip(),
                    row["Diagnosis Code"].strip(),
                    float(row["Allowed Amount"]),
                    float(row["Paid Amount"]),
                    row["Insurance Type"].strip(),
                    row["Claim Status"].strip(),
                    row["Reason Code"].strip(),
                    row["Follow-up Required"].strip(),
                    row["AR Status"].strip(),
                    row["Outcome"].strip(),
                )
                for row in reader
            ]

        conn.executemany(
            """
            INSERT INTO synthetic_claims (
                claim_id, provider_id, patient_id, date_of_service,
                billed_amount, procedure_code, diagnosis_code,
                allowed_amount, paid_amount, insurance_type,
                claim_status, reason_code, follow_up_required,
                ar_status, outcome
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()
        count = conn.execute("SELECT COUNT(*) FROM synthetic_claims").fetchone()[0]
    return count


def main() -> None:
    csv_path = download_dataset()
    db_path = PROJECT_ROOT / config.database.sqlite_path
    count = load_into_sqlite(csv_path, db_path)
    print(f"Loaded {count} rows into {db_path} (table: synthetic_claims)")


if __name__ == "__main__":
    main()
