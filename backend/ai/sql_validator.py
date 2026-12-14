"""SQLGlot AST-based SQL validator for ZestRCM AI."""

import logging
from dataclasses import dataclass
from typing import Optional, Set

import sqlglot
from sqlglot import exp

from config import config

logger = logging.getLogger(__name__)

ALLOWED_TABLES_SQLITE: Set[str] = {"synthetic_claims"}
ALLOWED_TABLES_POSTGRES: Set[str] = {
    "patients",
    "providers",
    "payers",
    "claims",
    "claim_lines",
    "payments",
    "denials",
    "adjustments",
}
FORBIDDEN_SYSTEM_TABLES: Set[str] = {
    "sqlite_master",
    "sqlite_schema",
    "sqlite_temp_master",
    "sqlite_temp_schema",
    "information_schema",
    "pg_catalog",
    "pg_tables",
    "pg_class",
    "pg_user",
    "pg_roles",
}
FORBIDDEN_EXPRESSIONS = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    exp.Command,
)


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of SQLGlot AST safety validation."""

    is_valid: bool
    validated_sql: Optional[str] = None
    error: Optional[str] = None


def _get_dialect() -> str:
    return "sqlite" if config.database.backend.lower() == "sqlite" else "postgres"


def _collect_cte_names(tree: exp.Expression) -> Set[str]:
    """Collect CTE aliases defined in WITH clauses so they are not flagged as unknown tables."""
    ctes: Set[str] = set()
    for cte in tree.find_all(exp.CTE):
        alias = cte.alias_or_name
        if alias:
            ctes.add(alias.lower())
    return ctes


def validate_sql(sql: str, max_rows: Optional[int] = None) -> ValidationResult:
    """Validate that LLM-generated SQL is a single, safe, read-only SELECT query."""
    if not sql or not sql.strip():
        return ValidationResult(is_valid=False, error="Generated SQL is empty.")

    dialect = _get_dialect()
    row_limit = max_rows or config.safety.max_result_rows

    try:
        expressions = sqlglot.parse(sql, read=dialect)
    except sqlglot.errors.ParseError as exc:
        return ValidationResult(is_valid=False, error=f"SQL syntax error: {exc}")

    # Filter out None entries from trailing semicolons
    expressions = [e for e in expressions if e is not None]
    if len(expressions) != 1:
        return ValidationResult(
            is_valid=False,
            error="Only a single SQL statement is allowed.",
        )

    tree = expressions[0]

    # Root must be SELECT (WITH ... SELECT parses as Select with a `with` arg) or UNION
    if not isinstance(tree, (exp.Select, exp.Union)):
        return ValidationResult(
            is_valid=False,
            error=f"Only SELECT queries are permitted (got {type(tree).__name__}).",
        )

    # Walk AST to reject any write/DDL/command nodes
    for node in tree.walk():
        if isinstance(node, FORBIDDEN_EXPRESSIONS):
            return ValidationResult(
                is_valid=False,
                error=f"Forbidden SQL operation detected: {type(node).__name__}.",
            )

    # Check table references and block system catalogs
    cte_names = _collect_cte_names(tree)
    base_allowed = (
        ALLOWED_TABLES_SQLITE
        if config.database.backend.lower() == "sqlite"
        else ALLOWED_TABLES_POSTGRES
    )
    allowed_tables = base_allowed | cte_names

    for table in tree.find_all(exp.Table):
        table_name = (table.name or "").lower()
        schema_name = (table.db or "").lower()

        if (
            table_name in FORBIDDEN_SYSTEM_TABLES
            or schema_name in FORBIDDEN_SYSTEM_TABLES
            or table_name.startswith("sqlite_")
            or table_name.startswith("pg_")
        ):
            return ValidationResult(
                is_valid=False,
                error=f"Access to system catalog '{table.sql(dialect=dialect)}' is forbidden.",
            )

        if table_name not in allowed_tables:
            return ValidationResult(
                is_valid=False,
                error=f"Unauthorized table '{table.name}'.",
            )

    # Enforce row limit on the outer query
    existing_limit = tree.args.get("limit")
    if existing_limit is None:
        tree.set("limit", exp.Limit(expression=exp.Literal.number(row_limit)))
    else:
        limit_expr = existing_limit.expression
        if isinstance(limit_expr, exp.Literal) and limit_expr.is_int:
            if int(limit_expr.this) > row_limit:
                existing_limit.set("expression", exp.Literal.number(row_limit))

    safe_sql = tree.sql(dialect=dialect)
    logger.info("Validated SQL: %s", safe_sql)
    return ValidationResult(is_valid=True, validated_sql=safe_sql)
