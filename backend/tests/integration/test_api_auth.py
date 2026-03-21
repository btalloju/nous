"""
Integration tests for POST /api/auth/login and JWT-protected endpoints.
"""
import pytest
from unittest.mock import patch

import app.config as app_config


@pytest.fixture(autouse=True)
def _set_test_password():
    """Override the singleton settings password for the duration of each test."""
    original = app_config.settings.nous_password
    app_config.settings.nous_password = "testpassword"
    yield
    app_config.settings.nous_password = original


def test_login_correct_password(test_client):
    """Correct password returns 200 with an access_token."""
    resp = test_client.post(
        "/api/auth/login",
        json={"password": "testpassword"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert len(data["access_token"]) > 0


def test_login_wrong_password(test_client):
    """Wrong password returns 401."""
    resp = test_client.post(
        "/api/auth/login",
        json={"password": "wrongpassword"},
    )
    assert resp.status_code == 401


def test_protected_endpoint_no_token(test_client):
    """GET /api/settings without a token is rejected (401 or 403)."""
    resp = test_client.get("/api/settings")
    assert resp.status_code in (401, 403)


def test_protected_endpoint_valid_token(test_client, auth_headers):
    """GET /api/settings with a valid token returns 200."""
    resp = test_client.get("/api/settings", headers=auth_headers)
    assert resp.status_code == 200
