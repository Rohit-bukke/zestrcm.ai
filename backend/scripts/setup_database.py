"""Automated PostgreSQL setup script for ZestRCM AI (Phase 2).

Creates the target database (zestrcm_ai), applies database/schema.sql,
and provisions a dedicated read-only user for chatbot queries.

Usage:
    python -m scripts.setup_database
"""

import logging
import sys
from pathlib import Path

import psycopg
from psycopg import sql

from config import config

logging.basicConfig(
    level=getattr(logging, config.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "database" / "schema.sql"


def ensure_database_exists() -> None:
    """Connect to the default 'postgres' DB and create zestrcm_ai if missing."""
    db = config.database
    logger.info("Connecting to PostgreSQL at %s:%s as '%s'...", db.host, db.port, db.admin_user)

    with psycopg.connect(
        host=db.host,
        port=db.port,
        dbname="postgres",
        user=db.admin_user,
        password=db.admin_password,
        autocommit=True,
    ) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (db.name,))
            exists = cur.fetchone() is not None
            if exists:
                logger.info("Database '%s' already exists.", db.name)
            else:
                cur.execute(sql.SQL("CREATE DATABASE {};").format(sql.Identifier(db.name)))
                logger.info("Created database '%s'.", db.name)


def apply_schema() -> None:
    """Execute database/schema.sql against the target database."""
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Schema file not found: {SCHEMA_PATH}")

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    db = config.database

    with psycopg.connect(
        host=db.host,
        port=db.port,
        dbname=db.name,
        user=db.admin_user,
        password=db.admin_password,
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(schema_sql)
        conn.commit()
    logger.info("Applied schema from %s.", SCHEMA_PATH.name)


def provision_readonly_user() -> None:
    """Create or update the read-only PostgreSQL user for chatbot queries."""
    db = config.database
    if not db.readonly_password:
        raise ValueError(
            "DB_READONLY_PASSWORD is empty. Set it in your .env file before running setup."
        )

    with psycopg.connect(
        host=db.host,
        port=db.port,
        dbname=db.name,
        user=db.admin_user,
        password=db.admin_password,
        autocommit=True,
    ) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s;", (db.readonly_user,))
            role_exists = cur.fetchone() is not None

            if role_exists:
                cur.execute(
                    sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD {};").format(
                        sql.Identifier(db.readonly_user),
                        sql.Literal(db.readonly_password),
                    )
                )
                logger.info("Updated password for existing role '%s'.", db.readonly_user)
            else:
                cur.execute(
                    sql.SQL("CREATE ROLE {} WITH LOGIN PASSWORD {};").format(
                        sql.Identifier(db.readonly_user),
                        sql.Literal(db.readonly_password),
                    )
                )
                logger.info("Created read-only role '%s'.", db.readonly_user)

            # Grant least-privilege read-only access
            cur.execute(
                sql.SQL("GRANT CONNECT ON DATABASE {} TO {};").format(
                    sql.Identifier(db.name),
                    sql.Identifier(db.readonly_user),
                )
            )
            cur.execute(
                sql.SQL("GRANT USAGE ON SCHEMA public TO {};").format(
                    sql.Identifier(db.readonly_user)
                )
            )
            cur.execute(
                sql.SQL("GRANT SELECT ON ALL TABLES IN SCHEMA public TO {};").format(
                    sql.Identifier(db.readonly_user)
                )
            )
            cur.execute(
                sql.SQL(
                    "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO {};"
                ).format(sql.Identifier(db.readonly_user))
            )
    logger.info("Granted SELECT-only privileges to '%s'.", db.readonly_user)


def verify_tables() -> list[str]:
    """Return all user tables in the public schema."""
    db = config.database
    with psycopg.connect(
        host=db.host,
        port=db.port,
        dbname=db.name,
        user=db.admin_user,
        password=db.admin_password,
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
                ORDER BY table_name;
                """
            )
            return [row[0] for row in cur.fetchall()]


def main() -> int:
    try:
        ensure_database_exists()
        apply_schema()
        provision_readonly_user()
        tables = verify_tables()
        logger.info("Setup complete! %d tables verified: %s", len(tables), ", ".join(tables))
        return 0
    except Exception as exc:
        logger.error("Database setup failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
