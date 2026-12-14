"""Lightweight multi-tenant authentication & organization service (SQLite-backed)."""

import base64
import hashlib
import hmac
import json
import os
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import config

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SECRET_KEY = os.getenv("APP_SECRET_KEY", "zestrcm-dev-secret-change-in-prod")


def _get_rw_conn() -> sqlite3.Connection:
    db_path = Path(config.database.sqlite_path)
    if not db_path.is_absolute():
        db_path = PROJECT_ROOT / db_path
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _hash_password(password: str, salt: Optional[str] = None) -> str:
    salt_hex = salt or os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 100_000)
    return f"{salt_hex}:{dk.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, _ = stored.split(":", 1)
        return hmac.compare_digest(_hash_password(password, salt_hex), stored)
    except Exception:
        return False


def create_token(payload: Dict[str, Any], ttl_seconds: int = 86400) -> str:
    data = {**payload, "exp": int(time.time()) + ttl_seconds}
    raw = base64.urlsafe_b64encode(json.dumps(data).encode()).decode()
    sig = hmac.new(SECRET_KEY.encode(), raw.encode(), hashlib.sha256).hexdigest()
    return f"{raw}.{sig}"


def verify_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        raw, sig = token.split(".", 1)
        expected = hmac.new(SECRET_KEY.encode(), raw.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        data = json.loads(base64.urlsafe_b64decode(raw.encode()).decode())
        if data.get("exp", 0) < int(time.time()):
            return None
        return data
    except Exception:
        return None


def init_auth_tables() -> None:
    """Create multi-tenant organizations, clients, and users tables if missing."""
    with _get_rw_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS organizations (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                org_type TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS clients (
                id TEXT PRIMARY KEY,
                organization_id TEXT NOT NULL,
                name TEXT NOT NULL,
                state TEXT DEFAULT 'CA',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                organization_id TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        # Seed default demo organization & admin user if empty
        org_count = conn.execute("SELECT COUNT(*) FROM organizations").fetchone()[0]
        if org_count == 0:
            org_id = str(uuid.uuid4())
            conn.execute(
                "INSERT INTO organizations (id, name, org_type) VALUES (?, ?, ?)",
                (org_id, "ZestRCM Demo Health System", "MEDICAL_BILLING_COMPANY"),
            )
            conn.execute(
                "INSERT INTO clients (id, organization_id, name, state) VALUES (?, ?, ?, ?)",
                (str(uuid.uuid4()), org_id, "Metro General Hospital", "TX"),
            )
            conn.execute(
                "INSERT INTO clients (id, organization_id, name, state) VALUES (?, ?, ?, ?)",
                (str(uuid.uuid4()), org_id, "Sunrise Family Clinic", "CA"),
            )
            conn.execute(
                "INSERT INTO users (id, organization_id, email, full_name, role, password_hash) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    str(uuid.uuid4()),
                    org_id,
                    "admin@zestrcm.ai",
                    "RCM Admin",
                    "Organization Admin",
                    _hash_password("zestrcm123"),
                ),
            )
        conn.commit()


def authenticate_user(email: str, password: str) -> Optional[Dict[str, Any]]:
    init_auth_tables()
    with _get_rw_conn() as conn:
        row = conn.execute(
            """
            SELECT u.*, o.name AS org_name, o.org_type
            FROM users u
            JOIN organizations o ON u.organization_id = o.id
            WHERE LOWER(u.email) = LOWER(?)
            """,
            (email.strip(),),
        ).fetchone()
        if not row or not _verify_password(password, row["password_hash"]):
            return None
        user_info = {
            "id": row["id"],
            "email": row["email"],
            "full_name": row["full_name"],
            "role": row["role"],
            "organization_id": row["organization_id"],
            "organization_name": row["org_name"],
            "org_type": row["org_type"],
        }
        return {"token": create_token(user_info), "user": user_info}


def list_organizations() -> List[Dict[str, Any]]:
    init_auth_tables()
    with _get_rw_conn() as conn:
        rows = conn.execute("SELECT id, name, org_type, created_at FROM organizations ORDER BY created_at").fetchall()
        return [dict(r) for r in rows]


def create_organization(name: str, org_type: str) -> Dict[str, Any]:
    init_auth_tables()
    org_id = str(uuid.uuid4())
    with _get_rw_conn() as conn:
        conn.execute(
            "INSERT INTO organizations (id, name, org_type) VALUES (?, ?, ?)",
            (org_id, name.strip(), org_type.strip()),
        )
        conn.commit()
    return {"id": org_id, "name": name.strip(), "org_type": org_type.strip()}


def list_clients(organization_id: Optional[str] = None) -> List[Dict[str, Any]]:
    init_auth_tables()
    with _get_rw_conn() as conn:
        if organization_id:
            rows = conn.execute(
                "SELECT id, organization_id, name, state, created_at FROM clients WHERE organization_id = ? ORDER BY name",
                (organization_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, organization_id, name, state, created_at FROM clients ORDER BY name"
            ).fetchall()
        return [dict(r) for r in rows]


def create_client(organization_id: str, name: str, state: str = "CA") -> Dict[str, Any]:
    init_auth_tables()
    client_id = str(uuid.uuid4())
    with _get_rw_conn() as conn:
        conn.execute(
            "INSERT INTO clients (id, organization_id, name, state) VALUES (?, ?, ?, ?)",
            (client_id, organization_id, name.strip(), state.strip()[:2].upper()),
        )
        conn.commit()
    return {"id": client_id, "organization_id": organization_id, "name": name.strip(), "state": state.strip()[:2].upper()}
