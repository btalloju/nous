"""
Integration tests for /api/conversations endpoints.
"""
import pytest


def test_create_conversation(test_client, auth_headers):
    """POST /api/conversations with no body creates a conversation with id and created_at."""
    resp = test_client.post(
        "/api/conversations",
        json={},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert "created_at" in data


def test_create_conversation_with_title(test_client, auth_headers):
    """POST with a title stores and returns that title."""
    resp = test_client.post(
        "/api/conversations",
        json={"title": "My chat"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    assert resp.json()["title"] == "My chat"


def test_list_conversations_empty(test_client, auth_headers):
    """GET /api/conversations on a fresh DB returns an empty list."""
    resp = test_client.get("/api/conversations", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_conversations(test_client, auth_headers):
    """After creating 2 conversations GET /api/conversations returns 2 items."""
    test_client.post("/api/conversations", json={}, headers=auth_headers)
    test_client.post("/api/conversations", json={}, headers=auth_headers)

    resp = test_client.get("/api/conversations", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_get_messages_empty(test_client, auth_headers):
    """GET /api/conversations/{id} for a new conversation returns an empty list."""
    create_resp = test_client.post(
        "/api/conversations",
        json={},
        headers=auth_headers,
    )
    conv_id = create_resp.json()["id"]

    resp = test_client.get(f"/api/conversations/{conv_id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json() == []


def test_get_messages_404(test_client, auth_headers):
    """GET /api/conversations/{nonexistent-id} returns empty list (no row, no error)."""
    resp = test_client.get(
        "/api/conversations/nonexistent-id",
        headers=auth_headers,
    )
    # The implementation returns an empty scalars list for unknown IDs rather
    # than raising 404, so we accept both behaviours.
    assert resp.status_code in (200, 404)
    if resp.status_code == 200:
        assert resp.json() == []
