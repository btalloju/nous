"""
End-to-end tests for the knowledge document upload and management pipeline.
"""
import uuid
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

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


def test_list_knowledge_empty_initially(test_client, auth_headers):
    """GET /api/knowledge returns an empty list on a fresh DB."""
    resp = test_client.get("/api/knowledge", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json() == []


def test_upload_url_creates_document(test_client, auth_headers):
    """POST /api/knowledge with URL details creates a document and GET shows 1."""
    with patch("app.api.knowledge.process_document", new=AsyncMock()), \
         patch("app.rag.parsers.url.parse_url", return_value="page content"):
        resp = test_client.post(
            "/api/knowledge",
            data={
                "source_type": "url",
                "title": "Test URL Doc",
                "url": "http://example.com",
                "tags": "",
            },
            headers=auth_headers,
        )
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data

    list_resp = test_client.get("/api/knowledge", headers=auth_headers)
    assert len(list_resp.json()) == 1


@pytest.mark.asyncio
async def test_delete_document(test_client, test_db, auth_headers):
    """DELETE /api/knowledge/{id} removes the document; GET shows 0."""
    doc = _make_doc()
    test_db.add(doc)
    await test_db.commit()

    del_resp = test_client.delete(f"/api/knowledge/{doc.id}", headers=auth_headers)
    assert del_resp.status_code == 204

    list_resp = test_client.get("/api/knowledge", headers=auth_headers)
    assert list_resp.json() == []


def test_upload_requires_auth(test_client):
    """POST /api/knowledge without auth is rejected."""
    resp = test_client.post(
        "/api/knowledge",
        data={
            "source_type": "url",
            "title": "Unauth Doc",
            "url": "http://example.com",
            "tags": "",
        },
    )
    assert resp.status_code in (401, 403)
