"""
Integration tests for app.rag.ingest (ingest_document) and
app.rag.retriever (retrieve).
"""
import pytest
import uuid
from unittest.mock import AsyncMock, MagicMock, patch, call


# ---------------------------------------------------------------------------
# ingest_document tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_ingest_empty_content():
    """Ingesting empty content returns 0 chunks; upsert is never called."""
    mock_client = AsyncMock()

    with patch("app.rag.ingest.embed_text", new=AsyncMock(return_value=[])), \
         patch("app.rag.ingest.get_qdrant", return_value=mock_client):
        from app.rag.ingest import ingest_document
        count = await ingest_document("", "doc-1", "url", [])

    assert count == 0
    mock_client.upsert.assert_not_called()


@pytest.mark.asyncio
async def test_ingest_short_text():
    """A short text (100 words) produces 1 chunk; upsert is called once."""
    short_text = " ".join([f"word{i}" for i in range(100)])
    mock_client = AsyncMock()
    fake_embeddings = [[0.1] * 768]

    with patch("app.rag.ingest.embed_text", new=AsyncMock(return_value=fake_embeddings)), \
         patch("app.rag.ingest.get_qdrant", return_value=mock_client):
        from app.rag.ingest import ingest_document
        count = await ingest_document(short_text, "doc-short", "url", [])

    assert count == 1
    assert mock_client.upsert.call_count == 1
    # Check the single upsert had exactly 1 point
    points = mock_client.upsert.call_args.kwargs.get("points", [])
    assert len(points) == 1


@pytest.mark.asyncio
async def test_ingest_long_text():
    """A 2000-word text produces multiple chunks; upsert is called once with N points."""
    long_text = " ".join([f"word{i}" for i in range(2000)])
    mock_client = AsyncMock()

    # We don't know chunk count ahead of time — match however many chunks are produced
    async def fake_embed(texts, **kwargs):
        return [[0.1] * 768 for _ in texts]

    with patch("app.rag.ingest.embed_text", side_effect=fake_embed), \
         patch("app.rag.ingest.get_qdrant", return_value=mock_client):
        from app.rag.ingest import ingest_document
        count = await ingest_document(long_text, "doc-long", "url", [])

    assert count > 1
    assert mock_client.upsert.call_count == 1


@pytest.mark.asyncio
async def test_ingest_returns_chunk_count():
    """Return value equals the number of points passed to upsert."""
    text = " ".join([f"word{i}" for i in range(300)])
    mock_client = AsyncMock()

    async def fake_embed(texts, **kwargs):
        return [[0.2] * 768 for _ in texts]

    with patch("app.rag.ingest.embed_text", side_effect=fake_embed), \
         patch("app.rag.ingest.get_qdrant", return_value=mock_client):
        from app.rag.ingest import ingest_document
        count = await ingest_document(text, "doc-count", "url", [])

    # Verify the return matches the actual points upserted
    points = mock_client.upsert.call_args.kwargs.get("points", [])
    assert count == len(points)


# ---------------------------------------------------------------------------
# retrieve tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_retrieve_calls_embed():
    """retrieve() calls embed_text with the query string."""
    mock_client = AsyncMock()
    mock_client.search = AsyncMock(return_value=[])

    embed_mock = AsyncMock(return_value=[[0.1] * 768])

    with patch("app.rag.retriever.embed_text", new=embed_mock), \
         patch("app.rag.retriever.get_qdrant", return_value=mock_client):
        from app.rag.retriever import retrieve
        results = await retrieve("test query")

    embed_mock.assert_called_once_with(["test query"])
    assert results == []


@pytest.mark.asyncio
async def test_retrieve_returns_results():
    """retrieve() maps a Qdrant hit with score 0.9 to confidence_tier='high'."""
    hit = MagicMock()
    hit.score = 0.9
    hit.payload = {
        "text": "Sample content",
        "document_id": "doc-1",
        "source_type": "url",
        "tags": ["health"],
    }

    mock_client = AsyncMock()
    mock_client.search = AsyncMock(return_value=[hit])

    with patch("app.rag.retriever.embed_text", new=AsyncMock(return_value=[[0.1] * 768])), \
         patch("app.rag.retriever.get_qdrant", return_value=mock_client):
        from app.rag.retriever import retrieve
        results = await retrieve("query")

    assert len(results) == 1
    assert results[0].confidence_tier == "high"
    assert results[0].text == "Sample content"
    assert results[0].score == 0.9


@pytest.mark.asyncio
async def test_retrieve_maps_all_tiers():
    """Scores 0.9, 0.7, 0.5 map to high, medium, low respectively."""
    def _hit(score):
        h = MagicMock()
        h.score = score
        h.payload = {
            "text": f"text at {score}",
            "document_id": "d",
            "source_type": "url",
            "tags": [],
        }
        return h

    hits = [_hit(0.9), _hit(0.7), _hit(0.5)]
    mock_client = AsyncMock()
    mock_client.search = AsyncMock(return_value=hits)

    with patch("app.rag.retriever.embed_text", new=AsyncMock(return_value=[[0.1] * 768])), \
         patch("app.rag.retriever.get_qdrant", return_value=mock_client):
        from app.rag.retriever import retrieve
        results = await retrieve("query")

    assert results[0].confidence_tier == "high"
    assert results[1].confidence_tier == "medium"
    assert results[2].confidence_tier == "low"
