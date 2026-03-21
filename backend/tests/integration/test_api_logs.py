"""
Integration tests for GET /api/logs.
Logs are written only via tool handlers, so these tests exercise read paths
and use direct DB insertion for setup.
"""
import uuid
import pytest
from sqlalchemy import text

from app.db.models import TrackingLog


def _make_log(log_type: str, notes: str = "test") -> TrackingLog:
    return TrackingLog(
        id=str(uuid.uuid4()),
        log_type=log_type,
        notes=notes,
    )


def test_list_logs_empty(test_client, auth_headers):
    """GET /api/logs on a fresh DB returns an empty list."""
    resp = test_client.get("/api/logs", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_list_logs_filter(test_client, test_db, auth_headers):
    """?log_type=meal returns only meal logs."""
    test_db.add(_make_log("meal", "Had salad"))
    test_db.add(_make_log("symptom", "Bloating"))
    await test_db.commit()

    resp = test_client.get("/api/logs?log_type=meal", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["log_type"] == "meal"


@pytest.mark.asyncio
async def test_list_logs_limit(test_client, test_db, auth_headers):
    """?limit=3 returns at most 3 logs even when 5 exist."""
    for i in range(5):
        test_db.add(_make_log("meal", f"meal {i}"))
    await test_db.commit()

    resp = test_client.get("/api/logs?limit=3", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 3
