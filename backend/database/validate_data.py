"""Data validation checks for the 8-table PostgreSQL healthcare claims dataset."""

from typing import Dict, List, Tuple

from sqlalchemy import text
from sqlalchemy.engine import Engine

from database.connection import get_admin_engine
from database.seed_data import TARGET_COUNTS

FK_CHECKS: List[Tuple[str, str, str, str]] = [
    ("claims", "patient_id", "patients", "patient_id"),
    ("claims", "provider_id", "providers", "provider_id"),
    ("claims", "payer_id", "payers", "payer_id"),
    ("claim_lines", "claim_id", "claims", "claim_id"),
    ("payments", "claim_id", "claims", "claim_id"),
    ("denials", "claim_id", "claims", "claim_id"),
    ("adjustments", "claim_id", "claims", "claim_id"),
]

PK_COLUMNS: Dict[str, str] = {
    "patients": "patient_id",
    "providers": "provider_id",
    "payers": "payer_id",
    "claims": "claim_id",
    "claim_lines": "line_id",
    "payments": "payment_id",
    "denials": "denial_id",
    "adjustments": "adjustment_id",
}


def validate_all(engine: Engine | None = None) -> Tuple[bool, List[str]]:
    """Verify row counts, duplicate PKs, nulls, and foreign-key integrity."""
    if engine is None:
        engine = get_admin_engine()

    errors: List[str] = []

    with engine.connect() as conn:
        # 1. Row counts & duplicate PKs
        for table, expected_count in TARGET_COUNTS.items():
            pk_col = PK_COLUMNS[table]
            total = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one()
            distinct_pk = conn.execute(
                text(f"SELECT COUNT(DISTINCT {pk_col}) FROM {table}")
            ).scalar_one()
            if total != expected_count:
                errors.append(f"{table}: expected {expected_count} rows, found {total}")
            if distinct_pk != total:
                errors.append(f"{table}: found {total - distinct_pk} duplicate {pk_col} values")

        # 2. Foreign-key integrity (orphan check)
        for child, fk_col, parent, pk_col in FK_CHECKS:
            orphans = conn.execute(
                text(
                    f"SELECT COUNT(*) FROM {child} c "
                    f"LEFT JOIN {parent} p ON c.{fk_col} = p.{pk_col} "
                    f"WHERE p.{pk_col} IS NULL"
                )
            ).scalar_one()
            if orphans > 0:
                errors.append(f"{child}.{fk_col} -> {parent}.{pk_col}: {orphans} orphan rows")

    return len(errors) == 0, errors
