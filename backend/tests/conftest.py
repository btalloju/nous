"""
Shared pytest fixtures for the Nous backend test suite.
"""
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from starlette.testclient import TestClient

from app.db.models import Base
from app.middleware.auth import create_access_token


# ---------------------------------------------------------------------------
# In-memory SQLite database fixture
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def test_db():
    """Create an in-memory SQLite async session for testing."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    TestSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
    async with TestSessionLocal() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


# ---------------------------------------------------------------------------
# LiteLLM mocks
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_litellm_chat(mocker):
    """Patch litellm.acompletion for both streaming and non-streaming calls.

    Non-streaming (tools round): returns a response with content and no tool calls.
    Streaming (final response): returns an async generator yielding one text chunk.
    """
    async def _acompletion(*args, **kwargs):
        if kwargs.get("stream"):
            async def _stream_gen():
                chunk = MagicMock()
                chunk.choices[0].delta.content = "Test response"
                yield chunk
            return _stream_gen()
        resp = MagicMock()
        resp.choices[0].message.content = "Test response"
        resp.choices[0].message.tool_calls = None
        return resp

    mock_fn = AsyncMock(side_effect=_acompletion)
    mocker.patch("litellm.acompletion", new=mock_fn)
    return mock_fn


@pytest.fixture
def mock_litellm_embed(mocker):
    """Patch litellm.aembedding with a 768-dim zero vector response."""
    mock_response = MagicMock()
    mock_response.data = [{"embedding": [0.1] * 768}]

    mock_fn = AsyncMock(return_value=mock_response)
    mocker.patch("litellm.aembedding", new=mock_fn)
    return mock_fn


# ---------------------------------------------------------------------------
# Qdrant mock
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_qdrant(mocker):
    """Mock the Qdrant client for both the internal singleton and DI."""
    mock_client = MagicMock()
    mock_client.search = AsyncMock(return_value=[])
    mock_client.upsert = AsyncMock()
    mock_client.delete = AsyncMock()
    mock_client.scroll = AsyncMock(return_value=([], None))
    mock_client.collection_exists = AsyncMock(return_value=True)
    mock_client.create_collection = AsyncMock()

    # Patch the internal singleton so MemoryStore / retriever use the mock
    mocker.patch("app.rag.store._client", new=mock_client)
    return mock_client


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------

@pytest.fixture
def auth_headers():
    """Return Authorization headers with a valid JWT token."""
    token = create_access_token()
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# TestClient
# ---------------------------------------------------------------------------

@pytest.fixture
def test_client(test_db, mock_litellm_chat, mock_litellm_embed, mock_qdrant):
    """
    Create a synchronous TestClient with the in-memory DB and mocked
    external services injected via dependency_overrides.
    """
    from app.main import app
    from app.db.engine import get_db
    from app.rag.store import get_qdrant

    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_qdrant] = lambda: mock_qdrant

    # Suppress lifespan startup (init_db / init_qdrant) during tests
    with patch("app.main.init_db", new=AsyncMock()), \
         patch("app.main.init_qdrant", new=AsyncMock()):
        with TestClient(app, raise_server_exceptions=True) as client:
            yield client

    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_qdrant, None)
