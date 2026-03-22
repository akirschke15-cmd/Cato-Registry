"""Unit tests for the pure risk detection functions in risk_detector.py.

All tests call detector functions directly with plain dicts — no database,
no HTTP client. Execution is instant and isolated.

Detectors under test:
    detect_schedule_risks    – schedule delay based on progress vs. elapsed time
    detect_blocker_risks     – technical blocker from status-entry blocker lists
    detect_milestone_risks   – milestone overdue / upcoming-not-started
    run_all_detections       – combined pipeline with deduplication
"""

from datetime import date, timedelta

import pytest

from app.services.risk_detector import (
    detect_blocker_risks,
    detect_milestone_risks,
    detect_schedule_risks,
    run_all_detections,
)

# ---------------------------------------------------------------------------
# Shared date helpers
# ---------------------------------------------------------------------------

TODAY = date.today()
YESTERDAY = TODAY - timedelta(days=1)
TOMORROW = TODAY + timedelta(days=1)
FAR_FUTURE = TODAY + timedelta(days=90)
PAST_DATE = TODAY - timedelta(days=10)


# ---------------------------------------------------------------------------
# detect_schedule_risks
# ---------------------------------------------------------------------------


def test_schedule_risk_high_when_behind_schedule() -> None:
    """Progress < 50% and > 50% of time elapsed → high schedule_delay."""
    start = TODAY - timedelta(days=60)   # 60 days ago
    target = TODAY + timedelta(days=40)  # 40 days left  → 60% elapsed
    ws = {
        "name": "Agent Design",
        "progress_percentage": 20,        # only 20% done
        "start_date": start,
        "target_completion_date": target,
        "status": "active",
    }
    risks = detect_schedule_risks(ws)
    assert len(risks) == 1
    risk = risks[0]
    assert risk["risk_type"] == "schedule_delay"
    assert risk["severity"] == "high"
    assert "behind schedule" in risk["title"].lower()


def test_schedule_risk_critical_when_very_behind() -> None:
    """Progress < 25% and > 75% of time elapsed → critical schedule_delay."""
    start = TODAY - timedelta(days=80)   # 80% of 100 days elapsed
    target = TODAY + timedelta(days=20)
    ws = {
        "name": "Platform",
        "progress_percentage": 10,        # only 10% done
        "start_date": start,
        "target_completion_date": target,
        "status": "active",
    }
    risks = detect_schedule_risks(ws)
    assert len(risks) == 1
    assert risks[0]["severity"] == "critical"


def test_schedule_risk_critical_overdue() -> None:
    """Target date passed and status is not complete → critical Overdue risk."""
    ws = {
        "name": "Change Management",
        "progress_percentage": 60,
        "start_date": TODAY - timedelta(days=30),
        "target_completion_date": YESTERDAY,  # target in the past
        "status": "active",
    }
    risks = detect_schedule_risks(ws)
    assert len(risks) == 1
    assert risks[0]["severity"] == "critical"
    assert risks[0]["title"] == "Overdue"
    assert risks[0]["risk_type"] == "schedule_delay"


def test_overdue_complete_workstream_not_flagged() -> None:
    """A completed workstream past its date must NOT be flagged as overdue."""
    ws = {
        "name": "Governance",
        "progress_percentage": 100,
        "start_date": TODAY - timedelta(days=30),
        "target_completion_date": YESTERDAY,
        "status": "complete",
    }
    risks = detect_schedule_risks(ws)
    assert risks == []


def test_no_schedule_risk_when_on_track() -> None:
    """Healthy workstream (> 50% progress, < 50% time elapsed) emits no risk."""
    start = TODAY - timedelta(days=20)   # 20% of 100 days elapsed
    target = TODAY + timedelta(days=80)
    ws = {
        "name": "Agent Design",
        "progress_percentage": 55,
        "start_date": start,
        "target_completion_date": target,
        "status": "active",
    }
    risks = detect_schedule_risks(ws)
    assert risks == []


def test_schedule_risk_missing_dates_skipped() -> None:
    """Without start/target dates, schedule risk cannot be calculated; no false positive."""
    ws = {
        "name": "Platform",
        "progress_percentage": 10,
        "start_date": None,
        "target_completion_date": None,
        "status": "active",
    }
    assert detect_schedule_risks(ws) == []


# ---------------------------------------------------------------------------
# detect_blocker_risks
# ---------------------------------------------------------------------------


def test_blocker_risk_from_consecutive_blocker_entries() -> None:
    """Two consecutive entries with blockers → high technical_blocker."""
    entries = [
        {"blockers": ["Waiting on platform team"]},
        {"blockers": ["Missing API spec"]},
    ]
    risks = detect_blocker_risks(entries)
    assert len(risks) == 1
    assert risks[0]["risk_type"] == "technical_blocker"
    assert risks[0]["severity"] == "high"


def test_blocker_risk_critical_when_many_blockers() -> None:
    """Latest entry with > 3 blockers → critical technical_blocker."""
    entries = [
        {
            "blockers": [
                "Missing API spec",
                "Platform team unresponsive",
                "Environment not provisioned",
                "Stakeholder sign-off pending",
            ]
        },
        {"blockers": []},
    ]
    risks = detect_blocker_risks(entries)
    assert len(risks) == 1
    assert risks[0]["severity"] == "critical"


def test_no_blocker_risk_when_only_one_entry_has_blockers() -> None:
    """Only latest entry has blockers; previous is clean → no high-severity risk."""
    entries = [
        {"blockers": ["Waiting on vendor"]},
        {"blockers": []},
    ]
    risks = detect_blocker_risks(entries)
    assert risks == []


def test_no_blocker_risk_when_no_entries() -> None:
    """Empty status entry list → no blocker risks."""
    assert detect_blocker_risks([]) == []


def test_no_blocker_risk_when_no_blockers_present() -> None:
    """Two clean entries → no risk emitted (no false positive)."""
    entries = [
        {"blockers": []},
        {"blockers": []},
    ]
    assert detect_blocker_risks(entries) == []


def test_blocker_risk_handles_none_blockers() -> None:
    """Entries where 'blockers' is None are treated as empty; no crash."""
    entries = [
        {"blockers": None},
        {"blockers": None},
    ]
    assert detect_blocker_risks(entries) == []


# ---------------------------------------------------------------------------
# detect_milestone_risks
# ---------------------------------------------------------------------------


def test_milestone_overdue_in_progress() -> None:
    """In-progress milestone with target_date in the past → high schedule_delay."""
    milestones = [
        {
            "title": "LangGraph integration complete",
            "status": "in_progress",
            "target_date": YESTERDAY,
        }
    ]
    risks = detect_milestone_risks(milestones)
    assert len(risks) == 1
    assert risks[0]["risk_type"] == "schedule_delay"
    assert risks[0]["severity"] == "high"
    assert "overdue" in risks[0]["title"].lower()


def test_upcoming_planned_milestone_not_started() -> None:
    """Planned milestone due within 7 days → medium dependency_risk."""
    due_soon = TODAY + timedelta(days=5)
    milestones = [
        {
            "title": "Architecture review",
            "status": "planned",
            "target_date": due_soon,
        }
    ]
    risks = detect_milestone_risks(milestones)
    assert len(risks) == 1
    assert risks[0]["risk_type"] == "dependency_risk"
    assert risks[0]["severity"] == "medium"
    assert "not started" in risks[0]["title"].lower()


def test_no_milestone_risk_when_all_on_track() -> None:
    """All milestones in a healthy state → no risks emitted."""
    milestones = [
        {"title": "Phase 1 kickoff", "status": "complete", "target_date": YESTERDAY},
        {"title": "Phase 2 design", "status": "in_progress", "target_date": FAR_FUTURE},
        {"title": "Phase 3 delivery", "status": "planned", "target_date": FAR_FUTURE},
    ]
    assert detect_milestone_risks(milestones) == []


def test_milestone_no_target_date_skipped() -> None:
    """Milestone without a target date should never cause a false positive."""
    milestones = [
        {"title": "Open-ended research", "status": "in_progress", "target_date": None}
    ]
    assert detect_milestone_risks(milestones) == []


def test_milestone_planned_but_far_future_not_flagged() -> None:
    """Planned milestone with target > 7 days away is NOT flagged."""
    milestones = [
        {
            "title": "Future milestone",
            "status": "planned",
            "target_date": TODAY + timedelta(days=14),
        }
    ]
    assert detect_milestone_risks(milestones) == []


# ---------------------------------------------------------------------------
# run_all_detections (deduplication)
# ---------------------------------------------------------------------------


def test_run_all_detections_combines_results() -> None:
    """All three detectors are invoked and results are merged."""
    start = TODAY - timedelta(days=80)
    target = TODAY + timedelta(days=20)
    ws = {
        "name": "Platform",
        "progress_percentage": 10,
        "start_date": start,
        "target_completion_date": target,
        "status": "active",
    }
    entries = [
        {"blockers": ["Vendor unresponsive"]},
        {"blockers": ["API spec missing"]},
    ]
    milestones = [
        {"title": "Phase 1 done", "status": "in_progress", "target_date": YESTERDAY}
    ]

    risks = run_all_detections(ws, entries, milestones)
    risk_types = {r["risk_type"] for r in risks}

    # Should contain schedule + blocker + milestone risks
    assert "schedule_delay" in risk_types
    assert "technical_blocker" in risk_types


def test_run_all_detections_deduplication() -> None:
    """Identical (risk_type, title) pairs from different detectors are deduplicated."""
    # Craft an overdue workstream + an overdue milestone to produce two
    # schedule_delay risks with different titles — but also inject a duplicate
    # directly by calling the function with crafted data that would produce the
    # same (type, title) pair twice.
    ws = {
        "name": "Test",
        "progress_percentage": 10,
        "start_date": TODAY - timedelta(days=80),
        "target_completion_date": TODAY + timedelta(days=20),
        "status": "active",
    }
    # Two consecutive entries with blockers produce ONE "Persistent blockers" risk.
    entries = [
        {"blockers": ["A"]},
        {"blockers": ["B"]},
    ]
    milestones: list = []

    risks = run_all_detections(ws, entries, milestones)

    # Count occurrences of each (risk_type, title) pair.
    seen: dict[tuple, int] = {}
    for r in risks:
        key = (r["risk_type"], r["title"])
        seen[key] = seen.get(key, 0) + 1

    # No pair should appear more than once.
    for key, count in seen.items():
        assert count == 1, f"Duplicate risk detected for key {key}"


def test_run_all_detections_no_false_positives_healthy_workstream() -> None:
    """A perfectly healthy workstream with clean milestones emits zero risks."""
    ws = {
        "name": "Governance",
        "progress_percentage": 70,
        "start_date": TODAY - timedelta(days=20),
        "target_completion_date": TODAY + timedelta(days=80),
        "status": "active",
    }
    entries = [
        {"blockers": []},
        {"blockers": []},
    ]
    milestones = [
        {"title": "Phase 1 done", "status": "complete", "target_date": PAST_DATE},
        {"title": "Phase 2 delivery", "status": "in_progress", "target_date": FAR_FUTURE},
    ]

    risks = run_all_detections(ws, entries, milestones)
    assert risks == []
