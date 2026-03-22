"""Slack bot handler for receiving and responding to status updates.

Handles three Slack interaction surfaces:
- Slash commands (/waypoint-status)
- Interactive component callbacks (button clicks)
- Outbound weekly status prompts to workstream leads

Per 12-INTEGRATIONS.md: all Slack interactions use Block Kit message format.
The handler is stateless; callers are responsible for persistence of any
parsed status data extracted from messages.
"""

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Block Kit element type constants
_BLOCK_TYPE_HEADER = "header"
_BLOCK_TYPE_SECTION = "section"
_BLOCK_TYPE_ACTIONS = "actions"
_BLOCK_TYPE_DIVIDER = "divider"
_TEXT_TYPE_PLAIN = "plain_text"
_TEXT_TYPE_MRKDWN = "mrkdwn"
_ELEMENT_TYPE_BUTTON = "button"

# Regex patterns for free-text status parsing
_PROGRESS_PATTERN = re.compile(r"progress[:\s]+(\d{1,3})\s*%", re.IGNORECASE)
_BLOCKED_PATTERN = re.compile(
    r"blocked\s+by\s+(.+?)(?=\.|next:|progress:|$)", re.IGNORECASE
)
_NEXT_PATTERN = re.compile(
    r"next\s*:\s*(.+?)(?=\.|blocked|progress:|$)", re.IGNORECASE
)


class SlackBotHandler:
    """Handle inbound Slack interactions and build outbound Bot messages.

    All methods return Slack Block Kit formatted response dicts. No I/O is
    performed inside this class; HTTP delivery is handled by the caller
    (slack_events.py endpoints or SlackService).
    """

    # ------------------------------------------------------------------
    # Inbound handlers
    # ------------------------------------------------------------------

    def handle_slash_command(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Handle a /waypoint-status slash command from Slack.

        Expected payload fields (per Slack slash command spec):
            command   - the slash command string, e.g. "/waypoint-status"
            text      - everything the user typed after the command
            user_id   - Slack user ID of the invoking user
            user_name - Slack username of the invoking user

        The text field is expected to follow the convention:
            /waypoint-status [workstream-name] [status update text]

        The first token is treated as the workstream name; the remainder
        is the free-text status update body.

        Returns:
            A Slack immediate response payload (Block Kit).
        """
        text: str = payload.get("text", "").strip()
        user_name: str = payload.get("user_name", "unknown")

        if not text:
            return self._ephemeral_response(
                "Please provide a workstream name and status update.\n"
                "Usage: `/waypoint-status [workstream] [your update]`"
            )

        parts = text.split(None, 1)
        workstream_name = parts[0]
        update_text = parts[1] if len(parts) > 1 else ""

        parsed = self.parse_status_from_message(update_text)

        logger.info(
            "Slash command received: user=%r workstream=%r progress=%s",
            user_name,
            workstream_name,
            parsed.get("progress_estimate"),
        )

        blocks = [
            {
                "type": _BLOCK_TYPE_HEADER,
                "text": {
                    "type": _TEXT_TYPE_PLAIN,
                    "text": f"Status Update Received: {workstream_name}",
                    "emoji": False,
                },
            },
            {
                "type": _BLOCK_TYPE_SECTION,
                "fields": [
                    {
                        "type": _TEXT_TYPE_MRKDWN,
                        "text": f"*Submitted by:* @{user_name}",
                    },
                    {
                        "type": _TEXT_TYPE_MRKDWN,
                        "text": f"*Workstream:* {workstream_name}",
                    },
                ],
            },
            {
                "type": _BLOCK_TYPE_SECTION,
                "text": {
                    "type": _TEXT_TYPE_MRKDWN,
                    "text": f"*Summary:* {parsed['summary'] or update_text or '_No summary provided_'}",
                },
            },
        ]

        if parsed["progress_estimate"] is not None:
            blocks.append(
                {
                    "type": _BLOCK_TYPE_SECTION,
                    "text": {
                        "type": _TEXT_TYPE_MRKDWN,
                        "text": f"*Progress:* {parsed['progress_estimate']}%",
                    },
                }
            )

        if parsed["blockers"]:
            blocker_lines = "\n".join(f"• {b}" for b in parsed["blockers"])
            blocks.append(
                {
                    "type": _BLOCK_TYPE_SECTION,
                    "text": {
                        "type": _TEXT_TYPE_MRKDWN,
                        "text": f"*Blockers:*\n{blocker_lines}",
                    },
                }
            )

        if parsed["next_steps"]:
            next_lines = "\n".join(f"• {n}" for n in parsed["next_steps"])
            blocks.append(
                {
                    "type": _BLOCK_TYPE_SECTION,
                    "text": {
                        "type": _TEXT_TYPE_MRKDWN,
                        "text": f"*Next Steps:*\n{next_lines}",
                    },
                }
            )

        return {
            "response_type": "ephemeral",
            "text": f"Status update acknowledged for {workstream_name}",
            "blocks": blocks,
        }

    def handle_interactive_action(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Handle button click or interactive component callback from Slack.

        Slack sends the full action payload; this method dispatches on the
        action_id of the first action in the payload.

        Expected action_ids:
            submit_status_update - user clicked "Submit Update" from weekly prompt
            dismiss_prompt       - user dismissed the weekly status prompt

        Returns:
            A Slack response payload (Block Kit) confirming the action.
        """
        actions: list[dict] = payload.get("actions", [])
        user: dict = payload.get("user", {})
        user_name: str = user.get("username", user.get("name", "unknown"))

        if not actions:
            logger.warning(
                "Interactive action payload contained no actions: user=%r", user_name
            )
            return self._ephemeral_response("No action found in payload.")

        action = actions[0]
        action_id: str = action.get("action_id", "")
        action_value: str = action.get("value", "")

        logger.info(
            "Interactive action: user=%r action_id=%r value=%r",
            user_name,
            action_id,
            action_value,
        )

        if action_id == "submit_status_update":
            return {
                "response_type": "ephemeral",
                "text": "Opening status update form...",
                "blocks": [
                    {
                        "type": _BLOCK_TYPE_SECTION,
                        "text": {
                            "type": _TEXT_TYPE_MRKDWN,
                            "text": (
                                f"Thanks @{user_name}! Use `/waypoint-status "
                                f"{action_value} [your update]` to submit your "
                                "status, or reply directly in the thread."
                            ),
                        },
                    }
                ],
            }

        if action_id == "dismiss_prompt":
            return {
                "response_type": "ephemeral",
                "text": "Prompt dismissed.",
                "blocks": [
                    {
                        "type": _BLOCK_TYPE_SECTION,
                        "text": {
                            "type": _TEXT_TYPE_MRKDWN,
                            "text": f"Got it, @{user_name}. You can submit anytime with `/waypoint-status`.",
                        },
                    }
                ],
            }

        logger.warning(
            "Unrecognised action_id=%r from user=%r; returning no-op response.",
            action_id,
            user_name,
        )
        return self._ephemeral_response(f"Unknown action: {action_id}")

    # ------------------------------------------------------------------
    # Outbound message builders
    # ------------------------------------------------------------------

    def send_weekly_prompt(
        self, workstream_name: str, lead_slack_id: str
    ) -> dict[str, Any]:
        """Build a Block Kit message prompting a workstream lead for their weekly status.

        The caller is responsible for delivering this payload via the Slack
        Web API (chat.postMessage) using the configured bot token.

        Args:
            workstream_name: Human-readable workstream name shown in the prompt.
            lead_slack_id:   Slack user ID (e.g. "U012AB3CD") to mention in
                             the message header.

        Returns:
            A Slack chat.postMessage-compatible payload dict with blocks.
        """
        blocks = [
            {
                "type": _BLOCK_TYPE_HEADER,
                "text": {
                    "type": _TEXT_TYPE_PLAIN,
                    "text": f"Weekly Status Prompt: {workstream_name}",
                    "emoji": False,
                },
            },
            {"type": _BLOCK_TYPE_DIVIDER},
            {
                "type": _BLOCK_TYPE_SECTION,
                "text": {
                    "type": _TEXT_TYPE_MRKDWN,
                    "text": (
                        f"Hi <@{lead_slack_id}>! It's time for your weekly status update "
                        f"for *{workstream_name}*.\n\n"
                        "Please share your update using the command below or click "
                        "*Submit Update* to get started:"
                    ),
                },
            },
            {
                "type": _BLOCK_TYPE_SECTION,
                "text": {
                    "type": _TEXT_TYPE_MRKDWN,
                    "text": (
                        f"```/waypoint-status {workstream_name} [your update here]```"
                    ),
                },
            },
            {
                "type": _BLOCK_TYPE_ACTIONS,
                "elements": [
                    {
                        "type": _ELEMENT_TYPE_BUTTON,
                        "text": {
                            "type": _TEXT_TYPE_PLAIN,
                            "text": "Submit Update",
                            "emoji": False,
                        },
                        "style": "primary",
                        "action_id": "submit_status_update",
                        "value": workstream_name,
                    },
                    {
                        "type": _ELEMENT_TYPE_BUTTON,
                        "text": {
                            "type": _TEXT_TYPE_PLAIN,
                            "text": "Dismiss",
                            "emoji": False,
                        },
                        "action_id": "dismiss_prompt",
                        "value": workstream_name,
                    },
                ],
            },
        ]

        return {
            "text": f"Weekly status prompt for {workstream_name}",
            "blocks": blocks,
        }

    # ------------------------------------------------------------------
    # Status text parser
    # ------------------------------------------------------------------

    def parse_status_from_message(self, text: str) -> dict[str, Any]:
        """Extract structured status fields from a free-text status message.

        Parsing rules (applied in order; all matches are case-insensitive):
            progress_estimate: first occurrence of "progress: N%" or "progress N%"
            blockers:          text following "blocked by" up to sentence boundary
            next_steps:        text following "next:" up to sentence boundary
            summary:           the full text with matched keywords stripped

        Args:
            text: Raw free-text status message from a slash command or DM.

        Returns:
            Dict with keys:
                summary          (str)       - cleaned summary text
                progress_estimate (int|None) - integer 0-100 or None if not found
                blockers         (list[str]) - extracted blocker strings
                next_steps       (list[str]) - extracted next step strings
        """
        if not text:
            return {
                "summary": "",
                "progress_estimate": None,
                "blockers": [],
                "next_steps": [],
            }

        progress_estimate: int | None = None
        blockers: list[str] = []
        next_steps: list[str] = []

        progress_match = _PROGRESS_PATTERN.search(text)
        if progress_match:
            raw_value = int(progress_match.group(1))
            # Clamp to valid percentage range
            progress_estimate = max(0, min(100, raw_value))

        for match in _BLOCKED_PATTERN.finditer(text):
            blocker_text = match.group(1).strip().rstrip(".")
            if blocker_text:
                blockers.append(blocker_text)

        for match in _NEXT_PATTERN.finditer(text):
            next_text = match.group(1).strip().rstrip(".")
            if next_text:
                next_steps.append(next_text)

        # Summary: strip matched keyword phrases to leave the narrative
        summary = text.strip()
        if progress_match:
            summary = summary.replace(progress_match.group(0), "").strip()
        for match in _BLOCKED_PATTERN.finditer(text):
            summary = summary.replace(match.group(0), "").strip()
        for match in _NEXT_PATTERN.finditer(text):
            summary = summary.replace(match.group(0), "").strip()
        # Clean up leftover punctuation artifacts from stripping
        summary = re.sub(r"\s{2,}", " ", summary).strip().strip(".,;")

        return {
            "summary": summary,
            "progress_estimate": progress_estimate,
            "blockers": blockers,
            "next_steps": next_steps,
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _ephemeral_response(self, message: str) -> dict[str, Any]:
        """Build a minimal ephemeral plain-text Slack response."""
        return {
            "response_type": "ephemeral",
            "text": message,
        }
