"""Natural-language answer generator from SQL query results."""

import logging
import re

import pandas as pd

from ai.ollama_client import generate_chat_response
from ai.prompts import ANSWER_SYSTEM_PROMPT, build_answer_user_prompt

logger = logging.getLogger(__name__)

CURRENCY_HINTS = ("amount", "billed", "paid", "allowed", "gap", "revenue", "lost")
PERCENT_HINTS = ("rate", "pct", "percent")


def _format_value(col_name: str, val: object) -> str:
    """Format a database cell value cleanly while preserving exact precision."""
    if pd.isna(val):
        return "N/A"
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        lower = col_name.lower()
        if any(h in lower for h in PERCENT_HINTS):
            return f"{float(val):.2f}%"
        if any(h in lower for h in CURRENCY_HINTS):
            return f"${float(val):,.2f}"
        if isinstance(val, int) or float(val).is_integer():
            return f"{int(val):,}"
        return f"{float(val):,.2f}"
    return str(val)


def format_exact_db_numbers(df: pd.DataFrame, max_rows: int = 10) -> str:
    """Format exact database values from the DataFrame so chat responses match DB numbers."""
    if df.empty:
        return ""

    lines = ["**Verified Database Numbers:**"]
    if len(df) == 1:
        row = df.iloc[0]
        for col in df.columns:
            label = col.replace("_", " ").title()
            lines.append(f"- **{label}:** {_format_value(col, row[col])}")
    else:
        for _, row in df.head(max_rows).iterrows():
            parts = [
                f"{col.replace('_', ' ').title()}: {_format_value(col, row[col])}"
                for col in df.columns
            ]
            lines.append(f"- {' | '.join(parts)}")
        if len(df) > max_rows:
            lines.append(f"- *...and {len(df) - max_rows} more row(s) in the table below.*")
    return "\n".join(lines)


def _format_results_for_llm(df: pd.DataFrame, max_preview_rows: int = 25) -> str:
    """Convert a DataFrame into a compact text table for the LLM."""
    if df.empty:
        return "(0 rows returned)"
    preview = df.head(max_preview_rows)
    text = preview.to_string(index=False)
    if len(df) > max_preview_rows:
        text += f"\n... ({len(df) - max_preview_rows} more rows omitted)"
    return text


def generate_answer(
    question: str,
    sql: str,
    df: pd.DataFrame,
    model: str | None = None,
) -> str:
    """Generate a plain-English explanation paired with exact database numbers."""
    if df.empty:
        return "No matching claims were found for your question."

    exact_numbers_block = format_exact_db_numbers(df)
    results_preview = _format_results_for_llm(df)
    user_prompt = build_answer_user_prompt(question, sql, results_preview)

    logger.debug("Answer Generation Prompt:\n%s", user_prompt)
    try:
        raw_answer = generate_chat_response(
            system_prompt=ANSWER_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.1,
            model=model,
        )
        cleaned = re.sub(
            r"<think>.*?</think>", "", raw_answer, flags=re.DOTALL | re.IGNORECASE
        ).strip()
        return f"{exact_numbers_block}\n\n{cleaned}" if cleaned else exact_numbers_block
    except Exception as exc:
        logger.warning("LLM explanation failed, returning exact DB numbers: %s", exc)
        return exact_numbers_block
