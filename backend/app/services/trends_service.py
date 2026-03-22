"""Service layer for health trend snapshots.

Responsibilities:
- Fetching snapshots for a workstream over a date window
- Capturing a point-in-time snapshot for all active workstreams

All database interaction is encapsulated here so route handlers stay thin
and this module remains independently testable.
"""

import logging
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.health_snapshot import HealthSnapshot
from app.models.workstream import Workstream, WorkstreamStatus
from app.services.status_aggregator import aggregate_workstream_status

logger = logging.getLogger(__name__)


def get_snapshots_for_workstream(
    db: Session,
    workstream_id: UUID,
    since: date,
) -> list[HealthSnapshot]:
    """Return all health snapshots for *workstream_id* on or after *since*.

    Results are ordered oldest-first so that chart libraries receive data
    in chronological order without needing to sort client-side.
    """
    stmt = (
        select(HealthSnapshot)
        .where(
            HealthSnapshot.workstream_id == workstream_id,
            HealthSnapshot.snapshot_date >= since,
        )
        .order_by(HealthSnapshot.snapshot_date.asc())
    )
    return list(db.scalars(stmt).all())


def capture_snapshot_for_workstream(
    db: Session,
    workstream: Workstream,
) -> HealthSnapshot:
    """Compute and persist a health snapshot for a single workstream.

    Uses the same aggregation logic as the status aggregator so the snapshot
    values are consistent with what the dashboard displays in real time.
    """
    breakdown = aggregate_workstream_status(db, workstream.id)

    from app.models.workstream import HealthColor  # avoid circular at module level

    snapshot = HealthSnapshot(
        workstream_id=workstream.id,
        health_color=HealthColor(breakdown["health_color"]),
        health_score=breakdown["health_score"],
        progress_percentage=int(breakdown["progress_pct"]),
        active_risk_count=breakdown["active_risk_count"],
        blocker_count=breakdown["active_blocker_count"],
        snapshot_date=date.today(),
    )
    db.add(snapshot)
    return snapshot


def capture_all_snapshots(db: Session) -> int:
    """Capture a health snapshot for every non-complete workstream.

    Commits the batch once all snapshots are written. Returns the number of
    snapshots successfully captured.
    """
    stmt = select(Workstream).where(Workstream.status != WorkstreamStatus.COMPLETE)
    workstreams = list(db.scalars(stmt).all())

    captured = 0
    for workstream in workstreams:
        try:
            capture_snapshot_for_workstream(db=db, workstream=workstream)
            captured += 1
        except Exception:
            logger.exception(
                "Failed to capture snapshot for workstream=%s; skipping",
                workstream.id,
            )

    db.commit()
    logger.info("Captured %d health snapshots", captured)
    return captured
