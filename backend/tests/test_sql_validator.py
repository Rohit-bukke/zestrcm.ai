"""Tests for SQLGlot AST-based SQL validator."""

from ai.sql_validator import validate_sql


def test_valid_select_passes_and_adds_limit():
    res = validate_sql("SELECT insurance_type, COUNT(*) AS cnt FROM synthetic_claims GROUP BY insurance_type")
    assert res.is_valid is True
    assert res.validated_sql is not None
    assert "LIMIT" in res.validated_sql.upper()


def test_caps_excessive_limit():
    res = validate_sql("SELECT * FROM synthetic_claims LIMIT 5000", max_rows=100)
    assert res.is_valid is True
    assert "LIMIT 100" in res.validated_sql.upper()


def test_rejects_dml_and_ddl():
    for bad_sql in [
        "INSERT INTO synthetic_claims (claim_id) VALUES ('x')",
        "UPDATE synthetic_claims SET paid_amount = 0",
        "DELETE FROM synthetic_claims",
        "DROP TABLE synthetic_claims",
        "ALTER TABLE synthetic_claims ADD COLUMN foo TEXT",
    ]:
        res = validate_sql(bad_sql)
        assert res.is_valid is False


def test_rejects_multiple_statements():
    res = validate_sql("SELECT COUNT(*) FROM synthetic_claims; DROP TABLE synthetic_claims;")
    assert res.is_valid is False


def test_rejects_system_catalogs_and_unknown_tables():
    assert validate_sql("SELECT * FROM sqlite_master").is_valid is False
    assert validate_sql("SELECT * FROM pg_catalog.pg_tables").is_valid is False
    assert validate_sql("SELECT * FROM users").is_valid is False


def test_allows_cte_with_select():
    sql = """
    WITH payer_totals AS (
        SELECT insurance_type, SUM(billed_amount) AS total_billed
        FROM synthetic_claims
        GROUP BY insurance_type
    )
    SELECT * FROM payer_totals
    """
    res = validate_sql(sql)
    assert res.is_valid is True
