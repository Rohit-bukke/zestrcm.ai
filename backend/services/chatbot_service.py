"""End-to-end chatbot orchestration service: Question -> SQL -> Validate -> Execute -> Explain."""

import logging
from dataclasses import dataclass
from typing import Optional

import pandas as pd

from ai.answer_generator import generate_answer
from ai.ollama_client import OllamaConnectionError
from ai.sql_generator import generate_sql, retry_sql_with_error
from ai.sql_validator import validate_sql
from services.query_service import execute_safe_query

logger = logging.getLogger(__name__)


@dataclass
class ChatbotResponse:
    """Structured response returned by the chatbot pipeline."""

    success: bool
    question: str
    generated_sql: str = ""
    validated_sql: str = ""
    df: Optional[pd.DataFrame] = None
    answer: str = ""
    row_count: int = 0
    execution_time_ms: float = 0.0
    error: Optional[str] = None


def ask_chatbot(question: str, model: Optional[str] = None) -> ChatbotResponse:
    """Run the full Text-to-SQL pipeline for a user's healthcare claims question."""
    cleaned_question = question.strip()
    if not cleaned_question:
        return ChatbotResponse(
            success=False,
            question=question,
            error="Please enter a non-empty question.",
        )

    # 1. Generate SQL using local Ollama
    try:
        generated_sql, _raw = generate_sql(cleaned_question, model=model)
    except OllamaConnectionError as exc:
        return ChatbotResponse(success=False, question=cleaned_question, error=str(exc))
    except Exception as exc:
        logger.exception("Unexpected error during SQL generation")
        return ChatbotResponse(
            success=False,
            question=cleaned_question,
            error=f"SQL generation failed: {exc}",
        )

    # 2. Validate generated SQL with SQLGlot AST (with 1 self-correction retry on error)
    validation = validate_sql(generated_sql)
    if not validation.is_valid or not validation.validated_sql:
        try:
            retried_sql, _ = retry_sql_with_error(
                cleaned_question,
                generated_sql,
                validation.error or "Validation failed",
                model=model,
            )
            retried_validation = validate_sql(retried_sql)
            if retried_validation.is_valid and retried_validation.validated_sql:
                generated_sql = retried_sql
                validation = retried_validation
            else:
                return ChatbotResponse(
                    success=False,
                    question=cleaned_question,
                    generated_sql=retried_sql,
                    error=f"SQL validation blocked query: {retried_validation.error}",
                )
        except Exception:
            return ChatbotResponse(
                success=False,
                question=cleaned_question,
                generated_sql=generated_sql,
                error=f"SQL validation blocked query: {validation.error}",
            )

    # 3. Execute read-only query against SQLite / PostgreSQL (with 1 retry on DB error)
    query_result = execute_safe_query(validation.validated_sql)
    if not query_result.success or query_result.df is None:
        try:
            retried_sql, _ = retry_sql_with_error(
                cleaned_question,
                validation.validated_sql,
                query_result.error or "Execution failed",
                model=model,
            )
            retried_validation = validate_sql(retried_sql)
            if retried_validation.is_valid and retried_validation.validated_sql:
                retried_result = execute_safe_query(retried_validation.validated_sql)
                if retried_result.success and retried_result.df is not None:
                    generated_sql = retried_sql
                    validation = retried_validation
                    query_result = retried_result
                else:
                    return ChatbotResponse(
                        success=False,
                        question=cleaned_question,
                        generated_sql=retried_sql,
                        validated_sql=retried_validation.validated_sql,
                        execution_time_ms=retried_result.execution_time_ms,
                        error=f"Query execution failed: {retried_result.error}",
                    )
            else:
                return ChatbotResponse(
                    success=False,
                    question=cleaned_question,
                    generated_sql=retried_sql,
                    error=f"SQL validation blocked retried query: {retried_validation.error}",
                )
        except Exception:
            return ChatbotResponse(
                success=False,
                question=cleaned_question,
                generated_sql=generated_sql,
                validated_sql=validation.validated_sql,
                execution_time_ms=query_result.execution_time_ms,
                error=f"Query execution failed: {query_result.error}",
            )

    # 4. Generate plain-English explanation from query results
    try:
        answer = generate_answer(
            question=cleaned_question,
            sql=validation.validated_sql,
            df=query_result.df,
            model=model,
        )
    except Exception as exc:
        logger.warning("Answer generation failed, returning table only: %s", exc)
        answer = (
            f"Query executed successfully and returned {query_result.row_count} row(s), "
            f"but natural-language explanation failed: {exc}"
        )

    return ChatbotResponse(
        success=True,
        question=cleaned_question,
        generated_sql=generated_sql,
        validated_sql=validation.validated_sql,
        df=query_result.df,
        answer=answer,
        row_count=query_result.row_count,
        execution_time_ms=query_result.execution_time_ms,
    )
