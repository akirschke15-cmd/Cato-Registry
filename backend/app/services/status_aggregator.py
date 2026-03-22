"""Status aggregation service for Waypoint workstreams.

Orchestrates the data assembly needed to compute a health score for a single
workstream, and provides a batch refresh operation for all active workstreams.

All heavy lifting (the score formula itself) is delegated to health_calculator
so this module stays focused on database interaction and data mapping.
"""

import logging
from datetime import date
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.risk_flag import RiskFlag, Severity
from app.models.status_entry import StatusEntry
from app.models.workstream import HealthColor, Workstream, WorkstreamStatus
from app.services.health_calculator import calculate_health_score
from app.services.workstream_service import get_workstream

logger = logging.getLogger(__name__)


def _days_remaining_pct(
    start_date: Optional[date],
    target_date: Optional[date],
    today: Optional[date] = None,
) -> float:
    """Return the percentage of the planned duration still remaining.

    Returns 0.0 when:
    - either date is missing (cannot compute a meaningful fraction)
    - the workstream is past its target date

    Returns 100.0 when the workstream has not yet started (start_date is in
    the future relative to today), treating the full duration as remaining.
    """
    reference = today or date.today()

    if start_date is None or target_date is None:
        return 0.0

    total_days = (target_date - start_date).days
    if total_days <= 0:
        # Zero-length or inverted date range – treat as no time remaining.
        return 0.0

    remaining_days = (target_date - reference).days
    if remaining_days <= 0:
        return 0.0

    return min(100.0, (remaining_days / total_days) * 100.0)


def _latest_status_entry(db: Session, workstream_id: UUID) -> Optional[StatusEntry]:
    """Return the most recent StatusEntry for the given workstream, or None."""
    stmt = (
        select(StatusEntry)
        .where(StatusEntry.workstream_id == workstream_id)
        .order_by(StatusEntry.created_at.desc())
        .limit(1)
    )
    return db.scalars(stmt).first()


def _active_risks(db: Session, workstream_id: UUID) -> list[RiskFlag]:
    """Return all active (unresolved) RiskFlag rows for the workstream."""
    stmt = select(RiskFlag).where(
        RiskFlag.workstream_id == workstream_id,
        RiskFlag.is_active == True,  # noqa: E712 – SQLAlchemy requires `== True`
    )
    return list(db.scalars(stmt).all())


def aggregate_workstream_status(db: Session, workstream_id: UUID) -> dict:
    """Compute and return a full health breakdown for a single workstream.

    The returned dict contains:

    - workstream_id          (str) UUID of the workstream
    - workstream_name        (str) display name
    - workstream_status      (str) lifecycle status value
    - latest_summary         (str | None) summary text from the newest status entry
    - progress_pct           (float) progress percentage from newest entry, or 0
    - active_blocker_count   (int) number of blockers in the newest status entry
    - active_risk_count      (int) number of currently active risk flags
    - has_critical_risk      (bool) True if any active risk is severity=critical
    - days_remaining_pct     (float) % of planned duration still remaining
    - health_score           (float) composite score 0.0-1.0
    - health_color           (str) "green" | "yellow" | "red"
    """
    workstream = get_workstream(db, workstream_id)

    # --- Progress & blockers from the latest status entry -------------------
    latest_entry = _latest_status_entry(db, workstream_id)
    progress_pct: float = float(latest_entry.progress_percentage) if latest_entry else 0.0
    latest_summary: Optional[str] = latest_entry.summary if latest_entry else None
    blocker_list: list = (latest_entry.blockers or []) if latest_entry else []
    active_blocker_count: int = len(blocker_list)

    # --- Risk flags ----------------------------------------------------------
    risks = _active_risks(db, workstream_id)
    active_risk_count: int = len(risks)
    has_critical_risk: bool = any(r.severity == Severity.CRITICAL for r in risks)

    # --- Schedule ------------------------------------------------------------
    days_remaining_pct: float = _days_remaining_pct(
        workstream.start_date,
        workstream.target_completion_date,
    )

    # --- Composite health score ----------------------------------------------
    health_score, health_color = calculate_health_score(
        progress_pct=progress_pct,
        days_remaining_pct=days_remaining_pct,
        active_risk_count=active_risk_count,
        has_critical_risk=has_critical_risk,
        blocker_count=active_blocker_count,
    )

    return {
        "workstream_id": str(workstream.id),
        "workstream_name": workstream.name,
        "workstream_status": workstream.status.value,
        "latest_summary": latest_summary,
        "progress_pct": progress_pct,
        "active_blocker_count": active_blocker_count,
        "active_risk_count": active_risk_count,
        "has_critical_risk": has_critical_risk,
        "days_remaining_pct": days_remaining_pct,
        "health_score": round(health_score, 4),
        "health_color": health_color.value,
    }


def refresh_all_health_scores(db: Session) -> dict:
    """Recompute and persist current_health for every active workstream.

    This is the batch operation triggered by the admin refresh endpoint and
    by the daily 7am cron job.  It updates Workstream.current_health in-place
    for every workstream that is not in COMPLETE status.

    Returns a summary dict with counts of how many workstreams were updated
    and a breakdown by resulting colour.
    """
    stmt = select(Workstream).where(Workstream.status != WorkstreamStatus.COMPLETE)
    active_workstreams: list[Workstream] = list(db.scalars(stmt).all())

    updated = 0
    color_counts: dict[str, int] = {"green": 0, "yellow": 0, "red": 0}

    for workstream in active_workstreams:
        try:
            breakdown = aggregate_workstream_status(db, workstream.id)
            new_color = HealthColor(breakdown["health_color"])

            if workstream.current_health != new_color:
                logger.info(
                    "Health updated workstream=%s %s → %s",
                    workstream.id,
                    workstream.current_health.value,
                    new_color.value,
                )
                workstream.current_health = new_color

            color_counts[new_color.value] += 1
            updated += 1
        except Exception:
            logger.exception(
                "Failed to refresh health for workstream=%s; skipping",
                workstream.id,
            )

    db.commit()

    logger.info(
        "Health refresh complete updated=%d breakdown=%s",
        updated,
        color_counts,
    )
    return {
        "updated": updated,
        "breakdown": color_counts,
    }
