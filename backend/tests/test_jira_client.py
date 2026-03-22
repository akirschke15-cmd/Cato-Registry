"""Tests for JiraClient (Task: Jira integration).

Covers:
- get_project_progress returns the correct shape when JIRA_ENABLED=False
- get_blockers returns an empty list when JIRA_ENABLED=False
- sync_workstream_from_jira returns stub data when JIRA_ENABLED=False

All tests run with JIRA_ENABLED=False (the default) so no live Jira instance
is required. Tests that exercise live HTTP calls belong in a separate
integration-test module guarded by a CI environment variable.
"""

from __future__ import annotations

import pytest

from app.config import settings
from app.integrations.jira_client import JiraClient


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def disabled_client() -> JiraClient:
    """Return a JiraClient with JIRA_ENABLED=False (the test default)."""
    # settings.JIRA_ENABLED is False by default; assert to be explicit.
    assert not settings.JIRA_ENABLED, (
        "JIRA_ENABLED must be False for unit tests. "
        "Set it in a separate integration test."
    )
    return JiraClient(
        base_url="https://swa.atlassian.net",
        api_token="test-token",
        user_email="service@swa.com",
        project_key="WAYPOINT",
    )


# ---------------------------------------------------------------------------
# get_project_progress — disabled mode
# ---------------------------------------------------------------------------


def test_get_project_progress_returns_correct_shape_when_disabled(
    disabled_client: JiraClient,
) -> None:
    """get_project_progress returns a dict with all required keys when disabled."""
    result = disabled_client.get_project_progress("WAYPOINT")
    assert set(result.keys()) == {
        "total_issues",
        "completed",
        "in_progress",
        "blocked",
        "progress_percentage",
    }


def test_get_project_progress_total_issues_zero_when_disabled(
    disabled_client: JiraClient,
) -> None:
    """get_project_progress returns total_issues=0 when JIRA_ENABLED=False."""
    result = disabled_client.get_project_progress("WAYPOINT")
    assert result["total_issues"] == 0


def test_get_project_progress_progress_percentage_zero_when_disabled(
    disabled_client: JiraClient,
) -> None:
    """get_project_progress returns progress_percentage=0.0 when disabled."""
    result = disabled_client.get_project_progress("WAYPOINT")
    assert result["progress_percentage"] == 0.0


def test_get_project_progress_completed_zero_when_disabled(
    disabled_client: JiraClient,
) -> None:
    """get_project_progress returns completed=0 when disabled."""
    result = disabled_client.get_project_progress("WAYPOINT")
    assert result["completed"] == 0


def test_get_project_progress_blocked_zero_when_disabled(
    disabled_client: JiraClient,
) -> None:
    """get_project_progress returns blocked=0 when disabled."""
    result = disabled_client.get_project_progress("WAYPOINT")
    assert result["blocked"] == 0


# ---------------------------------------------------------------------------
# get_blockers — disabled mode
# ---------------------------------------------------------------------------


def test_get_blockers_returns_empty_list_when_disabled(
    disabled_client: JiraClient,
) -> None:
    """get_blockers returns [] when JIRA_ENABLED=False."""
    result = disabled_client.get_blockers("WAYPOINT")
    assert result == []


def test_get_blockers_returns_list_type_when_disabled(
    disabled_client: JiraClient,
) -> None:
    """get_blockers return type is list even when disabled."""
    result = disabled_client.get_blockers("WAYPOINT")
    assert isinstance(result, list)


# ---------------------------------------------------------------------------
# get_milestones — disabled mode
# ---------------------------------------------------------------------------


def test_get_milestones_returns_empty_list_when_disabled(
    disabled_client: JiraClient,
) -> None:
    """get_milestones returns [] when JIRA_ENABLED=False."""
    result = disabled_client.get_milestones("WAYPOINT")
    assert result == []


# ---------------------------------------------------------------------------
# sync_workstream_from_jira — disabled mode
# ---------------------------------------------------------------------------


def test_sync_returns_stub_data_when_disabled(disabled_client: JiraClient) -> None:
    """sync_workstream_from_jira returns stub counts when JIRA_ENABLED=False."""
    result = disabled_client.sync_workstream_from_jira(
        workstream_id="ws-001",
        project_key="WAYPOINT",
    )
    assert result == {"status_entries_created": 0, "milestones_updated": 0}


def test_sync_returns_dict_with_required_keys_when_disabled(
    disabled_client: JiraClient,
) -> None:
    """sync_workstream_from_jira always returns the two required keys."""
    result = disabled_client.sync_workstream_from_jira(
        workstream_id="ws-002",
        project_key="ANY",
    )
    assert "status_entries_created" in result
    assert "milestones_updated" in result


def test_sync_entries_created_is_int_when_disabled(
    disabled_client: JiraClient,
) -> None:
    """sync_workstream_from_jira: status_entries_created is an integer."""
    result = disabled_client.sync_workstream_from_jira(
        workstream_id="ws-003",
        project_key="WAYPOINT",
    )
    assert isinstance(result["status_entries_created"], int)


def test_sync_milestones_updated_is_int_when_disabled(
    disabled_client: JiraClient,
) -> None:
    """sync_workstream_from_jira: milestones_updated is an integer."""
    result = disabled_client.sync_workstream_from_jira(
        workstream_id="ws-004",
        project_key="WAYPOINT",
    )
    assert isinstance(result["milestones_updated"], int)
