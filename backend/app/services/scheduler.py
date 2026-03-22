"""Scheduled task configuration for the Waypoint Visibility Dashboard.

Defines the configuration for all recurring background tasks without
implementing a runtime scheduler. Actual execution is delegated to
AWS CloudWatch Events (EventBridge) rules that invoke the ECS task or
Lambda handler at the configured cron expressions.

This module provides:
- A canonical registry of all scheduled tasks with their cron expressions
  and default recipients.
- `get_schedule()` – returns the full registry as a list of dicts.
- `should_run(task_name, last_run)` – determines whether a task is due
  based on its configured interval, for use in polling-style runners.

Per 06-IMPLEMENTATION-PLAN.md Tier 3 and 12-INTEGRATIONS.md.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Task registry
# ---------------------------------------------------------------------------
# Each entry defines:
#   name          – unique identifier referenced throughout the codebase
#   cron          – AWS EventBridge cron expression (UTC)
#   description   – human-readable description for the schedule endpoint
#   interval_hours – polling interval used by should_run(); mirrors the cron
#   recipients    – default email recipients (overridable at call time)

_SCHEDULED_TASKS: list[dict[str, Any]] = [
    {
        "name": "weekly_digest",
        "cron": "cron(0 14 ? * MON *)",  # Monday 9am EST = 14:00 UTC
        "description": "Weekly cross-workstream digest email — Monday 9am EST",
        "interval_hours": 168,  # 7 days
        "recipients": ["tamara@swa.com"],
        "enabled": True,
    },
    {
        "name": "daily_health_refresh",
        "cron": "cron(0 12 ? * MON-FRI *)",  # 7am EST = 12:00 UTC
        "description": "Daily health score recomputation for all active workstreams — 7am EST",
        "interval_hours": 24,
        "recipients": [],  # internal operation; no email
        "enabled": True,
    },
    {
        "name": "daily_risk_scan",
        "cron": "cron(0 13 ? * MON-FRI *)",  # 8am EST = 13:00 UTC
        "description": "Daily AI risk detection scan across all active workstreams — 8am EST",
        "interval_hours": 24,
        "recipients": ["tamara@swa.com"],
        "enabled": True,
    },
]

# Index by name for O(1) lookup in should_run().
_TASK_BY_NAME: dict[str, dict[str, Any]] = {t["name"]: t for t in _SCHEDULED_TASKS}


def get_schedule() -> list[dict[str, Any]]:
    """Return the full list of scheduled task configurations.

    Returns:
        List of task config dicts, each containing: name, cron, description,
        interval_hours, recipients, enabled.
    """
    # Return a shallow copy so callers cannot mutate the registry.
    return [dict(task) for task in _SCHEDULED_TASKS]


def should_run(task_name: str, last_run: datetime) -> bool:
    """Determine whether the named task is due to run again.

    Compares the current UTC time against `last_run + interval_hours`.
    This is suitable for polling-style runners (e.g., a Lambda invoked
    frequently that checks whether any scheduled work is overdue).

    Args:
        task_name: The `name` field of the task in the registry.
        last_run:  UTC datetime of the most recent successful execution.
                   Must be timezone-aware (UTC).

    Returns:
        True when the task interval has elapsed since `last_run`.
        False when the task is unknown, disabled, or not yet due.

    Raises:
        ValueError: When `last_run` is timezone-naive.
    """
    if last_run.tzinfo is None:
        raise ValueError(
            f"last_run must be timezone-aware (UTC). "
            f"Got naive datetime: {last_run!r}"
        )

    task = _TASK_BY_NAME.get(task_name)
    if task is None:
        logger.warning("should_run: unknown task name=%r", task_name)
        return False

    if not task.get("enabled", True):
        logger.debug("should_run: task=%r is disabled", task_name)
        return False

    interval = timedelta(hours=task["interval_hours"])
    now_utc = datetime.now(timezone.utc)
    is_due = (now_utc - last_run) >= interval

    logger.debug(
        "should_run: task=%r last_run=%s interval_hours=%d is_due=%s",
        task_name,
        last_run.isoformat(),
        task["interval_hours"],
        is_due,
    )
    return is_due
