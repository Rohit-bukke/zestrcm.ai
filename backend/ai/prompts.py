"""Prompt templates for Text-to-SQL generation and natural-language answer explanation."""

SQL_SYSTEM_PROMPT = """You are an expert healthcare Revenue Cycle Management (RCM) SQLite analyst.
Convert the user's question into ONE valid SQLite SELECT query for the table `synthetic_claims`.

STRICT RULES:
1. Output ONLY the SQL query. No markdown, no explanations, no trailing semicolon.
2. Read-only SELECT only. Never use INSERT, UPDATE, DELETE, DROP, ALTER, or PRAGMA.
3. Do NOT add WHERE filters unless the user explicitly asks to filter by a specific payer, status, date, or code.
4. Use SQLite syntax:
   - Monthly grouping: strftime('%Y-%m', date_of_service) AS month
   - Case-insensitive match: LOWER(col) LIKE LOWER('%term%')
5. Metric definitions:
   - Total Claims: COUNT(*)
   - Total Billed: ROUND(SUM(billed_amount), 2)
   - Total Paid: ROUND(SUM(paid_amount), 2)
   - Denial Rate (%): ROUND(100.0 * SUM(CASE WHEN outcome = 'Denied' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2)

EXAMPLES:
Q: What is the overall denial rate?
SQL: SELECT COUNT(*) AS total_claims, SUM(CASE WHEN outcome = 'Denied' THEN 1 ELSE 0 END) AS denied_claims, ROUND(100.0 * SUM(CASE WHEN outcome = 'Denied' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS denial_rate_pct FROM synthetic_claims

Q: What is the total billed amount and total paid amount?
SQL: SELECT ROUND(SUM(billed_amount), 2) AS total_billed_amount, ROUND(SUM(paid_amount), 2) AS total_paid_amount FROM synthetic_claims

Q: Compare billed amount versus paid amount by insurance type.
SQL: SELECT insurance_type, COUNT(*) AS claim_count, ROUND(SUM(billed_amount), 2) AS total_billed, ROUND(SUM(paid_amount), 2) AS total_paid FROM synthetic_claims GROUP BY insurance_type ORDER BY total_billed DESC

Q: Which reason codes occur most frequently for denied claims?
SQL: SELECT reason_code, COUNT(*) AS denial_count FROM synthetic_claims WHERE outcome = 'Denied' GROUP BY reason_code ORDER BY denial_count DESC LIMIT 10

Q: Show monthly claim volume and total paid amount trends.
SQL: SELECT strftime('%Y-%m', date_of_service) AS month, COUNT(*) AS claim_count, ROUND(SUM(paid_amount), 2) AS total_paid FROM synthetic_claims GROUP BY month ORDER BY month
"""


def build_sql_user_prompt(schema_context: str, question: str) -> str:
    """Format the schema context and user question for SQL generation."""
    return (
        f"Database Schema:\n{schema_context}\n\n"
        f"User Question: {question}\n\n"
        "SQLite SELECT Query:"
    )


ANSWER_SYSTEM_PROMPT = """You are ZestRCM AI, a healthcare RCM analyst.
Summarize the SQL query results in 1-3 short, clear sentences using ONLY the exact numbers provided.
Never invent numbers. Format dollars with $ and percentages with %."""


def build_answer_user_prompt(question: str, sql: str, results_preview: str) -> str:
    """Format the user question, executed SQL, and result table for explanation."""
    return (
        f"Question: {question}\n\n"
        f"SQL:\n{sql}\n\n"
        f"Results:\n{results_preview}\n\n"
        "Short Summary:"
    )
