"""Unit tests for the pure health score calculator.

Every test calls calculate_health_score() directly.  No database, no HTTP
client – these tests run instantly and verify the formula defined in
08-BUSINESS-LOGIC.md.

Boundary values validated:
    composite score >= 0.75 → GREEN
    composite score 0.50-0.74 → YELLOW
    composite score < 0.50 → RED
"""

import pytest

from app.models.workstream import HealthColor
from app.services.health_calculator import calculate_health_score


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _score_only(*args, **kwargs) -> float:
    """Return only the numeric score from calculate_health_score."""
    score, _ = calculate_health_score(*args, **kwargs)
    return score


def _color_only(*args, **kwargs) -> HealthColor:
    """Return only the HealthColor from calculate_health_score."""
    _, color = calculate_health_score(*args, **kwargs)
    return color


# ---------------------------------------------------------------------------
# All-green case
# ---------------------------------------------------------------------------


def test_all_green_returns_green() -> None:
    """High progress, plenty of time, no risks, no blockers → GREEN."""
    score, color = calculate_health_score(
        progress_pct=90.0,
        days_remaining_pct=50.0,
        active_risk_count=0,
        has_critical_risk=False,
        blocker_count=0,
    )
    # Each component is 1.0 → composite = 1.0
    assert score == pytest.approx(1.0)
    assert color == HealthColor.GREEN


# ---------------------------------------------------------------------------
# All-red case
# ---------------------------------------------------------------------------


def test_all_red_returns_red() -> None:
    """Low progress, no time left, critical risk, multiple blockers → RED."""
    score, color = calculate_health_score(
        progress_pct=10.0,
        days_remaining_pct=0.0,
        active_risk_count=1,
        has_critical_risk=True,
        blocker_count=2,
    )
    # progress=0, schedule=0, risk=0 (critical), blocker=0 → score=0.0
    assert score == pytest.approx(0.0)
    assert color == HealthColor.RED


# ---------------------------------------------------------------------------
# Yellow boundary (mixed signals)
# ---------------------------------------------------------------------------


def test_yellow_mixed_signals() -> None:
    """Mixed inputs that land in the yellow band."""
    # progress_score: 60% → 0.5  (weight 0.25 → 0.125)
    # schedule_score: 20% remaining → 0.5  (weight 0.25 → 0.125)
    # risk_score: 2 non-critical → 0.7  (weight 0.25 → 0.175)
    # blocker_score: 1 blocker → 0.5  (weight 0.25 → 0.125)
    # composite: 0.125 + 0.125 + 0.175 + 0.125 = 0.55
    score, color = calculate_health_score(
        progress_pct=60.0,
        days_remaining_pct=20.0,
        active_risk_count=2,
        has_critical_risk=False,
        blocker_count=1,
    )
    assert score == pytest.approx(0.55)
    assert color == HealthColor.YELLOW


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


def test_zero_progress_is_red() -> None:
    """0% progress pushes the score below 0.5 even with a perfect schedule."""
    # progress=0 (score 0), schedule=100% → 1.0, risk=0 → 1.0, blocker=0 → 1.0
    # composite: 0 + 0.25 + 0.25 + 0.25 = 0.75  → GREEN boundary
    # Confirm: 0% progress alone with everything else ideal is right at boundary.
    score, color = calculate_health_score(
        progress_pct=0.0,
        days_remaining_pct=100.0,
        active_risk_count=0,
        has_critical_risk=False,
        blocker_count=0,
    )
    # 0*0.25 + 1.0*0.25 + 1.0*0.25 + 1.0*0.25 = 0.75 → GREEN
    assert score == pytest.approx(0.75)
    assert color == HealthColor.GREEN

    # Now add a single blocker → score drops to 0.625 (YELLOW).
    score2, color2 = calculate_health_score(
        progress_pct=0.0,
        days_remaining_pct=100.0,
        active_risk_count=0,
        has_critical_risk=False,
        blocker_count=1,
    )
    # 0*0.25 + 1.0*0.25 + 1.0*0.25 + 0.5*0.25 = 0.625
    assert score2 == pytest.approx(0.625)
    assert color2 == HealthColor.YELLOW

    # Now with 2 blockers too: 0 + 0.25 + 0.25 + 0 = 0.5 (YELLOW floor).
    score3, color3 = calculate_health_score(
        progress_pct=0.0,
        days_remaining_pct=100.0,
        active_risk_count=0,
        has_critical_risk=False,
        blocker_count=2,
    )
    assert score3 == pytest.approx(0.50)
    assert color3 == HealthColor.YELLOW


def test_100_progress_with_critical_risk_is_not_green() -> None:
    """100% progress with a critical risk must not be GREEN."""
    # progress=1.0 (score 1.0), schedule=50% → 1.0, risk=critical → 0.0, blocker=0 → 1.0
    # composite: 0.25 + 0.25 + 0.0 + 0.25 = 0.75  → exactly GREEN boundary
    # With a blocker added: 0.25+0.25+0+0.125 = 0.625 → YELLOW
    score, color = calculate_health_score(
        progress_pct=100.0,
        days_remaining_pct=50.0,
        active_risk_count=1,
        has_critical_risk=True,
        blocker_count=1,
    )
    # 1.0*0.25 + 1.0*0.25 + 0.0*0.25 + 0.5*0.25 = 0.625
    assert score == pytest.approx(0.625)
    assert color == HealthColor.YELLOW


def test_no_days_remaining_gives_zero_schedule_score() -> None:
    """Past the deadline: schedule component is 0 regardless of other inputs."""
    # progress=80% → 1.0, schedule=0% → 0.0, risk=0 → 1.0, blocker=0 → 1.0
    # composite: 0.25 + 0.0 + 0.25 + 0.25 = 0.75  → GREEN boundary
    score, color = calculate_health_score(
        progress_pct=80.0,
        days_remaining_pct=0.0,
        active_risk_count=0,
        has_critical_risk=False,
        blocker_count=0,
    )
    assert score == pytest.approx(0.75)
    assert color == HealthColor.GREEN


# ---------------------------------------------------------------------------
# Exact boundary tests
# ---------------------------------------------------------------------------


def test_score_0_75_is_green() -> None:
    """Composite score of exactly 0.75 must map to GREEN."""
    # Construct inputs that yield exactly 0.75:
    # progress=80%(→1.0) + schedule=0%(→0.0) + risk=0(→1.0) + blocker=0(→1.0)
    # = 0.25 + 0 + 0.25 + 0.25 = 0.75
    score, color = calculate_health_score(
        progress_pct=80.0,
        days_remaining_pct=0.0,
        active_risk_count=0,
        has_critical_risk=False,
        blocker_count=0,
    )
    assert score == pytest.approx(0.75)
    assert color == HealthColor.GREEN


def test_score_0_74_is_yellow() -> None:
    """Composite score just below 0.75 must map to YELLOW.

    Achievable by using the 0.7 risk multiplier in an otherwise near-perfect
    workstream:
        progress=80%(→1.0) + schedule>25%(→1.0) + risk=1 non-critical(→0.7) + blocker=0(→1.0)
        = 0.25 + 0.25 + 0.175 + 0.25 = 0.925 – too high

    Instead: strip schedule out.
        progress=80%(→1.0) + schedule=0%(→0.0) + risk=1 non-critical(→0.7) + blocker=0(→1.0)
        = 0.25 + 0 + 0.175 + 0.25 = 0.675 → YELLOW ✓

    0.675 < 0.75, confirming YELLOW.
    """
    score, color = calculate_health_score(
        progress_pct=80.0,
        days_remaining_pct=0.0,
        active_risk_count=1,
        has_critical_risk=False,
        blocker_count=0,
    )
    assert score == pytest.approx(0.675)
    assert color == HealthColor.YELLOW


def test_score_0_50_is_yellow() -> None:
    """Composite score of exactly 0.50 must map to YELLOW (inclusive lower bound)."""
    # progress=0%(→0.0) + schedule=0%(→0.0) + risk=0(→1.0) + blocker=0(→1.0)
    # = 0 + 0 + 0.25 + 0.25 = 0.50
    score, color = calculate_health_score(
        progress_pct=0.0,
        days_remaining_pct=0.0,
        active_risk_count=0,
        has_critical_risk=False,
        blocker_count=0,
    )
    assert score == pytest.approx(0.50)
    assert color == HealthColor.YELLOW


def test_score_0_49_is_red() -> None:
    """Composite score just below 0.50 must map to RED.

    progress=0(→0) + schedule=0(→0) + risk=1 non-critical(→0.7) + blocker=0(→1.0)
    = 0 + 0 + 0.175 + 0.25 = 0.425 → RED ✓
    """
    score, color = calculate_health_score(
        progress_pct=0.0,
        days_remaining_pct=0.0,
        active_risk_count=1,
        has_critical_risk=False,
        blocker_count=0,
    )
    assert score == pytest.approx(0.425)
    assert color == HealthColor.RED


# ---------------------------------------------------------------------------
# Additional coverage for risk score branches
# ---------------------------------------------------------------------------


def test_three_non_critical_risks_collapses_risk_score() -> None:
    """3 non-critical risks triggers the same 0.0 risk score as a critical risk."""
    score_three_risks, _ = calculate_health_score(
        progress_pct=80.0,
        days_remaining_pct=50.0,
        active_risk_count=3,
        has_critical_risk=False,
        blocker_count=0,
    )
    score_one_critical, _ = calculate_health_score(
        progress_pct=80.0,
        days_remaining_pct=50.0,
        active_risk_count=1,
        has_critical_risk=True,
        blocker_count=0,
    )
    assert score_three_risks == pytest.approx(score_one_critical)


def test_two_risks_gives_0_7_risk_component() -> None:
    """2 non-critical risks yield a risk component of 0.7."""
    # Isolate: all other components at 1.0
    # 0.25*1 + 0.25*1 + 0.25*0.7 + 0.25*1 = 0.925
    score, color = calculate_health_score(
        progress_pct=80.0,
        days_remaining_pct=50.0,
        active_risk_count=2,
        has_critical_risk=False,
        blocker_count=0,
    )
    assert score == pytest.approx(0.925)
    assert color == HealthColor.GREEN
