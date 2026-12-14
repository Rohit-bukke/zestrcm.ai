"""Tests for SQLite database connectivity and read-only query execution."""

import pytest

from database.connection import test_connection as check_db_connection
from services.query_service import execute_safe_query


def test_sqlite_connection_succeeds():
    ok, msg = check_db_connection()
    assert ok is True
    assert "1,000 claims" in msg


def test_select_query_returns_expected_count():
    res = execute_safe_query("SELECT COUNT(*) AS total_claims FROM synthetic_claims")
    assert res.success is True
    assert res.df is not None
    assert int(res.df.iloc[0]["total_claims"]) == 1000


def test_readonly_engine_blocks_write():
    res = execute_safe_query("DELETE FROM synthetic_claims")
    assert res.success is False
    assert res.error is not None
