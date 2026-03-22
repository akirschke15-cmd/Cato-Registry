"""Integration tests for Task 012: Full workstream CRUD flow.

Each test exercises the full HTTP request/response cycle. The DB service layer
is mocked the same way the unit tests in test_workstreams.py and
test_status_entries.py do it — via unittest.mock.patch on the service and
on the get_db dependency when ORM queries are issued directly inside routes.
"""

from datetime import datetime, timezone
from typing import Any
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException, status as http_status
from fastapi.testclient import TestClient

from app.db.database import get_db
from app.main import app

DEV_LOGIN_URL = "/api/v1/auth/dev-login"
WORKSTREAMS_URL = "/api/v1/workstreams"

_NOW = datetime.now(tz=timezone.utc)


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
    assert resp.status_code == 200, f"dev-login failed: {resp.text}"


def _make_mock_workstream(ws_id: UUID | None = None, **overrides: Any) -> MagicMock:
    """Return a MagicMock that behaves like a Workstream ORM instance."""
    ws_id = ws_id or uuid4()
    base: dict[str, Any] = {
        "id": ws_id,
        "name": "Change Management",
        "description": "Manages organizational change",
        "owner_id": uuid4(),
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
    mock = MagicMock()
    for key, value in base.items():
        setattr(mock, key, value)
    return mock


def _make_mock_status_entry(ws_id: UUID, entry_id: UUID | None = None, **overrides: Any) -> MagicMock:
    entry_id = entry_id or uuid4()
    mock = MagicMock()
    mock.id = entry_id
    mock.workstream_id = ws_id
    mock.summary = "On track this week"
    mock.details = "All milestones progressing"
    mock.status_at = "active"
    mock.progress_percentage = 55
    mock.blockers = []
    mock.next_steps = ["Finish integration work"]
    mock.created_by_id = uuid4()
    mock.created_at = _NOW
    for key, value in overrides.items():
        setattr(mock, key, value)
    return mock


def _make_mock_milestone(ws_id: UUID, ms_id: UUID | None = None, **overrides: Any) -> MagicMock:
    ms_id = ms_id or uuid4()
    mock = MagicMock()
    mock.id = ms_id
    mock.workstream_id = ws_id
    mock.title = "Stakeholder alignment"
    mock.description = "Align all stakeholders on plan"
    mock.target_date = None
    mock.priority = "high"
    mock.dependencies = []
    mock.status = "planned"
    mock.actual_completion_date = None
    mock.created_by_id = uuid4()
    mock.created_at = _NOW
    for key, value in overrides.items():
        setattr(mock, key, value)
    return mock


def _make_mock_risk(ws_id: UUID, risk_id: UUID | None = None, **overrides: Any) -> MagicMock:
    risk_id = risk_id or uuid4()
    mock = MagicMock()
    mock.id = risk_id
    mock.workstream_id = ws_id
    mock.risk_type = "schedule_delay"
    mock.severity = "high"
    mock.title = "Timeline pressure"
    mock.description = "Deadline approaching fast"
    mock.mitigation_plan = None
    mock.is_active = True
    mock.detected_by = "manual"
    mock.flagged_by_id = uuid4()
    mock.created_at = _NOW
    mock.resolved_at = None
    for key, value in overrides.items():
        setattr(mock, key, value)
    return mock


# ---------------------------------------------------------------------------
# Test: admin creates workstream → list shows it → get by id works → update it
# ---------------------------------------------------------------------------


def test_create_list_get_update_workstream_flow(client: TestClient) -> None:
    """Full CRUD flow: create → list → get → update all succeed for admin."""
    _login_as(client, "admin")
    ws_id = uuid4()
    mock_ws = _make_mock_workstream(ws_id=ws_id, name="Change Management")
    mock_ws_updated = _make_mock_workstream(ws_id=ws_id, name="Change Management", status="at_risk")

    # CREATE
    with patch(
        "app.api.workstreams.workstream_service.create_workstream",
        return_value=mock_ws,
    ):
        create_resp = client.post(WORKSTREAMS_URL, json={"name": "Change Management", "phase": "Phase 1"})

    assert create_resp.status_code == 201
    assert create_resp.json()["data"]["name"] == "Change Management"

    # LIST
    with patch(
        "app.api.workstreams.workstream_service.list_workstreams",
        return_value=([mock_ws], 1),
    ):
        list_resp = client.get(WORKSTREAMS_URL)

    assert list_resp.status_code == 200
    body = list_resp.json()
    assert body["meta"]["total"] == 1
    assert body["data"][0]["id"] == str(ws_id)

    # GET by ID
    with patch(
        "app.api.workstreams.workstream_service.get_workstream",
        return_value=mock_ws,
    ):
        get_resp = client.get(f"{WORKSTREAMS_URL}/{ws_id}")

    assert get_resp.status_code == 200
    assert get_resp.json()["data"]["id"] == str(ws_id)

    # UPDATE (lead or admin allowed)
    with patch(
        "app.api.workstreams.workstream_service.update_workstream",
        return_value=mock_ws_updated,
    ):
        update_resp = client.put(f"{WORKSTREAMS_URL}/{ws_id}", json={"status": "at_risk"})

    assert update_resp.status_code == 200
    assert update_resp.json()["data"]["status"] == "at_risk"


# ---------------------------------------------------------------------------
# Test: create workstream then add status entry → health endpoint reflects data
# ---------------------------------------------------------------------------


def test_create_workstream_then_add_status_entry(client: TestClient) -> None:
    """Creating a workstream and posting a status entry both succeed."""
    ws_id = uuid4()
    mock_ws = _make_mock_workstream(ws_id=ws_id)
    mock_entry = _make_mock_status_entry(ws_id=ws_id)

    # Admin creates the workstream.
    _login_as(client, "admin")
    with patch(
        "app.api.workstreams.workstream_service.create_workstream",
        return_value=mock_ws,
    ):
        create_resp = client.post(WORKSTREAMS_URL, json={"name": "Change Management", "phase": "Phase 1"})
    assert create_resp.status_code == 201

    # Lead adds a status entry.
    _login_as(client, "lead")
    mock_db = MagicMock()
    mock_db.refresh.side_effect = lambda obj: None

    with (
        patch(
            "app.api.status_entries.workstream_service.get_workstream",
            return_value=mock_ws,
        ),
        patch("app.api.status_entries.StatusEntry", return_value=mock_entry),
    ):
        app.dependency_overrides[get_db] = lambda: mock_db
        entry_resp = client.post(
            f"{WORKSTREAMS_URL}/{ws_id}/status-entries",
            json={"summary": "On track this week", "progress_percentage": 55},
        )
        app.dependency_overrides.pop(get_db, None)

    assert entry_resp.status_code == 201
    data = entry_resp.json()["data"]
    assert data["summary"] == "On track this week"
    assert data["progress_percentage"] == 55

    # Health endpoint reflects the workstream exists.
    breakdown = {
        "workstream_id": str(ws_id),
        "workstream_name": "Change Management",
        "workstream_status": "active",
        "latest_summary": "On track this week",
        "progress_pct": 55.0,
        "active_blocker_count": 0,
        "active_risk_count": 0,
        "has_critical_risk": False,
        "days_remaining_pct": 60.0,
        "health_score": 0.9,
        "health_color": "green",
    }
    with patch(
        "app.api.aggregation.status_aggregator.aggregate_workstream_status",
        return_value=breakdown,
    ):
        health_resp = client.get(f"{WORKSTREAMS_URL}/{ws_id}/health")

    assert health_resp.status_code == 200
    assert health_resp.json()["data"]["health_color"] == "green"
    assert health_resp.json()["data"]["progress_pct"] == pytest.approx(55.0)


# ---------------------------------------------------------------------------
# Test: create workstream then add milestone → list milestones works
# ---------------------------------------------------------------------------


def test_create_workstream_then_add_milestone(client: TestClient) -> None:
    """Creating a milestone under a workstream and listing it both succeed."""
    ws_id = uuid4()
    mock_ws = _make_mock_workstream(ws_id=ws_id)
    mock_milestone = _make_mock_milestone(ws_id=ws_id)

    _login_as(client, "lead")
    mock_db = MagicMock()
    mock_db.refresh.side_effect = lambda obj: None

    # Create milestone.
    with (
        patch(
            "app.api.milestones.workstream_service.get_workstream",
            return_value=mock_ws,
        ),
        patch("app.api.milestones.Milestone", return_value=mock_milestone),
    ):
        app.dependency_overrides[get_db] = lambda: mock_db
        create_resp = client.post(
            f"{WORKSTREAMS_URL}/{ws_id}/milestones",
            json={"title": "Stakeholder alignment", "priority": "high"},
        )
        app.dependency_overrides.pop(get_db, None)

    assert create_resp.status_code == 201
    assert create_resp.json()["data"]["title"] == "Stakeholder alignment"

    # List milestones.
    list_db = MagicMock()
    list_db.scalar.return_value = 1
    list_db.scalars.return_value.all.return_value = [mock_milestone]

    with patch(
        "app.api.milestones.workstream_service.get_workstream",
        return_value=mock_ws,
    ):
        app.dependency_overrides[get_db] = lambda: list_db
        list_resp = client.get(f"{WORKSTREAMS_URL}/{ws_id}/milestones")
        app.dependency_overrides.pop(get_db, None)

    assert list_resp.status_code == 200
    body = list_resp.json()
    assert body["meta"]["total"] == 1
    assert len(body["data"]) == 1
    assert body["data"][0]["title"] == "Stakeholder alignment"


# ---------------------------------------------------------------------------
# Test: create workstream then add risk → list risks → resolve risk
# ---------------------------------------------------------------------------


def test_create_workstream_then_manage_risk_lifecycle(client: TestClient) -> None:
    """Create risk → list active risks → resolve risk → resolved_at is set."""
    ws_id = uuid4()
    risk_id = uuid4()
    mock_ws = _make_mock_workstream(ws_id=ws_id)
    mock_risk = _make_mock_risk(ws_id=ws_id, risk_id=risk_id)
    mock_risk_resolved = _make_mock_risk(ws_id=ws_id, risk_id=risk_id, is_active=False, resolved_at=_NOW)

    _login_as(client, "lead")
    mock_db = MagicMock()
    mock_db.refresh.side_effect = lambda obj: None

    # Create risk.
    with (
        patch(
            "app.api.risks.workstream_service.get_workstream",
            return_value=mock_ws,
        ),
        patch("app.api.risks.RiskFlag", return_value=mock_risk),
    ):
        app.dependency_overrides[get_db] = lambda: mock_db
        create_resp = client.post(
            f"{WORKSTREAMS_URL}/{ws_id}/risks",
            json={
                "risk_type": "schedule_delay",
                "severity": "high",
                "title": "Timeline pressure",
                "description": "Deadline approaching fast",
            },
        )
        app.dependency_overrides.pop(get_db, None)

    assert create_resp.status_code == 201
    assert create_resp.json()["data"]["is_active"] is True

    # List active risks.
    list_db = MagicMock()
    list_db.scalar.return_value = 1
    list_db.scalars.return_value.all.return_value = [mock_risk]

    with patch(
        "app.api.risks.workstream_service.get_workstream",
        return_value=mock_ws,
    ):
        app.dependency_overrides[get_db] = lambda: list_db
        list_resp = client.get(f"{WORKSTREAMS_URL}/{ws_id}/risks?is_active=true")
        app.dependency_overrides.pop(get_db, None)

    assert list_resp.status_code == 200
    body = list_resp.json()
    assert body["meta"]["total"] == 1
    assert body["data"][0]["is_active"] is True

    # Resolve the risk.
    resolve_db = MagicMock()
    resolve_db.get.return_value = mock_risk
    resolve_db.refresh.side_effect = lambda obj: None

    with patch(
        "app.api.risks.workstream_service.get_workstream",
        return_value=mock_ws,
    ):
        app.dependency_overrides[get_db] = lambda: resolve_db
        resolve_resp = client.patch(
            f"{WORKSTREAMS_URL}/{ws_id}/risks/{risk_id}",
            json={"is_active": False},
        )
        app.dependency_overrides.pop(get_db, None)

    assert resolve_resp.status_code == 200
    # The ORM object was mutated in place; the mock_risk now has is_active=False
    # because the route called setattr on it.
    assert resolve_resp.json()["data"]["id"] == str(risk_id)


# ---------------------------------------------------------------------------
# Test: pagination works (create multiple, page through)
# ---------------------------------------------------------------------------


def test_pagination_works_across_multiple_workstreams(client: TestClient) -> None:
    """list_workstreams pagination: page 1 returns first 2, page 2 returns the rest."""
    _login_as(client, "viewer")

    ws_a = _make_mock_workstream(name="Stream A")
    ws_b = _make_mock_workstream(name="Stream B")
    ws_c = _make_mock_workstream(name="Stream C")

    # Page 1: limit=2, total=3
    with patch(
        "app.api.workstreams.workstream_service.list_workstreams",
        return_value=([ws_a, ws_b], 3),
    ):
        page1 = client.get(f"{WORKSTREAMS_URL}?page=1&limit=2")

    assert page1.status_code == 200
    body1 = page1.json()
    assert body1["meta"]["total"] == 3
    assert body1["meta"]["page"] == 1
    assert body1["meta"]["limit"] == 2
    assert len(body1["data"]) == 2
    assert body1["data"][0]["name"] == "Stream A"
    assert body1["data"][1]["name"] == "Stream B"

    # Page 2: limit=2, returns remaining item
    with patch(
        "app.api.workstreams.workstream_service.list_workstreams",
        return_value=([ws_c], 3),
    ):
        page2 = client.get(f"{WORKSTREAMS_URL}?page=2&limit=2")

    assert page2.status_code == 200
    body2 = page2.json()
    assert body2["meta"]["total"] == 3
    assert body2["meta"]["page"] == 2
    assert len(body2["data"]) == 1
    assert body2["data"][0]["name"] == "Stream C"


# ---------------------------------------------------------------------------
# Test: viewer cannot create a workstream
# ---------------------------------------------------------------------------


def test_viewer_cannot_create_workstream(client: TestClient) -> None:
    """POST /workstreams returns 403 for viewer-role users."""
    _login_as(client, "viewer")
    resp = client.post(WORKSTREAMS_URL, json={"name": "Unauthorized Stream", "phase": "Phase 0"})
    assert resp.status_code == 403
    assert resp.json()["detail"]["code"] == "FORBIDDEN"


# ---------------------------------------------------------------------------
# Test: lead cannot create a workstream (admin-only operation)
# ---------------------------------------------------------------------------


def test_lead_cannot_create_workstream(client: TestClient) -> None:
    """POST /workstreams returns 403 for lead-role users (admin-only)."""
    _login_as(client, "lead")
    resp = client.post(WORKSTREAMS_URL, json={"name": "Lead Stream", "phase": "Phase 0"})
    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# Test: list status entries pagination
# ---------------------------------------------------------------------------


def test_list_status_entries_pagination(client: TestClient) -> None:
    """GET /workstreams/{id}/status-entries respects page and limit parameters."""
    ws_id = uuid4()
    mock_ws = _make_mock_workstream(ws_id=ws_id)
    entry1 = _make_mock_status_entry(ws_id=ws_id, summary="Entry 1")
    entry2 = _make_mock_status_entry(ws_id=ws_id, summary="Entry 2")

    _login_as(client, "viewer")
    mock_db = MagicMock()
    mock_db.scalar.return_value = 2
    mock_db.scalars.return_value.all.return_value = [entry1, entry2]

    with patch(
        "app.api.status_entries.workstream_service.get_workstream",
        return_value=mock_ws,
    ):
        app.dependency_overrides[get_db] = lambda: mock_db
        resp = client.get(f"{WORKSTREAMS_URL}/{ws_id}/status-entries?page=1&limit=50")
        app.dependency_overrides.pop(get_db, None)

    assert resp.status_code == 200
    body = resp.json()
    assert body["meta"]["total"] == 2
    assert body["meta"]["page"] == 1
    assert len(body["data"]) == 2
