"""Database connection management for ZestRCM AI.

Supports fast-track SQLite (sqlite.db) as the active backend and preserves
PostgreSQL connectivity for the later migration phase.
"""

import logging
import sqlite3
from pathlib import Path
from typing import Tuple

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine

from config import config

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def get_sqlite_db_path() -> Path:
    """Resolve the configured SQLite database path relative to project root."""
    configured = Path(config.database.sqlite_path)
    if configured.is_absolute():
        return configured
    return PROJECT_ROOT / configured


def get_readonly_engine() -> Engine:
    """Create a read-only SQLAlchemy Engine for chatbot query execution."""
    backend = config.database.backend.lower()

    if backend == "sqlite":
        db_path = get_sqlite_db_path()
        if not db_path.exists():
            raise FileNotFoundError(
                f"SQLite database not found at {db_path}. "
                "Run 'python scripts/load_sqlite_data.py' first."
            )
        # Use SQLite URI mode=ro for strict read-only access
        uri = f"sqlite:///file:{db_path.as_posix()}?mode=ro&uri=true"
        engine = create_engine(uri, future=True)

        @event.listens_for(engine, "connect")
        def _enforce_sqlite_readonly(dbapi_conn, _connection_record):
            if isinstance(dbapi_conn, sqlite3.Connection):
                dbapi_conn.execute("PRAGMA query_only = ON;")

        return engine

    if backend == "postgres":
        db = config.database
        url = (
            f"postgresql+psycopg://{db.readonly_user}:{db.readonly_password}"
            f"@{db.host}:{db.port}/{db.name}"
        )
        return create_engine(url, pool_pre_ping=True, future=True)

    raise ValueError(f"Unsupported DB_BACKEND: {config.database.backend}")


def get_admin_engine() -> Engine:
    """Create an admin SQLAlchemy Engine for schema setup and data seeding."""
    backend = config.database.backend.lower()
    if backend == "sqlite":
        db_path = get_sqlite_db_path()
        return create_engine(f"sqlite:///{db_path.as_posix()}", future=True)

    if backend == "postgres":
        db = config.database
        url = (
            f"postgresql+psycopg://{db.admin_user}:{db.admin_password}"
            f"@{db.host}:{db.port}/{db.name}"
        )
        return create_engine(url, pool_pre_ping=True, future=True)

    raise ValueError(f"Unsupported DB_BACKEND: {config.database.backend}")


def test_connection() -> Tuple[bool, str]:
    """Check whether the configured database is reachable and readable."""
    try:
        engine = get_readonly_engine()
        with engine.connect() as conn:
            if config.database.backend.lower() == "sqlite":
                count = conn.execute(
                    text("SELECT COUNT(*) FROM synthetic_claims")
                ).scalar_one()
                return True, f"SQLite connected ({count:,} claims)"
            conn.execute(text("SELECT 1"))
            return True, f"PostgreSQL connected ({config.database.name})"
    except Exception as exc:
        logger.warning("Database connection check failed: %s", exc)
        return False, str(exc)
