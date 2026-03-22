"""Risk orchestration layer for the Waypoint Visibility Dashboard.

Bridges the pure rule-based detectors in risk_detector.py with the database
layer. Responsible for:
- Fetching workstream data, status entries, and milestones from the DB.
- Invoking detectors and translating detected-risk dicts to RiskFlag ORM rows.
- Skipping creation when a similar active risk already exists (title match).
"""

import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.milestone import Milestone, MilestoneStatus
from app.models.risk_flag import DetectedBy, RiskFlag, RiskType, Severity
from app.models.status_entry import StatusEntry
from app.models.workstream import Workstream, WorkstreamStatus
from app.services import risk_detector
from app.services.workstream_service import get_workstream

logger = logging.getLogger(__name__)

# Maximum status entries fetched for blocker analysis (newest first).
_STATUS_ENTRY_FETCH_LIMIT = 3


def _workstream_to_dict(ws: Workstream) -> dict:
    """Serialise a Workstream ORM row into the shape expected by risk_detector."""
    return {
        "name": ws.name,
        "progress_percentage": (ws.metadata_ or {}).get("progress_percentage", 0),
        "start_date": ws.start_date,
        "target_completion_date": ws.target_completion_date,
        "status": ws.status.value if ws.status else "active",
    }


def _status_entry_to_dict(entry: StatusEntry) -> dict:
    """Serialise a StatusEntry ORM row into the shape expected by risk_detector."""
    return {
        "progress_percentage": entry.progress_percentage,
        "blockers": list(entry.blockers) if entry.blockers else [],
    }


def _milestone_to_dict(ms: Milestone) -> dict:
    """Serialise a Milestone ORM row into the shape expected by risk_detector."""
    return {
        "title": ms.title,
        "status": ms.status.value if ms.status else "planned",
        "target_date": ms.target_date,
    }


def scan_workstream_risks(
    db: Session, workstream_id: UUID
) -> list[dict]:
    """Run all risk detectors against live data for a single workstream.

    Fetches the workstream, its most recent status entries, and its non-complete
    milestones from the database, then delegates to the pure detectors.

    Args:
        db:             Active SQLAlchemy session.
        workstream_id:  Primary key of the workstream to analyse.

    Returns:
        List of detected risk dicts in risk_detector format.
        Raises 404 via get_workstream if the workstream does not exist.
    """
    workstream = get_workstream(db, workstream_id)

    # Fetch latest status entries ordered newest-first.
    entries = db.scalars(
        select(StatusEntry)
        .where(StatusEntry.workstream_id == workstream_id)
        .order_by(StatusEntry.created_at.desc())
        .limit(_STATUS_ENTRY_FETCH_LIMIT)
    ).all()

    # Fetch milestones that are not yet in a terminal state.
    milestones = db.scalars(
        select(Milestone)
        .where(Milestone.workstream_id == workstream_id)
        .where(Milestone.status.notin_([MilestoneStatus.COMPLETE, MilestoneStatus.MISSED]))
    ).all()

    ws_dict = _workstream_to_dict(workstream)
    entry_dicts = [_status_entry_to_dict(e) for e in entries]
    milestone_dicts = [_milestone_to_dict(m) for m in milestones]

    detected = risk_detector.run_all_detections(ws_dict, entry_dicts, milestone_dicts)

    logger.info(
        "Risk scan complete workstream=%s detected=%d",
        workstream_id,
        len(detected),
    )
    return detected


def scan_all_workstreams(db: Session) -> dict[str, list[dict]]:
    """Run risk detection across every non-complete workstream.

    Args:
        db: Active SQLAlchemy session.

    Returns:
        Dict mapping workstream_id (str) to list of detected risks.
    """
    active_workstreams = db.scalars(
        select(Workstream).where(Workstream.status != WorkstreamStatus.COMPLETE)
    ).all()

    results: dict[str, list[dict]] = {}
    for ws in active_workstreams:
        ws_id = str(ws.id)
        try:
            detected = scan_workstream_risks(db, ws.id)
            results[ws_id] = detected
        except Exception:
            logger.exception("Risk scan failed for workstream=%s; skipping", ws_id)
            results[ws_id] = []

    return results


def auto_create_risks(
    db: Session,
    workstream_id: UUID,
    detected_risks: list[dict],
) -> list[RiskFlag]:
    """Persist newly detected risks as RiskFlag rows, skipping duplicates.

    A risk is considered a duplicate when an active RiskFlag for the same
    workstream already has an identical title (case-insensitive). This
    prevents the scanner from creating repeated flags for an ongoing issue.

    Args:
        db:              Active SQLAlchemy session.
        workstream_id:   Workstream the risks belong to.
        detected_risks:  List of dicts from risk_detector.run_all_detections.

    Returns:
        List of newly-created RiskFlag ORM objects (excludes skipped duplicates).
    """
    # Fetch titles of all currently active risks for this workstream.
    existing_active = db.scalars(
        select(RiskFlag).where(
            RiskFlag.workstream_id == workstream_id,
            RiskFlag.is_active.is_(True),
        )
    ).all()
    existing_titles = {r.title.lower() for r in existing_active}

    created: list[RiskFlag] = []
    for risk_dict in detected_risks:
        title = risk_dict.get("title", "")
        if title.lower() in existing_titles:
            logger.debug(
                "Skipping duplicate risk '%s' for workstream=%s", title, workstream_id
            )
            continue

        try:
            risk_type = RiskType(risk_dict["risk_type"])
            severity = Severity(risk_dict["severity"])
        except ValueError:
            logger.warning(
                "Invalid risk_type or severity in detected risk: %s", risk_dict
            )
            continue

        flag = RiskFlag(
            workstream_id=workstream_id,
            risk_type=risk_type,
            severity=severity,
            title=title,
            description=risk_dict.get("description", ""),
            is_active=True,
            detected_by=DetectedBy.AI_DETECTION,
        )
        db.add(flag)
        created.append(flag)
        # Track the new title immediately so subsequent detections in the same
        # batch don't create a second flag for the same issue.
        existing_titles.add(title.lower())

    if created:
        db.commit()
        for flag in created:
            db.refresh(flag)
        logger.info(
            "Auto-created %d risk flag(s) for workstream=%s",
            len(created),
            workstream_id,
        )

    return created
