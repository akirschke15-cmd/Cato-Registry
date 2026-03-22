"""Notification orchestration service for the Waypoint Visibility Dashboard.

Routes outbound notifications to the appropriate channels (email, Slack) based
on feature flags. Each public method corresponds to a specific notification event
defined in 08-BUSINESS-LOGIC.md and 12-INTEGRATIONS.md.

Feature flag routing:
- ENABLE_EMAIL_ALERTS → delivers via EmailService
- ENABLE_SLACK_ALERTS → delivers via SlackService
- A notification call returns True if at least one channel sent successfully.
- If all channels are disabled the method returns False and logs a warning.
"""

import logging

from app.config import settings
from app.services.email_service import EmailService, get_email_service
from app.services.slack_service import SlackService, get_slack_service

logger = logging.getLogger(__name__)

# Placeholder dashboard URL used in email templates when a per-resource URL is
# not yet known. In production this should be resolved from settings.
_DASHBOARD_URL = "https://waypoint.swa.com"


class NotificationService:
    """Orchestrate notification delivery across email and Slack channels.

    Args:
        email_service: EmailService instance used for SES delivery.
        slack_service: SlackService instance used for webhook delivery.
    """

    def __init__(
        self,
        email_service: EmailService,
        slack_service: SlackService,
    ) -> None:
        self._email = email_service
        self._slack = slack_service

    # ------------------------------------------------------------------
    # Public notification methods
    # ------------------------------------------------------------------

    def send_risk_alert(
        self,
        risk_title: str,
        severity: str,
        workstream_name: str,
        recipients: list[str],
    ) -> bool:
        """Send a critical risk alert to email and/or Slack.

        Per 08-BUSINESS-LOGIC.md: critical risk → Slack + Email to workstream
        lead and Tamara. Retry semantics (3x, exp backoff) are the caller's
        responsibility when wrapping this in a job queue.

        Args:
            risk_title:       Short title of the risk being flagged.
            severity:         Severity level (critical/high/medium/low).
            workstream_name:  Human-readable workstream name.
            recipients:       Email addresses to notify.

        Returns:
            True if at least one channel delivered the notification.
        """
        logger.info(
            "Sending risk alert: workstream=%r risk=%r severity=%r recipients=%s",
            workstream_name,
            risk_title,
            severity,
            recipients,
        )

        sent_any = False

        if settings.ENABLE_EMAIL_ALERTS:
            subject = f"[Waypoint] Critical Risk: {risk_title} ({workstream_name})"
            html_body = self._email.risk_critical_alert_template(
                risk_title=risk_title,
                severity=severity,
                workstream_name=workstream_name,
                dashboard_url=_DASHBOARD_URL,
            )
            email_ok = self._email.send_email(
                to=recipients, subject=subject, html_body=html_body
            )
            if email_ok:
                sent_any = True
            else:
                logger.warning(
                    "Email delivery failed for risk alert: workstream=%r risk=%r",
                    workstream_name,
                    risk_title,
                )
        else:
            logger.debug("ENABLE_EMAIL_ALERTS=False; skipping email for risk alert.")

        if settings.ENABLE_SLACK_ALERTS:
            blocks = self._slack.build_risk_alert_blocks(
                risk_title=risk_title,
                severity=severity,
                workstream_name=workstream_name,
            )
            slack_text = f"Critical Risk: {risk_title} ({workstream_name}) — {severity.upper()}"
            slack_ok = self._slack.send_message(text=slack_text, blocks=blocks)
            if slack_ok:
                sent_any = True
            else:
                logger.warning(
                    "Slack delivery failed for risk alert: workstream=%r risk=%r",
                    workstream_name,
                    risk_title,
                )
        else:
            logger.debug("ENABLE_SLACK_ALERTS=False; skipping Slack for risk alert.")

        if not sent_any:
            logger.warning(
                "All notification channels disabled or failed for risk alert: "
                "workstream=%r risk=%r",
                workstream_name,
                risk_title,
            )

        return sent_any

    def send_milestone_overdue(
        self,
        milestone_title: str,
        workstream_name: str,
        days_overdue: int,
        recipients: list[str],
    ) -> bool:
        """Send a milestone overdue warning to email and/or Slack.

        Per 08-BUSINESS-LOGIC.md: batched nightly at 6pm EST; 1x daily until
        resolved. Scheduling is the caller's responsibility.

        Args:
            milestone_title:  Name of the overdue milestone.
            workstream_name:  Human-readable workstream name.
            days_overdue:     Number of calendar days past the target date.
            recipients:       Email addresses to notify.

        Returns:
            True if at least one channel delivered the notification.
        """
        logger.info(
            "Sending milestone overdue: workstream=%r milestone=%r days_overdue=%d recipients=%s",
            workstream_name,
            milestone_title,
            days_overdue,
            recipients,
        )

        sent_any = False

        if settings.ENABLE_EMAIL_ALERTS:
            subject = (
                f"[Waypoint] Milestone Overdue: {milestone_title} ({workstream_name})"
            )
            html_body = self._email.milestone_overdue_template(
                milestone_title=milestone_title,
                workstream_name=workstream_name,
                days_overdue=days_overdue,
                dashboard_url=_DASHBOARD_URL,
            )
            email_ok = self._email.send_email(
                to=recipients, subject=subject, html_body=html_body
            )
            if email_ok:
                sent_any = True
            else:
                logger.warning(
                    "Email delivery failed for milestone overdue: workstream=%r milestone=%r",
                    workstream_name,
                    milestone_title,
                )
        else:
            logger.debug(
                "ENABLE_EMAIL_ALERTS=False; skipping email for milestone overdue."
            )

        if settings.ENABLE_SLACK_ALERTS:
            blocks = self._slack.build_milestone_overdue_blocks(
                milestone_title=milestone_title,
                workstream_name=workstream_name,
                days_overdue=days_overdue,
            )
            day_label = "day" if days_overdue == 1 else "days"
            slack_text = (
                f"Milestone Overdue: {milestone_title} ({workstream_name}) "
                f"— {days_overdue} {day_label} past target date"
            )
            slack_ok = self._slack.send_message(text=slack_text, blocks=blocks)
            if slack_ok:
                sent_any = True
            else:
                logger.warning(
                    "Slack delivery failed for milestone overdue: workstream=%r milestone=%r",
                    workstream_name,
                    milestone_title,
                )
        else:
            logger.debug(
                "ENABLE_SLACK_ALERTS=False; skipping Slack for milestone overdue."
            )

        if not sent_any:
            logger.warning(
                "All notification channels disabled or failed for milestone overdue: "
                "workstream=%r milestone=%r",
                workstream_name,
                milestone_title,
            )

        return sent_any

    def send_daily_summary(
        self,
        summary_text: str,
        key_risks: list[str],
        recommendations: list[str],
        recipients: list[str],
    ) -> bool:
        """Send the daily executive summary email.

        Per 08-BUSINESS-LOGIC.md: scheduled 7am EST for Tamara. Scheduling is
        the caller's responsibility (Celery beat or APScheduler).

        Args:
            summary_text:     AI-generated executive summary narrative.
            key_risks:        Bulleted list of key risks (plain text items).
            recommendations:  Bulleted list of recommendations.
            recipients:       Email addresses to notify.

        Returns:
            True if at least one channel delivered the notification.
        """
        logger.info(
            "Sending daily summary: recipients=%s risks=%d recommendations=%d",
            recipients,
            len(key_risks),
            len(recommendations),
        )

        sent_any = False

        if settings.ENABLE_EMAIL_ALERTS:
            subject = "[Waypoint] Daily Executive Summary"
            html_body = self._email.daily_summary_template(
                summary=summary_text,
                key_risks=key_risks,
                recommendations=recommendations,
                dashboard_url=_DASHBOARD_URL,
            )
            email_ok = self._email.send_email(
                to=recipients, subject=subject, html_body=html_body
            )
            if email_ok:
                sent_any = True
            else:
                logger.warning("Email delivery failed for daily summary.")
        else:
            logger.debug("ENABLE_EMAIL_ALERTS=False; skipping email for daily summary.")

        # Daily summary is email-only per 08-BUSINESS-LOGIC.md; Slack is
        # optional and only used when the flag is explicitly enabled.
        if settings.ENABLE_SLACK_ALERTS:
            risks_text = "\n".join(f"• {r}" for r in key_risks) if key_risks else "None"
            slack_text = (
                f"*Daily Executive Summary*\n{summary_text}\n\n"
                f"*Key Risks:*\n{risks_text}"
            )
            slack_ok = self._slack.send_message(text=slack_text)
            if slack_ok:
                sent_any = True
            else:
                logger.warning("Slack delivery failed for daily summary.")
        else:
            logger.debug("ENABLE_SLACK_ALERTS=False; skipping Slack for daily summary.")

        if not sent_any:
            logger.warning(
                "All notification channels disabled or failed for daily summary."
            )

        return sent_any

    def send_weekly_report(
        self,
        workstreams_summary: list[dict],
        recipients: list[str],
    ) -> bool:
        """Send the weekly risk report to Tamara and all workstream leads.

        Per 08-BUSINESS-LOGIC.md: scheduled Monday 9am EST. Scheduling is the
        caller's responsibility.

        Args:
            workstreams_summary: List of dicts, each with keys:
                                 name (str), status (str), health (str),
                                 risk_count (int), milestone_count (int).
            recipients:          Email addresses to notify.

        Returns:
            True if at least one channel delivered the notification.
        """
        logger.info(
            "Sending weekly report: workstreams=%d recipients=%s",
            len(workstreams_summary),
            recipients,
        )

        sent_any = False

        if settings.ENABLE_EMAIL_ALERTS:
            html_body = self._build_weekly_report_html(workstreams_summary)
            subject = "[Waypoint] Weekly Risk Report"
            email_ok = self._email.send_email(
                to=recipients, subject=subject, html_body=html_body
            )
            if email_ok:
                sent_any = True
            else:
                logger.warning("Email delivery failed for weekly report.")
        else:
            logger.debug("ENABLE_EMAIL_ALERTS=False; skipping email for weekly report.")

        if settings.ENABLE_SLACK_ALERTS:
            lines = [f"*Weekly Risk Report* — {len(workstreams_summary)} workstream(s)"]
            for ws in workstreams_summary:
                lines.append(
                    f"• *{ws.get('name', 'Unknown')}* — "
                    f"Status: {ws.get('status', 'N/A')}, "
                    f"Health: {ws.get('health', 'N/A')}, "
                    f"Risks: {ws.get('risk_count', 0)}"
                )
            slack_text = "\n".join(lines)
            slack_ok = self._slack.send_message(text=slack_text)
            if slack_ok:
                sent_any = True
            else:
                logger.warning("Slack delivery failed for weekly report.")
        else:
            logger.debug(
                "ENABLE_SLACK_ALERTS=False; skipping Slack for weekly report."
            )

        if not sent_any:
            logger.warning(
                "All notification channels disabled or failed for weekly report."
            )

        return sent_any

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_weekly_report_html(self, workstreams_summary: list[dict]) -> str:
        """Return an HTML email body for the weekly risk report."""
        rows_html = ""
        for ws in workstreams_summary:
            name = ws.get("name", "Unknown")
            status = ws.get("status", "N/A")
            health = ws.get("health", "N/A")
            risk_count = ws.get("risk_count", 0)
            milestone_count = ws.get("milestone_count", 0)

            health_color = "#28a745" if health == "GREEN" else ("#ffc107" if health == "YELLOW" else "#dc3545")
            rows_html += f"""
        <tr>
          <td style="padding: 10px; border-bottom: 1px solid #eee;">{name}</td>
          <td style="padding: 10px; border-bottom: 1px solid #eee;">{status}</td>
          <td style="padding: 10px; border-bottom: 1px solid #eee;">
            <span style="color: {health_color}; font-weight: bold;">{health}</span>
          </td>
          <td style="padding: 10px; border-bottom: 1px solid #eee; text-align: center;">{risk_count}</td>
          <td style="padding: 10px; border-bottom: 1px solid #eee; text-align: center;">{milestone_count}</td>
        </tr>"""

        return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Weekly Risk Report</title></head>
<body style="font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f5f5f5;">
  <div style="max-width: 700px; margin: 0 auto; background: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
    <div style="background-color: #003087; padding: 24px; color: #ffffff;">
      <h1 style="margin: 0; font-size: 20px;">Weekly Risk Report</h1>
      <p style="margin: 8px 0 0 0; opacity: 0.9;">Waypoint Visibility Dashboard</p>
    </div>
    <div style="padding: 24px;">
      <table style="width: 100%; border-collapse: collapse;">
        <thead>
          <tr style="background-color: #f8f9fa;">
            <th style="padding: 10px; text-align: left; border-bottom: 2px solid #dee2e6;">Workstream</th>
            <th style="padding: 10px; text-align: left; border-bottom: 2px solid #dee2e6;">Status</th>
            <th style="padding: 10px; text-align: left; border-bottom: 2px solid #dee2e6;">Health</th>
            <th style="padding: 10px; text-align: center; border-bottom: 2px solid #dee2e6;">Risks</th>
            <th style="padding: 10px; text-align: center; border-bottom: 2px solid #dee2e6;">Milestones</th>
          </tr>
        </thead>
        <tbody>{rows_html}</tbody>
      </table>
      <a href="{_DASHBOARD_URL}" style="display: inline-block; background-color: #003087; color: #ffffff; text-decoration: none; padding: 12px 24px; border-radius: 4px; font-weight: bold; margin-top: 24px;">Open Dashboard</a>
    </div>
    <div style="background-color: #f5f5f5; padding: 16px 24px; font-size: 12px; color: #888;">
      <p style="margin: 0;">Southwest Airlines Waypoint Program &mdash; Weekly Report (Monday 9am EST)</p>
    </div>
  </div>
</body>
</html>"""


# ---------------------------------------------------------------------------
# Module-level singleton factory
# ---------------------------------------------------------------------------


def get_notification_service() -> NotificationService:
    """Return a NotificationService configured from application settings.

    Suitable for use as a FastAPI dependency.
    """
    return NotificationService(
        email_service=get_email_service(),
        slack_service=get_slack_service(),
    )
