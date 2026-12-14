"""Natural-language-to-SQL generator using local Ollama."""

import logging
import re
from typing import Tuple

from ai.ollama_client import generate_chat_response
from ai.prompts import SQL_SYSTEM_PROMPT, build_sql_user_prompt
from ai.schema_context import get_schema_context

logger = logging.getLogger(__name__)


def clean_sql_response(raw_text: str) -> str:
    """Strip markdown code fences, thinking tags, and extra whitespace from LLM output."""
    text = raw_text.strip()
    # Remove <think>...</think> blocks if a reasoning model emits them
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE).strip()

    # Extract SQL inside ```sql ... ``` or ``` ... ``` if present
    fence_match = re.search(
        r"```(?:sql)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE
    )
    if fence_match:
        text = fence_match.group(1).strip()

    # Remove accidental semicolon before LIMIT (e.g. "... FROM synthetic_claims; LIMIT 100")
    text = re.sub(r";\s*(LIMIT\b)", r" \1", text, flags=re.IGNORECASE)

    # Drop trailing semicolon for clean AST validation & wrapping
    return text.rstrip(";").strip()


def generate_sql(question: str, model: str | None = None) -> Tuple[str, str]:
    """Generate a SQLite SELECT query from a natural-language question.

    Returns:
        Tuple of (cleaned_sql, raw_llm_response)
    """
    schema_context = get_schema_context()
    user_prompt = build_sql_user_prompt(schema_context, question)

    logger.debug("SQL Generation User Prompt:\n%s", user_prompt)
    raw_response = generate_chat_response(
        system_prompt=SQL_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=model,
    )
    cleaned_sql = clean_sql_response(raw_response)
    logger.info("Generated SQL: %s", cleaned_sql)
    return cleaned_sql, raw_response


def retry_sql_with_error(
    question: str,
    failed_sql: str,
    error_message: str,
    model: str | None = None,
) -> Tuple[str, str]:
    """Ask the LLM to fix a SQL query that failed validation or execution."""
    schema_context = get_schema_context()
    retry_prompt = (
        f"Database Schema:\n{schema_context}\n\n"
        f"User Question: {question}\n\n"
        f"Previous SQL:\n{failed_sql}\n\n"
        f"Error:\n{error_message}\n\n"
        "Fix the query and return ONLY a valid SQLite SELECT query:"
    )
    logger.info("Retrying SQL generation after error: %s", error_message)
    raw_response = generate_chat_response(
        system_prompt=SQL_SYSTEM_PROMPT,
        user_prompt=retry_prompt,
        model=model,
    )
    cleaned_sql = clean_sql_response(raw_response)
    logger.info("Retried SQL: %s", cleaned_sql)
    return cleaned_sql, raw_response
