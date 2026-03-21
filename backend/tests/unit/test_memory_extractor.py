"""Unit tests for memory extraction from conversations."""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


def make_llm_response(content: str) -> MagicMock:
    """Build a mock LLM response with the given content string."""
    msg = MagicMock()
    msg.content = content
    choice = MagicMock()
    choice.message = msg
    response = MagicMock()
    response.choices = [choice]
    return response


@pytest.mark.asyncio
async def test_extract_returns_count_of_facts():
    facts_json = json.dumps([
        {"content": "User prefers oat milk", "category": "preference"},
        {"content": "User is lactose intolerant", "category": "context"},
    ])
    mock_store = AsyncMock()
    mock_store.add = AsyncMock()

    with (
        patch("app.memory.extractor.chat_completion", new=AsyncMock(return_value=make_llm_response(facts_json))),
        patch("app.memory.extractor.MemoryStore", return_value=mock_store),
    ):
        from app.memory.extractor import extract_and_store_memories
        count = await extract_and_store_memories("User: I prefer oat milk.", "conv-123")

    assert count == 2
    assert mock_store.add.call_count == 2


@pytest.mark.asyncio
async def test_extract_returns_zero_on_empty_list():
    with patch(
        "app.memory.extractor.chat_completion",
        new=AsyncMock(return_value=make_llm_response("[]")),
    ):
        from app.memory.extractor import extract_and_store_memories
        count = await extract_and_store_memories("No personal facts here.", "conv-456")

    assert count == 0


@pytest.mark.asyncio
async def test_extract_handles_wrapped_facts_key():
    """LLM returns {"facts": [...]} instead of a bare array."""
    wrapped = json.dumps({"facts": [{"content": "User jogs daily", "category": "progress"}]})
    mock_store = AsyncMock()
    mock_store.add = AsyncMock()

    with (
        patch("app.memory.extractor.chat_completion", new=AsyncMock(return_value=make_llm_response(wrapped))),
        patch("app.memory.extractor.MemoryStore", return_value=mock_store),
    ):
        from app.memory.extractor import extract_and_store_memories
        count = await extract_and_store_memories("User runs every morning.", "conv-789")

    assert count == 1


@pytest.mark.asyncio
async def test_extract_returns_zero_on_invalid_json():
    with patch(
        "app.memory.extractor.chat_completion",
        new=AsyncMock(return_value=make_llm_response("not json at all")),
    ):
        from app.memory.extractor import extract_and_store_memories
        count = await extract_and_store_memories("Some conversation.", "conv-000")

    assert count == 0


@pytest.mark.asyncio
async def test_extract_skips_facts_without_content():
    """Facts missing the 'content' key should be silently skipped."""
    bad_facts = json.dumps([
        {"category": "preference"},   # missing content
        {"content": "User drinks coffee", "category": "preference"},
    ])
    mock_store = AsyncMock()
    mock_store.add = AsyncMock()

    with (
        patch("app.memory.extractor.chat_completion", new=AsyncMock(return_value=make_llm_response(bad_facts))),
        patch("app.memory.extractor.MemoryStore", return_value=mock_store),
    ):
        from app.memory.extractor import extract_and_store_memories
        count = await extract_and_store_memories("User drinks coffee daily.", "conv-111")

    assert count == 1


@pytest.mark.asyncio
async def test_extract_uses_default_category_when_missing():
    """If 'category' is absent the fact should still be stored with default 'context'."""
    facts_json = json.dumps([{"content": "User is 30 years old"}])
    mock_store = AsyncMock()
    mock_store.add = AsyncMock()

    with (
        patch("app.memory.extractor.chat_completion", new=AsyncMock(return_value=make_llm_response(facts_json))),
        patch("app.memory.extractor.MemoryStore", return_value=mock_store),
    ):
        from app.memory.extractor import extract_and_store_memories
        count = await extract_and_store_memories("Conversation text.", "conv-222")

    assert count == 1
    stored_fact = mock_store.add.call_args[0][0]
    assert stored_fact.category == "context"
