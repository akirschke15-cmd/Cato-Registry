"""Tests for Task 007: Workstream API endpoints.

Uses a mock service layer via unittest.mock.patch so these tests remain
independent of PostgreSQL-specific column types that are incompatible with
the SQLite in-memory fixture used for unit testing.

The tests verify the HTTP contract: correct status codes, response shapes,
and authorization enforcement. Database-level behavior is covered by the
service unit tests and future integration tests.
"""

from datetime import datetime, timezone
from typing import Any
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.middleware.auth import COOKIE_NAME

DEV_LOGIN_URL = "/api/v1/auth/dev-login"
WORKSTREAMS_URL = "/api/v1/workstreams"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_NOW = datetime.now(tz=timezone.utc)
_WS_ID = uuid4()
_OWNER_ID = uuid4()


def _make_workstream_dict(**overrides: Any) -> dict:
    """Return a dict that matches WorkstreamResponse field set."""
    base = {
        "id": _WS_ID,
        "name": "Agent Design",
        "description": "Designs the Waypoint agents",
        "owner_id": _OWNER_ID,
        "status": "active",
        "phase": "Phase 1",
        "start_date": None,
        "target_completion_date": None,
        "actual_completion_date": None,
        "current_health": "green",
        "created_at": _NOW,
        "updated_at": _NOW,
    }
    base.update(overrides)
    return base


def _make_mock_workstream(**overrides: Any) -> MagicMock:
    """Return a MagicMock that behaves like a Workstream ORM instance."""
    data = _make_workstream_dict(**overrides)
    mock = MagicMock()
    for key, value in data.items():
        setattr(mock, key, value)
    return mock


def _login_as(client: TestClient, role: str = "admin") -> None:
    """Perform a dev-login and set the cookie on *client*."""
    payload = {
        "sso_id": f"USR-{role}",
        "email": f"{role}@swa.com",
        "name": f"Test {role.title()}",
        "role": role,
    }
    resp = client.post(DEV_LOGIN_URL, json=payload)
    assert resp.status_code == 200, resp.text


# ---------------------------------------------------------------------------
# List workstreams
# ---------------------------------------------------------------------------


def test_list_workstreams_returns_empty_list(client: TestClient) -> None:
    """GET /workstreams must return an empty list when no workstreams exist."""
    _login_as(client, "viewer")

    with patch(
        "app.api.workstreams.workstream_service.list_workstreams",
        return_value=([], 0),
    ):
        resp = client.get(WORKSTREAMS_URL)

    assert resp.status_code == 200
    body = resp.json()
    assert body["data"] == []
    assert body["meta"]["total"] == 0
    assert body["meta"]["page"] == 1
    assert body["meta"]["limit"] == 20


def test_list_workstreams_returns_items(client: TestClient) -> None:
    """GET /workstreams must return serialized workstream objects."""
    _login_as(client, "viewer")
    mock_ws = _make_mock_workstream()

    with patch(
        "app.api.workstreams.workstream_service.list_workstreams",
        return_value=([mock_ws], 1),
    ):
        resp = client.get(WORKSTREAMS_URL)

    assert resp.status_code == 200
    body = resp.json()
    assert body["meta"]["total"] == 1
    assert len(body["data"]) == 1
    assert body["data"][0]["name"] == "Agent Design"
    assert body["data"][0]["status"] == "active"


def test_list_workstreams_requires_auth(client: TestClient) -> None:
    """GET /workstreams must return 401 when no JWT is present."""
    client.cookies.clear()
    resp = client.get(WORKSTREAMS_URL)
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Create workstream
# ---------------------------------------------------------------------------


def test_create_workstream_as_admin(client: TestClient) -> None:
    """POST /workstreams must succeed for admin users and return 201."""
    _login_as(client, "admin")
    mock_ws = _make_mock_workstream(name="Change Management")

    with patch(
        "app.api.workstreams.workstream_service.create_workstream",
        return_value=mock_ws,
    ):
        resp = client.post(
            WORKSTREAMS_URL,
            json={"name": "Change Management", "phase": "Phase 0"},
        )

    assert resp.status_code == 201
    body = resp.json()
    assert body["data"]["name"] == "Change Management"


def test_create_workstream_forbidden_for_viewer(client: TestClient) -> None:
    """POST /workstreams must return 403 for viewer-role users."""
    _login_as(client, "viewer")

    resp = client.post(
        WORKSTREAMS_URL,
        json={"name": "Governance Alignment", "phase": "Phase 0"},
    )

    assert resp.status_code == 403
    body = resp.json()
    assert body["detail"]["code"] == "FORBIDDEN"


def test_create_workstream_forbidden_for_lead(client: TestClient) -> None:
    """POST /workstreams must return 403 for lead-role users (admin-only)."""
    _login_as(client, "lead")

    resp = client.post(
        WORKSTREAMS_URL,
        json={"name": "Governance Alignment", "phase": "Phase 0"},
    )

    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# Get workstream by ID
# ---------------------------------------------------------------------------


def test_get_workstream_by_id(client: TestClient) -> None:
    """GET /workstreams/{id} must return the matching workstream."""
    _login_as(client, "viewer")
    mock_ws = _make_mock_workstream()

    with patch(
        "app.api.workstreams.workstream_service.get_workstream",
        return_value=mock_ws,
    ):
        resp = client.get(f"{WORKSTREAMS_URL}/{_WS_ID}")

    assert resp.status_code == 200
    body = resp.json()
    assert body["data"]["id"] == str(_WS_ID)
    assert body["data"]["name"] == "Agent Design"


def test_get_workstream_not_found(client: TestClient) -> None:
    """GET /workstreams/{id} must return 404 when the workstream does not exist."""
    from fastapi import HTTPException, status as http_status

    _login_as(client, "viewer")
    missing_id = uuid4()

    with patch(
        "app.api.workstreams.workstream_service.get_workstream",
        side_effect=HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Workstream not found"},
        ),
    ):
        resp = client.get(f"{WORKSTREAMS_URL}/{missing_id}")

    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "NOT_FOUND"


# ---------------------------------------------------------------------------
# Update workstream
# ---------------------------------------------------------------------------


def test_update_workstream_as_lead(client: TestClient) -> None:
    """PUT /workstreams/{id} must succeed for lead-role users."""
    _login_as(client, "lead")
    updated_ws = _make_mock_workstream(status="at_risk")

    with patch(
        "app.api.workstreams.workstream_service.update_workstream",
        return_value=updated_ws,
    ):
        resp = client.put(
            f"{WORKSTREAMS_URL}/{_WS_ID}",
            json={"status": "at_risk"},
        )

    assert resp.status_code == 200
    body = resp.json()
    assert body["data"]["status"] == "at_risk"


def test_update_workstream_forbidden_for_viewer(client: TestClient) -> None:
    """PUT /workstreams/{id} must return 403 for viewer-role users."""
    _login_as(client, "viewer")

    resp = client.put(
        f"{WORKSTREAMS_URL}/{_WS_ID}",
        json={"status": "at_risk"},
    )

    assert resp.status_code == 403
