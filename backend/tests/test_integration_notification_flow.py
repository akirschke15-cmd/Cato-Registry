"""Integration tests for Task 012: Notification endpoint flow.

Exercises GET /notifications/config, POST /notifications/test-email,
and POST /notifications/test-slack through the TestClient.

All external delivery (SES, Slack) is mocked to prevent real network calls.
"""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

DEV_LOGIN_URL = "/api/v1/auth/dev-login"
CONFIG_URL = "/api/v1/notifications/config"
TEST_EMAIL_URL = "/api/v1/notifications/test-email"
TEST_SLACK_URL = "/api/v1/notifications/test-slack"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _login_as(client: TestClient, role: str, email: str = "") -> None:
    payload = {
        "sso_id": f"USR-{role}",
        "email": email or f"{role}@swa.com",
        "name": f"Test {role.title()}",
        "role": role,
    }
    resp = client.post(DEV_LOGIN_URL, json=payload)
    assert resp.status_code == 200, f"dev-login failed: {resp.text}"


# ---------------------------------------------------------------------------
# GET /notifications/config returns all flags
# ---------------------------------------------------------------------------


def test_get_notification_config_returns_all_flags(client: TestClient) -> None:
    """GET /notifications/config returns the full feature flag set for any authed user."""
    _login_as(client, "viewer")
    resp = client.get(CONFIG_URL)

    assert resp.status_code == 200
    data = resp.json()["data"]

    # All required fields must be present.
    expected_keys = {
        "enable_email_alerts",
        "enable_slack_alerts",
        "ses_enabled",
        "slack_enabled",
        "from_email",
        "slack_webhook_configured",
    }
    assert expected_keys <= set(data.keys())


def test_notification_config_accessible_by_all_roles(client: TestClient) -> None:
    """GET /notifications/config is accessible to viewer, lead, and admin."""
    for role in ("viewer", "lead", "admin"):
        client.cookies.clear()
        _login_as(client, role)
        resp = client.get(CONFIG_URL)
        assert resp.status_code == 200, f"Unexpected status for role={role}"


def test_notification_config_returns_boolean_flags(client: TestClient) -> None:
    """All boolean flags in the config response are actual booleans."""
    _login_as(client, "lead")
    resp = client.get(CONFIG_URL)
    data = resp.json()["data"]

    for key in ("enable_email_alerts", "enable_slack_alerts", "ses_enabled", "slack_enabled", "slack_webhook_configured"):
        assert isinstance(data[key], bool), f"Field {key!r} is not a boolean: {type(data[key])}"


# ---------------------------------------------------------------------------
# POST /notifications/test-email – mocked email delivery
# ---------------------------------------------------------------------------


def test_test_email_sends_mocked_email_for_admin(client: TestClient) -> None:
    """POST /notifications/test-email with mocked service returns sent=True for admin."""
    _login_as(client, "admin", email="admin@swa.com")

    with patch(
        "app.api.notifications.NotificationService.send_risk_alert",
        return_value=True,
    ):
        resp = client.post(TEST_EMAIL_URL)

    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["sent"] is True
    assert data["channel"] == "email"
    assert data["recipient"] == "admin@swa.com"


def test_test_email_reports_failure_when_service_fails(client: TestClient) -> None:
    """POST /notifications/test-email returns sent=False when delivery fails."""
    _login_as(client, "admin", email="admin@swa.com")

    with patch(
        "app.api.notifications.NotificationService.send_risk_alert",
        return_value=False,
    ):
        resp = client.post(TEST_EMAIL_URL)

    assert resp.status_code == 200
    assert resp.json()["data"]["sent"] is False


def test_test_email_blocked_for_lead(client: TestClient) -> None:
    """POST /notifications/test-email returns 403 for lead-role users."""
    _login_as(client, "lead")
    resp = client.post(TEST_EMAIL_URL)
    assert resp.status_code == 403
    assert resp.json()["detail"]["code"] == "FORBIDDEN"


def test_test_email_blocked_for_viewer(client: TestClient) -> None:
    """POST /notifications/test-email returns 403 for viewer-role users."""
    _login_as(client, "viewer")
    resp = client.post(TEST_EMAIL_URL)
    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# POST /notifications/test-slack – mocked Slack delivery
# ---------------------------------------------------------------------------


def test_test_slack_sends_mocked_message_for_admin(client: TestClient) -> None:
    """POST /notifications/test-slack with mocked SlackService returns sent=True."""
    _login_as(client, "admin")

    with patch(
        "app.services.slack_service.SlackService.send_message",
        return_value=True,
    ):
        resp = client.post(TEST_SLACK_URL)

    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["sent"] is True
    assert data["channel"] == "slack"


def test_test_slack_reports_failure_when_webhook_down(client: TestClient) -> None:
    """POST /notifications/test-slack returns sent=False when Slack delivery fails."""
    _login_as(client, "admin")

    with patch(
        "app.services.slack_service.SlackService.send_message",
        return_value=False,
    ):
        resp = client.post(TEST_SLACK_URL)

    assert resp.status_code == 200
    assert resp.json()["data"]["sent"] is False


def test_test_slack_blocked_for_lead(client: TestClient) -> None:
    """POST /notifications/test-slack returns 403 for lead-role users."""
    _login_as(client, "lead")
    resp = client.post(TEST_SLACK_URL)
    assert resp.status_code == 403
    assert resp.json()["detail"]["code"] == "FORBIDDEN"


def test_test_slack_blocked_for_viewer(client: TestClient) -> None:
    """POST /notifications/test-slack returns 403 for viewer-role users."""
    _login_as(client, "viewer")
    resp = client.post(TEST_SLACK_URL)
    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# POST /notifications/test-email – risk alert triggers notification
# The endpoint uses synthetic data clearly marked as a test; we verify
# the NotificationService is called with the expected risk severity.
# ---------------------------------------------------------------------------


def test_risk_alert_triggers_notification_when_critical(client: TestClient) -> None:
    """test-email endpoint internally dispatches a critical risk alert notification."""
    _login_as(client, "admin", email="admin@swa.com")
    captured_calls = []

    def _capture_send_risk_alert(
        risk_title: str,
        severity: str,
        workstream_name: str,
        recipients: list,
    ) -> bool:
        captured_calls.append(
            {
                "risk_title": risk_title,
                "severity": severity,
                "workstream_name": workstream_name,
                "recipients": recipients,
            }
        )
        return True

    with patch(
        "app.api.notifications.NotificationService.send_risk_alert",
        side_effect=_capture_send_risk_alert,
    ):
        resp = client.post(TEST_EMAIL_URL)

    assert resp.status_code == 200
    assert resp.json()["data"]["sent"] is True

    # Exactly one alert must have been dispatched.
    assert len(captured_calls) == 1
    call = captured_calls[0]
    # The test-email endpoint hard-codes severity="critical" in its payload.
    assert call["severity"] == "critical"
    assert "admin@swa.com" in call["recipients"]


# ---------------------------------------------------------------------------
# Authentication guards on all notification endpoints
# ---------------------------------------------------------------------------


def test_config_requires_auth(client: TestClient) -> None:
    """GET /notifications/config returns 401 without a JWT cookie."""
    client.cookies.clear()
    resp = client.get(CONFIG_URL)
    assert resp.status_code == 401


def test_test_email_requires_auth(client: TestClient) -> None:
    """POST /notifications/test-email returns 401 without a JWT cookie."""
    client.cookies.clear()
    resp = client.post(TEST_EMAIL_URL)
    assert resp.status_code == 401


def test_test_slack_requires_auth(client: TestClient) -> None:
    """POST /notifications/test-slack returns 401 without a JWT cookie."""
    client.cookies.clear()
    resp = client.post(TEST_SLACK_URL)
    assert resp.status_code == 401
