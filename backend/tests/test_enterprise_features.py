"""Tests for multi-tenant auth, deterministic anomaly insights, and CSV ingestion."""

from services.anomaly_service import generate_rcm_insights
from services.auth_service import authenticate_user, list_clients, list_organizations, verify_token
from services.ingestion_service import validate_and_import_csv


def test_demo_auth_login_and_token_verification():
    auth = authenticate_user("admin@zestrcm.ai", "zestrcm123")
    assert auth is not None
    assert "token" in auth
    decoded = verify_token(auth["token"])
    assert decoded is not None
    assert decoded["email"] == "admin@zestrcm.ai"
    assert len(list_organizations()) >= 1
    assert len(list_clients()) >= 1


def test_deterministic_anomaly_insights():
    insights = generate_rcm_insights()
    assert len(insights) >= 3
    for ins in insights:
        assert "title" in ins and "observed_value" in ins and "recommended_action" in ins


def test_csv_validation_rejects_missing_columns():
    res = validate_and_import_csv("bad.csv", b"col1,col2\n1,2\n", confirm=False)
    assert res["success"] is False
    assert "missing_columns" in res
