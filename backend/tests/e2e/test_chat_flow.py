"""
End-to-end tests for the /api/chat endpoint via TestClient.
"""
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


def _mock_llm_text_response(text: str = "Hello from Nous!"):
    choice = MagicMock()
    choice.message.content = text
    choice.message.tool_calls = None
    resp = MagicMock()
    resp.choices = [choice]
    return resp


def _chat_payload(text: str = "Hello!", conversation_id: str | None = None):
    payload = {"messages": [{"role": "user", "content": text}]}
    if conversation_id:
        payload["conversation_id"] = conversation_id
    return payload


def test_chat_unauthenticated(test_client):
    """POST /api/chat without auth header is rejected."""
    resp = test_client.post("/api/chat", json=_chat_payload())
    assert resp.status_code in (401, 403)


def test_chat_creates_conversation(test_client, auth_headers):
    """A successful chat response includes X-Conversation-Id header."""
    resp = test_client.post(
        "/api/chat",
        json=_chat_payload("Hello!"),
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert "x-conversation-id" in resp.headers


def test_chat_streams_sse(test_client, auth_headers):
    """Response body contains at least one SSE-format line (0: or d:)."""
    resp = test_client.post(
        "/api/chat",
        json=_chat_payload("Say something"),
        headers=auth_headers,
    )
    assert resp.status_code == 200
    body = resp.text
    assert any(line.startswith("0:") or line.startswith("d:") for line in body.splitlines())


def test_chat_persists_user_message(test_client, auth_headers):
    """After a chat, GET /api/conversations/{id} shows the user message."""
    resp = test_client.post(
        "/api/chat",
        json=_chat_payload("Remember this"),
        headers=auth_headers,
    )
    assert resp.status_code == 200
    conv_id = resp.headers.get("x-conversation-id")
    assert conv_id is not None

    msgs_resp = test_client.get(
        f"/api/conversations/{conv_id}",
        headers=auth_headers,
    )
    assert msgs_resp.status_code == 200
    messages = msgs_resp.json()
    user_msgs = [m for m in messages if m["role"] == "user"]
    assert len(user_msgs) >= 1
    assert user_msgs[0]["content"] == "Remember this"


def test_chat_reuses_conversation(test_client, auth_headers):
    """Sending a second message with the same conversation_id reuses the conversation."""
    # First message — creates a new conversation
    first = test_client.post(
        "/api/chat",
        json=_chat_payload("First message"),
        headers=auth_headers,
    )
    assert first.status_code == 200
    conv_id = first.headers.get("x-conversation-id")
    assert conv_id is not None

    # Second message — reuse the conversation
    second = test_client.post(
        "/api/chat",
        json=_chat_payload("Second message", conversation_id=conv_id),
        headers=auth_headers,
    )
    assert second.status_code == 200
    # The conversation id in the response should be the same
    assert second.headers.get("x-conversation-id") == conv_id

    # Should still be only 1 conversation in the list
    list_resp = test_client.get("/api/conversations", headers=auth_headers)
    conversations = list_resp.json()
    assert len(conversations) == 1
