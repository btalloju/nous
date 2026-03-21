"""
Integration tests for GET/PUT /api/settings.
"""
import pytest


def test_get_settings_creates_default(test_client, auth_headers):
    """First GET creates a default settings row with expected defaults."""
    resp = test_client.get("/api/settings", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["knowledge_mode"] == "augmented"
    assert data["personal_memory_enabled"] is True


def test_put_settings_updates_display_name(test_client, auth_headers):
    """PUT with display_name updates the value; subsequent GET reflects it."""
    put_resp = test_client.put(
        "/api/settings",
        json={"display_name": "Alice"},
        headers=auth_headers,
    )
    assert put_resp.status_code == 200

    get_resp = test_client.get("/api/settings", headers=auth_headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["display_name"] == "Alice"


def test_put_settings_partial_update(test_client, auth_headers):
    """PUT with only knowledge_mode leaves personal_memory_enabled intact."""
    # First, ensure defaults exist
    test_client.get("/api/settings", headers=auth_headers)

    put_resp = test_client.put(
        "/api/settings",
        json={"knowledge_mode": "strict"},
        headers=auth_headers,
    )
    assert put_resp.status_code == 200

    get_resp = test_client.get("/api/settings", headers=auth_headers)
    data = get_resp.json()
    assert data["knowledge_mode"] == "strict"
    assert data["personal_memory_enabled"] is True


def test_put_settings_knowledge_mode(test_client, auth_headers):
    """All three knowledge modes are accepted."""
    for mode in ("strict", "augmented", "open"):
        resp = test_client.put(
            "/api/settings",
            json={"knowledge_mode": mode},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["knowledge_mode"] == mode
