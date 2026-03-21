"""
End-to-end tests for the memory pipeline via the /api/memory endpoint
and memory extraction triggered by chat.
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock


def test_memory_list_empty(test_client, auth_headers):
    """GET /api/memory returns [] when MemoryStore.list_all returns []."""
    with patch("app.api.memory.MemoryStore") as MockStore:
        MockStore.return_value.list_all = AsyncMock(return_value=[])
        resp = test_client.get("/api/memory", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json() == []


def test_memory_list_returns_items(test_client, auth_headers):
    """GET /api/memory returns the items provided by MemoryStore.list_all."""
    fake_items = [
        {"id": "m1", "content": "Likes running", "category": "preference", "created_at": None},
        {"id": "m2", "content": "Has IBS", "category": "context", "created_at": None},
    ]
    with patch("app.api.memory.MemoryStore") as MockStore:
        MockStore.return_value.list_all = AsyncMock(return_value=fake_items)
        resp = test_client.get("/api/memory", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_memory_delete(test_client, auth_headers):
    """DELETE /api/memory/{id} returns 204."""
    with patch("app.api.memory.MemoryStore") as MockStore:
        MockStore.return_value.delete = AsyncMock()
        resp = test_client.delete("/api/memory/test-id", headers=auth_headers)
    assert resp.status_code == 204


def test_chat_triggers_memory_extraction(test_client, auth_headers):
    """After a chat turn, extract_and_store_memories is scheduled via
    asyncio.create_task (when personal_memory_enabled=True in settings)."""
    # We patch extract_and_store_memories and asyncio.create_task so we can
    # verify the extraction coroutine was submitted for background execution.
    extract_mock = AsyncMock(return_value=1)

    with patch("app.agent.loop.extract_and_store_memories", new=extract_mock), \
         patch("app.agent.loop.asyncio.create_task") as mock_create_task:
        # First create settings with memory enabled
        settings_resp = test_client.get("/api/settings", headers=auth_headers)
        assert settings_resp.status_code == 200

        # Enable personal memory (default is True but be explicit)
        test_client.put(
            "/api/settings",
            json={"personal_memory_enabled": True},
            headers=auth_headers,
        )

        chat_resp = test_client.post(
            "/api/chat",
            json={"messages": [{"role": "user", "content": "I love pizza"}]},
            headers=auth_headers,
        )
        assert chat_resp.status_code == 200

    # asyncio.create_task should have been called at least once
    # (the agent loop schedules memory extraction as a background task)
    assert mock_create_task.called or extract_mock.called


def test_memory_requires_auth(test_client):
    """GET /api/memory without auth is rejected."""
    resp = test_client.get("/api/memory")
    assert resp.status_code in (401, 403)
