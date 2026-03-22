"""Rule-based risk detection for the Waypoint Visibility Dashboard.

All detection functions are pure: they accept plain dicts/dataclasses and
return lists of risk dicts. No database access happens here; orchestration
lives in risk_service.py.

Detected risk dict shape:
    {
        "risk_type": str,   # RiskType enum value
        "severity":  str,   # Severity enum value
        "title":     str,
        "description": str,
    }
"""

import logging
from datetime import date, timedelta
from typing import Any

logger = logging.getLogger(__name__)

# ---- type aliases for clarity -----------------------------------------------
WorkstreamData = dict[str, Any]
StatusEntryData = dict[str, Any]
MilestoneData = dict[str, Any]
DetectedRisk = dict[str, str]

# ---- thresholds (named constants, never magic numbers) ----------------------
_SCHEDULE_HIGH_PROGRESS_THRESHOLD = 50       # % progress
_SCHEDULE_HIGH_ELAPSED_THRESHOLD = 50        # % of time elapsed
_SCHEDULE_CRITICAL_PROGRESS_THRESHOLD = 25   # % progress
_SCHEDULE_CRITICAL_ELAPSED_THRESHOLD = 75    # % of time elapsed
_CONSECUTIVE_BLOCKER_ENTRIES = 2             # how many consecutive entries must have blockers
_BLOCKER_COUNT_CRITICAL = 3                  # blockers in one entry → critical
_MILESTONE_UPCOMING_WARNING_DAYS = 7         # days before planned milestone target to warn


def detect_schedule_risks(workstream_data: WorkstreamData) -> list[DetectedRisk]:
    """Detect schedule-delay risks from workstream progress and date information.

    Evaluates three conditions:
    1. Progress < 50% with > 50% time elapsed → high risk
    2. Progress < 25% with > 75% time elapsed → critical risk (overrides high)
    3. Target date already passed and workstream not complete → critical "Overdue"

    Args:
        workstream_data: Dict with keys: progress_percentage (int),
                         start_date (date|None), target_completion_date (date|None),
                         status (str), and optionally name (str).

    Returns:
        List of detected risk dicts (may be empty).
    """
    risks: list[DetectedRisk] = []
    today = date.today()

    progress = workstream_data.get("progress_percentage", 0) or 0
    start = workstream_data.get("start_date")
    target = workstream_data.get("target_completion_date")
    ws_status = workstream_data.get("status", "")
    name = workstream_data.get("name", "this workstream")

    # Condition 3: already overdue (target passed, not complete)
    if target and ws_status != "complete" and today > target:
        risks.append(
            {
                "risk_type": "schedule_delay",
                "severity": "critical",
                "title": "Overdue",
                "description": (
                    f"{name} passed its target date ({target.isoformat()}) "
                    f"with {progress}% progress and is not yet complete."
                ),
            }
        )
        # Overdue already implies schedule delay; return early to avoid duplicates.
        return risks

    # Conditions 1 & 2 require both start_date and target_completion_date.
    if not (start and target):
        return risks

    total_days = (target - start).days
    if total_days <= 0:
        return risks

    elapsed_days = (today - start).days
    if elapsed_days < 0:
        # Work hasn't started yet — no schedule risk from elapsed time.
        return risks

    elapsed_pct = (elapsed_days / total_days) * 100

    # Evaluate critical before high so only the highest-severity risk is emitted.
    if (
        progress < _SCHEDULE_CRITICAL_PROGRESS_THRESHOLD
        and elapsed_pct > _SCHEDULE_CRITICAL_ELAPSED_THRESHOLD
    ):
        risks.append(
            {
                "risk_type": "schedule_delay",
                "severity": "critical",
                "title": "Critically behind schedule",
                "description": (
                    f"{name} is {progress}% complete but {elapsed_pct:.0f}% "
                    f"of scheduled time has elapsed."
                ),
            }
        )
    elif (
        progress < _SCHEDULE_HIGH_PROGRESS_THRESHOLD
        and elapsed_pct > _SCHEDULE_HIGH_ELAPSED_THRESHOLD
    ):
        risks.append(
            {
                "risk_type": "schedule_delay",
                "severity": "high",
                "title": "Behind schedule",
                "description": (
                    f"{name} is {progress}% complete but {elapsed_pct:.0f}% "
                    f"of scheduled time has elapsed."
                ),
            }
        )

    return risks


def detect_blocker_risks(status_entries: list[StatusEntryData]) -> list[DetectedRisk]:
    """Detect technical-blocker risks from the most-recent status entries.

    Evaluates two conditions on the *latest* entries (most recent first):
    1. Both of the last 2 entries contain at least one blocker → high risk.
    2. The latest entry has more than 3 blockers → critical risk (overrides high).

    Args:
        status_entries: List of status entry dicts ordered newest-first.
                        Each dict has a "blockers" key (list[str] or None).

    Returns:
        List of detected risk dicts (may be empty).
    """
    if not status_entries:
        return []

    risks: list[DetectedRisk] = []

    # Normalise blockers: treat None/missing as empty list.
    def _blocker_count(entry: StatusEntryData) -> int:
        blockers = entry.get("blockers") or []
        return len([b for b in blockers if b])

    latest = status_entries[0]
    latest_count = _blocker_count(latest)

    # Condition 2: many blockers in the single latest entry.
    if latest_count > _BLOCKER_COUNT_CRITICAL:
        risks.append(
            {
                "risk_type": "technical_blocker",
                "severity": "critical",
                "title": "Multiple blockers reported",
                "description": (
                    f"The latest status entry reports {latest_count} active blockers. "
                    f"Immediate triage is required."
                ),
            }
        )
        return risks

    # Condition 1: two consecutive entries both have blockers.
    if len(status_entries) >= _CONSECUTIVE_BLOCKER_ENTRIES:
        previous = status_entries[1]
        if latest_count > 0 and _blocker_count(previous) > 0:
            risks.append(
                {
                    "risk_type": "technical_blocker",
                    "severity": "high",
                    "title": "Persistent blockers across updates",
                    "description": (
                        "Blockers were reported in the two most recent status entries, "
                        "suggesting they are not being resolved."
                    ),
                }
            )

    return risks


def detect_milestone_risks(milestones: list[MilestoneData]) -> list[DetectedRisk]:
    """Detect schedule and dependency risks from milestone data.

    Evaluates two conditions per milestone:
    1. Milestone is in_progress and target_date < today → high schedule delay.
    2. Milestone is planned, target_date exists, and target_date is within 7 days → medium dependency risk.

    Args:
        milestones: List of milestone dicts. Each dict has keys:
                    title (str), status (str), target_date (date|None).

    Returns:
        List of detected risk dicts (may be empty, one entry per at-risk milestone).
    """
    risks: list[DetectedRisk] = []
    today = date.today()

    for milestone in milestones:
        title = milestone.get("title", "Unnamed milestone")
        ms_status = milestone.get("status", "")
        target = milestone.get("target_date")

        if not target:
            continue

        # Condition 1: in-progress milestone past its target date.
        if ms_status == "in_progress" and today > target:
            risks.append(
                {
                    "risk_type": "schedule_delay",
                    "severity": "high",
                    "title": "Milestone overdue",
                    "description": (
                        f"Milestone '{title}' is in progress but passed its "
                        f"target date of {target.isoformat()}."
                    ),
                }
            )

        # Condition 2: planned milestone due within 7 days but not yet started.
        elif ms_status == "planned":
            days_until = (target - today).days
            if 0 <= days_until <= _MILESTONE_UPCOMING_WARNING_DAYS:
                risks.append(
                    {
                        "risk_type": "dependency_risk",
                        "severity": "medium",
                        "title": "Upcoming milestone not started",
                        "description": (
                            f"Milestone '{title}' is still in 'planned' status "
                            f"but is due in {days_until} day(s) "
                            f"({target.isoformat()})."
                        ),
                    }
                )

    return risks


def run_all_detections(
    workstream_data: WorkstreamData,
    status_entries: list[StatusEntryData],
    milestones: list[MilestoneData],
) -> list[DetectedRisk]:
    """Run every detector and return a deduplicated combined list.

    Deduplication key: (risk_type, title). When the same risk is detected by
    more than one rule the first occurrence (from schedule → blocker →
    milestone evaluation order) is kept.

    Args:
        workstream_data: As accepted by detect_schedule_risks.
        status_entries:  As accepted by detect_blocker_risks (newest-first).
        milestones:      As accepted by detect_milestone_risks.

    Returns:
        Deduplicated list of detected risk dicts.
    """
    schedule_risks = detect_schedule_risks(workstream_data)
    blocker_risks = detect_blocker_risks(status_entries)
    milestone_risks = detect_milestone_risks(milestones)

    all_risks = schedule_risks + blocker_risks + milestone_risks

    seen: set[tuple[str, str]] = set()
    deduplicated: list[DetectedRisk] = []
    for risk in all_risks:
        key = (risk["risk_type"], risk["title"])
        if key not in seen:
            seen.add(key)
            deduplicated.append(risk)

    logger.debug(
        "Risk detection complete: %d raw, %d after dedup",
        len(all_risks),
        len(deduplicated),
    )
    return deduplicated
