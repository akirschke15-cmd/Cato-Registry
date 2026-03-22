"""Tests for DigestService: weekly digest generation, HTML rendering, and send.

All tests use mocks and stubs — no database or real email delivery required.

Coverage targets per 10-TESTING.md:
- generate_weekly_digest returns the correct top-level structure
- build_digest_html contains workstream names
- build_digest_html produces valid HTML (DOCTYPE + html tags present)
- Empty workstream list produces a graceful, non-crashing digest
"""

from unittest.mock import MagicMock, patch

import pytest

from app.services.digest_service import DigestService
from app.services.email_service import EmailService
from app.services.ai_service import AIService


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _make_email_service() -> EmailService:
    """Return a stubbed EmailService that never contacts AWS SES."""
    return EmailService(
        from_email="noreply@waypoint.swa.com",
        ses_enabled=False,
        aws_region="us-east-1",
    )


def _make_ai_service_stub() -> AIService:
    """Return an AIService that always returns the stub summary (no API key)."""
    return AIService(api_key="", model="claude-3-5-sonnet-20241022")


def _make_digest_service() -> DigestService:
    return DigestService(
        email_service=_make_email_service(),
        ai_service=_make_ai_service_stub(),
    )


def _make_mock_db() -> MagicMock:
    """Return a MagicMock that acts as a SQLAlchemy Session."""
    return MagicMock()


def _sample_workstream_summary() -> dict:
    return {
        "name": "Agent Design",
        "health": "green",
        "health_label": "On Track",
        "health_score": 0.875,
        "progress": 65.0,
        "status": "active",
        "key_updates": ["Completed initial spec draft"],
        "risks": [],
        "milestone_changes": [],
        "active_blocker_count": 0,
        "active_risk_count": 0,
    }


def _sample_digest_data(workstream_summaries: list[dict] | None = None) -> dict:
    summaries = workstream_summaries if workstream_summaries is not None else [_sample_workstream_summary()]
    return {
        "executive_summary": "The Waypoint program is progressing steadily this week.",
        "workstream_summaries": summaries,
        "week_highlights": ["Agent Design completed initial spec draft."],
        "action_items": ["Monitor Governance Alignment sign-off timeline."],
        "generated_at": "2026-03-22T14:00:00+00:00",
    }


# ---------------------------------------------------------------------------
# generate_weekly_digest: structure validation
# ---------------------------------------------------------------------------


def test_generate_weekly_digest_returns_correct_keys() -> None:
    """generate_weekly_digest returns a dict with all required top-level keys."""
    svc = _make_digest_service()
    db = _make_mock_db()

    # Patch out all DB calls so no real queries run.
    with (
        patch.object(svc, "_fetch_active_workstreams", return_value=[]),
    ):
        result = svc.generate_weekly_digest(db)

    required_keys = {
        "executive_summary",
        "workstream_summaries",
        "week_highlights",
        "action_items",
        "generated_at",
    }
    assert required_keys.issubset(result.keys()), (
        f"Missing keys: {required_keys - result.keys()}"
    )


def test_generate_weekly_digest_returns_correct_types() -> None:
    """generate_weekly_digest returns correct types for each field."""
    svc = _make_digest_service()
    db = _make_mock_db()

    with patch.object(svc, "_fetch_active_workstreams", return_value=[]):
        result = svc.generate_weekly_digest(db)

    assert isinstance(result["executive_summary"], str)
    assert isinstance(result["workstream_summaries"], list)
    assert isinstance(result["week_highlights"], list)
    assert isinstance(result["action_items"], list)
    assert isinstance(result["generated_at"], str)


def test_generate_weekly_digest_with_one_workstream_includes_summary() -> None:
    """generate_weekly_digest includes a workstream_summary entry per active workstream."""
    svc = _make_digest_service()
    db = _make_mock_db()

    mock_ws = MagicMock()
    mock_ws.id = "ws-001"
    mock_ws.name = "Platform"

    mock_breakdown = {
        "workstream_id": "ws-001",
        "workstream_name": "Platform",
        "workstream_status": "active",
        "latest_summary": "On track.",
        "progress_pct": 70.0,
        "active_blocker_count": 0,
        "active_risk_count": 0,
        "has_critical_risk": False,
        "days_remaining_pct": 40.0,
        "health_score": 0.875,
        "health_color": "green",
    }

    with (
        patch.object(svc, "_fetch_active_workstreams", return_value=[mock_ws]),
        patch(
            "app.services.digest_service.aggregate_workstream_status",
            return_value=mock_breakdown,
        ),
        patch.object(svc, "_fetch_recent_status_entries", return_value=[]),
        patch.object(svc, "_fetch_recent_risks", return_value=[]),
        patch.object(svc, "_fetch_milestone_changes", return_value=[]),
    ):
        result = svc.generate_weekly_digest(db)

    assert len(result["workstream_summaries"]) == 1
    assert result["workstream_summaries"][0]["name"] == "Platform"


def test_generate_weekly_digest_generated_at_is_iso_string() -> None:
    """generated_at is a non-empty ISO-8601 string."""
    svc = _make_digest_service()
    db = _make_mock_db()

    with patch.object(svc, "_fetch_active_workstreams", return_value=[]):
        result = svc.generate_weekly_digest(db)

    generated_at = result["generated_at"]
    assert generated_at, "generated_at must be non-empty"
    # ISO format contains 'T' separator between date and time.
    assert "T" in generated_at


# ---------------------------------------------------------------------------
# build_digest_html: workstream name presence
# ---------------------------------------------------------------------------


def test_build_digest_html_contains_workstream_name() -> None:
    """build_digest_html includes the workstream name in the rendered HTML."""
    svc = _make_digest_service()
    digest_data = _sample_digest_data()

    html = svc.build_digest_html(digest_data)

    assert "Agent Design" in html


def test_build_digest_html_contains_all_workstream_names_when_multiple() -> None:
    """build_digest_html renders cards for all provided workstreams."""
    svc = _make_digest_service()

    summaries = [
        {**_sample_workstream_summary(), "name": "Agent Design"},
        {**_sample_workstream_summary(), "name": "Platform", "health": "yellow"},
        {**_sample_workstream_summary(), "name": "Change Management", "health": "red"},
    ]
    digest_data = _sample_digest_data(workstream_summaries=summaries)

    html = svc.build_digest_html(digest_data)

    assert "Agent Design" in html
    assert "Platform" in html
    assert "Change Management" in html


def test_build_digest_html_contains_executive_summary_text() -> None:
    """build_digest_html includes the executive summary narrative."""
    svc = _make_digest_service()
    digest_data = _sample_digest_data()

    html = svc.build_digest_html(digest_data)

    assert "The Waypoint program is progressing steadily this week." in html


def test_build_digest_html_contains_dashboard_link() -> None:
    """build_digest_html includes a link to the dashboard."""
    svc = _make_digest_service()
    digest_data = _sample_digest_data()

    html = svc.build_digest_html(digest_data)

    assert "waypoint.swa.com" in html


# ---------------------------------------------------------------------------
# build_digest_html: valid HTML structure
# ---------------------------------------------------------------------------


def test_build_digest_html_is_valid_html_has_doctype() -> None:
    """build_digest_html output begins with <!DOCTYPE html>."""
    svc = _make_digest_service()
    digest_data = _sample_digest_data()

    html = svc.build_digest_html(digest_data)

    assert html.strip().lower().startswith("<!doctype html")


def test_build_digest_html_has_html_tag() -> None:
    """build_digest_html output contains an <html> element."""
    svc = _make_digest_service()
    digest_data = _sample_digest_data()

    html = svc.build_digest_html(digest_data)

    assert "<html" in html
    assert "</html>" in html


def test_build_digest_html_has_body_tag() -> None:
    """build_digest_html output contains a <body> element."""
    svc = _make_digest_service()
    digest_data = _sample_digest_data()

    html = svc.build_digest_html(digest_data)

    assert "<body" in html
    assert "</body>" in html


def test_build_digest_html_has_head_tag() -> None:
    """build_digest_html output contains a <head> element with meta charset."""
    svc = _make_digest_service()
    digest_data = _sample_digest_data()

    html = svc.build_digest_html(digest_data)

    assert "<head>" in html
    assert "UTF-8" in html


# ---------------------------------------------------------------------------
# Empty workstream list: graceful digest
# ---------------------------------------------------------------------------


def test_generate_weekly_digest_empty_workstreams_does_not_raise() -> None:
    """generate_weekly_digest with no active workstreams returns a valid structure."""
    svc = _make_digest_service()
    db = _make_mock_db()

    with patch.object(svc, "_fetch_active_workstreams", return_value=[]):
        result = svc.generate_weekly_digest(db)

    assert result["workstream_summaries"] == []
    assert isinstance(result["executive_summary"], str)
    assert len(result["executive_summary"]) > 0


def test_build_digest_html_empty_workstreams_renders_gracefully() -> None:
    """build_digest_html with zero workstreams does not raise and produces valid HTML."""
    svc = _make_digest_service()
    digest_data = _sample_digest_data(workstream_summaries=[])

    html = svc.build_digest_html(digest_data)

    # Must still be valid HTML structure.
    assert "<!DOCTYPE html" in html
    assert "<html" in html
    # Should not crash or produce an error message.
    assert "Error" not in html or "error" not in html.lower()


def test_build_digest_html_empty_workstreams_shows_fallback_text() -> None:
    """build_digest_html shows a graceful fallback when no workstreams are present."""
    svc = _make_digest_service()
    digest_data = _sample_digest_data(workstream_summaries=[])

    html = svc.build_digest_html(digest_data)

    # Fallback text for no workstreams.
    assert "No active workstreams" in html


# ---------------------------------------------------------------------------
# send_weekly_digest: orchestration
# ---------------------------------------------------------------------------


def test_send_weekly_digest_calls_email_service() -> None:
    """send_weekly_digest invokes email_service.send_email exactly once."""
    svc = _make_digest_service()
    db = _make_mock_db()

    with (
        patch.object(svc, "_fetch_active_workstreams", return_value=[]),
        patch.object(svc._email, "send_email", return_value=True) as mock_send,
    ):
        result = svc.send_weekly_digest(db, recipients=["tamara@swa.com"])

    assert result is True
    mock_send.assert_called_once()


def test_send_weekly_digest_returns_false_on_email_failure() -> None:
    """send_weekly_digest returns False when email delivery fails."""
    svc = _make_digest_service()
    db = _make_mock_db()

    with (
        patch.object(svc, "_fetch_active_workstreams", return_value=[]),
        patch.object(svc._email, "send_email", return_value=False),
    ):
        result = svc.send_weekly_digest(db, recipients=["tamara@swa.com"])

    assert result is False
