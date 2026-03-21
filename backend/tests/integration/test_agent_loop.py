"""
Integration tests for app.agent.loop.run_agent.
Includes the 2 original tests plus 4 new ones.
"""
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch, call


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _simple_response(content: str = "Test response"):
    """Build a mock LLM response with no tool calls."""
    choice = MagicMock()
    choice.message.content = content
    choice.message.tool_calls = None
    resp = MagicMock()
    resp.choices = [choice]
    return resp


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


def _make_db(settings_row=None):
    """Create a minimal async mock DB that returns *settings_row* from execute."""
    result = MagicMock()
    result.scalar_one_or_none.return_value = settings_row
    db = AsyncMock()
    db.execute = AsyncMock(return_value=result)
    return db


# ---------------------------------------------------------------------------
# Original tests (preserved from tests/test_agent_loop.py)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_agent_loop_simple_response():
    """Agent loop returns text when no tool calls are needed."""
    from app.agent.loop import run_agent

    messages = [{"role": "user", "content": "Hello, what is 2+2?"}]

    with patch("app.agent.loop.chat_completion", return_value=_simple_response("2+2 equals 4.")), \
         patch("app.memory.store.MemoryStore.search", new=AsyncMock(return_value=[])):
        chunks = []
        async for chunk in run_agent(messages, "test-conv-123", _make_db()):
            chunks.append(chunk)

    text_chunks = [c for c in chunks if c.startswith("0:")]
    finish_chunks = [c for c in chunks if c.startswith("d:")]
    assert len(text_chunks) > 0
    assert len(finish_chunks) == 1


@pytest.mark.asyncio
async def test_agent_loop_max_iterations():
    """Agent loop stops at max iterations when a tool keeps being called."""
    from app.agent.loop import run_agent

    messages = [{"role": "user", "content": "Test"}]

    with patch("app.agent.loop.chat_completion", return_value=_tool_response("get_user_context")), \
         patch("app.memory.store.MemoryStore.search", new=AsyncMock(return_value=[])), \
         patch(
             "app.agent.tool_handlers.handle_get_user_context",
             new=AsyncMock(return_value={"display_name": None}),
         ):
        chunks = []
        async for chunk in run_agent(messages, "test-conv", _make_db()):
            chunks.append(chunk)

    finish_chunks = [c for c in chunks if c.startswith("d:")]
    assert len(finish_chunks) == 1


# ---------------------------------------------------------------------------
# New tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_agent_loop_tool_call_then_text():
    """First LLM call returns a tool call; second returns text → all SSE event
    types (9:, a:, 0:, d:) are present in the output."""
    from app.agent.loop import run_agent

    messages = [{"role": "user", "content": "Log my meal"}]

    tool_resp = _tool_response("log_entry", "tc_x", {"log_type": "meal"})
    text_resp = _simple_response("Meal logged!")

    call_count = 0

    async def _side_effect(**kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return tool_resp
        return text_resp

    with patch("app.agent.loop.chat_completion", side_effect=_side_effect), \
         patch("app.memory.store.MemoryStore.search", new=AsyncMock(return_value=[])), \
         patch(
             "app.agent.loop.TOOL_HANDLERS",
             {"log_entry": AsyncMock(return_value={"logged": True, "log_type": "meal"})},
         ):
        chunks = []
        async for chunk in run_agent(messages, "conv-1", _make_db()):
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
    tool_resp = _tool_response("log_entry", "tc_y", {"log_type": "meal"})
    text_resp = _simple_response("Done")

    call_count = 0

    async def _side_effect(**kwargs):
        nonlocal call_count
        call_count += 1
        return tool_resp if call_count == 1 else text_resp

    with patch("app.agent.loop.chat_completion", side_effect=_side_effect), \
         patch("app.memory.store.MemoryStore.search", new=AsyncMock(return_value=[])), \
         patch(
             "app.agent.loop.TOOL_HANDLERS",
             {"log_entry": AsyncMock(return_value={"logged": True})},
         ):
        chunks = []
        async for chunk in run_agent(messages, "conv-2", _make_db()):
            chunks.append(chunk)

    tool_events = [c for c in chunks if c.startswith("9:")]
    assert len(tool_events) >= 1
    payload = json.loads(tool_events[0][2:])
    assert payload["toolName"] == "log_entry"


@pytest.mark.asyncio
async def test_agent_loop_injects_memories():
    """When MemoryStore.search returns memories, the system prompt should
    contain the memory content."""
    from app.agent.loop import run_agent

    messages = [{"role": "user", "content": "What do I like to eat?"}]
    fake_memory = [{"content": "Likes running", "category": "preference", "score": 0.9}]

    captured_messages = []

    async def _capture(**kwargs):
        captured_messages.extend(kwargs.get("messages", []))
        return _simple_response("You like running!")

    settings_row = MagicMock()
    settings_row.knowledge_mode = "augmented"
    settings_row.personal_memory_enabled = True

    with patch("app.agent.loop.chat_completion", side_effect=_capture), \
         patch("app.memory.store.MemoryStore.search", new=AsyncMock(return_value=fake_memory)):
        async for _ in run_agent(messages, "conv-3", _make_db(settings_row)):
            pass

    system_msgs = [m for m in captured_messages if m.get("role") == "system"]
    assert system_msgs, "No system message was sent"
    system_content = system_msgs[0]["content"]
    assert "Likes running" in system_content


@pytest.mark.asyncio
async def test_agent_loop_skips_memory_when_disabled():
    """When personal_memory_enabled=False, MemoryStore.search is NOT called."""
    from app.agent.loop import run_agent

    messages = [{"role": "user", "content": "Hello"}]

    settings_row = MagicMock()
    settings_row.knowledge_mode = "augmented"
    settings_row.personal_memory_enabled = False

    search_mock = AsyncMock(return_value=[])

    with patch("app.agent.loop.chat_completion", return_value=_simple_response()), \
         patch("app.memory.store.MemoryStore.search", new=search_mock):
        async for _ in run_agent(messages, "conv-4", _make_db(settings_row)):
            pass

    search_mock.assert_not_called()
