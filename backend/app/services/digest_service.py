"""Weekly digest generation service for the Waypoint Visibility Dashboard.

Assembles a full cross-workstream weekly digest including an AI-generated
executive summary, per-workstream status cards, risk summaries, and action
items. Renders the digest as a polished SWA-branded HTML email and
orchestrates delivery via EmailService.

Per 06-IMPLEMENTATION-PLAN.md (Tier 3 features) and 12-INTEGRATIONS.md.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.milestone import Milestone, MilestoneStatus
from app.models.risk_flag import RiskFlag, Severity
from app.models.status_entry import StatusEntry
from app.models.workstream import Workstream, WorkstreamStatus
from app.services.ai_service import AIService, get_ai_service
from app.services.email_service import EmailService, get_email_service
from app.services.status_aggregator import aggregate_workstream_status

logger = logging.getLogger(__name__)

_DASHBOARD_URL = "https://waypoint.swa.com"

# Health colour → display-friendly label and hex accent used in HTML cards.
_HEALTH_LABEL: dict[str, str] = {
    "green": "On Track",
    "yellow": "At Risk",
    "red": "Blocked",
}

_HEALTH_COLOR_HEX: dict[str, str] = {
    "green": "#28a745",
    "yellow": "#e6a817",
    "red": "#dc3545",
}

_HEALTH_BG_HEX: dict[str, str] = {
    "green": "#f0fff4",
    "yellow": "#fffbf0",
    "red": "#fff5f5",
}


class DigestService:
    """Generate and deliver the weekly Waypoint program digest.

    Args:
        email_service: Pre-configured EmailService for delivery.
        ai_service:    Pre-configured AIService for executive summary generation.
    """

    def __init__(self, email_service: EmailService, ai_service: AIService) -> None:
        self._email = email_service
        self._ai = ai_service

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_weekly_digest(self, db: Session) -> dict[str, Any]:
        """Assemble the full weekly digest payload from live database state.

        Fetches all active workstreams, recent status entries, risk flag
        activity, and milestone changes from the past seven days. Calls the
        AI service for an executive summary (falls back gracefully when AI is
        disabled).

        Returns:
            dict with keys:
                executive_summary (str)
                workstream_summaries (list[dict])
                week_highlights (list[str])
                action_items (list[str])
                generated_at (str) ISO-8601 UTC timestamp
        """
        now_utc = datetime.now(timezone.utc)
        week_ago = now_utc - timedelta(days=7)

        active_workstreams = self._fetch_active_workstreams(db)

        workstream_summaries: list[dict[str, Any]] = []
        ai_input_data: list[dict[str, Any]] = []

        for ws in active_workstreams:
            try:
                breakdown = aggregate_workstream_status(db, ws.id)
            except Exception:
                logger.exception(
                    "Failed to aggregate health for workstream=%s; skipping", ws.id
                )
                continue

            recent_entries = self._fetch_recent_status_entries(db, ws.id, week_ago)
            recent_risks = self._fetch_recent_risks(db, ws.id, week_ago)
            milestone_changes = self._fetch_milestone_changes(db, ws.id)

            key_updates = self._extract_key_updates(recent_entries)
            risks_summary = [
                {"title": r.title, "severity": r.severity.value, "is_active": r.is_active}
                for r in recent_risks
            ]

            ws_summary: dict[str, Any] = {
                "name": ws.name,
                "health": breakdown["health_color"],
                "health_label": _HEALTH_LABEL.get(breakdown["health_color"], "Unknown"),
                "health_score": breakdown["health_score"],
                "progress": breakdown["progress_pct"],
                "status": breakdown["workstream_status"],
                "key_updates": key_updates,
                "risks": risks_summary,
                "milestone_changes": milestone_changes,
                "active_blocker_count": breakdown["active_blocker_count"],
                "active_risk_count": breakdown["active_risk_count"],
            }
            workstream_summaries.append(ws_summary)

            # Build reduced payload for AI prompt (avoid sending full HTML content).
            ai_input_data.append(
                {
                    "name": ws.name,
                    "health": breakdown["health_color"],
                    "progress_pct": breakdown["progress_pct"],
                    "active_risk_count": breakdown["active_risk_count"],
                    "has_critical_risk": breakdown["has_critical_risk"],
                    "latest_summary": breakdown.get("latest_summary") or "",
                }
            )

        executive_summary_data = self._generate_executive_summary(ai_input_data)
        week_highlights = self._derive_week_highlights(workstream_summaries)
        action_items = self._derive_action_items(workstream_summaries)

        return {
            "executive_summary": executive_summary_data.get(
                "summary",
                "No summary available.",
            ),
            "workstream_summaries": workstream_summaries,
            "week_highlights": week_highlights,
            "action_items": action_items,
            "generated_at": now_utc.isoformat(),
        }

    def build_digest_html(self, digest_data: dict[str, Any]) -> str:
        """Render the weekly digest payload as a polished SWA-branded HTML email.

        Args:
            digest_data: Output dict from generate_weekly_digest.

        Returns:
            Complete HTML document string suitable for SES delivery.
        """
        executive_summary = digest_data.get("executive_summary", "")
        workstream_summaries = digest_data.get("workstream_summaries", [])
        week_highlights = digest_data.get("week_highlights", [])
        action_items = digest_data.get("action_items", [])
        generated_at = digest_data.get("generated_at", "")

        workstream_cards_html = self._render_workstream_cards(workstream_summaries)
        highlights_html = self._render_list_items(week_highlights, fallback="No highlights this week.")
        action_items_html = self._render_list_items(action_items, fallback="No action items identified.")
        risks_table_html = self._render_risks_table(workstream_summaries)

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Waypoint Weekly Digest</title>
</head>
<body style="margin:0;padding:0;background-color:#f0f2f5;font-family:Arial,sans-serif;">
  <div style="max-width:720px;margin:32px auto;background:#ffffff;border-radius:10px;overflow:hidden;box-shadow:0 4px 12px rgba(0,0,0,0.12);">

    <!-- Header -->
    <div style="background:linear-gradient(135deg,#003087 0%,#001f5b 100%);padding:32px 36px;">
      <table style="width:100%;border-collapse:collapse;">
        <tr>
          <td>
            <h1 style="margin:0;font-size:22px;color:#ffffff;letter-spacing:0.5px;">Waypoint Program</h1>
            <p style="margin:6px 0 0;font-size:14px;color:#c8d8f0;opacity:0.9;">Weekly Digest &mdash; Cross-Workstream Summary</p>
          </td>
          <td style="text-align:right;vertical-align:top;">
            <span style="background-color:#c9a227;color:#ffffff;font-size:11px;font-weight:bold;padding:4px 10px;border-radius:12px;letter-spacing:0.5px;">WEEKLY REPORT</span>
          </td>
        </tr>
      </table>
    </div>

    <!-- Executive Summary -->
    <div style="padding:28px 36px 20px;">
      <h2 style="margin:0 0 12px;font-size:16px;color:#003087;border-bottom:2px solid #c9a227;padding-bottom:8px;">Executive Summary</h2>
      <p style="color:#444;line-height:1.7;margin:0;">{executive_summary}</p>
    </div>

    <!-- Week Highlights -->
    <div style="padding:0 36px 20px;">
      <h2 style="margin:0 0 12px;font-size:16px;color:#003087;border-bottom:2px solid #c9a227;padding-bottom:8px;">Week Highlights</h2>
      <ul style="color:#444;padding-left:20px;margin:0;line-height:1.8;">{highlights_html}</ul>
    </div>

    <!-- Workstream Status Cards -->
    <div style="padding:0 36px 20px;">
      <h2 style="margin:0 0 16px;font-size:16px;color:#003087;border-bottom:2px solid #c9a227;padding-bottom:8px;">Workstream Status</h2>
      {workstream_cards_html}
    </div>

    <!-- Risk Summary Table -->
    <div style="padding:0 36px 20px;">
      <h2 style="margin:0 0 12px;font-size:16px;color:#003087;border-bottom:2px solid #c9a227;padding-bottom:8px;">Active Risks This Week</h2>
      {risks_table_html}
    </div>

    <!-- Action Items -->
    <div style="padding:0 36px 28px;">
      <h2 style="margin:0 0 12px;font-size:16px;color:#003087;border-bottom:2px solid #c9a227;padding-bottom:8px;">Action Items</h2>
      <ul style="color:#444;padding-left:20px;margin:0;line-height:1.8;">{action_items_html}</ul>
      <div style="margin-top:24px;">
        <a href="{_DASHBOARD_URL}" style="display:inline-block;background-color:#003087;color:#ffffff;text-decoration:none;padding:12px 28px;border-radius:5px;font-weight:bold;font-size:14px;">Open Dashboard</a>
      </div>
    </div>

    <!-- Footer -->
    <div style="background-color:#f5f7fa;border-top:1px solid #e0e4ea;padding:18px 36px;font-size:12px;color:#888;">
      <table style="width:100%;border-collapse:collapse;">
        <tr>
          <td>Southwest Airlines &mdash; Waypoint Program Weekly Digest</td>
          <td style="text-align:right;color:#aaa;">{generated_at[:10] if generated_at else ""}</td>
        </tr>
      </table>
    </div>

  </div>
</body>
</html>"""

    def send_weekly_digest(self, db: Session, recipients: list[str]) -> bool:
        """Generate, render, and send the weekly digest to the given recipients.

        Args:
            db:         Active SQLAlchemy session.
            recipients: List of recipient email addresses.

        Returns:
            True when the email was sent (or stubbed) successfully.
        """
        logger.info(
            "Generating weekly digest for recipients=%s",
            recipients,
        )
        try:
            digest_data = self.generate_weekly_digest(db)
        except Exception:
            logger.exception("Failed to generate weekly digest; aborting send.")
            return False

        html_body = self.build_digest_html(digest_data)
        subject = "[Waypoint] Weekly Program Digest"

        sent = self._email.send_email(
            to=recipients,
            subject=subject,
            html_body=html_body,
        )

        if sent:
            logger.info(
                "Weekly digest sent successfully to %d recipient(s).", len(recipients)
            )
        else:
            logger.error(
                "Weekly digest email delivery failed for recipients=%s", recipients
            )

        return sent

    # ------------------------------------------------------------------
    # Internal helpers: data assembly
    # ------------------------------------------------------------------

    def _fetch_active_workstreams(self, db: Session) -> list[Workstream]:
        """Return all workstreams that are not in COMPLETE status."""
        stmt = select(Workstream).where(
            Workstream.status != WorkstreamStatus.COMPLETE
        )
        return list(db.scalars(stmt).all())

    def _fetch_recent_status_entries(
        self, db: Session, workstream_id: Any, since: datetime
    ) -> list[StatusEntry]:
        """Return status entries for the workstream created within the past week."""
        stmt = (
            select(StatusEntry)
            .where(
                StatusEntry.workstream_id == workstream_id,
                StatusEntry.created_at >= since,
            )
            .order_by(StatusEntry.created_at.desc())
        )
        return list(db.scalars(stmt).all())

    def _fetch_recent_risks(
        self, db: Session, workstream_id: Any, since: datetime
    ) -> list[RiskFlag]:
        """Return risk flags for the workstream that were created or resolved in the past week."""
        stmt = (
            select(RiskFlag)
            .where(
                RiskFlag.workstream_id == workstream_id,
                RiskFlag.created_at >= since,
            )
            .order_by(RiskFlag.severity)
        )
        return list(db.scalars(stmt).all())

    def _fetch_milestone_changes(
        self, db: Session, workstream_id: Any
    ) -> list[dict[str, Any]]:
        """Return milestones that are overdue or were completed recently."""
        from datetime import date

        today = date.today()
        stmt = select(Milestone).where(
            Milestone.workstream_id == workstream_id,
            Milestone.status.in_(
                [MilestoneStatus.MISSED, MilestoneStatus.COMPLETE, MilestoneStatus.IN_PROGRESS]
            ),
        )
        milestones = db.scalars(stmt).all()

        changes: list[dict[str, Any]] = []
        for ms in milestones:
            is_overdue = (
                ms.status not in (MilestoneStatus.COMPLETE, MilestoneStatus.MISSED)
                and ms.target_date is not None
                and ms.target_date < today
            )
            changes.append(
                {
                    "title": ms.title,
                    "status": ms.status.value,
                    "target_date": ms.target_date.isoformat() if ms.target_date else None,
                    "is_overdue": is_overdue,
                }
            )
        return changes

    def _extract_key_updates(self, status_entries: list[StatusEntry]) -> list[str]:
        """Pull the summary text from each recent status entry."""
        return [entry.summary for entry in status_entries if entry.summary]

    def _generate_executive_summary(
        self, workstreams_data: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Delegate to AI service; fall back gracefully when AI is unavailable."""
        if not workstreams_data:
            return {
                "summary": "No active workstreams to summarize this week.",
                "key_risks": [],
                "recommendations": [],
            }
        try:
            return self._ai.generate_executive_summary(workstreams_data)
        except Exception:
            logger.warning(
                "AI executive summary failed; using rule-based fallback.",
                exc_info=True,
            )
            return self._fallback_executive_summary(workstreams_data)

    def _fallback_executive_summary(
        self, workstreams_data: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Rule-based summary used when AI service is unavailable."""
        total = len(workstreams_data)
        red_count = sum(1 for w in workstreams_data if w.get("health") == "red")
        yellow_count = sum(1 for w in workstreams_data if w.get("health") == "yellow")
        green_count = total - red_count - yellow_count

        summary_parts = [
            f"The Waypoint program currently has {total} active workstream(s): "
            f"{green_count} on track, {yellow_count} at risk, and {red_count} blocked."
        ]

        blocked_names = [w["name"] for w in workstreams_data if w.get("health") == "red"]
        if blocked_names:
            summary_parts.append(
                f"Immediate attention required on: {', '.join(blocked_names)}."
            )

        return {
            "summary": " ".join(summary_parts),
            "key_risks": [],
            "recommendations": [],
        }

    def _derive_week_highlights(
        self, workstream_summaries: list[dict[str, Any]]
    ) -> list[str]:
        """Generate plain-text highlight bullets from workstream data."""
        highlights: list[str] = []

        completed_milestones = [
            f"{ws['name']}: milestone '{ms['title']}' completed"
            for ws in workstream_summaries
            for ms in ws.get("milestone_changes", [])
            if ms.get("status") == "complete"
        ]
        highlights.extend(completed_milestones)

        for ws in workstream_summaries:
            if ws.get("health") == "green" and ws.get("progress", 0) >= 80:
                highlights.append(
                    f"{ws['name']} is {ws['progress']:.0f}% complete and on track."
                )

        if not highlights:
            highlights.append("All workstreams continued steady progress this week.")

        return highlights

    def _derive_action_items(
        self, workstream_summaries: list[dict[str, Any]]
    ) -> list[str]:
        """Derive concrete action items from workstream health and risk data."""
        items: list[str] = []

        for ws in workstream_summaries:
            if ws.get("health") == "red":
                items.append(
                    f"URGENT: Resolve blockers in {ws['name']} "
                    f"({ws.get('active_blocker_count', 0)} active blocker(s))."
                )

        for ws in workstream_summaries:
            if ws.get("health") == "yellow":
                items.append(
                    f"Review risk mitigation plan for {ws['name']} "
                    f"({ws.get('active_risk_count', 0)} active risk(s))."
                )

        overdue = [
            f"Address overdue milestone '{ms['title']}' in {ws['name']}."
            for ws in workstream_summaries
            for ms in ws.get("milestone_changes", [])
            if ms.get("is_overdue")
        ]
        items.extend(overdue)

        if not items:
            items.append("No critical action items this week — maintain current velocity.")

        return items

    # ------------------------------------------------------------------
    # Internal helpers: HTML rendering
    # ------------------------------------------------------------------

    def _render_workstream_cards(
        self, workstream_summaries: list[dict[str, Any]]
    ) -> str:
        """Render each workstream as a colour-coded status card."""
        if not workstream_summaries:
            return '<p style="color:#888;font-style:italic;">No active workstreams found.</p>'

        cards: list[str] = []
        for ws in workstream_summaries:
            health = ws.get("health", "green")
            color_hex = _HEALTH_COLOR_HEX.get(health, "#6c757d")
            bg_hex = _HEALTH_BG_HEX.get(health, "#f8f9fa")
            health_label = _HEALTH_LABEL.get(health, "Unknown")

            progress = ws.get("progress", 0)
            risk_count = ws.get("active_risk_count", 0)
            blocker_count = ws.get("active_blocker_count", 0)

            key_updates = ws.get("key_updates", [])
            updates_html = (
                "".join(f"<li>{u}</li>" for u in key_updates[:3])
                if key_updates
                else "<li style='color:#aaa;'>No status updates this week.</li>"
            )

            cards.append(f"""
<div style="border:1px solid {color_hex};border-left:5px solid {color_hex};border-radius:6px;margin-bottom:14px;background:{bg_hex};overflow:hidden;">
  <table style="width:100%;border-collapse:collapse;">
    <tr>
      <td style="padding:14px 16px;">
        <strong style="font-size:15px;color:#1a1a2e;">{ws.get('name', 'Unknown')}</strong>
        <span style="margin-left:10px;background:{color_hex};color:#fff;font-size:11px;font-weight:bold;padding:2px 8px;border-radius:10px;">{health_label}</span>
      </td>
      <td style="padding:14px 16px;text-align:right;color:#555;font-size:13px;">
        Progress: <strong>{progress:.0f}%</strong>
        &nbsp;&nbsp;|&nbsp;&nbsp;
        Risks: <strong style="color:{'#dc3545' if risk_count > 0 else '#28a745'};">{risk_count}</strong>
        &nbsp;&nbsp;|&nbsp;&nbsp;
        Blockers: <strong style="color:{'#dc3545' if blocker_count > 0 else '#28a745'};">{blocker_count}</strong>
      </td>
    </tr>
    <tr>
      <td colspan="2" style="padding:0 16px 14px;">
        <div style="font-size:12px;color:#555;">
          <strong>Key Updates:</strong>
          <ul style="margin:4px 0 0;padding-left:18px;line-height:1.7;">{updates_html}</ul>
        </div>
      </td>
    </tr>
  </table>
</div>""")

        return "\n".join(cards)

    def _render_risks_table(
        self, workstream_summaries: list[dict[str, Any]]
    ) -> str:
        """Render all active risks from all workstreams as an HTML table."""
        all_risks: list[tuple[str, str, str, bool]] = []  # (workstream, title, severity, is_active)
        for ws in workstream_summaries:
            for risk in ws.get("risks", []):
                all_risks.append(
                    (ws.get("name", ""), risk.get("title", ""), risk.get("severity", ""), risk.get("is_active", True))
                )

        if not all_risks:
            return '<p style="color:#888;font-style:italic;">No new risk activity this week.</p>'

        severity_color: dict[str, str] = {
            "critical": "#dc3545",
            "high": "#e6a817",
            "medium": "#0d6efd",
            "low": "#6c757d",
        }

        rows = ""
        for ws_name, title, sev, is_active in all_risks:
            sev_color = severity_color.get(sev, "#6c757d")
            status_label = "Active" if is_active else "Resolved"
            status_color = "#dc3545" if is_active else "#28a745"
            rows += f"""
  <tr>
    <td style="padding:9px 12px;border-bottom:1px solid #eee;">{ws_name}</td>
    <td style="padding:9px 12px;border-bottom:1px solid #eee;">{title}</td>
    <td style="padding:9px 12px;border-bottom:1px solid #eee;">
      <span style="background:{sev_color};color:#fff;font-size:11px;font-weight:bold;padding:2px 7px;border-radius:4px;">{sev.upper()}</span>
    </td>
    <td style="padding:9px 12px;border-bottom:1px solid #eee;color:{status_color};font-weight:bold;">{status_label}</td>
  </tr>"""

        return f"""<table style="width:100%;border-collapse:collapse;font-size:13px;">
  <thead>
    <tr style="background:#f5f7fa;">
      <th style="padding:10px 12px;text-align:left;color:#555;font-weight:bold;border-bottom:2px solid #dde2ea;">Workstream</th>
      <th style="padding:10px 12px;text-align:left;color:#555;font-weight:bold;border-bottom:2px solid #dde2ea;">Risk</th>
      <th style="padding:10px 12px;text-align:left;color:#555;font-weight:bold;border-bottom:2px solid #dde2ea;">Severity</th>
      <th style="padding:10px 12px;text-align:left;color:#555;font-weight:bold;border-bottom:2px solid #dde2ea;">Status</th>
    </tr>
  </thead>
  <tbody>{rows}</tbody>
</table>"""

    @staticmethod
    def _render_list_items(items: list[str], fallback: str = "") -> str:
        """Convert a list of strings to HTML <li> elements."""
        if not items:
            return f'<li style="color:#aaa;">{fallback}</li>'
        return "".join(f"<li>{item}</li>" for item in items)


# ---------------------------------------------------------------------------
# Module-level singleton factory
# ---------------------------------------------------------------------------


def get_digest_service() -> DigestService:
    """Return a DigestService configured from application settings.

    Suitable for use as a FastAPI dependency.
    """
    return DigestService(
        email_service=get_email_service(),
        ai_service=get_ai_service(),
    )
