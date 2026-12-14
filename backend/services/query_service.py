"""Safe read-only SQL query execution service."""

import logging
import time
from dataclasses import dataclass
from typing import Optional

import pandas as pd
from sqlalchemy import text

from config import config
from database.connection import get_readonly_engine

logger = logging.getLogger(__name__)


@dataclass
class QueryResult:
    """Result container for executed SQL queries."""

    success: bool
    df: Optional[pd.DataFrame] = None
    row_count: int = 0
    execution_time_ms: float = 0.0
    error: Optional[str] = None


def execute_safe_query(sql: str) -> QueryResult:
    """Execute a validated SELECT query against the read-only database engine."""
    start = time.perf_counter()
    try:
        engine = get_readonly_engine()
        with engine.connect() as conn:
            if config.database.backend.lower() == "postgres":
                timeout_ms = config.safety.query_timeout_seconds * 1000
                conn.execute(text(f"SET LOCAL statement_timeout = {timeout_ms}"))

            result = conn.execute(text(sql))
            columns = list(result.keys())
            rows = result.fetchmany(config.safety.max_result_rows)
            df = pd.DataFrame(rows, columns=columns)

        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "Executed query in %.1f ms, returned %d rows.", elapsed_ms, len(df)
        )
        return QueryResult(
            success=True,
            df=df,
            row_count=len(df),
            execution_time_ms=elapsed_ms,
        )
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.error("Query execution failed after %.1f ms: %s", elapsed_ms, exc)
        return QueryResult(
            success=False,
            execution_time_ms=elapsed_ms,
            error=str(exc),
        )
