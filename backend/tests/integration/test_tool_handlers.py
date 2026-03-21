"""
Integration tests for app.agent.tool_handlers.
Each handler is called directly (not via HTTP).
AsyncSessionLocal is patched to yield the in-memory test_db session.
"""
import uuid
import pytest
import pytest_asyncio
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import select

from app.db.models import Base, Settings as SettingsModel, TrackingLog
from app.rag.retriever import RetrievalResult


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_async_session_cm(session):
    """Return an async context manager that yields *session*."""
    @asynccontextmanager
    async def _cm():
        yield session
    return _cm


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def db_session():
    """Fresh in-memory SQLite session for each test."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    SessionLocal = async_sessionmaker(engine, expire_on_commit=False)
    async with SessionLocal() as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


# ---------------------------------------------------------------------------
# handle_get_user_context
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_user_context_no_settings(db_session):
    with patch(
        "app.agent.tool_handlers.AsyncSessionLocal",
        side_effect=_make_async_session_cm(db_session),
    ):
        from app.agent.tool_handlers import handle_get_user_context
        result = await handle_get_user_context({})

    assert result["display_name"] is None
    assert result["about_me"] is None
    assert result["health_context"] is None
    assert result["goals"] is None


@pytest.mark.asyncio
async def test_get_user_context_with_settings(db_session):
    row = SettingsModel(id=1, display_name="Bob")
    db_session.add(row)
    await db_session.commit()

    with patch(
        "app.agent.tool_handlers.AsyncSessionLocal",
        side_effect=_make_async_session_cm(db_session),
    ):
        from app.agent.tool_handlers import handle_get_user_context
        result = await handle_get_user_context({})

    assert result["display_name"] == "Bob"


# ---------------------------------------------------------------------------
# handle_update_user_context
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_update_user_context_creates_settings(db_session):
    with patch(
        "app.agent.tool_handlers.AsyncSessionLocal",
        side_effect=_make_async_session_cm(db_session),
    ):
        from app.agent.tool_handlers import handle_update_user_context
        result = await handle_update_user_context({"display_name": "Carol"})

    assert result["updated"] is True
    fetched = await db_session.execute(
        select(SettingsModel).where(SettingsModel.id == 1)
    )
    row = fetched.scalar_one_or_none()
    assert row is not None
    assert row.display_name == "Carol"


@pytest.mark.asyncio
async def test_update_user_context_updates_existing(db_session):
    db_session.add(SettingsModel(id=1, display_name="Old"))
    await db_session.commit()

    with patch(
        "app.agent.tool_handlers.AsyncSessionLocal",
        side_effect=_make_async_session_cm(db_session),
    ):
        from app.agent.tool_handlers import handle_update_user_context
        await handle_update_user_context({"display_name": "New"})

    fetched = await db_session.execute(
        select(SettingsModel).where(SettingsModel.id == 1)
    )
    row = fetched.scalar_one()
    assert row.display_name == "New"


# ---------------------------------------------------------------------------
# handle_log_entry
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_log_entry_creates_row(db_session):
    with patch(
        "app.agent.tool_handlers.AsyncSessionLocal",
        side_effect=_make_async_session_cm(db_session),
    ):
        from app.agent.tool_handlers import handle_log_entry
        result = await handle_log_entry({"log_type": "meal", "notes": "Had salad"})

    assert result["logged"] is True
    assert result["log_type"] == "meal"

    fetched = await db_session.execute(select(TrackingLog))
    rows = fetched.scalars().all()
    assert len(rows) == 1
    assert rows[0].log_type == "meal"


# ---------------------------------------------------------------------------
# handle_get_tracking_history
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_tracking_history_empty(db_session):
    with patch(
        "app.agent.tool_handlers.AsyncSessionLocal",
        side_effect=_make_async_session_cm(db_session),
    ):
        from app.agent.tool_handlers import handle_get_tracking_history
        result = await handle_get_tracking_history({})

    assert result == {"logs": []}


@pytest.mark.asyncio
async def test_get_tracking_history_filter(db_session):
    db_session.add(TrackingLog(id=str(uuid.uuid4()), log_type="meal", notes="Salad"))
    db_session.add(TrackingLog(id=str(uuid.uuid4()), log_type="symptom", notes="Bloating"))
    await db_session.commit()

    with patch(
        "app.agent.tool_handlers.AsyncSessionLocal",
        side_effect=_make_async_session_cm(db_session),
    ):
        from app.agent.tool_handlers import handle_get_tracking_history
        result = await handle_get_tracking_history({"log_type": "meal"})

    assert len(result["logs"]) == 1
    assert result["logs"][0]["log_type"] == "meal"


# ---------------------------------------------------------------------------
# handle_search_knowledge_base
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_search_knowledge_base(db_session):
    fake_results = [
        RetrievalResult(
            text="Some content",
            score=0.9,
            confidence_tier="high",
            document_id="doc-1",
            source_type="url",
            tags=["health"],
        )
    ]
    with patch("app.agent.tool_handlers.retrieve", new=AsyncMock(return_value=fake_results)):
        from app.agent.tool_handlers import handle_search_knowledge_base
        result = await handle_search_knowledge_base({"query": "test"})

    assert len(result["results"]) == 1
    assert result["results"][0]["text"] == "Some content"
    assert result["results"][0]["confidence_tier"] == "high"


# ---------------------------------------------------------------------------
# handle_generate_plan
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_generate_plan(db_session):
    import json

    plan_json = json.dumps({
        "title": "7-Day Meal Plan",
        "summary": "Balanced meals",
        "duration_days": 7,
        "days": [{"day": 1, "tasks": ["Breakfast: oats"], "notes": ""}],
    })

    mock_response = MagicMock()
    mock_response.choices[0].message.content = plan_json

    with patch(
        "app.agent.tool_handlers.chat_completion",
        new=AsyncMock(return_value=mock_response),
    ):
        from app.agent.tool_handlers import handle_generate_plan
        result = await handle_generate_plan({
            "plan_type": "meal",
            "description": "Healthy week",
        })

    assert "title" in result
    assert result["title"] == "7-Day Meal Plan"


# ---------------------------------------------------------------------------
# handle_get_personal_memories
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_personal_memories_no_query():
    """When no query is given, MemoryStore.list_all is called."""
    fake_memories = [{"id": "m1", "content": "Likes running", "category": "preference"}]
    with patch("app.agent.tool_handlers.MemoryStore") as MockStore:
        instance = MockStore.return_value
        instance.list_all = AsyncMock(return_value=fake_memories)
        instance.search = AsyncMock(return_value=[])

        from app.agent.tool_handlers import handle_get_personal_memories
        result = await handle_get_personal_memories({})

    instance.list_all.assert_called_once()
    assert result["memories"] == fake_memories


@pytest.mark.asyncio
async def test_get_personal_memories_with_query():
    """When a query is given, MemoryStore.search is called with that query."""
    fake_memories = [{"id": "m2", "content": "Eats low-FODMAP", "category": "preference"}]
    with patch("app.agent.tool_handlers.MemoryStore") as MockStore:
        instance = MockStore.return_value
        instance.search = AsyncMock(return_value=fake_memories)
        instance.list_all = AsyncMock(return_value=[])

        from app.agent.tool_handlers import handle_get_personal_memories
        result = await handle_get_personal_memories({"query": "food"})

    instance.search.assert_called_once_with("food")
    assert result["memories"] == fake_memories
