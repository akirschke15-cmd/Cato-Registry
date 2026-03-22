"""Slack webhook notification service for the Waypoint Visibility Dashboard.

Sends structured Block Kit messages to a configured Slack webhook URL. When
SLACK_ENABLED is False the service logs the message and returns True so local
development never requires a real Slack workspace.

Per 12-INTEGRATIONS.md:
- Webhook URL: stored in Secrets Manager as SLACK_WEBHOOK_URL
- Critical alerts: #waypoint-alerts
- Milestone warnings: #waypoint-milestones
- Message format: Slack Block Kit JSON payload
"""

import json
import logging
from typing import Any

from app.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# httpx import with graceful fallback
# ---------------------------------------------------------------------------

try:
    import httpx as _httpx

    _HTTPX_AVAILABLE = True
except ImportError:
    _httpx = None  # type: ignore[assignment]
    _HTTPX_AVAILABLE = False
    logger.warning(
        "httpx is not installed. Slack webhook delivery is unavailable; "
        "the dev stub will be used regardless of SLACK_ENABLED."
    )

# Timeout for outbound Slack webhook POST requests.
_REQUEST_TIMEOUT_SECONDS = 10


class SlackService:
    """Send Slack Block Kit messages via an incoming webhook.

    Args:
        webhook_url:   Slack incoming webhook URL.
        slack_enabled: When False the service stubs delivery by logging the
                       payload and returning True.
    """

    def __init__(self, webhook_url: str, slack_enabled: bool) -> None:
        self._webhook_url = webhook_url
        self._slack_enabled = slack_enabled

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def send_message(
        self, text: str, blocks: list[dict[str, Any]] | None = None
    ) -> bool:
        """Post a message to the configured Slack channel.

        Args:
            text:   Fallback plain-text summary (used by Slack for
                    notifications when blocks are not rendered).
            blocks: Optional list of Slack Block Kit block objects.

        Returns:
            True when the message was sent (or stubbed successfully).
            False when the webhook request failed.
        """
        if not self._slack_enabled:
            payload = {"text": text}
            if blocks:
                payload["blocks"] = blocks  # type: ignore[assignment]
            logger.info(
                "SLACK_ENABLED=False; stubbing Slack message. text=%r blocks=%d",
                text,
                len(blocks) if blocks else 0,
            )
            logger.debug("Slack payload (stub): %s", json.dumps(payload))
            return True

        if not self._webhook_url:
            logger.error(
                "SLACK_ENABLED=True but SLACK_WEBHOOK_URL is empty; cannot send message."
            )
            return False

        if not _HTTPX_AVAILABLE:
            logger.error(
                "SLACK_ENABLED=True but httpx is not installed; cannot send message."
            )
            return False

        return self._post_webhook(text, blocks)

    # ------------------------------------------------------------------
    # Block Kit builders
    # ------------------------------------------------------------------

    def build_risk_alert_blocks(
        self,
        risk_title: str,
        severity: str,
        workstream_name: str,
    ) -> list[dict[str, Any]]:
        """Build Slack Block Kit blocks for a critical risk alert.

        Per 12-INTEGRATIONS.md message format: header + section + actions.
        """
        severity_upper = severity.upper()
        return [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"Critical Risk: {workstream_name}",
                    "emoji": False,
                },
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Risk:* {risk_title}",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Severity:* {severity_upper}",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Workstream:* {workstream_name}",
                    },
                ],
            },
        ]

    def build_milestone_overdue_blocks(
        self,
        milestone_title: str,
        workstream_name: str,
        days_overdue: int,
    ) -> list[dict[str, Any]]:
        """Build Slack Block Kit blocks for a milestone overdue warning.

        Per 12-INTEGRATIONS.md message format: header + section.
        """
        day_label = "day" if days_overdue == 1 else "days"
        return [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"Milestone Overdue: {workstream_name}",
                    "emoji": False,
                },
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Milestone:* {milestone_title}",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Workstream:* {workstream_name}",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Overdue by:* {days_overdue} {day_label}",
                    },
                ],
            },
        ]

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _post_webhook(
        self, text: str, blocks: list[dict[str, Any]] | None
    ) -> bool:
        """POST the message payload to the Slack incoming webhook URL.

        Returns True on HTTP 200, False on any error.
        """
        payload: dict[str, Any] = {"text": text}
        if blocks:
            payload["blocks"] = blocks

        try:
            response = _httpx.post(
                self._webhook_url,
                json=payload,
                timeout=_REQUEST_TIMEOUT_SECONDS,
            )
            if response.status_code == 200:
                logger.info(
                    "Slack message sent text=%r blocks=%d",
                    text,
                    len(blocks) if blocks else 0,
                )
                return True

            logger.error(
                "Slack webhook returned non-200 status=%d body=%r",
                response.status_code,
                response.text[:200],
            )
            return False

        except Exception as exc:
            logger.error(
                "Slack webhook POST failed text=%r error=%r",
                text,
                exc,
            )
            return False


# ---------------------------------------------------------------------------
# Module-level singleton factory
# ---------------------------------------------------------------------------


def get_slack_service() -> SlackService:
    """Return a SlackService configured from application settings.

    Suitable for use as a FastAPI dependency.
    """
    return SlackService(
        webhook_url=settings.SLACK_WEBHOOK_URL,
        slack_enabled=settings.SLACK_ENABLED,
    )
