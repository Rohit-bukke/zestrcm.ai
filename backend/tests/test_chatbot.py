"""Phase 11 tests: RCM metrics service, chatbot retry pipeline, and 30 RCM benchmark queries."""

from unittest.mock import patch

import pytest

from ai.answer_generator import format_exact_db_numbers
from ai.sql_validator import validate_sql
from services.chatbot_service import ask_chatbot
from services.metrics_service import get_rcm_summary_metrics
from services.query_service import execute_safe_query

# 30 curated Healthcare RCM benchmark questions and expected SQL patterns
RCM_BENCHMARK_CASES = [
    ("1. Total claims count", "SELECT COUNT(*) AS total_claims FROM synthetic_claims"),
    ("2. Total billed amount", "SELECT ROUND(SUM(billed_amount), 2) AS total_billed FROM synthetic_claims"),
    ("3. Total allowed amount", "SELECT ROUND(SUM(allowed_amount), 2) AS total_allowed FROM synthetic_claims"),
    ("4. Total paid amount", "SELECT ROUND(SUM(paid_amount), 2) AS total_paid FROM synthetic_claims"),
    ("5. Overall denial rate", "SELECT ROUND(100.0 * SUM(CASE WHEN outcome = 'Denied' THEN 1 ELSE 0 END) / COUNT(*), 2) AS denial_rate FROM synthetic_claims"),
    ("6. Overall collection rate", "SELECT ROUND(100.0 * SUM(paid_amount) / NULLIF(SUM(billed_amount), 0), 2) AS collection_rate FROM synthetic_claims"),
    ("7. Total revenue gap", "SELECT ROUND(SUM(billed_amount - paid_amount), 2) AS revenue_gap FROM synthetic_claims"),
    ("8. Claims by insurance type", "SELECT insurance_type, COUNT(*) AS claim_count FROM synthetic_claims GROUP BY insurance_type"),
    ("9. Billed vs paid by insurance type", "SELECT insurance_type, ROUND(SUM(billed_amount), 2) AS billed, ROUND(SUM(paid_amount), 2) AS paid FROM synthetic_claims GROUP BY insurance_type"),
    ("10. Denial rate by insurance type", "SELECT insurance_type, ROUND(100.0 * SUM(CASE WHEN outcome = 'Denied' THEN 1 ELSE 0 END) / COUNT(*), 2) AS denial_rate FROM synthetic_claims GROUP BY insurance_type"),
    ("11. Claims by claim_status", "SELECT claim_status, COUNT(*) AS cnt FROM synthetic_claims GROUP BY claim_status"),
    ("12. Claims by outcome", "SELECT outcome, COUNT(*) AS cnt FROM synthetic_claims GROUP BY outcome"),
    ("13. Claims by AR status", "SELECT ar_status, COUNT(*) AS cnt FROM synthetic_claims GROUP BY ar_status"),
    ("14. Top 10 reason codes for denials", "SELECT reason_code, COUNT(*) AS denial_count FROM synthetic_claims WHERE outcome = 'Denied' GROUP BY reason_code ORDER BY denial_count DESC LIMIT 10"),
    ("15. Revenue lost on denied claims", "SELECT ROUND(SUM(billed_amount - paid_amount), 2) AS denied_gap FROM synthetic_claims WHERE outcome = 'Denied'"),
    ("16. Top 10 providers by billed amount", "SELECT provider_id, ROUND(SUM(billed_amount), 2) AS total_billed FROM synthetic_claims GROUP BY provider_id ORDER BY total_billed DESC LIMIT 10"),
    ("17. Top 10 providers by claim volume", "SELECT provider_id, COUNT(*) AS claim_count FROM synthetic_claims GROUP BY provider_id ORDER BY claim_count DESC LIMIT 10"),
    ("18. Average billed, allowed, and paid per claim", "SELECT ROUND(AVG(billed_amount), 2) AS avg_billed, ROUND(AVG(allowed_amount), 2) AS avg_allowed, ROUND(AVG(paid_amount), 2) AS avg_paid FROM synthetic_claims"),
    ("19. Monthly claim volume trend", "SELECT strftime('%Y-%m', date_of_service) AS month, COUNT(*) AS claims FROM synthetic_claims GROUP BY month ORDER BY month"),
    ("20. Monthly billed vs paid trend", "SELECT strftime('%Y-%m', date_of_service) AS month, ROUND(SUM(billed_amount), 2) AS billed, ROUND(SUM(paid_amount), 2) AS paid FROM synthetic_claims GROUP BY month ORDER BY month"),
    ("21. Monthly denial trend", "SELECT strftime('%Y-%m', date_of_service) AS month, SUM(CASE WHEN outcome = 'Denied' THEN 1 ELSE 0 END) AS denials FROM synthetic_claims GROUP BY month ORDER BY month"),
    ("22. Top 10 procedure codes by volume", "SELECT procedure_code, COUNT(*) AS cnt FROM synthetic_claims GROUP BY procedure_code ORDER BY cnt DESC LIMIT 10"),
    ("23. Top 10 procedure codes by billed amount", "SELECT procedure_code, ROUND(SUM(billed_amount), 2) AS total_billed FROM synthetic_claims GROUP BY procedure_code ORDER BY total_billed DESC LIMIT 10"),
    ("24. Top 10 diagnosis codes by volume", "SELECT diagnosis_code, COUNT(*) AS cnt FROM synthetic_claims GROUP BY diagnosis_code ORDER BY cnt DESC LIMIT 10"),
    ("25. Claims requiring follow-up", "SELECT follow_up_required, COUNT(*) AS cnt FROM synthetic_claims GROUP BY follow_up_required"),
    ("26. Follow-up required by AR status", "SELECT ar_status, COUNT(*) AS cnt FROM synthetic_claims WHERE follow_up_required = 'Yes' GROUP BY ar_status"),
    ("27. Medicare vs Medicaid paid comparison", "SELECT insurance_type, ROUND(SUM(paid_amount), 2) AS total_paid FROM synthetic_claims WHERE insurance_type IN ('Medicare', 'Medicaid') GROUP BY insurance_type"),
    ("28. Claims with zero paid amount", "SELECT COUNT(*) AS unpaid_claims FROM synthetic_claims WHERE paid_amount = 0"),
    ("29. Unique patients and providers", "SELECT COUNT(DISTINCT patient_id) AS unique_patients, COUNT(DISTINCT provider_id) AS unique_providers FROM synthetic_claims"),
    ("30. Highest single billed claim", "SELECT claim_id, provider_id, billed_amount, paid_amount, outcome FROM synthetic_claims ORDER BY billed_amount DESC LIMIT 5"),
]


def test_rcm_summary_metrics():
    metrics = get_rcm_summary_metrics()
    assert metrics is not None
    assert metrics.total_claims == 1000
    assert metrics.total_billed > 0
    assert metrics.total_paid > 0
    assert 0 <= metrics.denial_rate_pct <= 100
    assert 0 <= metrics.collection_rate_pct <= 100


@pytest.mark.parametrize("label,sql", RCM_BENCHMARK_CASES)
def test_30_rcm_benchmark_queries_validate_and_execute(label, sql):
    validation = validate_sql(sql)
    assert validation.is_valid, f"{label} failed validation: {validation.error}"
    result = execute_safe_query(validation.validated_sql)
    assert result.success, f"{label} failed execution: {result.error}"
    assert result.df is not None


def test_chatbot_empty_question_rejected():
    res = ask_chatbot("   ")
    assert res.success is False
    assert res.error is not None


def test_chatbot_retries_and_succeeds_after_invalid_sql():
    with (
        patch(
            "services.chatbot_service.generate_sql",
            return_value=("DROP TABLE synthetic_claims", "DROP TABLE synthetic_claims"),
        ),
        patch(
            "services.chatbot_service.retry_sql_with_error",
            return_value=(
                "SELECT COUNT(*) AS total_claims FROM synthetic_claims",
                "SELECT COUNT(*) AS total_claims FROM synthetic_claims",
            ),
        ),
        patch(
            "services.chatbot_service.generate_answer",
            return_value="There are 1,000 claims in the dataset.",
        ),
    ):
        res = ask_chatbot("How many claims are there?")
        assert res.success is True
        assert res.row_count == 1
        assert "1,000" in res.answer


def test_format_exact_db_numbers_matches_query_results():
    res = execute_safe_query(
        "SELECT ROUND(SUM(billed_amount), 2) AS total_billed_amount, "
        "ROUND(SUM(paid_amount), 2) AS total_paid_amount FROM synthetic_claims"
    )
    assert res.success and res.df is not None
    formatted = format_exact_db_numbers(res.df)
    assert "$297,191.00" in formatted
    assert "$200,754.00" in formatted
