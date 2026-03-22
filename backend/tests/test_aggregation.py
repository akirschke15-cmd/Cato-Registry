"""Tests for Task 008: Aggregation API endpoints.

Uses unittest.mock.patch to stub the service layer so these tests remain
independent of PostgreSQL-specific column types (UUID, ARRAY, JSONB) that
are incompatible with the SQLite in-memory fixture.

Covers:
    GET  /workstreams/{id}/health  – authenticated, returns breakdown
    POST /workstreams/refresh-health – admin-only batch refresh
"""

from typing import Any
from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app

DEV_LOGIN_URL = "/api/v1/auth/dev-login"

_WS_ID = uuid4()
HEALTH_URL = f"/api/v1/workstreams/{_WS_ID}/health"
REFRESH_URL = "/api/v1/workstreams/refresh-health"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_breakdown(**overrides: Any) -> dict:
    """Return a dict matching the shape returned by aggregate_workstream_status."""
    base = {
        "workstream_id": str(_WS_ID),
        "workstream_name": "Agent Design",
        "workstream_status": "active",
        "latest_summary": "Progress is on track",
        "progress_pct": 75.0,
        "active_blocker_count": 0,
        "active_risk_count": 1,
        "has_critical_risk": False,
        "days_remaining_pct": 40.0,
        "health_score": 0.925,
        "health_color": "green",
    }
    base.update(overrides)
    return base


def _login_as(client: TestClient, role: str = "viewer") -> None:
    """Perform a dev-login and persist the auth cookie on *client*."""
    payload = {
        "sso_id": f"USR-{role}",
        "email": f"{role}@swa.com",
        "name": f"Test {role.title()}",
        "role": role,
    }
    resp = client.post(DEV_LOGIN_URL, json=payload)
    assert resp.status_code == 200, resp.text


# ---------------------------------------------------------------------------
# GET /workstreams/{id}/health
# ---------------------------------------------------------------------------


def test_health_endpoint_returns_breakdown(client: TestClient) -> None:
    """Authenticated request returns the health breakdown envelope."""
    _login_as(client, "viewer")
    breakdown = _make_breakdown()

    with patch(
        "app.api.aggregation.status_aggregator.aggregate_workstream_status",
        return_value=breakdown,
    ):
        resp = client.get(HEALTH_URL)

    assert resp.status_code == 200
    body = resp.json()
    assert "data" in body
    data = body["data"]

    assert data["workstream_id"] == str(_WS_ID)
    assert data["workstream_name"] == "Agent Design"
    assert data["health_color"] == "green"
    assert data["health_score"] == pytest.approx(0.925)
    assert data["active_risk_count"] == 1
    assert data["progress_pct"] == pytest.approx(75.0)


def test_health_endpoint_requires_auth(client: TestClient) -> None:
    """Unauthenticated request to the health endpoint returns 401."""
    client.cookies.clear()
    resp = client.get(HEALTH_URL)
    assert resp.status_code == 401


def test_health_endpoint_forwards_404_from_service(client: TestClient) -> None:
    """When the workstream does not exist the service 404 propagates cleanly."""
    from fastapi import HTTPException, status as http_status

    _login_as(client, "viewer")

    with patch(
        "app.api.aggregation.status_aggregator.aggregate_workstream_status",
        side_effect=HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Workstream not found"},
        ),
    ):
        resp = client.get(f"/api/v1/workstreams/{uuid4()}/health")

    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "NOT_FOUND"


def test_health_endpoint_returns_red_breakdown(client: TestClient) -> None:
    """Health endpoint correctly surfaces a RED health colour."""
    _login_as(client, "lead")
    breakdown = _make_breakdown(
        health_color="red",
        health_score=0.0,
        progress_pct=5.0,
        active_risk_count=3,
        has_critical_risk=True,
        active_blocker_count=2,
        days_remaining_pct=0.0,
    )

    with patch(
        "app.api.aggregation.status_aggregator.aggregate_workstream_status",
        return_value=breakdown,
    ):
        resp = client.get(HEALTH_URL)

    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["health_color"] == "red"
    assert data["has_critical_risk"] is True
    assert data["active_blocker_count"] == 2


# ---------------------------------------------------------------------------
# POST /workstreams/refresh-health
# ---------------------------------------------------------------------------


def test_refresh_health_requires_admin(client: TestClient) -> None:
    """Non-admin users must receive 403 on the refresh endpoint."""
    for role in ("viewer", "lead"):
        _login_as(client, role)
        with patch(
            "app.api.aggregation.status_aggregator.refresh_all_health_scores",
            return_value={"updated": 5, "breakdown": {"green": 3, "yellow": 2, "red": 0}},
        ):
            resp = client.post(REFRESH_URL)
        assert resp.status_code == 403, f"Expected 403 for role={role}, got {resp.status_code}"


def test_refresh_health_succeeds_for_admin(client: TestClient) -> None:
    """Admin users can trigger the batch health refresh and get a summary."""
    _login_as(client, "admin")
    mock_result = {"updated": 5, "breakdown": {"green": 3, "yellow": 1, "red": 1}}

    with patch(
        "app.api.aggregation.status_aggregator.refresh_all_health_scores",
        return_value=mock_result,
    ):
        resp = client.post(REFRESH_URL)

    assert resp.status_code == 200
    body = resp.json()
    assert "data" in body
    data = body["data"]
    assert data["updated"] == 5
    assert data["breakdown"]["green"] == 3
    assert data["breakdown"]["red"] == 1


def test_refresh_health_returns_zero_when_no_workstreams(client: TestClient) -> None:
    """Refresh with no active workstreams returns a zero-count summary."""
    _login_as(client, "admin")
    mock_result = {"updated": 0, "breakdown": {"green": 0, "yellow": 0, "red": 0}}

    with patch(
        "app.api.aggregation.status_aggregator.refresh_all_health_scores",
        return_value=mock_result,
    ):
        resp = client.post(REFRESH_URL)

    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["updated"] == 0
    assert sum(data["breakdown"].values()) == 0
