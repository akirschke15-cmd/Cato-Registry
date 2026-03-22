"""Export service for meeting-ready report generation.

Assembles all workstream data into structured formats suitable for PDF and
PowerPoint export. The PDF path uses HTML-to-bytes encoding (UTF-8 HTML that
browsers or headless tools can print to PDF). The PPT path returns structured
slide data consumable by the SWA PPT template skill.

No third-party PDF/PPT libraries are required at this layer — the structured
data contracts are the integration surface; rendering is delegated to the
caller's preferred tool.
"""

import logging
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.milestone import Milestone, MilestoneStatus
from app.models.risk_flag import RiskFlag, Severity
from app.models.status_entry import StatusEntry
from app.models.workstream import Workstream, WorkstreamStatus
from app.services.status_aggregator import aggregate_workstream_status

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Slide content-type constants
# ---------------------------------------------------------------------------
SLIDE_TYPE_TITLE = "title"
SLIDE_TYPE_BULLETS = "bullets"
SLIDE_TYPE_GRID = "grid"
SLIDE_TYPE_MATRIX = "matrix"
SLIDE_TYPE_TIMELINE = "timeline"


class ExportService:
    """Assembles all data needed for meeting-ready export in any format."""

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_export_data(self, db: Session) -> dict[str, Any]:
        """Assemble the full export payload from live database state.

        Returns a structured dict with all sections that PDF and PPT
        renderers consume.  Calling code should not need to touch the
        database directly after this call.
        """
        workstreams = self._fetch_workstreams(db)
        health_rows = self._compute_health_rows(db, workstreams)
        risks = self._fetch_active_risks(db)
        milestones = self._fetch_upcoming_milestones(db)
        trends = self._fetch_recent_trends(db, workstreams)

        summary_stats = self._compute_summary_stats(health_rows)
        risk_matrix = self._build_risk_matrix(risks)
        recommendations = self._derive_recommendations(health_rows, risks)

        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "report_date": date.today().isoformat(),
            "summary_stats": summary_stats,
            "workstreams": health_rows,
            "risk_matrix": risk_matrix,
            "milestones": milestones,
            "health_trends": trends,
            "recommendations": recommendations,
        }

    def generate_ppt_data(self, db: Session) -> dict[str, Any]:
        """Return structured slide data for PPT generation.

        Each slide dict carries: title, subtitle, content_type, content,
        and notes.  The content field structure depends on content_type:

        - title      → {"headline": str, "date": str}
        - bullets    → {"items": list[str]}
        - grid       → {"columns": list[str], "rows": list[list[str]]}
        - matrix     → {"rows": list[dict], "columns": list[str]}
        - timeline   → {"events": list[dict]}
        """
        export_data = self.generate_export_data(db)
        stats = export_data["summary_stats"]

        slides = [
            self._slide_title(export_data),
            self._slide_executive_summary(export_data, stats),
            self._slide_health_dashboard(export_data),
            self._slide_risk_matrix(export_data),
            self._slide_milestones(export_data),
            self._slide_recommendations(export_data),
        ]

        return {
            "generated_at": export_data["generated_at"],
            "slide_count": len(slides),
            "slides": slides,
        }

    def generate_pdf_report(self, export_data: dict[str, Any]) -> bytes:
        """Render the export data as a UTF-8 HTML document.

        The HTML is structured so that browsers or headless tools (e.g.
        WeasyPrint, Puppeteer) can print it directly to PDF.  Each logical
        section maps to a page-break-safe <section> element.
        """
        html = self._render_html_report(export_data)
        return html.encode("utf-8")

    # ------------------------------------------------------------------
    # Slide builders
    # ------------------------------------------------------------------

    def _slide_title(self, data: dict[str, Any]) -> dict[str, Any]:
        return {
            "slide_number": 1,
            "title": "Waypoint Program Status",
            "subtitle": f"Executive Briefing — {data['report_date']}",
            "content_type": SLIDE_TYPE_TITLE,
            "content": {
                "headline": "Waypoint Program Status",
                "date": data["report_date"],
            },
            "notes": "Title slide. Presenter: Tamara or designated program lead.",
        }

    def _slide_executive_summary(
        self, data: dict[str, Any], stats: dict[str, Any]
    ) -> dict[str, Any]:
        green = stats["green_count"]
        yellow = stats["yellow_count"]
        red = stats["red_count"]
        total = stats["total_workstreams"]
        avg_progress = stats["avg_progress_pct"]

        summary_bullets = [
            f"Total workstreams tracked: {total}",
            f"Green (on track): {green} workstream(s)",
            f"Yellow (at risk): {yellow} workstream(s)",
            f"Red (blocked): {red} workstream(s)",
            f"Average program progress: {avg_progress:.0f}%",
            f"Active risks requiring attention: {stats['active_risk_count']}",
        ]

        return {
            "slide_number": 2,
            "title": "Executive Summary",
            "subtitle": "Overall program health at a glance",
            "content_type": SLIDE_TYPE_BULLETS,
            "content": {"items": summary_bullets},
            "notes": (
                "Highlight any red workstreams by name. Call out the risk count "
                "and ask leads to confirm blockers are being actively worked."
            ),
        }

    def _slide_health_dashboard(self, data: dict[str, Any]) -> dict[str, Any]:
        columns = ["Workstream", "Health", "Progress", "Active Risks", "Blockers"]
        rows = [
            [
                ws["workstream_name"],
                ws["health_color"].upper(),
                f"{ws['progress_pct']:.0f}%",
                str(ws["active_risk_count"]),
                str(ws["active_blocker_count"]),
            ]
            for ws in data["workstreams"]
        ]

        return {
            "slide_number": 3,
            "title": "Health Dashboard",
            "subtitle": "Per-workstream status overview",
            "content_type": SLIDE_TYPE_GRID,
            "content": {"columns": columns, "rows": rows},
            "notes": (
                "Walk through each row. Green rows are on track. Yellow rows need "
                "verbal update from lead. Red rows require immediate action item."
            ),
        }

    def _slide_risk_matrix(self, data: dict[str, Any]) -> dict[str, Any]:
        matrix = data["risk_matrix"]
        rows = [
            {
                "title": r["title"],
                "workstream": r["workstream_name"],
                "severity": r["severity"],
                "risk_type": r["risk_type"],
                "mitigation": r["mitigation_plan"] or "No mitigation plan recorded.",
            }
            for r in matrix
        ]

        return {
            "slide_number": 4,
            "title": "Risk Matrix",
            "subtitle": "Active risks by severity",
            "content_type": SLIDE_TYPE_MATRIX,
            "content": {
                "columns": ["Risk", "Workstream", "Severity", "Type", "Mitigation"],
                "rows": rows,
            },
            "notes": "Critical and high severity risks should each have a named owner and due date.",
        }

    def _slide_milestones(self, data: dict[str, Any]) -> dict[str, Any]:
        events = [
            {
                "title": m["title"],
                "workstream": m["workstream_name"],
                "target_date": m["target_date"],
                "status": m["status"],
                "priority": m["priority"],
            }
            for m in data["milestones"]
        ]

        return {
            "slide_number": 5,
            "title": "Milestones Timeline",
            "subtitle": "Upcoming and in-progress milestones",
            "content_type": SLIDE_TYPE_TIMELINE,
            "content": {"events": events},
            "notes": "Focus on any milestones marked 'missed' — assign recovery owner.",
        }

    def _slide_recommendations(self, data: dict[str, Any]) -> dict[str, Any]:
        return {
            "slide_number": 6,
            "title": "Recommendations & Next Steps",
            "subtitle": "Actions required from leadership",
            "content_type": SLIDE_TYPE_BULLETS,
            "content": {"items": data["recommendations"]},
            "notes": (
                "Each recommendation should result in a named owner and a follow-up "
                "date before the meeting ends."
            ),
        }

    # ------------------------------------------------------------------
    # Data assembly helpers
    # ------------------------------------------------------------------

    def _fetch_workstreams(self, db: Session) -> list[Workstream]:
        stmt = select(Workstream).order_by(Workstream.name)
        return list(db.scalars(stmt).all())

    def _compute_health_rows(
        self, db: Session, workstreams: list[Workstream]
    ) -> list[dict[str, Any]]:
        rows = []
        for ws in workstreams:
            try:
                breakdown = aggregate_workstream_status(db, ws.id)
                rows.append(breakdown)
            except Exception:
                logger.exception(
                    "Export: failed to aggregate health for workstream=%s", ws.id
                )
        return rows

    def _fetch_active_risks(self, db: Session) -> list[dict[str, Any]]:
        """Return active risks joined with their workstream name, severity-sorted."""
        stmt = (
            select(RiskFlag, Workstream.name.label("workstream_name"))
            .join(Workstream, RiskFlag.workstream_id == Workstream.id)
            .where(RiskFlag.is_active == True)  # noqa: E712
            .order_by(RiskFlag.severity)
        )
        results = db.execute(stmt).all()

        severity_order = {
            Severity.CRITICAL: 0,
            Severity.HIGH: 1,
            Severity.MEDIUM: 2,
            Severity.LOW: 3,
        }

        risks = []
        for row in results:
            risk: RiskFlag = row[0]
            ws_name: str = row[1]
            risks.append(
                {
                    "id": str(risk.id),
                    "title": risk.title,
                    "workstream_name": ws_name,
                    "severity": risk.severity.value,
                    "risk_type": risk.risk_type.value,
                    "mitigation_plan": risk.mitigation_plan,
                    "_severity_order": severity_order.get(risk.severity, 99),
                }
            )

        risks.sort(key=lambda r: r["_severity_order"])
        for r in risks:
            del r["_severity_order"]

        return risks

    def _fetch_upcoming_milestones(self, db: Session) -> list[dict[str, Any]]:
        """Return non-complete milestones joined with workstream name."""
        stmt = (
            select(Milestone, Workstream.name.label("workstream_name"))
            .join(Workstream, Milestone.workstream_id == Workstream.id)
            .where(Milestone.status != MilestoneStatus.COMPLETE)
            .order_by(Milestone.target_date.asc().nullslast())
        )
        results = db.execute(stmt).all()

        milestones = []
        for row in results:
            m: Milestone = row[0]
            ws_name: str = row[1]
            milestones.append(
                {
                    "id": str(m.id),
                    "title": m.title,
                    "workstream_name": ws_name,
                    "status": m.status.value,
                    "target_date": m.target_date.isoformat() if m.target_date else None,
                    "priority": m.priority.value,
                }
            )
        return milestones

    def _fetch_recent_trends(
        self, db: Session, workstreams: list[Workstream]
    ) -> list[dict[str, Any]]:
        """Return the last 30 days of health snapshots per workstream.

        Trends are optional; if the health_snapshots table is empty (e.g.
        no snapshots have been captured yet), this returns an empty list
        without raising an error.
        """
        from datetime import timedelta

        from app.models.health_snapshot import HealthSnapshot
        from app.services.trends_service import get_snapshots_for_workstream

        since = date.today() - timedelta(days=30)
        trends = []
        for ws in workstreams:
            try:
                snapshots = get_snapshots_for_workstream(
                    db=db, workstream_id=ws.id, since=since
                )
                trends.append(
                    {
                        "workstream_id": str(ws.id),
                        "workstream_name": ws.name,
                        "snapshots": [
                            {
                                "date": s.snapshot_date.isoformat(),
                                "score": s.health_score,
                                "health_color": s.health_color.value,
                                "progress_percentage": s.progress_percentage,
                            }
                            for s in snapshots
                        ],
                    }
                )
            except Exception:
                logger.exception(
                    "Export: failed to fetch trends for workstream=%s", ws.id
                )
        return trends

    def _compute_summary_stats(
        self, health_rows: list[dict[str, Any]]
    ) -> dict[str, Any]:
        green = sum(1 for r in health_rows if r["health_color"] == "green")
        yellow = sum(1 for r in health_rows if r["health_color"] == "yellow")
        red = sum(1 for r in health_rows if r["health_color"] == "red")
        total = len(health_rows)
        avg_progress = (
            sum(r["progress_pct"] for r in health_rows) / total if total > 0 else 0.0
        )
        total_risks = sum(r["active_risk_count"] for r in health_rows)

        return {
            "total_workstreams": total,
            "green_count": green,
            "yellow_count": yellow,
            "red_count": red,
            "avg_progress_pct": avg_progress,
            "active_risk_count": total_risks,
        }

    def _build_risk_matrix(
        self, risks: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        # Already sorted by severity from _fetch_active_risks.
        return risks

    def _derive_recommendations(
        self,
        health_rows: list[dict[str, Any]],
        risks: list[dict[str, Any]],
    ) -> list[str]:
        """Derive action-oriented recommendations from current program state.

        These are heuristic recommendations — production grade would feed
        this data to the AI summarization pipeline. For now, rule-based logic
        covers the most impactful patterns.
        """
        recommendations: list[str] = []

        red_workstreams = [r for r in health_rows if r["health_color"] == "red"]
        for ws in red_workstreams:
            recommendations.append(
                f"Escalate blockers in {ws['workstream_name']} — workstream is red-flagged."
            )

        critical_risks = [r for r in risks if r["severity"] == "critical"]
        for risk in critical_risks:
            recommendations.append(
                f"Address critical risk in {risk['workstream_name']}: {risk['title']}"
            )

        blocked_workstreams = [
            r for r in health_rows if r["active_blocker_count"] > 0
        ]
        if blocked_workstreams:
            names = ", ".join(ws["workstream_name"] for ws in blocked_workstreams)
            recommendations.append(
                f"Clear active blockers in: {names} before next milestone review."
            )

        if not recommendations:
            recommendations.append(
                "All workstreams are tracking within acceptable parameters. "
                "Maintain current cadence and escalate immediately if status changes."
            )

        return recommendations

    # ------------------------------------------------------------------
    # HTML rendering
    # ------------------------------------------------------------------

    def _render_html_report(self, data: dict[str, Any]) -> str:
        """Return a complete HTML document for PDF printing.

        Each section uses `page-break-after: always` so browsers print each
        section on its own page when the user prints via the browser dialog
        or a headless tool.
        """
        stats = data["summary_stats"]
        report_date = data["report_date"]
        workstreams = data["workstreams"]
        risks = data["risk_matrix"]
        milestones = data["milestones"]
        recommendations = data["recommendations"]

        health_color_css = {
            "green": "#22C55E",
            "yellow": "#FFBF00",
            "red": "#C8102E",
        }

        def badge(color: str) -> str:
            css = health_color_css.get(color, "#6B7280")
            return (
                f'<span style="background:{css};color:#fff;padding:2px 8px;'
                f'border-radius:4px;font-size:11px;font-weight:700;">'
                f"{color.upper()}</span>"
            )

        # --- Workstream rows ---
        ws_rows = "".join(
            f"<tr>"
            f"<td>{ws['workstream_name']}</td>"
            f"<td>{badge(ws['health_color'])}</td>"
            f"<td>{ws['progress_pct']:.0f}%</td>"
            f"<td>{ws['active_risk_count']}</td>"
            f"<td>{ws['active_blocker_count']}</td>"
            f"</tr>"
            for ws in workstreams
        )

        # --- Risk rows ---
        risk_rows = "".join(
            f"<tr>"
            f"<td>{r['title']}</td>"
            f"<td>{r['workstream_name']}</td>"
            f"<td>{badge(r['severity']) if r['severity'] in health_color_css else r['severity'].upper()}</td>"
            f"<td>{r['risk_type'].replace('_', ' ').title()}</td>"
            f"<td>{r['mitigation_plan'] or 'None'}</td>"
            f"</tr>"
            for r in risks
        )

        # --- Milestone rows ---
        milestone_rows = "".join(
            f"<tr>"
            f"<td>{m['title']}</td>"
            f"<td>{m['workstream_name']}</td>"
            f"<td>{m['target_date'] or '—'}</td>"
            f"<td>{m['status'].replace('_', ' ').title()}</td>"
            f"<td>{m['priority'].title()}</td>"
            f"</tr>"
            for m in milestones
        )

        # --- Recommendation bullets ---
        rec_items = "".join(f"<li>{r}</li>" for r in recommendations)

        table_style = (
            "width:100%;border-collapse:collapse;margin-top:12px;font-size:13px;"
        )
        th_style = (
            "background:#304CB2;color:#fff;padding:8px 10px;text-align:left;"
        )
        td_style = "padding:7px 10px;border-bottom:1px solid #e5e7eb;"

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Waypoint Program Status — {report_date}</title>
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #111; margin: 0; padding: 0; }}
  section {{ padding: 40px 48px; page-break-after: always; }}
  h1 {{ color: #304CB2; margin: 0 0 4px; font-size: 28px; }}
  h2 {{ color: #304CB2; font-size: 20px; margin: 0 0 16px; }}
  .subtitle {{ color: #6B7280; font-size: 14px; margin-bottom: 32px; }}
  .stat-grid {{ display: flex; gap: 24px; margin-bottom: 24px; flex-wrap: wrap; }}
  .stat {{ background: #F9FAFB; border: 1px solid #E5E7EB; border-radius: 8px;
           padding: 16px 24px; min-width: 120px; text-align: center; }}
  .stat-value {{ font-size: 32px; font-weight: 700; color: #304CB2; }}
  .stat-label {{ font-size: 12px; color: #6B7280; margin-top: 4px; }}
  table {{ {table_style} }}
  th {{ {th_style} }}
  td {{ {td_style} }}
  tr:last-child td {{ border-bottom: none; }}
  ul {{ padding-left: 20px; line-height: 2; }}
  .title-page {{ display: flex; flex-direction: column; justify-content: center;
                min-height: 80vh; }}
  .swa-logo {{ font-size: 48px; font-weight: 900; color: #304CB2;
               letter-spacing: -2px; margin-bottom: 16px; }}
</style>
</head>
<body>

<!-- Page 1: Title -->
<section class="title-page">
  <div class="swa-logo">Southwest Airlines</div>
  <h1>Waypoint Program Status</h1>
  <p class="subtitle">Executive Briefing &mdash; {report_date}</p>
  <p style="color:#6B7280;font-size:13px;">Generated {data['generated_at']}</p>
</section>

<!-- Page 2: Executive Summary -->
<section>
  <h2>Executive Summary</h2>
  <p class="subtitle">Overall program health at a glance</p>
  <div class="stat-grid">
    <div class="stat"><div class="stat-value">{stats['total_workstreams']}</div><div class="stat-label">Workstreams</div></div>
    <div class="stat"><div class="stat-value" style="color:#22C55E;">{stats['green_count']}</div><div class="stat-label">Green</div></div>
    <div class="stat"><div class="stat-value" style="color:#FFBF00;">{stats['yellow_count']}</div><div class="stat-label">Yellow</div></div>
    <div class="stat"><div class="stat-value" style="color:#C8102E;">{stats['red_count']}</div><div class="stat-label">Red</div></div>
    <div class="stat"><div class="stat-value">{stats['avg_progress_pct']:.0f}%</div><div class="stat-label">Avg Progress</div></div>
    <div class="stat"><div class="stat-value">{stats['active_risk_count']}</div><div class="stat-label">Active Risks</div></div>
  </div>
</section>

<!-- Page 3: Health Dashboard -->
<section>
  <h2>Health Dashboard</h2>
  <p class="subtitle">Per-workstream status overview</p>
  <table>
    <thead>
      <tr>
        <th>Workstream</th><th>Health</th><th>Progress</th>
        <th>Active Risks</th><th>Blockers</th>
      </tr>
    </thead>
    <tbody>{ws_rows}</tbody>
  </table>
</section>

<!-- Page 4: Risk Matrix -->
<section>
  <h2>Risk Matrix</h2>
  <p class="subtitle">Active risks by severity</p>
  <table>
    <thead>
      <tr>
        <th>Risk</th><th>Workstream</th><th>Severity</th>
        <th>Type</th><th>Mitigation</th>
      </tr>
    </thead>
    <tbody>{risk_rows if risk_rows else "<tr><td colspan='5' style='text-align:center;color:#6B7280;'>No active risks</td></tr>"}</tbody>
  </table>
</section>

<!-- Page 5: Milestones -->
<section>
  <h2>Milestones Timeline</h2>
  <p class="subtitle">Upcoming and in-progress milestones</p>
  <table>
    <thead>
      <tr>
        <th>Milestone</th><th>Workstream</th><th>Target Date</th>
        <th>Status</th><th>Priority</th>
      </tr>
    </thead>
    <tbody>{milestone_rows if milestone_rows else "<tr><td colspan='5' style='text-align:center;color:#6B7280;'>No upcoming milestones</td></tr>"}</tbody>
  </table>
</section>

<!-- Page 6: Recommendations -->
<section>
  <h2>Recommendations &amp; Next Steps</h2>
  <p class="subtitle">Actions required from leadership</p>
  <ul>{rec_items}</ul>
</section>

</body>
</html>"""
