"""Email delivery service for the Waypoint Visibility Dashboard.

Provides HTML email delivery via AWS SES. When SES_ENABLED is False the service
logs the email content and returns True so local development never requires AWS
credentials or a verified sender identity.

Per 12-INTEGRATIONS.md:
- Provider: AWS SES (Simple Email Service)
- FROM_EMAIL: configured via settings.FROM_EMAIL
- In production, SES sends via IAM task role (no SMTP credentials stored in code)
- Template variables match the canonical list in 12-INTEGRATIONS.md
"""

import logging
from typing import Any

from app.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# boto3 import with graceful fallback for environments without AWS SDK
# ---------------------------------------------------------------------------

try:
    import boto3 as _boto3

    _BOTO3_AVAILABLE = True
except ImportError:
    _boto3 = None  # type: ignore[assignment]
    _BOTO3_AVAILABLE = False
    logger.warning(
        "boto3 is not installed. SES email delivery is unavailable; "
        "the dev stub will be used regardless of SES_ENABLED."
    )


class EmailService:
    """Send HTML emails via AWS SES or log them in development mode.

    Args:
        from_email:  Verified sender address (FROM_EMAIL setting).
        ses_enabled: When False the service stubs delivery by logging the
                     email content and returning True.
        aws_region:  AWS region for the SES client.
    """

    def __init__(
        self,
        from_email: str,
        ses_enabled: bool,
        aws_region: str,
    ) -> None:
        self._from_email = from_email
        self._ses_enabled = ses_enabled
        self._aws_region = aws_region
        self._client: Any = None  # Lazy-initialised on first real SES call.

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def send_email(self, to: list[str], subject: str, html_body: str) -> bool:
        """Send an HTML email to one or more recipients.

        Args:
            to:        List of recipient email addresses.
            subject:   Email subject line.
            html_body: Full HTML body content.

        Returns:
            True when the email was sent (or stubbed successfully).
            False when SES rejected the request.
        """
        if not self._ses_enabled:
            logger.info(
                "SES_ENABLED=False; stubbing email delivery. "
                "to=%s subject=%r chars=%d",
                to,
                subject,
                len(html_body),
            )
            logger.debug("Email body (stub): %s", html_body)
            return True

        if not _BOTO3_AVAILABLE:
            logger.error(
                "SES_ENABLED=True but boto3 is not installed; "
                "cannot send email to %s",
                to,
            )
            return False

        return self._send_via_ses(to, subject, html_body)

    # ------------------------------------------------------------------
    # HTML Template builders
    # ------------------------------------------------------------------

    def risk_critical_alert_template(
        self,
        risk_title: str,
        severity: str,
        workstream_name: str,
        dashboard_url: str,
    ) -> str:
        """Return an HTML email body for a critical risk alert.

        Template variables per 12-INTEGRATIONS.md:
        {{WORKSTREAM_NAME}}, {{RISK_TITLE}}, {{RISK_SEVERITY}}, {{DASHBOARD_URL}}
        """
        severity_upper = severity.upper()
        return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Critical Risk Alert</title></head>
<body style="font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f5f5f5;">
  <div style="max-width: 600px; margin: 0 auto; background: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
    <div style="background-color: #cc0000; padding: 24px; color: #ffffff;">
      <h1 style="margin: 0; font-size: 20px;">Critical Risk Alert</h1>
      <p style="margin: 8px 0 0 0; opacity: 0.9;">Waypoint Visibility Dashboard</p>
    </div>
    <div style="padding: 24px;">
      <table style="width: 100%; border-collapse: collapse; margin-bottom: 24px;">
        <tr>
          <td style="padding: 8px 0; font-weight: bold; width: 140px; color: #555;">Workstream</td>
          <td style="padding: 8px 0;">{workstream_name}</td>
        </tr>
        <tr>
          <td style="padding: 8px 0; font-weight: bold; color: #555;">Risk</td>
          <td style="padding: 8px 0;">{risk_title}</td>
        </tr>
        <tr>
          <td style="padding: 8px 0; font-weight: bold; color: #555;">Severity</td>
          <td style="padding: 8px 0;">
            <span style="background-color: #cc0000; color: white; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: bold;">{severity_upper}</span>
          </td>
        </tr>
      </table>
      <a href="{dashboard_url}" style="display: inline-block; background-color: #003087; color: #ffffff; text-decoration: none; padding: 12px 24px; border-radius: 4px; font-weight: bold;">View in Dashboard</a>
    </div>
    <div style="background-color: #f5f5f5; padding: 16px 24px; font-size: 12px; color: #888;">
      <p style="margin: 0;">Southwest Airlines Waypoint Program &mdash; Automated Alert</p>
    </div>
  </div>
</body>
</html>"""

    def milestone_overdue_template(
        self,
        milestone_title: str,
        workstream_name: str,
        days_overdue: int,
        dashboard_url: str,
    ) -> str:
        """Return an HTML email body for a milestone overdue warning.

        Template variables per 12-INTEGRATIONS.md:
        {{MILESTONE_TITLE}}, {{WORKSTREAM_NAME}}, {{DAYS_OVERDUE}}, {{DASHBOARD_URL}}
        """
        day_label = "day" if days_overdue == 1 else "days"
        return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Milestone Overdue Warning</title></head>
<body style="font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f5f5f5;">
  <div style="max-width: 600px; margin: 0 auto; background: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
    <div style="background-color: #e65c00; padding: 24px; color: #ffffff;">
      <h1 style="margin: 0; font-size: 20px;">Milestone Overdue</h1>
      <p style="margin: 8px 0 0 0; opacity: 0.9;">Waypoint Visibility Dashboard</p>
    </div>
    <div style="padding: 24px;">
      <table style="width: 100%; border-collapse: collapse; margin-bottom: 24px;">
        <tr>
          <td style="padding: 8px 0; font-weight: bold; width: 140px; color: #555;">Workstream</td>
          <td style="padding: 8px 0;">{workstream_name}</td>
        </tr>
        <tr>
          <td style="padding: 8px 0; font-weight: bold; color: #555;">Milestone</td>
          <td style="padding: 8px 0;">{milestone_title}</td>
        </tr>
        <tr>
          <td style="padding: 8px 0; font-weight: bold; color: #555;">Days Overdue</td>
          <td style="padding: 8px 0; color: #cc0000; font-weight: bold;">{days_overdue} {day_label}</td>
        </tr>
      </table>
      <p style="color: #555; margin-bottom: 24px;">This milestone has passed its target date and requires immediate attention.</p>
      <a href="{dashboard_url}" style="display: inline-block; background-color: #003087; color: #ffffff; text-decoration: none; padding: 12px 24px; border-radius: 4px; font-weight: bold;">View in Dashboard</a>
    </div>
    <div style="background-color: #f5f5f5; padding: 16px 24px; font-size: 12px; color: #888;">
      <p style="margin: 0;">Southwest Airlines Waypoint Program &mdash; Automated Alert</p>
    </div>
  </div>
</body>
</html>"""

    def daily_summary_template(
        self,
        summary: str,
        key_risks: list[str],
        recommendations: list[str],
        dashboard_url: str,
    ) -> str:
        """Return an HTML email body for the daily executive summary.

        Template variables per 12-INTEGRATIONS.md:
        {{EXEC_SUMMARY}}, {{KEY_RISKS}}, {{RECOMMENDATIONS}}, {{DASHBOARD_URL}}
        """
        risks_html = "".join(f"<li>{risk}</li>" for risk in key_risks) if key_risks else "<li>No critical risks at this time.</li>"
        recs_html = "".join(f"<li>{rec}</li>" for rec in recommendations) if recommendations else "<li>No recommendations at this time.</li>"
        return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Daily Executive Summary</title></head>
<body style="font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f5f5f5;">
  <div style="max-width: 600px; margin: 0 auto; background: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
    <div style="background-color: #003087; padding: 24px; color: #ffffff;">
      <h1 style="margin: 0; font-size: 20px;">Daily Executive Summary</h1>
      <p style="margin: 8px 0 0 0; opacity: 0.9;">Waypoint Visibility Dashboard</p>
    </div>
    <div style="padding: 24px;">
      <h2 style="font-size: 16px; color: #333; margin-top: 0;">Program Status</h2>
      <p style="color: #555; line-height: 1.6;">{summary}</p>
      <h2 style="font-size: 16px; color: #333;">Key Risks</h2>
      <ul style="color: #555; padding-left: 20px; line-height: 1.8;">{risks_html}</ul>
      <h2 style="font-size: 16px; color: #333;">Recommendations</h2>
      <ul style="color: #555; padding-left: 20px; line-height: 1.8;">{recs_html}</ul>
      <a href="{dashboard_url}" style="display: inline-block; background-color: #003087; color: #ffffff; text-decoration: none; padding: 12px 24px; border-radius: 4px; font-weight: bold; margin-top: 8px;">Open Dashboard</a>
    </div>
    <div style="background-color: #f5f5f5; padding: 16px 24px; font-size: 12px; color: #888;">
      <p style="margin: 0;">Southwest Airlines Waypoint Program &mdash; Daily Summary (7am EST)</p>
    </div>
  </div>
</body>
</html>"""

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_ses_client(self) -> Any:
        """Return (or initialise) the boto3 SES client."""
        if self._client is None:
            self._client = _boto3.client("ses", region_name=self._aws_region)
        return self._client

    def _send_via_ses(self, to: list[str], subject: str, html_body: str) -> bool:
        """Deliver an email through AWS SES.

        Returns True on success, False on any SES error.
        """
        client = self._get_ses_client()
        try:
            client.send_email(
                Source=self._from_email,
                Destination={"ToAddresses": to},
                Message={
                    "Subject": {"Data": subject, "Charset": "UTF-8"},
                    "Body": {"Html": {"Data": html_body, "Charset": "UTF-8"}},
                },
            )
            logger.info(
                "SES email sent to=%s subject=%r",
                to,
                subject,
            )
            return True
        except Exception as exc:
            logger.error(
                "SES delivery failed to=%s subject=%r error=%r",
                to,
                subject,
                exc,
            )
            return False


# ---------------------------------------------------------------------------
# Module-level singleton factory
# ---------------------------------------------------------------------------


def get_email_service() -> EmailService:
    """Return an EmailService configured from application settings.

    Suitable for use as a FastAPI dependency.
    """
    return EmailService(
        from_email=settings.FROM_EMAIL,
        ses_enabled=settings.SES_ENABLED,
        aws_region=settings.AWS_REGION,
    )
