"""Tests for Task 011: NotificationService, EmailService, and SlackService.

Uses mock patches to avoid real SES or Slack HTTP calls. Tests verify:
- Correct channel dispatch based on feature flags
- Return value semantics (True/False)
- Dev stub behavior when SES and Slack are disabled
- HTML template field presence
- Slack block structure
"""

from unittest.mock import MagicMock, patch

import pytest

from app.services.email_service import EmailService
from app.services.notification_service import NotificationService
from app.services.slack_service import SlackService


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _make_email_service(ses_enabled: bool = False) -> EmailService:
    return EmailService(
        from_email="noreply@waypoint.swa.com",
        ses_enabled=ses_enabled,
        aws_region="us-east-1",
    )


def _make_slack_service(slack_enabled: bool = False, webhook_url: str = "") -> SlackService:
    return SlackService(
        webhook_url=webhook_url,
        slack_enabled=slack_enabled,
    )


def _make_notification_service(
    email_enabled: bool = False,
    slack_enabled: bool = False,
    ses_enabled: bool = False,
    slack_webhook: str = "",
) -> NotificationService:
    return NotificationService(
        email_service=_make_email_service(ses_enabled=ses_enabled),
        slack_service=_make_slack_service(
            slack_enabled=slack_enabled, webhook_url=slack_webhook
        ),
    )


# ---------------------------------------------------------------------------
# NotificationService: send_risk_alert
# ---------------------------------------------------------------------------


def test_risk_alert_sends_email_when_email_flag_enabled() -> None:
    """send_risk_alert returns True when email channel sends successfully."""
    svc = _make_notification_service(ses_enabled=False)

    with (
        patch("app.services.notification_service.settings") as mock_settings,
        patch.object(svc._email, "send_email", return_value=True) as mock_send,
    ):
        mock_settings.ENABLE_EMAIL_ALERTS = True
        mock_settings.ENABLE_SLACK_ALERTS = False

        result = svc.send_risk_alert(
            risk_title="Agent dependency missing",
            severity="critical",
            workstream_name="Agent Design",
            recipients=["tamara@swa.com"],
        )

    assert result is True
    mock_send.assert_called_once()
    call_kwargs = mock_send.call_args
    assert call_kwargs[1]["to"] == ["tamara@swa.com"] or call_kwargs[0][0] == ["tamara@swa.com"]


def test_risk_alert_sends_slack_when_slack_flag_enabled() -> None:
    """send_risk_alert returns True when Slack channel sends successfully."""
    svc = _make_notification_service(slack_webhook="https://hooks.slack.com/test")

    with (
        patch("app.services.notification_service.settings") as mock_settings,
        patch.object(svc._slack, "send_message", return_value=True) as mock_send,
    ):
        mock_settings.ENABLE_EMAIL_ALERTS = False
        mock_settings.ENABLE_SLACK_ALERTS = True

        result = svc.send_risk_alert(
            risk_title="Platform delay",
            severity="critical",
            workstream_name="Platform",
            recipients=["lead@swa.com"],
        )

    assert result is True
    mock_send.assert_called_once()


def test_risk_alert_sends_both_channels_when_both_enabled() -> None:
    """send_risk_alert calls both email and Slack when both flags are on."""
    svc = _make_notification_service(slack_webhook="https://hooks.slack.com/test")

    with (
        patch("app.services.notification_service.settings") as mock_settings,
        patch.object(svc._email, "send_email", return_value=True) as mock_email,
        patch.object(svc._slack, "send_message", return_value=True) as mock_slack,
    ):
        mock_settings.ENABLE_EMAIL_ALERTS = True
        mock_settings.ENABLE_SLACK_ALERTS = True

        result = svc.send_risk_alert(
            risk_title="LangGraph blocked",
            severity="high",
            workstream_name="Agent Design",
            recipients=["lead@swa.com", "tamara@swa.com"],
        )

    assert result is True
    mock_email.assert_called_once()
    mock_slack.assert_called_once()


def test_risk_alert_returns_false_when_all_channels_disabled() -> None:
    """send_risk_alert returns False when both ENABLE_EMAIL_ALERTS and ENABLE_SLACK_ALERTS are False."""
    svc = _make_notification_service()

    with patch("app.services.notification_service.settings") as mock_settings:
        mock_settings.ENABLE_EMAIL_ALERTS = False
        mock_settings.ENABLE_SLACK_ALERTS = False

        result = svc.send_risk_alert(
            risk_title="Orphaned risk",
            severity="low",
            workstream_name="Governance",
            recipients=["lead@swa.com"],
        )

    assert result is False


# ---------------------------------------------------------------------------
# NotificationService: send_milestone_overdue
# ---------------------------------------------------------------------------


def test_milestone_overdue_sends_email_when_flag_enabled() -> None:
    """send_milestone_overdue routes to email when ENABLE_EMAIL_ALERTS is True."""
    svc = _make_notification_service()

    with (
        patch("app.services.notification_service.settings") as mock_settings,
        patch.object(svc._email, "send_email", return_value=True) as mock_send,
    ):
        mock_settings.ENABLE_EMAIL_ALERTS = True
        mock_settings.ENABLE_SLACK_ALERTS = False

        result = svc.send_milestone_overdue(
            milestone_title="Design spec finalized",
            workstream_name="Change Management",
            days_overdue=5,
            recipients=["lead@swa.com"],
        )

    assert result is True
    mock_send.assert_called_once()


def test_milestone_overdue_returns_false_when_all_disabled() -> None:
    """send_milestone_overdue returns False when all channel flags are off."""
    svc = _make_notification_service()

    with patch("app.services.notification_service.settings") as mock_settings:
        mock_settings.ENABLE_EMAIL_ALERTS = False
        mock_settings.ENABLE_SLACK_ALERTS = False

        result = svc.send_milestone_overdue(
            milestone_title="MVP launch",
            workstream_name="Platform",
            days_overdue=3,
            recipients=["lead@swa.com"],
        )

    assert result is False


# ---------------------------------------------------------------------------
# NotificationService: send_daily_summary
# ---------------------------------------------------------------------------


def test_daily_summary_sends_email_when_flag_enabled() -> None:
    """send_daily_summary routes to email when ENABLE_EMAIL_ALERTS is True."""
    svc = _make_notification_service()

    with (
        patch("app.services.notification_service.settings") as mock_settings,
        patch.object(svc._email, "send_email", return_value=True) as mock_send,
    ):
        mock_settings.ENABLE_EMAIL_ALERTS = True
        mock_settings.ENABLE_SLACK_ALERTS = False

        result = svc.send_daily_summary(
            summary_text="Program is on track.",
            key_risks=["Risk A", "Risk B"],
            recommendations=["Escalate item X"],
            recipients=["tamara@swa.com"],
        )

    assert result is True
    mock_send.assert_called_once()


def test_daily_summary_returns_false_when_all_disabled() -> None:
    """send_daily_summary returns False when all channel flags are off."""
    svc = _make_notification_service()

    with patch("app.services.notification_service.settings") as mock_settings:
        mock_settings.ENABLE_EMAIL_ALERTS = False
        mock_settings.ENABLE_SLACK_ALERTS = False

        result = svc.send_daily_summary(
            summary_text="Summary text",
            key_risks=[],
            recommendations=[],
            recipients=["tamara@swa.com"],
        )

    assert result is False


# ---------------------------------------------------------------------------
# NotificationService: send_weekly_report
# ---------------------------------------------------------------------------


def test_weekly_report_sends_email_when_flag_enabled() -> None:
    """send_weekly_report routes to email when ENABLE_EMAIL_ALERTS is True."""
    svc = _make_notification_service()
    workstreams = [
        {"name": "Agent Design", "status": "ACTIVE", "health": "GREEN", "risk_count": 0, "milestone_count": 3},
        {"name": "Platform", "status": "AT_RISK", "health": "YELLOW", "risk_count": 2, "milestone_count": 1},
    ]

    with (
        patch("app.services.notification_service.settings") as mock_settings,
        patch.object(svc._email, "send_email", return_value=True) as mock_send,
    ):
        mock_settings.ENABLE_EMAIL_ALERTS = True
        mock_settings.ENABLE_SLACK_ALERTS = False

        result = svc.send_weekly_report(
            workstreams_summary=workstreams,
            recipients=["tamara@swa.com", "lead@swa.com"],
        )

    assert result is True
    mock_send.assert_called_once()


def test_weekly_report_returns_false_when_all_disabled() -> None:
    """send_weekly_report returns False when all channel flags are off."""
    svc = _make_notification_service()

    with patch("app.services.notification_service.settings") as mock_settings:
        mock_settings.ENABLE_EMAIL_ALERTS = False
        mock_settings.ENABLE_SLACK_ALERTS = False

        result = svc.send_weekly_report(
            workstreams_summary=[],
            recipients=["tamara@swa.com"],
        )

    assert result is False


# ---------------------------------------------------------------------------
# EmailService: dev stub behavior
# ---------------------------------------------------------------------------


def test_email_service_returns_true_when_ses_disabled(caplog: pytest.LogCaptureFixture) -> None:
    """EmailService.send_email returns True and logs when SES_ENABLED=False."""
    import logging

    svc = _make_email_service(ses_enabled=False)

    with caplog.at_level(logging.INFO, logger="app.services.email_service"):
        result = svc.send_email(
            to=["test@swa.com"],
            subject="Test Subject",
            html_body="<p>Test</p>",
        )

    assert result is True
    assert any("SES_ENABLED=False" in record.message for record in caplog.records)


def test_email_service_logs_recipient_when_stubbed(caplog: pytest.LogCaptureFixture) -> None:
    """EmailService stub logs recipient address so developers can verify delivery."""
    import logging

    svc = _make_email_service(ses_enabled=False)

    with caplog.at_level(logging.INFO, logger="app.services.email_service"):
        svc.send_email(
            to=["audit@swa.com"],
            subject="Audit Test",
            html_body="<p>Hello</p>",
        )

    full_log = " ".join(record.message for record in caplog.records)
    assert "audit@swa.com" in full_log


# ---------------------------------------------------------------------------
# SlackService: dev stub behavior
# ---------------------------------------------------------------------------


def test_slack_service_returns_true_when_disabled(caplog: pytest.LogCaptureFixture) -> None:
    """SlackService.send_message returns True and logs when SLACK_ENABLED=False."""
    import logging

    svc = _make_slack_service(slack_enabled=False)

    with caplog.at_level(logging.INFO, logger="app.services.slack_service"):
        result = svc.send_message(text="Hello Slack", blocks=None)

    assert result is True
    assert any("SLACK_ENABLED=False" in record.message for record in caplog.records)


def test_slack_service_logs_when_stubbed(caplog: pytest.LogCaptureFixture) -> None:
    """SlackService stub logs message text so developers can verify content."""
    import logging

    svc = _make_slack_service(slack_enabled=False)

    with caplog.at_level(logging.INFO, logger="app.services.slack_service"):
        svc.send_message(text="Stub verification message")

    full_log = " ".join(record.message for record in caplog.records)
    assert "SLACK_ENABLED=False" in full_log


# ---------------------------------------------------------------------------
# EmailService: template field verification
# ---------------------------------------------------------------------------


def test_risk_critical_alert_template_contains_required_fields() -> None:
    """risk_critical_alert_template HTML includes workstream, risk, severity, and URL."""
    svc = _make_email_service()
    html = svc.risk_critical_alert_template(
        risk_title="Platform team delay",
        severity="critical",
        workstream_name="Agent Design",
        dashboard_url="https://waypoint.swa.com",
    )

    assert "Platform team delay" in html
    assert "CRITICAL" in html
    assert "Agent Design" in html
    assert "https://waypoint.swa.com" in html


def test_milestone_overdue_template_contains_required_fields() -> None:
    """milestone_overdue_template HTML includes milestone, workstream, days overdue, and URL."""
    svc = _make_email_service()
    html = svc.milestone_overdue_template(
        milestone_title="Design spec finalized",
        workstream_name="Change Management",
        days_overdue=7,
        dashboard_url="https://waypoint.swa.com",
    )

    assert "Design spec finalized" in html
    assert "Change Management" in html
    assert "7" in html
    assert "https://waypoint.swa.com" in html


def test_daily_summary_template_contains_required_fields() -> None:
    """daily_summary_template HTML includes summary text, risks, recommendations, and URL."""
    svc = _make_email_service()
    html = svc.daily_summary_template(
        summary="Program is progressing well.",
        key_risks=["Timeline risk in Platform"],
        recommendations=["Escalate blocker to Alex"],
        dashboard_url="https://waypoint.swa.com",
    )

    assert "Program is progressing well." in html
    assert "Timeline risk in Platform" in html
    assert "Escalate blocker to Alex" in html
    assert "https://waypoint.swa.com" in html


def test_milestone_overdue_template_uses_singular_day_label() -> None:
    """milestone_overdue_template uses 'day' (not 'days') when days_overdue == 1."""
    svc = _make_email_service()
    html = svc.milestone_overdue_template(
        milestone_title="Test milestone",
        workstream_name="Test workstream",
        days_overdue=1,
        dashboard_url="https://waypoint.swa.com",
    )
    assert "1 day" in html
    assert "1 days" not in html


# ---------------------------------------------------------------------------
# SlackService: block structure verification
# ---------------------------------------------------------------------------


def test_risk_alert_blocks_have_header_and_section() -> None:
    """build_risk_alert_blocks returns blocks with a header and a section."""
    svc = _make_slack_service()
    blocks = svc.build_risk_alert_blocks(
        risk_title="Agent missing",
        severity="critical",
        workstream_name="Agent Design",
    )

    assert len(blocks) >= 2
    block_types = [b["type"] for b in blocks]
    assert "header" in block_types
    assert "section" in block_types


def test_risk_alert_blocks_contain_workstream_name() -> None:
    """build_risk_alert_blocks header text includes the workstream name."""
    svc = _make_slack_service()
    blocks = svc.build_risk_alert_blocks(
        risk_title="Agent missing",
        severity="high",
        workstream_name="Platform",
    )

    header_block = next(b for b in blocks if b["type"] == "header")
    assert "Platform" in header_block["text"]["text"]


def test_risk_alert_blocks_severity_is_uppercased() -> None:
    """build_risk_alert_blocks renders severity in uppercase in section fields."""
    svc = _make_slack_service()
    blocks = svc.build_risk_alert_blocks(
        risk_title="Test",
        severity="critical",
        workstream_name="Test WS",
    )

    section_block = next(b for b in blocks if b["type"] == "section")
    all_field_text = " ".join(f["text"] for f in section_block["fields"])
    assert "CRITICAL" in all_field_text


def test_milestone_overdue_blocks_have_header_and_section() -> None:
    """build_milestone_overdue_blocks returns blocks with a header and a section."""
    svc = _make_slack_service()
    blocks = svc.build_milestone_overdue_blocks(
        milestone_title="MVP launch",
        workstream_name="Platform",
        days_overdue=3,
    )

    assert len(blocks) >= 2
    block_types = [b["type"] for b in blocks]
    assert "header" in block_types
    assert "section" in block_types


def test_milestone_overdue_blocks_contain_days_overdue() -> None:
    """build_milestone_overdue_blocks section fields include the days overdue count."""
    svc = _make_slack_service()
    blocks = svc.build_milestone_overdue_blocks(
        milestone_title="MVP launch",
        workstream_name="Platform",
        days_overdue=5,
    )

    section_block = next(b for b in blocks if b["type"] == "section")
    all_field_text = " ".join(f["text"] for f in section_block["fields"])
    assert "5" in all_field_text


def test_milestone_overdue_blocks_singular_day_label() -> None:
    """build_milestone_overdue_blocks uses 'day' when days_overdue == 1."""
    svc = _make_slack_service()
    blocks = svc.build_milestone_overdue_blocks(
        milestone_title="Test",
        workstream_name="Test WS",
        days_overdue=1,
    )

    section_block = next(b for b in blocks if b["type"] == "section")
    all_field_text = " ".join(f["text"] for f in section_block["fields"])
    assert "1 day" in all_field_text
    assert "1 days" not in all_field_text
