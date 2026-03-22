"""Notification management endpoints for the Waypoint Visibility Dashboard.

Endpoints:
    GET  /notifications/config      – returns current notification feature flag status
    POST /notifications/test-email  – admin only, sends a test email to the current user
    POST /notifications/test-slack  – admin only, sends a test Slack message

All test-* endpoints are restricted to admin users to prevent notification spam
and to avoid accidental delivery to production Slack channels or SES recipients.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.config import settings
from app.dependencies import get_current_user, require_admin
from app.services.notification_service import NotificationService, get_notification_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get(
    "/config",
    status_code=status.HTTP_200_OK,
    response_model=dict,
)
async def get_notification_config(
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    """Return the current notification feature flag and channel status.

    Any authenticated user may read the config; it contains no sensitive data.
    """
    return {
        "data": {
            "enable_email_alerts": settings.ENABLE_EMAIL_ALERTS,
            "enable_slack_alerts": settings.ENABLE_SLACK_ALERTS,
            "ses_enabled": settings.SES_ENABLED,
            "slack_enabled": settings.SLACK_ENABLED,
            "from_email": settings.FROM_EMAIL,
            "slack_webhook_configured": bool(settings.SLACK_WEBHOOK_URL),
        }
    }


@router.post(
    "/test-email",
    status_code=status.HTTP_200_OK,
    response_model=dict,
)
async def test_email(
    current_user: Annotated[dict, Depends(require_admin)],
    notification_service: Annotated[
        NotificationService, Depends(get_notification_service)
    ],
) -> dict:
    """Send a test email to the authenticated admin user.

    Useful for verifying SES configuration and template rendering without
    triggering a real workstream event. The test risk alert uses synthetic
    data clearly marked as a test.

    Admin-only: prevents accidental delivery to production recipients.
    """
    recipient_email = current_user.get("email", "")
    if not recipient_email:
        return {
            "data": {
                "sent": False,
                "reason": "Authenticated user has no email address in their JWT claims.",
            }
        }

    sent = notification_service.send_risk_alert(
        risk_title="Test Risk Alert (Configuration Check)",
        severity="critical",
        workstream_name="Test Workstream",
        recipients=[recipient_email],
    )

    logger.info(
        "Test email triggered by admin user=%s sent=%s",
        current_user.get("sub"),
        sent,
    )

    return {
        "data": {
            "sent": sent,
            "recipient": recipient_email,
            "channel": "email",
        }
    }


@router.post(
    "/test-slack",
    status_code=status.HTTP_200_OK,
    response_model=dict,
)
async def test_slack(
    current_user: Annotated[dict, Depends(require_admin)],
    notification_service: Annotated[
        NotificationService, Depends(get_notification_service)
    ],
) -> dict:
    """Send a test Slack message to the configured webhook.

    Useful for verifying Slack integration without triggering a real event.
    Uses synthetic data clearly marked as a test.

    Admin-only: prevents accidental posts to production Slack channels.
    """
    # Drive through the SlackService directly for a clean test payload.
    slack_service = notification_service._slack
    blocks = slack_service.build_risk_alert_blocks(
        risk_title="Test Risk Alert (Configuration Check)",
        severity="critical",
        workstream_name="Test Workstream",
    )
    sent = slack_service.send_message(
        text="Waypoint Slack integration test — please ignore.",
        blocks=blocks,
    )

    logger.info(
        "Test Slack message triggered by admin user=%s sent=%s",
        current_user.get("sub"),
        sent,
    )

    return {
        "data": {
            "sent": sent,
            "channel": "slack",
        }
    }
