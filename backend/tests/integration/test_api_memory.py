"""
Integration tests for /api/memory endpoints.
MemoryStore is patched so no Qdrant connection is needed.
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock


def test_list_memories_empty(test_client, auth_headers):
    """GET /api/memory returns [] when MemoryStore.list_all returns []."""
    with patch("app.api.memory.MemoryStore") as MockStore:
        instance = MockStore.return_value
        instance.list_all = AsyncMock(return_value=[])
        resp = test_client.get("/api/memory", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_memories(test_client, auth_headers):
    """GET /api/memory returns the items provided by MemoryStore.list_all."""
    fake_memories = [
        {"id": "m1", "content": "Likes running", "category": "preference", "created_at": None},
        {"id": "m2", "content": "Has IBS", "category": "context", "created_at": None},
    ]
    with patch("app.api.memory.MemoryStore") as MockStore:
        instance = MockStore.return_value
        instance.list_all = AsyncMock(return_value=fake_memories)
        resp = test_client.get("/api/memory", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_delete_memory(test_client, auth_headers):
    """DELETE /api/memory/{id} calls MemoryStore.delete and returns 204."""
    with patch("app.api.memory.MemoryStore") as MockStore:
        instance = MockStore.return_value
        instance.delete = AsyncMock()
        resp = test_client.delete("/api/memory/some-id", headers=auth_headers)

    assert resp.status_code == 204
    instance.delete.assert_called_once_with("some-id")
