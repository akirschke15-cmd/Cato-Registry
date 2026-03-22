"""Tests for Task 011: Notification API endpoints.

Covers:
    GET  /notifications/config      – returns feature flag status for any authed user
    POST /notifications/test-email  – admin only
    POST /notifications/test-slack  – admin only

Service calls are patched so tests do not require AWS SES or Slack credentials.
"""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.main import app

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
    assert resp.status_code == 200, f"Dev login failed: {resp.text}"


# ---------------------------------------------------------------------------
# GET /notifications/config
# ---------------------------------------------------------------------------


def test_config_returns_feature_flag_status_for_authed_user(client: TestClient) -> None:
    """GET /notifications/config returns notification flags for any authenticated user."""
    _login_as(client, "viewer")
    resp = client.get(CONFIG_URL)

    assert resp.status_code == 200
    body = resp.json()
    assert "data" in body
    data = body["data"]
    assert "enable_email_alerts" in data
    assert "enable_slack_alerts" in data
    assert "ses_enabled" in data
    assert "slack_enabled" in data
    assert "from_email" in data
    assert "slack_webhook_configured" in data


def test_config_returns_correct_types(client: TestClient) -> None:
    """GET /notifications/config data fields have correct Python types."""
    _login_as(client, "viewer")
    resp = client.get(CONFIG_URL)

    data = resp.json()["data"]
    assert isinstance(data["enable_email_alerts"], bool)
    assert isinstance(data["enable_slack_alerts"], bool)
    assert isinstance(data["ses_enabled"], bool)
    assert isinstance(data["slack_enabled"], bool)
    assert isinstance(data["from_email"], str)
    assert isinstance(data["slack_webhook_configured"], bool)


def test_config_requires_authentication(client: TestClient) -> None:
    """GET /notifications/config returns 401 when no JWT is present."""
    client.cookies.clear()
    resp = client.get(CONFIG_URL)
    assert resp.status_code == 401


def test_config_accessible_to_lead_role(client: TestClient) -> None:
    """GET /notifications/config is accessible to lead-role users."""
    _login_as(client, "lead")
    resp = client.get(CONFIG_URL)
    assert resp.status_code == 200


def test_config_accessible_to_admin_role(client: TestClient) -> None:
    """GET /notifications/config is accessible to admin-role users."""
    _login_as(client, "admin")
    resp = client.get(CONFIG_URL)
    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# POST /notifications/test-email
# ---------------------------------------------------------------------------


def test_test_email_requires_admin(client: TestClient) -> None:
    """POST /notifications/test-email returns 403 for lead-role users."""
    _login_as(client, "lead")
    resp = client.post(TEST_EMAIL_URL)
    assert resp.status_code == 403
    assert resp.json()["detail"]["code"] == "FORBIDDEN"


def test_test_email_requires_admin_not_viewer(client: TestClient) -> None:
    """POST /notifications/test-email returns 403 for viewer-role users."""
    _login_as(client, "viewer")
    resp = client.post(TEST_EMAIL_URL)
    assert resp.status_code == 403


def test_test_email_requires_authentication(client: TestClient) -> None:
    """POST /notifications/test-email returns 401 when no JWT is present."""
    client.cookies.clear()
    resp = client.post(TEST_EMAIL_URL)
    assert resp.status_code == 401


def test_test_email_admin_sends_successfully(client: TestClient) -> None:
    """POST /notifications/test-email returns sent=True for admin when service succeeds."""
    _login_as(client, "admin", email="admin@swa.com")

    with patch(
        "app.api.notifications.NotificationService.send_risk_alert",
        return_value=True,
    ):
        resp = client.post(TEST_EMAIL_URL)

    assert resp.status_code == 200
    body = resp.json()
    assert "data" in body
    assert body["data"]["sent"] is True
    assert body["data"]["channel"] == "email"


def test_test_email_returns_recipient_in_response(client: TestClient) -> None:
    """POST /notifications/test-email response includes the recipient email address."""
    _login_as(client, "admin", email="admin@swa.com")

    with patch(
        "app.api.notifications.NotificationService.send_risk_alert",
        return_value=True,
    ):
        resp = client.post(TEST_EMAIL_URL)

    body = resp.json()
    assert body["data"]["recipient"] == "admin@swa.com"


def test_test_email_returns_false_when_delivery_fails(client: TestClient) -> None:
    """POST /notifications/test-email returns sent=False when service reports failure."""
    _login_as(client, "admin", email="admin@swa.com")

    with patch(
        "app.api.notifications.NotificationService.send_risk_alert",
        return_value=False,
    ):
        resp = client.post(TEST_EMAIL_URL)

    assert resp.status_code == 200
    assert resp.json()["data"]["sent"] is False


# ---------------------------------------------------------------------------
# POST /notifications/test-slack
# ---------------------------------------------------------------------------


def test_test_slack_requires_admin(client: TestClient) -> None:
    """POST /notifications/test-slack returns 403 for lead-role users."""
    _login_as(client, "lead")
    resp = client.post(TEST_SLACK_URL)
    assert resp.status_code == 403
    assert resp.json()["detail"]["code"] == "FORBIDDEN"


def test_test_slack_requires_admin_not_viewer(client: TestClient) -> None:
    """POST /notifications/test-slack returns 403 for viewer-role users."""
    _login_as(client, "viewer")
    resp = client.post(TEST_SLACK_URL)
    assert resp.status_code == 403


def test_test_slack_requires_authentication(client: TestClient) -> None:
    """POST /notifications/test-slack returns 401 when no JWT is present."""
    client.cookies.clear()
    resp = client.post(TEST_SLACK_URL)
    assert resp.status_code == 401


def test_test_slack_admin_sends_successfully(client: TestClient) -> None:
    """POST /notifications/test-slack returns sent=True for admin when service succeeds."""
    _login_as(client, "admin")

    with patch(
        "app.services.slack_service.SlackService.send_message",
        return_value=True,
    ):
        resp = client.post(TEST_SLACK_URL)

    assert resp.status_code == 200
    body = resp.json()
    assert "data" in body
    assert body["data"]["sent"] is True
    assert body["data"]["channel"] == "slack"


def test_test_slack_returns_false_when_delivery_fails(client: TestClient) -> None:
    """POST /notifications/test-slack returns sent=False when the Slack service reports failure."""
    _login_as(client, "admin")

    with patch(
        "app.services.slack_service.SlackService.send_message",
        return_value=False,
    ):
        resp = client.post(TEST_SLACK_URL)

    assert resp.status_code == 200
    assert resp.json()["data"]["sent"] is False
