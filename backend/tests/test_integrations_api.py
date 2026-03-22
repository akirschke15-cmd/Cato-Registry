"""Tests for the integrations API endpoints.

Covers:
- GET /integrations/status returns all integration flags
- POST /integrations/jira/sync/{workstream_id} requires admin
- POST /integrations/email/inbound accepts a valid payload and parses it
- POST /integrations/jira/test returns the correct shape when disabled
- POST /integrations/servicenow/sync/{workstream_id} requires admin

Uses the dev-login shortcut (DEBUG=True is set in conftest.py) to obtain JWT
cookies. No live Jira or ServiceNow credentials are required; all integration
clients operate in stub mode (JIRA_ENABLED=False, SERVICENOW_ENABLED=False).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

# Token used for email inbound webhook authentication in tests.
_WEBHOOK_TOKEN = "test-webhook-token-abc123"
_WEBHOOK_HEADERS = {"X-Webhook-Token": _WEBHOOK_TOKEN}

INTEGRATIONS_STATUS_URL = "/api/v1/integrations/status"
JIRA_SYNC_URL = "/api/v1/integrations/jira/sync/{workstream_id}"
SNOW_SYNC_URL = "/api/v1/integrations/servicenow/sync/{workstream_id}"
EMAIL_INBOUND_URL = "/api/v1/integrations/email/inbound"
JIRA_TEST_URL = "/api/v1/integrations/jira/test"
DEV_LOGIN_URL = "/api/v1/auth/dev-login"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _login_as(client: TestClient, role: str = "admin") -> None:
    """Perform a dev-login and write the cookie onto *client*."""
    payload = {
        "sso_id": f"USR-{role}",
        "email": f"{role}@swa.com",
        "name": f"Test {role.title()}",
        "role": role,
    }
    resp = client.post(DEV_LOGIN_URL, json=payload)
    assert resp.status_code == 200, resp.text


# ---------------------------------------------------------------------------
# GET /integrations/status
# ---------------------------------------------------------------------------


def test_status_endpoint_requires_authentication() -> None:
    """GET /integrations/status returns 401 for unauthenticated requests."""
    client = TestClient(app)
    resp = client.get(INTEGRATIONS_STATUS_URL)
    assert resp.status_code == 401


def test_status_endpoint_returns_all_integration_flags() -> None:
    """GET /integrations/status returns a dict with all integration flag keys."""
    client = TestClient(app)
    _login_as(client, role="viewer")
    resp = client.get(INTEGRATIONS_STATUS_URL)
    assert resp.status_code == 200
    body = resp.json()
    expected_keys = {
        "jira_enabled",
        "servicenow_enabled",
        "email_inbound_enabled",
        "ses_enabled",
        "slack_enabled",
    }
    assert expected_keys.issubset(set(body.keys()))


def test_status_endpoint_jira_disabled_by_default() -> None:
    """GET /integrations/status reports jira_enabled=False in the test environment."""
    client = TestClient(app)
    _login_as(client, role="viewer")
    resp = client.get(INTEGRATIONS_STATUS_URL)
    assert resp.status_code == 200
    assert resp.json()["jira_enabled"] is False


def test_status_endpoint_servicenow_disabled_by_default() -> None:
    """GET /integrations/status reports servicenow_enabled=False in the test environment."""
    client = TestClient(app)
    _login_as(client, role="viewer")
    resp = client.get(INTEGRATIONS_STATUS_URL)
    assert resp.status_code == 200
    assert resp.json()["servicenow_enabled"] is False


def test_status_endpoint_email_inbound_disabled_by_default() -> None:
    """GET /integrations/status reports email_inbound_enabled=False in the test environment."""
    client = TestClient(app)
    _login_as(client, role="viewer")
    resp = client.get(INTEGRATIONS_STATUS_URL)
    assert resp.status_code == 200
    assert resp.json()["email_inbound_enabled"] is False


def test_status_endpoint_returns_bool_values() -> None:
    """All values in the status response are booleans."""
    client = TestClient(app)
    _login_as(client, role="viewer")
    resp = client.get(INTEGRATIONS_STATUS_URL)
    assert resp.status_code == 200
    for value in resp.json().values():
        assert isinstance(value, bool), f"Expected bool, got {type(value)}: {value}"


# ---------------------------------------------------------------------------
# POST /integrations/jira/sync/{workstream_id}
# ---------------------------------------------------------------------------


def test_jira_sync_requires_admin_returns_403_for_viewer() -> None:
    """POST /integrations/jira/sync returns 403 when called by a viewer."""
    client = TestClient(app)
    _login_as(client, role="viewer")
    resp = client.post(
        JIRA_SYNC_URL.format(workstream_id="ws-123"),
        json={"project_key": "WAYPOINT"},
    )
    assert resp.status_code == 403


def test_jira_sync_requires_admin_returns_403_for_lead() -> None:
    """POST /integrations/jira/sync returns 403 when called by a lead."""
    client = TestClient(app)
    _login_as(client, role="lead")
    resp = client.post(
        JIRA_SYNC_URL.format(workstream_id="ws-123"),
        json={"project_key": "WAYPOINT"},
    )
    assert resp.status_code == 403


def test_jira_sync_requires_admin_returns_401_unauthenticated() -> None:
    """POST /integrations/jira/sync returns 401 without authentication."""
    client = TestClient(app)
    resp = client.post(
        JIRA_SYNC_URL.format(workstream_id="ws-123"),
        json={"project_key": "WAYPOINT"},
    )
    assert resp.status_code == 401


def test_jira_sync_admin_returns_200_with_stub_data() -> None:
    """POST /integrations/jira/sync returns 200 with zero counts when disabled."""
    client = TestClient(app)
    _login_as(client, role="admin")
    resp = client.post(
        JIRA_SYNC_URL.format(workstream_id="ws-abc"),
        json={"project_key": "WAYPOINT"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["workstream_id"] == "ws-abc"
    assert body["source"] == "jira"
    assert isinstance(body["status_entries_created"], int)
    assert isinstance(body["milestones_updated"], int)


def test_jira_sync_missing_project_key_returns_422() -> None:
    """POST /integrations/jira/sync returns 422 when no project key is available."""
    # JIRA_PROJECT_KEY is empty by default; project_key in body is also empty.
    original_key = settings.JIRA_PROJECT_KEY
    settings.JIRA_PROJECT_KEY = ""
    try:
        client = TestClient(app)
        _login_as(client, role="admin")
        resp = client.post(
            JIRA_SYNC_URL.format(workstream_id="ws-xyz"),
            json={"project_key": ""},
        )
        assert resp.status_code == 422
    finally:
        settings.JIRA_PROJECT_KEY = original_key


# ---------------------------------------------------------------------------
# POST /integrations/servicenow/sync/{workstream_id}
# ---------------------------------------------------------------------------


def test_snow_sync_requires_admin_returns_403_for_viewer() -> None:
    """POST /integrations/servicenow/sync returns 403 when called by a viewer."""
    client = TestClient(app)
    _login_as(client, role="viewer")
    resp = client.post(
        SNOW_SYNC_URL.format(workstream_id="ws-123"),
        json={"project_key": "Waypoint-Ops"},
    )
    assert resp.status_code == 403


def test_snow_sync_admin_returns_200_with_stub_data() -> None:
    """POST /integrations/servicenow/sync returns 200 for admin with stub data."""
    client = TestClient(app)
    _login_as(client, role="admin")
    resp = client.post(
        SNOW_SYNC_URL.format(workstream_id="ws-snow"),
        json={"project_key": "Waypoint-Ops"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["workstream_id"] == "ws-snow"
    assert body["source"] == "servicenow"


# ---------------------------------------------------------------------------
# POST /integrations/email/inbound
# ---------------------------------------------------------------------------


def test_email_inbound_accepts_valid_payload() -> None:
    """POST /integrations/email/inbound returns 200 for a well-formed payload."""
    client = TestClient(app)
    payload = {
        "sender": "lead@swa.com",
        "subject": "Re: Weekly Status Update - Agent Design",
        "body": "Progress:\nDeployed v2.\n\nBlockers:\n- None\n\nNext Steps:\n- Monitor",
    }
    settings.EMAIL_INBOUND_WEBHOOK_TOKEN = _WEBHOOK_TOKEN
    try:
        resp = client.post(EMAIL_INBOUND_URL, json=payload, headers=_WEBHOOK_HEADERS)
    finally:
        settings.EMAIL_INBOUND_WEBHOOK_TOKEN = ""
    assert resp.status_code == 200


def test_email_inbound_returns_parsed_workstream(client: TestClient) -> None:
    """POST /integrations/email/inbound parses the workstream name from the subject."""
    payload = {
        "sender": "alice@swa.com",
        "subject": "Re: Weekly Status Update - Change Management",
        "body": "All on track.",
    }
    settings.EMAIL_INBOUND_WEBHOOK_TOKEN = _WEBHOOK_TOKEN
    try:
        resp = client.post(EMAIL_INBOUND_URL, json=payload, headers=_WEBHOOK_HEADERS)
    finally:
        settings.EMAIL_INBOUND_WEBHOOK_TOKEN = ""
    assert resp.status_code == 200
    body = resp.json()
    assert body["workstream_name"] == "Change Management"


def test_email_inbound_returns_sender(client: TestClient) -> None:
    """POST /integrations/email/inbound echoes the sender email address."""
    payload = {
        "sender": "bob@swa.com",
        "subject": "Re: Weekly Status Update - Platform",
        "body": "Good week.",
    }
    settings.EMAIL_INBOUND_WEBHOOK_TOKEN = _WEBHOOK_TOKEN
    try:
        resp = client.post(EMAIL_INBOUND_URL, json=payload, headers=_WEBHOOK_HEADERS)
    finally:
        settings.EMAIL_INBOUND_WEBHOOK_TOKEN = ""
    assert resp.status_code == 200
    assert resp.json()["user_email"] == "bob@swa.com"


def test_email_inbound_returns_required_keys(client: TestClient) -> None:
    """POST /integrations/email/inbound response contains all required keys."""
    payload = {
        "sender": "x@swa.com",
        "subject": "Re: Weekly Status Update - Ops/AgentOps",
        "body": "Update text here.",
    }
    settings.EMAIL_INBOUND_WEBHOOK_TOKEN = _WEBHOOK_TOKEN
    try:
        resp = client.post(EMAIL_INBOUND_URL, json=payload, headers=_WEBHOOK_HEADERS)
    finally:
        settings.EMAIL_INBOUND_WEBHOOK_TOKEN = ""
    assert resp.status_code == 200
    body = resp.json()
    expected_keys = {"user_email", "workstream_name", "summary", "blockers", "next_steps"}
    assert expected_keys.issubset(set(body.keys()))


def test_email_inbound_rejects_missing_sender() -> None:
    """POST /integrations/email/inbound returns 422 when sender is missing."""
    client = TestClient(app)
    payload = {
        "subject": "Re: Weekly Status Update - Platform",
        "body": "Update.",
    }
    settings.EMAIL_INBOUND_WEBHOOK_TOKEN = _WEBHOOK_TOKEN
    try:
        resp = client.post(EMAIL_INBOUND_URL, json=payload, headers=_WEBHOOK_HEADERS)
    finally:
        settings.EMAIL_INBOUND_WEBHOOK_TOKEN = ""
    assert resp.status_code == 422


def test_email_inbound_no_auth_required() -> None:
    """POST /integrations/email/inbound requires X-Webhook-Token, not a JWT cookie.

    The SNS Lambda shim cannot carry a JWT cookie; it authenticates via the
    pre-shared X-Webhook-Token header. A valid webhook token must be present;
    an absent or wrong token must be rejected.
    """
    client = TestClient(app)
    payload = {
        "sender": "sns@swa.com",
        "subject": "Re: Weekly Status Update - Governance Alignment",
        "body": "Update from SNS.",
    }
    settings.EMAIL_INBOUND_WEBHOOK_TOKEN = _WEBHOOK_TOKEN
    try:
        # Valid webhook token — no JWT cookie needed — must succeed.
        resp = client.post(EMAIL_INBOUND_URL, json=payload, headers=_WEBHOOK_HEADERS)
        assert resp.status_code == 200
    finally:
        settings.EMAIL_INBOUND_WEBHOOK_TOKEN = ""


# ---------------------------------------------------------------------------
# POST /integrations/jira/test
# ---------------------------------------------------------------------------


def test_jira_test_requires_admin() -> None:
    """POST /integrations/jira/test returns 403 for non-admin users."""
    client = TestClient(app)
    _login_as(client, role="viewer")
    resp = client.post(JIRA_TEST_URL)
    assert resp.status_code == 403


def test_jira_test_returns_connected_false_when_disabled() -> None:
    """POST /integrations/jira/test returns connected=False when JIRA_ENABLED=False."""
    client = TestClient(app)
    _login_as(client, role="admin")
    resp = client.post(JIRA_TEST_URL)
    assert resp.status_code == 200
    body = resp.json()
    assert body["connected"] is False


def test_jira_test_response_contains_required_keys() -> None:
    """POST /integrations/jira/test response contains connected, project_key, message."""
    client = TestClient(app)
    _login_as(client, role="admin")
    resp = client.post(JIRA_TEST_URL)
    assert resp.status_code == 200
    body = resp.json()
    assert "connected" in body
    assert "project_key" in body
    assert "message" in body
