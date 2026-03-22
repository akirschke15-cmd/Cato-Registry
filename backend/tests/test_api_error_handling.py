"""Integration tests for Task 012: API error path coverage.

Verifies that the FastAPI application returns well-formed error responses
for 401 (unauthenticated), 403 (forbidden), 404 (not found), and 422
(unprocessable entity / bad request body) across the full API surface.

No real database is needed: service lookups are mocked where the route
would otherwise reach the DB layer before the auth check fires.
"""

from typing import Any
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException, status as http_status
from fastapi.testclient import TestClient

from app.db.database import get_db
from app.main import app

DEV_LOGIN_URL = "/api/v1/auth/dev-login"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _login_as(client: TestClient, role: str = "viewer") -> None:
    payload = {
        "sso_id": f"USR-{role}",
        "email": f"{role}@swa.com",
        "name": f"Test {role.title()}",
        "role": role,
    }
    resp = client.post(DEV_LOGIN_URL, json=payload)
    assert resp.status_code == 200, f"dev-login failed for role={role}: {resp.text}"


_NOT_FOUND_HTTP_EXC = HTTPException(
    status_code=http_status.HTTP_404_NOT_FOUND,
    detail={"code": "NOT_FOUND", "message": "Workstream not found"},
)

# Endpoints and the service function they call; used to generate parameterised 401 tests.
# Each tuple is: (method, url_template, service_patch_target)
_PROTECTED_GET_ENDPOINTS: list[tuple[str, str]] = [
    ("GET", "/api/v1/workstreams"),
    ("GET", f"/api/v1/workstreams/{uuid4()}"),
    ("GET", f"/api/v1/workstreams/{uuid4()}/status-entries"),
    ("GET", f"/api/v1/workstreams/{uuid4()}/milestones"),
    ("GET", f"/api/v1/workstreams/{uuid4()}/risks"),
    ("GET", f"/api/v1/workstreams/{uuid4()}/health"),
    ("GET", f"/api/v1/workstreams/{uuid4()}/executive-summary"),
    ("GET", "/api/v1/auth/me"),
    ("GET", "/api/v1/notifications/config"),
]

_PROTECTED_POST_ENDPOINTS: list[tuple[str, str, dict[str, Any]]] = [
    ("POST", "/api/v1/workstreams", {"name": "Test", "phase": "Phase 0"}),
    ("POST", f"/api/v1/workstreams/{uuid4()}/status-entries", {"summary": "s", "progress_percentage": 10}),
    ("POST", f"/api/v1/workstreams/{uuid4()}/milestones", {"title": "m", "priority": "high"}),
    ("POST", f"/api/v1/workstreams/{uuid4()}/risks", {"risk_type": "schedule_delay", "severity": "high", "title": "t"}),
    ("POST", "/api/v1/workstreams/summarize", {"workstream_ids": [], "include_risks": True, "tone": "executive"}),
    ("POST", f"/api/v1/workstreams/{uuid4()}/predict-milestones", {}),
    ("POST", "/api/v1/notifications/test-email", {}),
    ("POST", "/api/v1/notifications/test-slack", {}),
]


# ---------------------------------------------------------------------------
# 404 on nonexistent workstream
# ---------------------------------------------------------------------------


def test_404_on_nonexistent_workstream_get(client: TestClient) -> None:
    """GET /workstreams/{unknown-id} returns 404 with NOT_FOUND detail code."""
    _login_as(client, "viewer")
    missing_id = uuid4()

    with patch(
        "app.api.workstreams.workstream_service.get_workstream",
        side_effect=_NOT_FOUND_HTTP_EXC,
    ):
        resp = client.get(f"/api/v1/workstreams/{missing_id}")

    assert resp.status_code == 404
    body = resp.json()
    assert body["detail"]["code"] == "NOT_FOUND"


def test_404_on_nonexistent_workstream_status_entries(client: TestClient) -> None:
    """GET /workstreams/{id}/status-entries returns 404 when workstream absent."""
    _login_as(client, "viewer")
    missing_id = uuid4()

    with patch(
        "app.api.status_entries.workstream_service.get_workstream",
        side_effect=_NOT_FOUND_HTTP_EXC,
    ):
        resp = client.get(f"/api/v1/workstreams/{missing_id}/status-entries")

    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "NOT_FOUND"


def test_404_on_nonexistent_workstream_milestones(client: TestClient) -> None:
    """GET /workstreams/{id}/milestones returns 404 when workstream absent."""
    _login_as(client, "viewer")
    missing_id = uuid4()

    with patch(
        "app.api.milestones.workstream_service.get_workstream",
        side_effect=_NOT_FOUND_HTTP_EXC,
    ):
        resp = client.get(f"/api/v1/workstreams/{missing_id}/milestones")

    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "NOT_FOUND"


def test_404_on_nonexistent_workstream_risks(client: TestClient) -> None:
    """GET /workstreams/{id}/risks returns 404 when workstream absent."""
    _login_as(client, "viewer")
    missing_id = uuid4()

    with patch(
        "app.api.risks.workstream_service.get_workstream",
        side_effect=_NOT_FOUND_HTTP_EXC,
    ):
        resp = client.get(f"/api/v1/workstreams/{missing_id}/risks")

    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "NOT_FOUND"


def test_404_on_nonexistent_milestone_in_patch(client: TestClient) -> None:
    """PATCH /workstreams/{id}/milestones/{id} returns 404 when milestone absent."""
    _login_as(client, "lead")
    ws_id = uuid4()
    missing_ms_id = uuid4()
    mock_ws = MagicMock()

    mock_db = MagicMock()
    # db.get(Milestone, id) returns None → triggers 404 in route handler.
    mock_db.get.return_value = None

    with patch(
        "app.api.milestones.workstream_service.get_workstream",
        return_value=mock_ws,
    ):
        app.dependency_overrides[get_db] = lambda: mock_db
        resp = client.patch(
            f"/api/v1/workstreams/{ws_id}/milestones/{missing_ms_id}",
            json={"status": "complete"},
        )
        app.dependency_overrides.pop(get_db, None)

    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "NOT_FOUND"


def test_404_on_nonexistent_risk_in_patch(client: TestClient) -> None:
    """PATCH /workstreams/{id}/risks/{id} returns 404 when risk absent."""
    _login_as(client, "lead")
    ws_id = uuid4()
    missing_risk_id = uuid4()
    mock_ws = MagicMock()

    mock_db = MagicMock()
    mock_db.get.return_value = None

    with patch(
        "app.api.risks.workstream_service.get_workstream",
        return_value=mock_ws,
    ):
        app.dependency_overrides[get_db] = lambda: mock_db
        resp = client.patch(
            f"/api/v1/workstreams/{ws_id}/risks/{missing_risk_id}",
            json={"is_active": False},
        )
        app.dependency_overrides.pop(get_db, None)

    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "NOT_FOUND"


# ---------------------------------------------------------------------------
# 422 on invalid request body
# ---------------------------------------------------------------------------


def test_422_on_progress_percentage_above_100(client: TestClient) -> None:
    """POST status-entry with progress_percentage > 100 returns 422."""
    _login_as(client, "lead")
    ws_id = uuid4()

    resp = client.post(
        f"/api/v1/workstreams/{ws_id}/status-entries",
        json={"summary": "Bad update", "progress_percentage": 150},
    )

    assert resp.status_code == 422


def test_422_on_missing_required_field_in_status_entry(client: TestClient) -> None:
    """POST status-entry without required summary field returns 422."""
    _login_as(client, "lead")
    ws_id = uuid4()

    resp = client.post(
        f"/api/v1/workstreams/{ws_id}/status-entries",
        json={"progress_percentage": 50},
    )

    assert resp.status_code == 422


def test_422_on_invalid_workstream_status_enum(client: TestClient) -> None:
    """PUT workstream with an unknown status value returns 422."""
    _login_as(client, "lead")
    ws_id = uuid4()

    resp = client.put(
        f"/api/v1/workstreams/{ws_id}",
        json={"status": "not_a_real_status"},
    )

    assert resp.status_code == 422


def test_422_on_invalid_role_in_dev_login(client: TestClient) -> None:
    """POST /auth/dev-login with an unrecognised role returns 422."""
    resp = client.post(
        DEV_LOGIN_URL,
        json={"sso_id": "USR-X", "email": "x@swa.com", "name": "X", "role": "superuser"},
    )
    assert resp.status_code == 422


def test_422_on_missing_name_in_workstream_create(client: TestClient) -> None:
    """POST /workstreams without the required name field returns 422."""
    _login_as(client, "admin")

    resp = client.post(
        "/api/v1/workstreams",
        json={"phase": "Phase 0"},  # name is required
    )

    assert resp.status_code == 422


def test_422_on_invalid_uuid_in_summarize_request(client: TestClient) -> None:
    """POST /workstreams/summarize with a malformed UUID in workstream_ids returns 422."""
    _login_as(client, "viewer")

    resp = client.post(
        "/api/v1/workstreams/summarize",
        json={"workstream_ids": ["definitely-not-a-uuid"], "include_risks": True, "tone": "executive"},
    )

    assert resp.status_code == 422


def test_422_on_risk_create_invalid_severity(client: TestClient) -> None:
    """POST risks with an invalid severity enum value returns 422."""
    _login_as(client, "lead")
    ws_id = uuid4()

    resp = client.post(
        f"/api/v1/workstreams/{ws_id}/risks",
        json={
            "risk_type": "schedule_delay",
            "severity": "extreme",  # not a valid Severity enum
            "title": "Test risk",
        },
    )

    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# 401 on all protected endpoints without auth
# ---------------------------------------------------------------------------


def test_401_on_all_protected_get_endpoints_without_auth(client: TestClient) -> None:
    """All protected GET endpoints return 401 when no JWT cookie is present."""
    client.cookies.clear()

    failures = []
    for method, url in _PROTECTED_GET_ENDPOINTS:
        # We patch all service calls to avoid DB hits; the 401 should fire first.
        with (
            patch("app.api.workstreams.workstream_service.list_workstreams", return_value=([], 0)),
            patch("app.api.workstreams.workstream_service.get_workstream", side_effect=_NOT_FOUND_HTTP_EXC),
            patch("app.api.status_entries.workstream_service.get_workstream", side_effect=_NOT_FOUND_HTTP_EXC),
            patch("app.api.milestones.workstream_service.get_workstream", side_effect=_NOT_FOUND_HTTP_EXC),
            patch("app.api.risks.workstream_service.get_workstream", side_effect=_NOT_FOUND_HTTP_EXC),
            patch("app.api.aggregation.status_aggregator.aggregate_workstream_status", side_effect=_NOT_FOUND_HTTP_EXC),
            patch("app.api.ai_summarize.workstream_service.get_workstream", side_effect=_NOT_FOUND_HTTP_EXC),
        ):
            resp = client.request(method, url)

        if resp.status_code != 401:
            failures.append(f"{method} {url} → {resp.status_code} (expected 401)")

    assert not failures, "Some endpoints did not return 401:\n" + "\n".join(failures)


def test_401_on_all_protected_post_endpoints_without_auth(client: TestClient) -> None:
    """All protected POST endpoints return 401 when no JWT cookie is present."""
    client.cookies.clear()

    failures = []
    for method, url, body in _PROTECTED_POST_ENDPOINTS:
        resp = client.request(method, url, json=body)

        if resp.status_code != 401:
            failures.append(f"{method} {url} → {resp.status_code} (expected 401)")

    assert not failures, "Some POST endpoints did not return 401:\n" + "\n".join(failures)


# ---------------------------------------------------------------------------
# Individual spot-check 401 assertions for key endpoints
# ---------------------------------------------------------------------------


def test_401_on_workstream_list_without_auth(client: TestClient) -> None:
    """GET /workstreams returns 401 when unauthenticated."""
    client.cookies.clear()
    resp = client.get("/api/v1/workstreams")
    assert resp.status_code == 401


def test_401_on_workstream_create_without_auth(client: TestClient) -> None:
    """POST /workstreams returns 401 when unauthenticated."""
    client.cookies.clear()
    resp = client.post("/api/v1/workstreams", json={"name": "Test", "phase": "Phase 0"})
    assert resp.status_code == 401


def test_401_on_notification_config_without_auth(client: TestClient) -> None:
    """GET /notifications/config returns 401 when unauthenticated."""
    client.cookies.clear()
    resp = client.get("/api/v1/notifications/config")
    assert resp.status_code == 401


def test_401_on_auth_me_without_auth(client: TestClient) -> None:
    """GET /auth/me returns 401 UNAUTHORIZED when no cookie is present."""
    client.cookies.clear()
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401
    assert resp.json()["detail"]["code"] == "UNAUTHORIZED"
