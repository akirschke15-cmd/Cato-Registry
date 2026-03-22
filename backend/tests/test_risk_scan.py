"""Tests for Task 009: Risk Scan API endpoints.

Uses mock patches on the service layer so tests remain independent of
PostgreSQL-specific column types. The HTTP contract is verified:
correct status codes, response shapes, and authorization enforcement.

Endpoints under test:
    POST /workstreams/{id}/scan-risks   – single workstream (lead or admin)
    POST /workstreams/scan-all-risks    – all workstreams (admin only)
"""

from datetime import datetime, timezone
from typing import Any
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app

DEV_LOGIN_URL = "/api/v1/auth/dev-login"

_NOW = datetime.now(tz=timezone.utc)
_WS_ID = uuid4()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _login_as(client: TestClient, role: str = "admin") -> None:
    payload = {
        "sso_id": f"USR-{role}",
        "email": f"{role}@swa.com",
        "name": f"Test {role.title()}",
        "role": role,
    }
    resp = client.post(DEV_LOGIN_URL, json=payload)
    assert resp.status_code == 200, resp.text


def _make_mock_flag(**overrides: Any) -> MagicMock:
    """Return a MagicMock that behaves like a RiskFlag ORM row."""
    flag = MagicMock()
    flag.id = uuid4()
    flag.workstream_id = _WS_ID
    flag.risk_type = "schedule_delay"
    flag.severity = "high"
    flag.title = "Behind schedule"
    flag.description = "Workstream is behind schedule."
    flag.mitigation_plan = None
    flag.is_active = True
    flag.detected_by = "ai_detection"
    flag.flagged_by_id = None
    flag.created_at = _NOW
    flag.resolved_at = None
    for key, value in overrides.items():
        setattr(flag, key, value)
    return flag


# ---------------------------------------------------------------------------
# POST /workstreams/{id}/scan-risks
# ---------------------------------------------------------------------------


def test_scan_workstream_returns_detected_risks(client: TestClient) -> None:
    """POST /workstreams/{id}/scan-risks returns newly created risk flags."""
    _login_as(client, "lead")

    mock_flag = _make_mock_flag()
    detected = [
        {
            "risk_type": "schedule_delay",
            "severity": "high",
            "title": "Behind schedule",
            "description": "40% done but 60% of time elapsed.",
        }
    ]

    with (
        patch(
            "app.api.risk_scan.risk_service.scan_workstream_risks",
            return_value=detected,
        ),
        patch(
            "app.api.risk_scan.risk_service.auto_create_risks",
            return_value=[mock_flag],
        ),
    ):
        resp = client.post(f"/api/v1/workstreams/{_WS_ID}/scan-risks")

    assert resp.status_code == 200
    body = resp.json()
    assert "data" in body
    assert "meta" in body
    assert body["meta"]["detected"] == 1
    assert body["meta"]["created"] == 1
    assert len(body["data"]) == 1
    assert body["data"][0]["title"] == "Behind schedule"
    assert body["data"][0]["severity"] == "high"


def test_scan_workstream_returns_empty_when_no_new_risks(client: TestClient) -> None:
    """POST /workstreams/{id}/scan-risks returns empty list when no new flags created."""
    _login_as(client, "lead")

    with (
        patch(
            "app.api.risk_scan.risk_service.scan_workstream_risks",
            return_value=[],
        ),
        patch(
            "app.api.risk_scan.risk_service.auto_create_risks",
            return_value=[],
        ),
    ):
        resp = client.post(f"/api/v1/workstreams/{_WS_ID}/scan-risks")

    assert resp.status_code == 200
    body = resp.json()
    assert body["data"] == []
    assert body["meta"]["detected"] == 0
    assert body["meta"]["created"] == 0


def test_scan_workstream_requires_lead_or_admin(client: TestClient) -> None:
    """POST /workstreams/{id}/scan-risks returns 403 for viewer-role users."""
    _login_as(client, "viewer")
    resp = client.post(f"/api/v1/workstreams/{_WS_ID}/scan-risks")
    assert resp.status_code == 403
    assert resp.json()["detail"]["code"] == "FORBIDDEN"


def test_scan_workstream_requires_auth(client: TestClient) -> None:
    """POST /workstreams/{id}/scan-risks returns 401 when no JWT is present."""
    client.cookies.clear()
    resp = client.post(f"/api/v1/workstreams/{_WS_ID}/scan-risks")
    assert resp.status_code == 401


def test_scan_workstream_lead_role_allowed(client: TestClient) -> None:
    """POST /workstreams/{id}/scan-risks must succeed for lead role."""
    _login_as(client, "lead")

    with (
        patch(
            "app.api.risk_scan.risk_service.scan_workstream_risks",
            return_value=[],
        ),
        patch(
            "app.api.risk_scan.risk_service.auto_create_risks",
            return_value=[],
        ),
    ):
        resp = client.post(f"/api/v1/workstreams/{_WS_ID}/scan-risks")

    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# POST /workstreams/scan-all-risks
# ---------------------------------------------------------------------------


def test_scan_all_requires_admin(client: TestClient) -> None:
    """POST /workstreams/scan-all-risks returns 403 for lead-role users."""
    _login_as(client, "lead")
    resp = client.post("/api/v1/workstreams/scan-all-risks")
    assert resp.status_code == 403
    assert resp.json()["detail"]["code"] == "FORBIDDEN"


def test_scan_all_requires_admin_not_viewer(client: TestClient) -> None:
    """POST /workstreams/scan-all-risks returns 403 for viewer-role users."""
    _login_as(client, "viewer")
    resp = client.post("/api/v1/workstreams/scan-all-risks")
    assert resp.status_code == 403


def test_scan_all_requires_auth(client: TestClient) -> None:
    """POST /workstreams/scan-all-risks returns 401 when unauthenticated."""
    client.cookies.clear()
    resp = client.post("/api/v1/workstreams/scan-all-risks")
    assert resp.status_code == 401


def test_scan_all_admin_returns_summary(client: TestClient) -> None:
    """POST /workstreams/scan-all-risks returns per-workstream summary for admin."""
    _login_as(client, "admin")

    ws_id = str(uuid4())
    mock_flag = _make_mock_flag(workstream_id=ws_id)

    detected_by_ws = {ws_id: [{"risk_type": "schedule_delay", "severity": "high", "title": "Behind schedule", "description": "..."}]}

    with (
        patch(
            "app.api.risk_scan.risk_service.scan_all_workstreams",
            return_value=detected_by_ws,
        ),
        patch(
            "app.api.risk_scan.risk_service.auto_create_risks",
            return_value=[mock_flag],
        ),
    ):
        resp = client.post("/api/v1/workstreams/scan-all-risks")

    assert resp.status_code == 200
    body = resp.json()
    assert "data" in body
    assert "meta" in body
    assert body["meta"]["workstreams_scanned"] == 1
    assert body["meta"]["total_created"] == 1
    assert ws_id in body["data"]
    assert body["data"][ws_id]["detected"] == 1
    assert body["data"][ws_id]["created"] == 1


def test_scan_all_empty_when_no_workstreams(client: TestClient) -> None:
    """POST /workstreams/scan-all-risks returns zero totals when no workstreams exist."""
    _login_as(client, "admin")

    with (
        patch(
            "app.api.risk_scan.risk_service.scan_all_workstreams",
            return_value={},
        ),
    ):
        resp = client.post("/api/v1/workstreams/scan-all-risks")

    assert resp.status_code == 200
    body = resp.json()
    assert body["meta"]["workstreams_scanned"] == 0
    assert body["meta"]["total_created"] == 0
    assert body["data"] == {}
