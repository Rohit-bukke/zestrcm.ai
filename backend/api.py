"""FastAPI backend wrapper for ZestClaims AI (provides Swagger UI at /docs)."""

import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai.ollama_client import check_ollama_health
from ai.sql_validator import validate_sql
from config import config
from database.connection import test_connection
from services.anomaly_service import generate_rcm_insights
from services.auth_service import (
    authenticate_user,
    create_client,
    create_organization,
    list_clients,
    list_organizations,
    verify_token,
)
from services.chatbot_service import ask_chatbot
from services.ingestion_service import list_import_history, validate_and_import_csv
from services.metrics_service import (
    get_insurance_breakdown,
    get_rcm_summary_metrics,
    get_recent_claims,
)
from services.query_service import execute_safe_query

app = FastAPI(
    title="ZestClaims AI API",
    description="Local Healthcare RCM Analytics & Text-to-SQL Backend API",
    version="1.0.0",
)

_cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, examples=["What is the overall denial rate?"])
    model: Optional[str] = Field(default=None, description="Optional Ollama model override")


class SqlQueryRequest(BaseModel):
    sql: str = Field(
        ...,
        min_length=1,
        examples=["SELECT insurance_type, COUNT(*) AS claims FROM synthetic_claims GROUP BY insurance_type"],
    )


@app.get("/health", tags=["System"])
def health_check() -> Dict[str, Any]:
    """Check database and Ollama LLM connectivity."""
    db_ok, db_msg = test_connection()
    llm_ok, llm_msg = check_ollama_health()
    return {
        "status": "ok" if db_ok else "degraded",
        "backend": config.database.backend,
        "model": config.ollama.model,
        "database": {"ok": db_ok, "message": db_msg},
        "ollama": {"ok": llm_ok, "message": llm_msg},
    }


@app.get("/metrics", tags=["Analytics"])
def rcm_metrics() -> Dict[str, Any]:
    """Return executive Healthcare RCM KPIs."""
    metrics = get_rcm_summary_metrics()
    if metrics is None:
        raise HTTPException(status_code=503, detail="Unable to load RCM metrics from database.")
    return {
        "total_claims": metrics.total_claims,
        "total_billed": metrics.total_billed,
        "total_allowed": metrics.total_allowed,
        "total_paid": metrics.total_paid,
        "denied_claims": metrics.denied_claims,
        "denial_rate_pct": metrics.denial_rate_pct,
        "collection_rate_pct": metrics.collection_rate_pct,
        "revenue_gap": metrics.revenue_gap,
    }


@app.get("/analytics/insurance", tags=["Analytics"])
def insurance_breakdown() -> List[Dict[str, Any]]:
    """Return claim volume, financials, and denial rate by insurance type."""
    df = get_insurance_breakdown()
    return df.to_dict(orient="records")


@app.get("/claims/recent", tags=["Claims"])
def recent_claims(limit: int = 15) -> List[Dict[str, Any]]:
    """Return recent healthcare claims activity."""
    safe_limit = max(1, min(limit, config.safety.max_result_rows))
    df = get_recent_claims(limit=safe_limit)
    return df.to_dict(orient="records")


@app.post("/chat", tags=["AI Chatbot"])
def chat(req: ChatRequest) -> Dict[str, Any]:
    """Run the Text-to-SQL + validation + explanation pipeline."""
    res = ask_chatbot(req.question, model=req.model)
    return {
        "success": res.success,
        "question": res.question,
        "validated_sql": res.validated_sql,
        "answer": res.answer,
        "row_count": res.row_count,
        "execution_time_ms": res.execution_time_ms,
        "rows": res.df.to_dict(orient="records") if res.df is not None else [],
        "error": res.error,
    }


@app.post("/query", tags=["Database"])
def run_validated_query(req: SqlQueryRequest) -> Dict[str, Any]:
    """Validate a SELECT query via SQLGlot AST and execute it read-only."""
    validation = validate_sql(req.sql)
    if not validation.is_valid or not validation.validated_sql:
        raise HTTPException(status_code=400, detail=validation.error)

    result = execute_safe_query(validation.validated_sql)
    if not result.success or result.df is None:
        raise HTTPException(status_code=400, detail=result.error)

    return {
        "validated_sql": validation.validated_sql,
        "row_count": result.row_count,
        "execution_time_ms": result.execution_time_ms,
        "rows": result.df.to_dict(orient="records"),
    }


# --- Multi-Tenant Auth & Organizations ---

class LoginRequest(BaseModel):
    email: str = Field(..., examples=["admin@zestrcm.ai"])
    password: str = Field(..., examples=["zestrcm123"])


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=2)
    org_type: str = Field(default="CLINIC")


class ClientCreate(BaseModel):
    organization_id: str
    name: str = Field(..., min_length=2)
    state: str = Field(default="CA", min_length=2, max_length=2)


@app.post("/auth/login", tags=["Auth"])
def login(req: LoginRequest) -> Dict[str, Any]:
    """Authenticate user and return signed session token + organization context."""
    auth = authenticate_user(req.email, req.password)
    if not auth:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return auth


@app.get("/auth/me", tags=["Auth"])
def auth_me(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    """Return current authenticated user profile."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token.")
    user = verify_token(authorization.split(" ", 1)[1])
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired token.")
    return user


@app.get("/organizations", tags=["Organizations"])
def get_organizations() -> List[Dict[str, Any]]:
    return list_organizations()


@app.post("/organizations", tags=["Organizations"])
def add_organization(req: OrganizationCreate) -> Dict[str, Any]:
    return create_organization(req.name, req.org_type)


@app.get("/clients", tags=["Organizations"])
def get_clients(organization_id: Optional[str] = None) -> List[Dict[str, Any]]:
    return list_clients(organization_id)


@app.post("/clients", tags=["Organizations"])
def add_client(req: ClientCreate) -> Dict[str, Any]:
    return create_client(req.organization_id, req.name, req.state)


# --- AI Anomaly & Insight Engine ---

@app.get("/ai/insights", tags=["AI Intelligence"])
def ai_insights() -> List[Dict[str, Any]]:
    """Return deterministic RCM anomaly and denial/AR insights."""
    return generate_rcm_insights()


# --- Data Ingestion & Import History ---

@app.post("/imports/upload", tags=["Data Ingestion"])
async def upload_claims_csv(
    file: UploadFile = File(...),
    confirm: bool = Form(default=False),
) -> Dict[str, Any]:
    """Validate and optionally import uploaded CSV claims into synthetic_claims."""
    content = await file.read()
    result = validate_and_import_csv(file.filename or "upload.csv", content, confirm=confirm)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Invalid CSV"))
    return result


@app.get("/imports/history", tags=["Data Ingestion"])
def import_history() -> List[Dict[str, Any]]:
    """Return recent CSV import jobs."""
    return list_import_history()
