"""Explicit Healthcare RCM metric definitions and summary queries."""

from dataclasses import dataclass
from typing import Optional

import pandas as pd

from config import config
from services.query_service import execute_safe_query


@dataclass(frozen=True)
class RcmSummaryMetrics:
    """Top-level Revenue Cycle Management KPIs from synthetic_claims."""

    total_claims: int
    total_billed: float
    total_allowed: float
    total_paid: float
    denied_claims: int
    denial_rate_pct: float
    collection_rate_pct: float
    revenue_gap: float


def get_rcm_summary_metrics() -> Optional[RcmSummaryMetrics]:
    """Compute canonical RCM KPIs directly from the active database backend."""
    if config.database.backend.lower() == "postgres":
        sql = """
        SELECT
            (SELECT COUNT(*) FROM claims) AS total_claims,
            (SELECT ROUND(COALESCE(SUM(claim_amount), 0), 2) FROM claims) AS total_billed,
            (SELECT ROUND(COALESCE(SUM(claim_amount), 0), 2) FROM claims) AS total_allowed,
            (SELECT ROUND(COALESCE(SUM(paid_amount), 0), 2) FROM payments) AS total_paid,
            (SELECT COUNT(DISTINCT claim_id) FROM denials) AS denied_claims,
            ROUND(
                100.0 * (SELECT COUNT(DISTINCT claim_id) FROM denials)
                / NULLIF((SELECT COUNT(*) FROM claims), 0),
                2
            ) AS denial_rate_pct,
            ROUND(
                100.0 * (SELECT COALESCE(SUM(paid_amount), 0) FROM payments)
                / NULLIF((SELECT COALESCE(SUM(claim_amount), 0) FROM claims), 0),
                2
            ) AS collection_rate_pct,
            ROUND(
                (SELECT COALESCE(SUM(claim_amount), 0) FROM claims)
                - (SELECT COALESCE(SUM(paid_amount), 0) FROM payments),
                2
            ) AS revenue_gap
        """
    else:
        sql = """
        SELECT
            COUNT(*) AS total_claims,
            ROUND(COALESCE(SUM(billed_amount), 0), 2) AS total_billed,
            ROUND(COALESCE(SUM(allowed_amount), 0), 2) AS total_allowed,
            ROUND(COALESCE(SUM(paid_amount), 0), 2) AS total_paid,
            SUM(CASE WHEN outcome = 'Denied' THEN 1 ELSE 0 END) AS denied_claims,
            ROUND(
                100.0 * SUM(CASE WHEN outcome = 'Denied' THEN 1 ELSE 0 END)
                / NULLIF(COUNT(*), 0),
                2
            ) AS denial_rate_pct,
            ROUND(
                100.0 * COALESCE(SUM(paid_amount), 0)
                / NULLIF(COALESCE(SUM(billed_amount), 0), 0),
                2
            ) AS collection_rate_pct,
            ROUND(COALESCE(SUM(billed_amount - paid_amount), 0), 2) AS revenue_gap
        FROM synthetic_claims
        """
    res = execute_safe_query(sql)
    if not res.success or res.df is None or res.df.empty:
        return None

    row = res.df.iloc[0]
    return RcmSummaryMetrics(
        total_claims=int(row["total_claims"]),
        total_billed=float(row["total_billed"]),
        total_allowed=float(row["total_allowed"]),
        total_paid=float(row["total_paid"]),
        denied_claims=int(row["denied_claims"]),
        denial_rate_pct=float(row["denial_rate_pct"]),
        collection_rate_pct=float(row["collection_rate_pct"]),
        revenue_gap=float(row["revenue_gap"]),
    )


def get_paid_claims_count() -> int:
    """Return the count of claims with Paid outcome."""
    sql = (
        "SELECT COUNT(*) AS cnt FROM claims WHERE claim_status = 'Paid'"
        if config.database.backend.lower() == "postgres"
        else "SELECT COUNT(*) AS cnt FROM synthetic_claims WHERE outcome = 'Paid'"
    )
    res = execute_safe_query(sql)
    if res.success and res.df is not None and not res.df.empty:
        return int(res.df.iloc[0]["cnt"])
    return 0


def get_monthly_trends() -> pd.DataFrame:
    """Return monthly claim volume, billed, and paid revenue trends."""
    sql = """
    SELECT
        strftime('%Y-%m', date_of_service) AS month,
        COUNT(*) AS claim_count,
        ROUND(SUM(billed_amount), 2) AS total_billed,
        ROUND(SUM(paid_amount), 2) AS total_paid
    FROM synthetic_claims
    GROUP BY month
    ORDER BY month ASC
    """
    res = execute_safe_query(sql)
    return res.df if res.success and res.df is not None else pd.DataFrame()


def get_insurance_breakdown() -> pd.DataFrame:
    """Return claim volume, financials, and denial rate by insurance type."""
    sql = """
    SELECT
        insurance_type,
        COUNT(*) AS claim_count,
        ROUND(SUM(billed_amount), 2) AS total_billed,
        ROUND(SUM(paid_amount), 2) AS total_paid,
        ROUND(100.0 * SUM(CASE WHEN outcome = 'Denied' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS denial_rate_pct
    FROM synthetic_claims
    GROUP BY insurance_type
    ORDER BY total_billed DESC
    """
    res = execute_safe_query(sql)
    return res.df if res.success and res.df is not None else pd.DataFrame()


def get_claim_status_breakdown() -> pd.DataFrame:
    """Return claim counts grouped by claim_status."""
    sql = """
    SELECT claim_status, COUNT(*) AS claim_count
    FROM synthetic_claims
    GROUP BY claim_status
    ORDER BY claim_count DESC
    """
    res = execute_safe_query(sql)
    return res.df if res.success and res.df is not None else pd.DataFrame()


def get_recent_claims(limit: int = 20) -> pd.DataFrame:
    """Return most recent claims activity."""
    sql = f"""
    SELECT
        claim_id,
        date_of_service,
        insurance_type,
        procedure_code,
        diagnosis_code,
        billed_amount,
        paid_amount,
        claim_status,
        outcome
    FROM synthetic_claims
    ORDER BY date_of_service DESC
    LIMIT {int(limit)}
    """
    res = execute_safe_query(sql)
    return res.df if res.success and res.df is not None else pd.DataFrame()
