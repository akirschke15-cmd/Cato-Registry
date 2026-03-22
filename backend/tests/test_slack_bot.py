"""Tests for the Slack bot integration: SlackBotHandler and slack_events endpoints.

Coverage targets:
- parse_status_from_message: summary, blockers, progress extraction
- handle_slash_command: acknowledgement structure
- send_weekly_prompt: Block Kit structure validation
- GET /integrations/slack/health: returns 200
- POST /integrations/slack/events: returns 503 when SLACK_ENABLED=False
"""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.integrations.slack_bot import SlackBotHandler
from app.main import app

_DEV_LOGIN_URL = "/api/v1/auth/dev-login"
_DEV_USER = {
    "sso_id": "USR-slack-test",
    "email": "slack-test@swa.com",
    "name": "Slack Test User",
    "role": "viewer",
}


def _login(client: TestClient) -> None:
    """Perform dev-login to obtain a JWT cookie on *client*."""
    resp = client.post(_DEV_LOGIN_URL, json=_DEV_USER)
    assert resp.status_code == 200, resp.text


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def handler() -> SlackBotHandler:
    """Return a fresh SlackBotHandler for each test."""
    return SlackBotHandler()


@pytest.fixture
def client() -> TestClient:
    """Return a FastAPI test client."""
    return TestClient(app)


# ---------------------------------------------------------------------------
# parse_status_from_message — summary extraction
# ---------------------------------------------------------------------------


class TestParseStatusSummary:
    def test_returns_summary_from_plain_text(self, handler: SlackBotHandler) -> None:
        text = "Deployment pipeline is stable and all gates passing."
        result = handler.parse_status_from_message(text)

        assert result["summary"] != ""
        assert "Deployment pipeline" in result["summary"] or "stable" in result["summary"]

    def test_returns_empty_summary_for_empty_input(self, handler: SlackBotHandler) -> None:
        result = handler.parse_status_from_message("")

        assert result["summary"] == ""
        assert result["progress_estimate"] is None
        assert result["blockers"] == []
        assert result["next_steps"] == []

    def test_summary_strips_keyword_phrases(self, handler: SlackBotHandler) -> None:
        # Summary should not echo back the structured keyword tokens verbatim
        text = "progress: 80% blocked by vendor delay next: schedule retro"
        result = handler.parse_status_from_message(text)

        # The raw keyword patterns should be removed from summary
        assert "progress: 80%" not in result["summary"]

    def test_returns_all_required_keys(self, handler: SlackBotHandler) -> None:
        result = handler.parse_status_from_message("Some text here.")

        assert "summary" in result
        assert "progress_estimate" in result
        assert "blockers" in result
        assert "next_steps" in result


# ---------------------------------------------------------------------------
# parse_status_from_message — blocker extraction
# ---------------------------------------------------------------------------


class TestParseStatusBlockers:
    def test_extracts_single_blocker(self, handler: SlackBotHandler) -> None:
        text = "Everything on track. Blocked by vendor approval delay."
        result = handler.parse_status_from_message(text)

        assert len(result["blockers"]) == 1
        assert "vendor approval delay" in result["blockers"][0]

    def test_extracts_blocker_case_insensitive(self, handler: SlackBotHandler) -> None:
        text = "BLOCKED BY legal review"
        result = handler.parse_status_from_message(text)

        assert len(result["blockers"]) >= 1

    def test_returns_empty_blockers_when_none_present(self, handler: SlackBotHandler) -> None:
        text = "All systems are green and moving forward."
        result = handler.parse_status_from_message(text)

        assert result["blockers"] == []

    def test_blockers_are_list_type(self, handler: SlackBotHandler) -> None:
        result = handler.parse_status_from_message("blocked by infra team")

        assert isinstance(result["blockers"], list)


# ---------------------------------------------------------------------------
# parse_status_from_message — progress extraction
# ---------------------------------------------------------------------------


class TestParseStatusProgress:
    def test_extracts_progress_percentage(self, handler: SlackBotHandler) -> None:
        text = "Phase one complete. Progress: 65%"
        result = handler.parse_status_from_message(text)

        assert result["progress_estimate"] == 65

    def test_extracts_progress_without_colon(self, handler: SlackBotHandler) -> None:
        text = "progress 40% complete on migration"
        result = handler.parse_status_from_message(text)

        assert result["progress_estimate"] == 40

    def test_progress_clamped_to_100(self, handler: SlackBotHandler) -> None:
        text = "progress: 150%"
        result = handler.parse_status_from_message(text)

        assert result["progress_estimate"] == 100

    def test_progress_clamped_to_zero_floor(self, handler: SlackBotHandler) -> None:
        # Negative percentages can't appear due to regex (\d+), so test 0
        text = "progress: 0%"
        result = handler.parse_status_from_message(text)

        assert result["progress_estimate"] == 0

    def test_returns_none_when_no_progress_present(self, handler: SlackBotHandler) -> None:
        text = "Design review completed. Awaiting sign-off."
        result = handler.parse_status_from_message(text)

        assert result["progress_estimate"] is None

    def test_progress_is_integer_type(self, handler: SlackBotHandler) -> None:
        text = "progress: 72%"
        result = handler.parse_status_from_message(text)

        assert isinstance(result["progress_estimate"], int)


# ---------------------------------------------------------------------------
# handle_slash_command — acknowledgement
# ---------------------------------------------------------------------------


class TestHandleSlashCommand:
    def test_returns_acknowledgement_for_valid_command(
        self, handler: SlackBotHandler
    ) -> None:
        payload = {
            "command": "/waypoint-status",
            "text": "change-management All milestones on track. Progress: 70%",
            "user_id": "U012AB3CD",
            "user_name": "alex.johnson",
        }
        result = handler.handle_slash_command(payload)

        assert "text" in result or "blocks" in result

    def test_response_contains_workstream_name(self, handler: SlackBotHandler) -> None:
        payload = {
            "command": "/waypoint-status",
            "text": "agent-design Completed design sprint.",
            "user_name": "testuser",
        }
        result = handler.handle_slash_command(payload)

        response_str = str(result)
        assert "agent-design" in response_str

    def test_response_is_ephemeral(self, handler: SlackBotHandler) -> None:
        payload = {
            "command": "/waypoint-status",
            "text": "governance Status update here.",
            "user_name": "testuser",
        }
        result = handler.handle_slash_command(payload)

        assert result.get("response_type") == "ephemeral"

    def test_missing_text_returns_usage_guidance(self, handler: SlackBotHandler) -> None:
        payload = {
            "command": "/waypoint-status",
            "text": "",
            "user_name": "testuser",
        }
        result = handler.handle_slash_command(payload)

        assert result.get("response_type") == "ephemeral"
        assert "Usage" in result.get("text", "") or "usage" in result.get("text", "").lower()

    def test_returns_dict(self, handler: SlackBotHandler) -> None:
        payload = {
            "command": "/waypoint-status",
            "text": "ops-agentops Weekly update.",
            "user_name": "testuser",
        }
        result = handler.handle_slash_command(payload)

        assert isinstance(result, dict)

    def test_blocks_are_list_when_present(self, handler: SlackBotHandler) -> None:
        payload = {
            "command": "/waypoint-status",
            "text": "platform Integration complete.",
            "user_name": "testuser",
        }
        result = handler.handle_slash_command(payload)

        if "blocks" in result:
            assert isinstance(result["blocks"], list)


# ---------------------------------------------------------------------------
# send_weekly_prompt — Block Kit structure
# ---------------------------------------------------------------------------


class TestSendWeeklyPrompt:
    def test_returns_dict_with_blocks(self, handler: SlackBotHandler) -> None:
        result = handler.send_weekly_prompt(
            workstream_name="Change Management",
            lead_slack_id="U012AB3CD",
        )

        assert isinstance(result, dict)
        assert "blocks" in result
        assert isinstance(result["blocks"], list)

    def test_blocks_contain_header(self, handler: SlackBotHandler) -> None:
        result = handler.send_weekly_prompt(
            workstream_name="Agent Design",
            lead_slack_id="U99ZZZZZZ",
        )
        block_types = [b.get("type") for b in result["blocks"]]

        assert "header" in block_types

    def test_blocks_contain_actions(self, handler: SlackBotHandler) -> None:
        result = handler.send_weekly_prompt(
            workstream_name="Governance Alignment",
            lead_slack_id="U11112222",
        )
        block_types = [b.get("type") for b in result["blocks"]]

        assert "actions" in block_types

    def test_actions_include_submit_button(self, handler: SlackBotHandler) -> None:
        result = handler.send_weekly_prompt(
            workstream_name="Platform",
            lead_slack_id="U33334444",
        )
        actions_block = next(
            (b for b in result["blocks"] if b.get("type") == "actions"), None
        )

        assert actions_block is not None
        elements = actions_block.get("elements", [])
        action_ids = [e.get("action_id") for e in elements]
        assert "submit_status_update" in action_ids

    def test_prompt_mentions_lead_slack_id(self, handler: SlackBotHandler) -> None:
        result = handler.send_weekly_prompt(
            workstream_name="Ops/AgentOps",
            lead_slack_id="USPECIFIC1",
        )
        result_str = str(result)

        assert "USPECIFIC1" in result_str

    def test_prompt_includes_workstream_name(self, handler: SlackBotHandler) -> None:
        result = handler.send_weekly_prompt(
            workstream_name="My Special Workstream",
            lead_slack_id="U00000000",
        )
        result_str = str(result)

        assert "My Special Workstream" in result_str

    def test_has_fallback_text_field(self, handler: SlackBotHandler) -> None:
        result = handler.send_weekly_prompt(
            workstream_name="Change Management",
            lead_slack_id="UTEST1234",
        )

        assert "text" in result


# ---------------------------------------------------------------------------
# Slack event endpoint — HTTP-level tests
# ---------------------------------------------------------------------------


class TestSlackEventsEndpoint:
    def test_health_endpoint_returns_200(self, client: TestClient) -> None:
        _login(client)
        response = client.get("/api/v1/integrations/slack/health")

        assert response.status_code == 200

    def test_health_response_includes_slack_enabled_key(
        self, client: TestClient
    ) -> None:
        _login(client)
        response = client.get("/api/v1/integrations/slack/health")
        body = response.json()

        assert "data" in body
        assert "slack_enabled" in body["data"]

    def test_events_endpoint_returns_503_when_slack_disabled(
        self, client: TestClient
    ) -> None:
        # Default SLACK_ENABLED=False in test settings
        with patch("app.api.slack_events.settings") as mock_settings:
            mock_settings.SLACK_ENABLED = False
            mock_settings.SLACK_SIGNING_SECRET = ""
            response = client.post(
                "/api/v1/integrations/slack/events",
                json={"type": "url_verification", "challenge": "test-challenge"},
            )

        assert response.status_code == 503

    def test_commands_endpoint_returns_503_when_slack_disabled(
        self, client: TestClient
    ) -> None:
        with patch("app.api.slack_events.settings") as mock_settings:
            mock_settings.SLACK_ENABLED = False
            mock_settings.SLACK_SIGNING_SECRET = ""
            response = client.post(
                "/api/v1/integrations/slack/commands",
                data="command=%2Fwaypoint-status&text=test&user_name=testuser",
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )

        assert response.status_code == 503

    def test_interactive_endpoint_returns_503_when_slack_disabled(
        self, client: TestClient
    ) -> None:
        with patch("app.api.slack_events.settings") as mock_settings:
            mock_settings.SLACK_ENABLED = False
            mock_settings.SLACK_SIGNING_SECRET = ""
            response = client.post(
                "/api/v1/integrations/slack/interactive",
                data="payload=%7B%7D",
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )

        assert response.status_code == 503
