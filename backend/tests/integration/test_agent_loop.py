"""
Integration tests for app.agent.loop.run_agent.
"""
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _tool_response(tool_name: str, tool_id: str = "tc_1", args: dict | None = None):
    """Build a mock LLM response that contains a single tool call."""
    tc = MagicMock()
    tc.id = tool_id
    tc.function.name = tool_name
    tc.function.arguments = json.dumps(args or {})
    tc.model_dump.return_value = {
        "id": tool_id,
        "function": {"name": tool_name, "arguments": tc.function.arguments},
    }

    choice = MagicMock()
    choice.message.content = None
    choice.message.tool_calls = [tc]
    resp = MagicMock()
    resp.choices = [choice]
    return resp


def _no_tool_response():
    """Build a mock LLM response with no tool calls (triggers streaming path)."""
    choice = MagicMock()
    choice.message.content = None
    choice.message.tool_calls = None
    resp = MagicMock()
    resp.choices = [choice]
    return resp


async def _stream_tokens(*tokens: str):
    """Async generator that yields a fixed sequence of tokens."""
    for token in tokens:
        yield token


def _make_db(settings_row=None):
    """Create a minimal async mock DB."""
    result = MagicMock()
    result.scalar_one_or_none.return_value = settings_row
    db = AsyncMock()
    db.execute = AsyncMock(return_value=result)
    return db


def _make_qdrant():
    return MagicMock()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_agent_loop_simple_response():
    """Agent loop emits text and finish events when no tool calls are made."""
    from app.agent.loop import run_agent

    messages = [{"role": "user", "content": "Hello, what is 2+2?"}]

    with patch("app.agent.loop.chat_completion", return_value=_no_tool_response()), \
         patch(
             "app.agent.loop.stream_chat_completion",
             return_value=_stream_tokens("2+2 ", "equals 4."),
         ), \
         patch("app.memory.store.MemoryStore.search", new=AsyncMock(return_value=[])):
        chunks = []
        async for chunk in run_agent(messages, "conv-1", _make_db(), _make_qdrant()):
            chunks.append(chunk)

    text_chunks = [c for c in chunks if c.startswith("0:")]
    finish_chunks = [c for c in chunks if c.startswith("d:")]
    assert len(text_chunks) > 0
    assert len(finish_chunks) == 1


@pytest.mark.asyncio
async def test_agent_loop_max_iterations():
    """Agent loop emits a finish event after hitting max iterations."""
    from app.agent.loop import run_agent

    messages = [{"role": "user", "content": "Test"}]

    with patch("app.agent.loop.chat_completion", return_value=_tool_response("get_user_context")), \
         patch("app.memory.store.MemoryStore.search", new=AsyncMock(return_value=[])), \
         patch(
             "app.agent.loop.TOOL_HANDLERS",
             {"get_user_context": AsyncMock(return_value={"display_name": None})},
         ):
        chunks = []
        async for chunk in run_agent(messages, "conv-2", _make_db(), _make_qdrant()):
            chunks.append(chunk)

    finish_chunks = [c for c in chunks if c.startswith("d:")]
    assert len(finish_chunks) == 1


@pytest.mark.asyncio
async def test_agent_loop_tool_call_then_text():
    """First LLM call returns tool call; second enters streaming — all SSE types present."""
    from app.agent.loop import run_agent

    messages = [{"role": "user", "content": "Log my meal"}]

    call_count = 0

    async def _chat_side_effect(**kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return _tool_response("log_entry", "tc_x", {"log_type": "meal"})
        return _no_tool_response()

    with patch("app.agent.loop.chat_completion", side_effect=_chat_side_effect), \
         patch(
             "app.agent.loop.stream_chat_completion",
             return_value=_stream_tokens("Meal logged!"),
         ), \
         patch("app.memory.store.MemoryStore.search", new=AsyncMock(return_value=[])), \
         patch(
             "app.agent.loop.TOOL_HANDLERS",
             {"log_entry": AsyncMock(return_value={"logged": True, "log_type": "meal"})},
         ):
        chunks = []
        async for chunk in run_agent(messages, "conv-3", _make_db(), _make_qdrant()):
            chunks.append(chunk)

    prefixes = {c.split(":")[0] for c in chunks}
    assert "9" in prefixes, "Missing tool call event (9:)"
    assert "a" in prefixes, "Missing tool result event (a:)"
    assert "0" in prefixes, "Missing text chunk event (0:)"
    assert "d" in prefixes, "Missing finish event (d:)"


@pytest.mark.asyncio
async def test_agent_loop_emits_correct_tool_name():
    """The 9: event JSON should contain toolName='log_entry'."""
    from app.agent.loop import run_agent

    messages = [{"role": "user", "content": "Log a meal"}]
    call_count = 0

    async def _chat_side_effect(**kwargs):
        nonlocal call_count
        call_count += 1
        return _tool_response("log_entry", "tc_y", {"log_type": "meal"}) if call_count == 1 else _no_tool_response()

    with patch("app.agent.loop.chat_completion", side_effect=_chat_side_effect), \
         patch(
             "app.agent.loop.stream_chat_completion",
             return_value=_stream_tokens("Done"),
         ), \
         patch("app.memory.store.MemoryStore.search", new=AsyncMock(return_value=[])), \
         patch(
             "app.agent.loop.TOOL_HANDLERS",
             {"log_entry": AsyncMock(return_value={"logged": True})},
         ):
        chunks = []
        async for chunk in run_agent(messages, "conv-4", _make_db(), _make_qdrant()):
            chunks.append(chunk)

    tool_events = [c for c in chunks if c.startswith("9:")]
    assert len(tool_events) >= 1
    payload = json.loads(tool_events[0][2:])
    assert payload["toolName"] == "log_entry"


@pytest.mark.asyncio
async def test_agent_loop_injects_memories():
    """When MemoryStore returns memories, system prompt includes them."""
    from app.agent.loop import run_agent

    messages = [{"role": "user", "content": "What do I like to eat?"}]
    fake_memory = [{"content": "Likes running", "category": "preference", "score": 0.9}]

    captured_messages = []

    async def _capture(**kwargs):
        captured_messages.extend(kwargs.get("messages", []))
        return _no_tool_response()

    settings_row = MagicMock()
    settings_row.knowledge_mode = "augmented"
    settings_row.personal_memory_enabled = True

    with patch("app.agent.loop.chat_completion", side_effect=_capture), \
         patch(
             "app.agent.loop.stream_chat_completion",
             return_value=_stream_tokens("You like running!"),
         ), \
         patch("app.memory.store.MemoryStore.search", new=AsyncMock(return_value=fake_memory)):
        async for _ in run_agent(messages, "conv-5", _make_db(settings_row), _make_qdrant()):
            pass

    system_msgs = [m for m in captured_messages if m.get("role") == "system"]
    assert system_msgs, "No system message was sent"
    assert "Likes running" in system_msgs[0]["content"]


@pytest.mark.asyncio
async def test_agent_loop_skips_memory_when_disabled():
    """When personal_memory_enabled=False, MemoryStore.search is NOT called."""
    from app.agent.loop import run_agent

    messages = [{"role": "user", "content": "Hello"}]

    settings_row = MagicMock()
    settings_row.knowledge_mode = "augmented"
    settings_row.personal_memory_enabled = False

    search_mock = AsyncMock(return_value=[])

    with patch("app.agent.loop.chat_completion", return_value=_no_tool_response()), \
         patch(
             "app.agent.loop.stream_chat_completion",
             return_value=_stream_tokens("Hi!"),
         ), \
         patch("app.memory.store.MemoryStore.search", new=search_mock):
        async for _ in run_agent(messages, "conv-6", _make_db(settings_row), _make_qdrant()):
            pass

    search_mock.assert_not_called()
