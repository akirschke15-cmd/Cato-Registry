"""Tests for Task 007: StatusEntry API endpoints.

Uses mock patches on the service and ORM layers so tests remain independent
of PostgreSQL-specific column types (ARRAY, UUID) that are not supported by
the SQLite in-memory fixture.
"""

from datetime import datetime, timezone
from typing import Any
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException, status as http_status
from fastapi.testclient import TestClient

from app.main import app
from app.middleware.auth import COOKIE_NAME

DEV_LOGIN_URL = "/api/v1/auth/dev-login"

_NOW = datetime.now(tz=timezone.utc)
_WS_ID = uuid4()
_ENTRY_ID = uuid4()
_USER_ID = uuid4()

STATUS_ENTRIES_URL = f"/api/v1/workstreams/{_WS_ID}/status-entries"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_mock_workstream() -> MagicMock:
    mock = MagicMock()
    mock.id = _WS_ID
    mock.name = "Agent Design"
    return mock


def _make_mock_entry(**overrides: Any) -> MagicMock:
    mock = MagicMock()
    mock.id = _ENTRY_ID
    mock.workstream_id = _WS_ID
    mock.summary = "Weekly status update"
    mock.details = "All tasks on track"
    mock.status_at = "active"
    mock.progress_percentage = 60
    mock.blockers = []
    mock.next_steps = ["Complete integration tests"]
    mock.created_by_id = _USER_ID
    mock.created_at = _NOW
    for key, value in overrides.items():
        setattr(mock, key, value)
    return mock


def _login_as(client: TestClient, role: str = "lead") -> None:
    payload = {
        "sso_id": f"USR-{role}",
        "email": f"{role}@swa.com",
        "name": f"Test {role.title()}",
        "role": role,
    }
    resp = client.post(DEV_LOGIN_URL, json=payload)
    assert resp.status_code == 200, resp.text


# ---------------------------------------------------------------------------
# List status entries
# ---------------------------------------------------------------------------


def test_list_status_entries_returns_empty(client: TestClient) -> None:
    """GET /workstreams/{id}/status-entries returns empty list when none exist."""
    _login_as(client, "viewer")

    mock_ws = _make_mock_workstream()

    with (
        patch(
            "app.api.status_entries.workstream_service.get_workstream",
            return_value=mock_ws,
        ),
        patch("app.api.status_entries.Session") as _mock_session,
    ):
        # Patch the db dependency to return a mock session that returns empty results.
        mock_db = MagicMock()
        mock_db.scalar.return_value = 0
        mock_db.scalars.return_value.all.return_value = []

        from app.db.database import get_db
        app.dependency_overrides[get_db] = lambda: mock_db

        resp = client.get(STATUS_ENTRIES_URL)

        app.dependency_overrides.pop(get_db, None)

    assert resp.status_code == 200
    body = resp.json()
    assert body["data"] == []
    assert body["meta"]["total"] == 0


def test_list_status_entries_returns_items(client: TestClient) -> None:
    """GET /workstreams/{id}/status-entries returns serialized entries."""
    _login_as(client, "viewer")

    mock_ws = _make_mock_workstream()
    mock_entry = _make_mock_entry()

    mock_db = MagicMock()
    mock_db.scalar.return_value = 1
    mock_db.scalars.return_value.all.return_value = [mock_entry]

    from app.db.database import get_db

    with patch(
        "app.api.status_entries.workstream_service.get_workstream",
        return_value=mock_ws,
    ):
        app.dependency_overrides[get_db] = lambda: mock_db
        resp = client.get(STATUS_ENTRIES_URL)
        app.dependency_overrides.pop(get_db, None)

    assert resp.status_code == 200
    body = resp.json()
    assert body["meta"]["total"] == 1
    assert len(body["data"]) == 1
    assert body["data"][0]["summary"] == "Weekly status update"
    assert body["data"][0]["progress_percentage"] == 60


def test_list_status_entries_requires_auth(client: TestClient) -> None:
    """GET /workstreams/{id}/status-entries returns 401 without token."""
    client.cookies.clear()
    resp = client.get(STATUS_ENTRIES_URL)
    assert resp.status_code == 401


def test_list_status_entries_404_on_missing_workstream(client: TestClient) -> None:
    """GET /workstreams/{id}/status-entries returns 404 when workstream absent."""
    _login_as(client, "viewer")

    with patch(
        "app.api.status_entries.workstream_service.get_workstream",
        side_effect=HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Workstream not found"},
        ),
    ):
        resp = client.get(STATUS_ENTRIES_URL)

    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Create status entry
# ---------------------------------------------------------------------------


def test_create_status_entry_as_lead(client: TestClient) -> None:
    """POST /workstreams/{id}/status-entries succeeds for lead-role users."""
    _login_as(client, "lead")

    mock_ws = _make_mock_workstream()
    mock_entry = _make_mock_entry()
    mock_db = MagicMock()
    mock_db.refresh.side_effect = lambda obj: None

    from app.db.database import get_db

    with patch(
        "app.api.status_entries.workstream_service.get_workstream",
        return_value=mock_ws,
    ):
        app.dependency_overrides[get_db] = lambda: mock_db

        # Intercept StatusEntry constructor to return our controlled mock.
        with patch("app.api.status_entries.StatusEntry", return_value=mock_entry):
            resp = client.post(
                STATUS_ENTRIES_URL,
                json={
                    "summary": "Weekly status update",
                    "progress_percentage": 60,
                    "next_steps": ["Complete integration tests"],
                },
            )

        app.dependency_overrides.pop(get_db, None)

    assert resp.status_code == 201
    body = resp.json()
    assert body["data"]["summary"] == "Weekly status update"
    assert body["data"]["progress_percentage"] == 60


def test_create_status_entry_forbidden_for_viewer(client: TestClient) -> None:
    """POST /workstreams/{id}/status-entries returns 403 for viewer-role users."""
    _login_as(client, "viewer")

    resp = client.post(
        STATUS_ENTRIES_URL,
        json={"summary": "Unauthorized update", "progress_percentage": 10},
    )

    assert resp.status_code == 403


def test_create_status_entry_validates_progress_percentage(client: TestClient) -> None:
    """POST /workstreams/{id}/status-entries returns 422 when progress > 100."""
    _login_as(client, "lead")

    resp = client.post(
        STATUS_ENTRIES_URL,
        json={"summary": "Bad update", "progress_percentage": 150},
    )

    assert resp.status_code == 422


def test_create_status_entry_validates_summary_required(client: TestClient) -> None:
    """POST /workstreams/{id}/status-entries returns 422 when summary is missing."""
    _login_as(client, "lead")

    resp = client.post(
        STATUS_ENTRIES_URL,
        json={"progress_percentage": 50},
    )

    assert resp.status_code == 422
