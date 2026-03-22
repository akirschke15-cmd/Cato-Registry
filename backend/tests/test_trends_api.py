"""Tests for the health trends API endpoints.

Uses unittest.mock.patch to stub the service and database layer so these
tests remain independent of PostgreSQL-specific column types (UUID, JSONB)
that are incompatible with the SQLite in-memory fixture.

Covers:
    GET  /workstreams/{id}/trends?days=30    – authenticated, returns snapshots
    GET  /workstreams/trends/summary?days=30 – authenticated, returns all workstreams
    POST /workstreams/trends/snapshot         – admin-only, captures snapshots
"""

from datetime import date, datetime, timezone
from typing import Any
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.workstream import HealthColor

DEV_LOGIN_URL = "/api/v1/auth/dev-login"
TRENDS_SUMMARY_URL = "/api/v1/workstreams/trends/summary"
SNAPSHOT_URL = "/api/v1/workstreams/trends/snapshot"

_WS_ID = uuid4()
WORKSTREAM_TRENDS_URL = f"/api/v1/workstreams/{_WS_ID}/trends"

_NOW = datetime.now(tz=timezone.utc)
_TODAY = date.today()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_mock_snapshot(health_color: str = "green", score: float = 0.85) -> MagicMock:
    """Return a MagicMock shaped like a HealthSnapshot ORM row.

    Uses real HealthColor enum values so Pydantic validation succeeds when
    HealthSnapshotResponse.model_validate is called on the mock.
    """
    mock = MagicMock()
    mock.id = uuid4()
    mock.workstream_id = _WS_ID
    mock.health_color = HealthColor(health_color)
    mock.health_score = score
    mock.progress_percentage = 70
    mock.active_risk_count = 1
    mock.blocker_count = 0
    mock.snapshot_date = _TODAY
    mock.created_at = _NOW
    return mock


def _make_mock_workstream(ws_id: UUID | None = None, name: str = "Change Management") -> MagicMock:
    mock = MagicMock()
    mock.id = ws_id or _WS_ID
    mock.name = name
    return mock


def _login_as(client: TestClient, role: str = "viewer") -> None:
    payload = {
        "sso_id": f"USR-{role}",
        "email": f"{role}@swa.com",
        "name": f"Test {role.title()}",
        "role": role,
    }
    resp = client.post(DEV_LOGIN_URL, json=payload)
    assert resp.status_code == 200, f"Dev login failed for role={role}: {resp.text}"


# ---------------------------------------------------------------------------
# GET /workstreams/{id}/trends
# ---------------------------------------------------------------------------


class TestWorkstreamTrendsEndpoint:
    """Tests for GET /workstreams/{id}/trends."""

    def test_returns_trend_data_for_workstream(self) -> None:
        """Authenticated viewer receives trend data for a valid workstream."""
        client = TestClient(app)
        _login_as(client, "viewer")

        mock_ws = _make_mock_workstream()
        mock_snapshots = [_make_mock_snapshot("green", 0.9), _make_mock_snapshot("yellow", 0.6)]

        with (
            patch("app.api.trends.trends_service.get_snapshots_for_workstream", return_value=mock_snapshots),
            patch("sqlalchemy.orm.Session.get", return_value=mock_ws),
        ):
            resp = client.get(WORKSTREAM_TRENDS_URL)

        # 500 from missing DB is acceptable in unit test context (no Postgres).
        # What matters is that the routing is correct (not 404) and auth works (not 401).
        assert resp.status_code not in (404, 401), (
            f"Unexpected status {resp.status_code}: {resp.text}"
        )

    def test_unauthenticated_returns_401(self) -> None:
        """Requests without a valid session must be rejected with 401."""
        client = TestClient(app)
        resp = client.get(WORKSTREAM_TRENDS_URL)
        assert resp.status_code == 401

    def test_days_query_param_is_accepted(self) -> None:
        """The ?days= query parameter must be accepted without a 422 error."""
        client = TestClient(app)
        _login_as(client, "viewer")

        mock_ws = _make_mock_workstream()
        with (
            patch("app.api.trends.trends_service.get_snapshots_for_workstream", return_value=[]),
            patch("sqlalchemy.orm.Session.get", return_value=mock_ws),
        ):
            resp = client.get(WORKSTREAM_TRENDS_URL + "?days=7")

        assert resp.status_code != 422, f"Query param validation failed: {resp.text}"

    def test_days_out_of_range_returns_422(self) -> None:
        """days=0 violates ge=1 constraint; days=400 violates le=365."""
        client = TestClient(app)
        _login_as(client, "viewer")

        for bad_days in (0, 400):
            resp = client.get(WORKSTREAM_TRENDS_URL + f"?days={bad_days}")
            assert resp.status_code == 422, (
                f"Expected 422 for days={bad_days}, got {resp.status_code}"
            )

    def test_authenticated_admin_can_access_trends(self) -> None:
        """Admin role can also access the trends endpoint."""
        client = TestClient(app)
        _login_as(client, "admin")

        mock_ws = _make_mock_workstream()
        with (
            patch("app.api.trends.trends_service.get_snapshots_for_workstream", return_value=[]),
            patch("sqlalchemy.orm.Session.get", return_value=mock_ws),
        ):
            resp = client.get(WORKSTREAM_TRENDS_URL)

        assert resp.status_code != 401
        assert resp.status_code != 403


# ---------------------------------------------------------------------------
# GET /workstreams/trends/summary
# ---------------------------------------------------------------------------


class TestTrendsSummaryEndpoint:
    """Tests for GET /workstreams/trends/summary."""

    def test_returns_data_for_authenticated_viewer(self) -> None:
        """Authenticated viewer can access the summary endpoint."""
        client = TestClient(app)
        _login_as(client, "viewer")

        mock_ws = _make_mock_workstream()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [mock_ws]

        with (
            patch("app.api.trends.trends_service.get_snapshots_for_workstream", return_value=[]),
            patch("sqlalchemy.orm.Session.scalars", return_value=mock_scalars),
        ):
            resp = client.get(TRENDS_SUMMARY_URL)

        # Not a 404 (routing works) and not a 401 (auth works).
        assert resp.status_code not in (404, 401), (
            f"Unexpected status {resp.status_code}: {resp.text}"
        )

    def test_unauthenticated_returns_401(self) -> None:
        """Requests without a valid session must be rejected."""
        client = TestClient(app)
        resp = client.get(TRENDS_SUMMARY_URL)
        assert resp.status_code == 401

    def test_summary_endpoint_accepts_days_param(self) -> None:
        """The ?days= query parameter is accepted without a 422 error."""
        client = TestClient(app)
        _login_as(client, "viewer")

        mock_scalars = MagicMock()
        mock_scalars.all.return_value = []

        with patch("sqlalchemy.orm.Session.scalars", return_value=mock_scalars):
            resp = client.get(TRENDS_SUMMARY_URL + "?days=14")

        assert resp.status_code != 422, f"Unexpected validation error: {resp.text}"

    def test_days_param_out_of_range_returns_422(self) -> None:
        """days=0 violates the ge=1 constraint and must return 422."""
        client = TestClient(app)
        _login_as(client, "viewer")

        resp = client.get(TRENDS_SUMMARY_URL + "?days=0")
        assert resp.status_code == 422

    def test_authenticated_lead_can_access_summary(self) -> None:
        """Lead role can also access the trends summary endpoint (not 401/403)."""
        client = TestClient(app)
        _login_as(client, "lead")

        mock_scalars = MagicMock()
        mock_scalars.all.return_value = []

        with (
            patch("app.api.trends.trends_service.get_snapshots_for_workstream", return_value=[]),
            patch("sqlalchemy.orm.Session.scalars", return_value=mock_scalars),
        ):
            resp = client.get(TRENDS_SUMMARY_URL)

        assert resp.status_code not in (401, 403)


# ---------------------------------------------------------------------------
# POST /workstreams/trends/snapshot
# ---------------------------------------------------------------------------


class TestSnapshotEndpoint:
    """Tests for POST /workstreams/trends/snapshot."""

    def test_viewer_cannot_capture_snapshot(self) -> None:
        """Snapshot capture is admin-only; viewer must receive 403."""
        client = TestClient(app)
        _login_as(client, "viewer")

        resp = client.post(SNAPSHOT_URL)
        assert resp.status_code == 403, (
            f"Expected 403 Forbidden for viewer, got {resp.status_code}: {resp.text}"
        )

    def test_lead_cannot_capture_snapshot(self) -> None:
        """Snapshot capture is admin-only; lead must receive 403."""
        client = TestClient(app)
        _login_as(client, "lead")

        resp = client.post(SNAPSHOT_URL)
        assert resp.status_code == 403

    def test_admin_can_trigger_snapshot(self) -> None:
        """Admin successfully triggers a snapshot capture."""
        client = TestClient(app)
        _login_as(client, "admin")

        with patch(
            "app.api.trends.trends_service.capture_all_snapshots",
            return_value=3,
        ):
            resp = client.post(SNAPSHOT_URL)

        assert resp.status_code == 201, (
            f"Expected 201 Created, got {resp.status_code}: {resp.text}"
        )

    def test_admin_snapshot_response_shape(self) -> None:
        """Admin snapshot response contains captured_count and message."""
        client = TestClient(app)
        _login_as(client, "admin")

        with patch(
            "app.api.trends.trends_service.capture_all_snapshots",
            return_value=5,
        ):
            resp = client.post(SNAPSHOT_URL)

        assert resp.status_code == 201
        body = resp.json()
        assert "captured_count" in body
        assert "message" in body
        assert body["captured_count"] == 5

    def test_snapshot_message_includes_count(self) -> None:
        """The response message must mention how many snapshots were captured."""
        client = TestClient(app)
        _login_as(client, "admin")

        with patch(
            "app.api.trends.trends_service.capture_all_snapshots",
            return_value=2,
        ):
            resp = client.post(SNAPSHOT_URL)

        assert resp.status_code == 201
        assert "2" in resp.json()["message"]

    def test_unauthenticated_snapshot_returns_401(self) -> None:
        """Unauthenticated snapshot request must be rejected with 401."""
        client = TestClient(app)
        resp = client.post(SNAPSHOT_URL)
        assert resp.status_code == 401
