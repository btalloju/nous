"""
Integration tests for app.memory.store.MemoryStore.
All Qdrant I/O and embedding calls are mocked.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.memory.store import MemoryStore, MemoryFact


def _make_hit(memory_id: str, content: str, category: str, score: float = 0.8):
    hit = MagicMock()
    hit.id = memory_id
    hit.score = score
    hit.payload = {"content": content, "category": category, "date": None}
    return hit


def _make_point(point_id: str, content: str, category: str):
    pt = MagicMock()
    pt.id = point_id
    pt.payload = {"content": content, "category": category, "date": None}
    return pt


@pytest.mark.asyncio
async def test_add_calls_embed_and_upsert():
    """add() calls embed_text and qdrant.upsert; returns a string id."""
    mock_client = AsyncMock()
    mock_client.upsert = AsyncMock()

    with patch("app.memory.store.embed_text", new=AsyncMock(return_value=[[0.1] * 768])), \
         patch("app.memory.store.get_qdrant", return_value=mock_client):
        store = MemoryStore()
        returned_id = await store.add(
            MemoryFact(content="Likes running", category="preference")
        )

    assert isinstance(returned_id, str)
    assert len(returned_id) > 0
    mock_client.upsert.assert_called_once()


@pytest.mark.asyncio
async def test_search_calls_embed_and_search():
    """search() calls embed_text with the query and qdrant.search."""
    mock_client = AsyncMock()
    mock_client.search = AsyncMock(return_value=[])

    embed_mock = AsyncMock(return_value=[[0.1] * 768])

    with patch("app.memory.store.embed_text", new=embed_mock), \
         patch("app.memory.store.get_qdrant", return_value=mock_client):
        store = MemoryStore()
        results = await store.search("query")

    embed_mock.assert_called_once_with(["query"])
    assert results == []


@pytest.mark.asyncio
async def test_search_returns_formatted_results():
    """search() formats Qdrant hits into dicts with id, content, category, score."""
    hit = _make_hit("abc-123", "Prefers low-FODMAP", "preference", score=0.88)
    mock_client = AsyncMock()
    mock_client.search = AsyncMock(return_value=[hit])

    with patch("app.memory.store.embed_text", new=AsyncMock(return_value=[[0.1] * 768])), \
         patch("app.memory.store.get_qdrant", return_value=mock_client):
        store = MemoryStore()
        results = await store.search("food")

    assert len(results) == 1
    r = results[0]
    assert r["id"] == "abc-123"
    assert r["content"] == "Prefers low-FODMAP"
    assert r["category"] == "preference"
    assert r["score"] == 0.88


@pytest.mark.asyncio
async def test_list_all_calls_scroll():
    """list_all() calls qdrant.scroll on the memory collection."""
    pt = _make_point("pt-1", "Has IBS", "context")
    mock_client = AsyncMock()
    mock_client.scroll = AsyncMock(return_value=([pt], None))

    with patch("app.memory.store.get_qdrant", return_value=mock_client):
        store = MemoryStore()
        results = await store.list_all()

    mock_client.scroll.assert_called_once()
    assert len(results) == 1
    assert results[0]["content"] == "Has IBS"


@pytest.mark.asyncio
async def test_delete_calls_qdrant_delete():
    """delete() calls qdrant.delete with the given memory id."""
    mock_client = AsyncMock()
    mock_client.delete = AsyncMock()

    with patch("app.memory.store.get_qdrant", return_value=mock_client):
        store = MemoryStore()
        await store.delete("some-id")

    mock_client.delete.assert_called_once()
    # Verify "some-id" appears somewhere in the call arguments
    call_args_str = str(mock_client.delete.call_args)
    assert "some-id" in call_args_str
