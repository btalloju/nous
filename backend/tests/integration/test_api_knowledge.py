"""
Integration tests for /api/knowledge endpoints.
"""
import uuid
import pytest
from unittest.mock import patch, AsyncMock, MagicMock

from app.db.models import KnowledgeDocument


def _make_doc(**kwargs) -> KnowledgeDocument:
    return KnowledgeDocument(
        id=kwargs.get("id", str(uuid.uuid4())),
        title=kwargs.get("title", "Test Doc"),
        source_type=kwargs.get("source_type", "url"),
        source_ref=kwargs.get("source_ref", "http://example.com"),
        status=kwargs.get("status", "pending"),
        tags=kwargs.get("tags", []),
    )


def test_list_knowledge_empty(test_client, auth_headers):
    """GET /api/knowledge returns an empty list on a fresh DB."""
    resp = test_client.get("/api/knowledge", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json() == []


def test_upload_url(test_client, auth_headers):
    """POST /api/knowledge with source_type=url creates a document row."""
    with patch("app.api.knowledge.process_document", new=AsyncMock()), \
         patch("app.rag.parsers.url.parse_url", return_value="some content"):
        resp = test_client.post(
            "/api/knowledge",
            data={
                "source_type": "url",
                "title": "My URL",
                "url": "http://example.com",
                "tags": "",
            },
            headers=auth_headers,
        )
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert data["status"] in ("pending", "processing", "ready")


def test_upload_creates_db_row(test_client, auth_headers):
    """After a URL upload, GET /api/knowledge shows exactly 1 document."""
    with patch("app.api.knowledge.process_document", new=AsyncMock()), \
         patch("app.rag.parsers.url.parse_url", return_value="content"):
        test_client.post(
            "/api/knowledge",
            data={
                "source_type": "url",
                "title": "Test",
                "url": "http://example.com",
                "tags": "",
            },
            headers=auth_headers,
        )

    resp = test_client.get("/api/knowledge", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


@pytest.mark.asyncio
async def test_delete_knowledge_success(test_client, test_db, auth_headers):
    """DELETE /api/knowledge/{id} removes the document; GET returns empty list."""
    doc = _make_doc()
    test_db.add(doc)
    await test_db.commit()

    resp = test_client.delete(f"/api/knowledge/{doc.id}", headers=auth_headers)
    assert resp.status_code == 204

    list_resp = test_client.get("/api/knowledge", headers=auth_headers)
    assert list_resp.json() == []


def test_delete_knowledge_not_found(test_client, auth_headers):
    """DELETE /api/knowledge/{bad-id} returns 404."""
    resp = test_client.delete("/api/knowledge/bad-id", headers=auth_headers)
    assert resp.status_code == 404
