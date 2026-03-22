"""Pure health score calculation engine for Waypoint workstreams.

All functions in this module are pure: no database access, no side effects.
This makes them independently testable and safe to call from any context.

Health score formula (from 08-BUSINESS-LOGIC.md):
    score = 0.25 * progress_score
          + 0.25 * schedule_score
          + 0.25 * risk_score
          + 0.25 * blocker_score

    GREEN  >= 0.75
    YELLOW  0.50 – 0.74
    RED    < 0.50
"""

from app.models.workstream import HealthColor

# Each component is weighted equally at 0.25.
_PROGRESS_WEIGHT: float = 0.25
_SCHEDULE_WEIGHT: float = 0.25
_RISK_WEIGHT: float = 0.25
_BLOCKER_WEIGHT: float = 0.25

# Thresholds for the final composite score → colour mapping.
_GREEN_THRESHOLD: float = 0.75
_YELLOW_THRESHOLD: float = 0.50


def _progress_score(progress_pct: float) -> float:
    """Map a progress percentage to a [0, 1] component score.

    >= 80 % → 1.0 (on track)
    50-79 % → 0.5 (moderate concern)
    <  50 % → 0.0 (behind)
    """
    if progress_pct >= 80.0:
        return 1.0
    if progress_pct >= 50.0:
        return 0.5
    return 0.0


def _schedule_score(days_remaining_pct: float) -> float:
    """Map the fraction of time remaining to a [0, 1] component score.

    *days_remaining_pct* is expressed as a percentage (0-100), representing
    how much of the total duration remains.  A workstream past its deadline
    receives 0 remaining days, which maps to the red bucket.

    > 25 % remaining → 1.0
    10-25 % remaining → 0.5
    < 10 % remaining (or past deadline) → 0.0
    """
    if days_remaining_pct > 25.0:
        return 1.0
    if days_remaining_pct >= 10.0:
        return 0.5
    return 0.0


def _risk_score(active_risk_count: int, has_critical_risk: bool) -> float:
    """Map risk exposure to a [0, 0.7, 1.0] component score.

    0 active risks → 1.0
    1-2 risks (any severity) → 0.7
    3+ risks OR any critical → 0.0
    """
    if has_critical_risk or active_risk_count >= 3:
        return 0.0
    if active_risk_count == 0:
        return 1.0
    # 1 or 2 non-critical risks
    return 0.7


def _blocker_score(blocker_count: int) -> float:
    """Map active blocker count to a [0, 1] component score.

    0 blockers → 1.0
    1 blocker → 0.5
    2+ blockers → 0.0
    """
    if blocker_count == 0:
        return 1.0
    if blocker_count == 1:
        return 0.5
    return 0.0


def _score_to_color(score: float) -> HealthColor:
    """Translate a composite score to the corresponding HealthColor bucket."""
    if score >= _GREEN_THRESHOLD:
        return HealthColor.GREEN
    if score >= _YELLOW_THRESHOLD:
        return HealthColor.YELLOW
    return HealthColor.RED


def calculate_health_score(
    progress_pct: float,
    days_remaining_pct: float,
    active_risk_count: int,
    has_critical_risk: bool,
    blocker_count: int,
) -> tuple[float, HealthColor]:
    """Compute the composite health score and colour for a workstream.

    Parameters
    ----------
    progress_pct:
        Current completion percentage, 0-100.
    days_remaining_pct:
        Percentage of the total planned duration still remaining, 0-100.
        Pass 0 when the workstream is past its target date.
    active_risk_count:
        Number of currently active (unresolved) risk flags.
    has_critical_risk:
        True if at least one active risk flag has severity='critical'.
    blocker_count:
        Number of active blockers (entries in the latest status entry's
        blockers list, or explicit blocker flags).

    Returns
    -------
    tuple[float, HealthColor]
        The raw composite score (0.0–1.0) and the colour classification.
    """
    score = (
        _PROGRESS_WEIGHT * _progress_score(progress_pct)
        + _SCHEDULE_WEIGHT * _schedule_score(days_remaining_pct)
        + _RISK_WEIGHT * _risk_score(active_risk_count, has_critical_risk)
        + _BLOCKER_WEIGHT * _blocker_score(blocker_count)
    )
    color = _score_to_color(score)
    return score, color
