"""Inbound email handler for the Waypoint Visibility Dashboard.

Processes emails delivered by AWS SES → SNS → API Gateway webhook. A workstream
lead replies to a weekly status prompt and the body is parsed into a structured
status update that the caller can persist as a StatusEntry.

Per 12-INTEGRATIONS.md: inbound email is an optional collection channel. When
EMAIL_INBOUND_ENABLED=False the handler still parses; callers decide whether to
persist.
"""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Signature boundary patterns — ordered most-specific first so that a line
# like "-- " is matched before a bare "--".
# ---------------------------------------------------------------------------
_SIGNATURE_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"^--\s*$", re.MULTILINE),              # standard "-- " separator
    re.compile(r"^-{2,}\s*$", re.MULTILINE),           # bare "---" or "--"
    re.compile(r"^Sent from my ", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^Best regards[,.]?", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^Kind regards[,.]?", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^Thanks[,.]?\s*$", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^Regards[,.]?\s*$", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^Sincerely[,.]?\s*$", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^On .+ wrote:$", re.MULTILINE),       # Outlook/Gmail thread opener
]

# Lines that start a quoted reply block.
_QUOTED_LINE_PREFIX = re.compile(r"^>", re.MULTILINE)

# Subject patterns that identify a status prompt reply.
# Expected form: "Re: Weekly Status Update - Agent Design"
_SUBJECT_WORKSTREAM_RE = re.compile(
    r"(?:Re:\s*)?Weekly Status(?:\s+Update)?\s*[-–]\s*(.+)",
    re.IGNORECASE,
)

# Simple extractors for body sections.  Handles both "**Blockers:**" and
# "Blockers:" header styles that the prompt template uses.
_SECTION_RE = {
    "blockers": re.compile(
        r"(?:blockers?|blocking issues?)[:\s*]*\n(.*?)(?=\n\n|\n[A-Z*]|$)",
        re.IGNORECASE | re.DOTALL,
    ),
    "next_steps": re.compile(
        r"(?:next steps?|action items?)[:\s*]*\n(.*?)(?=\n\n|\n[A-Z*]|$)",
        re.IGNORECASE | re.DOTALL,
    ),
    "progress": re.compile(
        r"(?:progress|this week)[:\s*]*\n(.*?)(?=\n\n|\n[A-Z*]|$)",
        re.IGNORECASE | re.DOTALL,
    ),
}


class EmailInboundHandler:
    """Parse inbound status-update emails from SES/SNS webhook payloads.

    The class is stateless; all context is derived from the raw email dict
    passed to each method so the same instance can handle concurrent requests.
    """

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def parse_inbound_email(self, raw_email: dict[str, Any]) -> dict[str, Any]:
        """Parse a raw SES/SNS email notification into a structured status update.

        Args:
            raw_email: Dict with at minimum keys ``sender``, ``subject``, and
                       ``body``.  SES delivers these inside the SNS ``Message``
                       payload after JSON-decoding.

        Returns:
            Dict with keys:
                user_email (str): Sender address.
                workstream_name (str | None): Parsed from subject; None when
                    subject does not match the weekly-status template.
                summary (str): Cleaned body text (signature + quoted text stripped).
                blockers (list[str]): Extracted blocker bullet points.
                next_steps (list[str]): Extracted next-step bullet points.
        """
        sender: str = raw_email.get("sender", "").strip()
        subject: str = raw_email.get("subject", "").strip()
        body: str = raw_email.get("body", "")

        logger.info(
            "Parsing inbound email: sender=%r subject=%r body_len=%d",
            sender,
            subject,
            len(body),
        )

        workstream_name = self._extract_workstream_name(subject)
        clean_body = self.strip_email_signature(body)

        blockers = self._extract_section(clean_body, "blockers")
        next_steps = self._extract_section(clean_body, "next_steps")

        # Summary is the body text minus any structured sections; fall back to
        # the full cleaned body when no structured sections are detected.
        summary = self._extract_summary(clean_body)

        return {
            "user_email": sender,
            "workstream_name": workstream_name,
            "summary": summary,
            "blockers": blockers,
            "next_steps": next_steps,
        }

    def strip_email_signature(self, body: str) -> str:
        """Remove email signatures and quoted reply threads from *body*.

        Handles:
        - Standard "-- " MIME signature separator
        - "Sent from my iPhone/Android/…" lines
        - Common sign-off salutations (Best regards, Sincerely, etc.)
        - Quoted-reply lines beginning with ">"
        - Outlook-style "On <date>, <person> wrote:" thread openers

        Args:
            body: Raw email body text.

        Returns:
            Cleaned body with signature and quoted content removed, stripped
            of leading/trailing whitespace.
        """
        # First remove quoted blocks (lines starting with ">").
        lines = body.split("\n")
        non_quoted_lines: list[str] = []
        for line in lines:
            if _QUOTED_LINE_PREFIX.match(line):
                continue
            non_quoted_lines.append(line)
        cleaned = "\n".join(non_quoted_lines)

        # Now truncate at the first signature boundary.
        for pattern in _SIGNATURE_PATTERNS:
            match = pattern.search(cleaned)
            if match:
                cleaned = cleaned[: match.start()]

        return cleaned.strip()

    def generate_status_prompt_email(
        self,
        workstream_name: str,
        current_health: str,
        to_email: str,
    ) -> dict[str, str]:
        """Build the weekly status prompt email that a workstream lead replies to.

        The returned dict is suitable for passing directly to
        ``EmailService.send_email``.

        Args:
            workstream_name: Human-readable workstream name (e.g. "Agent Design").
            current_health:  Current health indicator (GREEN / YELLOW / RED).
            to_email:        Recipient email address.

        Returns:
            Dict with keys ``to`` (str), ``subject`` (str), ``html_body`` (str).
        """
        subject = f"Weekly Status Update - {workstream_name}"

        health_color_map = {
            "GREEN": "#28a745",
            "YELLOW": "#ffc107",
            "RED": "#dc3545",
        }
        health_color = health_color_map.get(current_health.upper(), "#6c757d")
        health_upper = current_health.upper()

        html_body = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>{subject}</title></head>
<body style="font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f5f5f5;">
  <div style="max-width: 600px; margin: 0 auto; background: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
    <div style="background-color: #003087; padding: 24px; color: #ffffff;">
      <h1 style="margin: 0; font-size: 20px;">Weekly Status Update Request</h1>
      <p style="margin: 8px 0 0 0; opacity: 0.9;">{workstream_name} &mdash; Waypoint Visibility Dashboard</p>
    </div>
    <div style="padding: 24px;">
      <p style="color: #555; margin-top: 0;">
        Please reply to this email with your workstream status update. Your reply will be
        automatically imported into the Waypoint dashboard.
      </p>
      <table style="width: 100%; border-collapse: collapse; margin-bottom: 24px;">
        <tr>
          <td style="padding: 8px 0; font-weight: bold; width: 160px; color: #555;">Workstream</td>
          <td style="padding: 8px 0;">{workstream_name}</td>
        </tr>
        <tr>
          <td style="padding: 8px 0; font-weight: bold; color: #555;">Current Health</td>
          <td style="padding: 8px 0;">
            <span style="background-color: {health_color}; color: white; padding: 2px 10px; border-radius: 4px; font-size: 13px; font-weight: bold;">{health_upper}</span>
          </td>
        </tr>
      </table>
      <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;" />
      <p style="color: #333; font-weight: bold; margin-bottom: 8px;">Please include the following sections in your reply:</p>
      <p style="color: #555; margin: 4px 0;"><strong>Progress:</strong><br/>What did your workstream accomplish this week?</p>
      <p style="color: #555; margin: 16px 0 4px 0;"><strong>Blockers:</strong><br/>What is blocking progress? (list each on a new line)</p>
      <p style="color: #555; margin: 16px 0 4px 0;"><strong>Next Steps:</strong><br/>What are your priorities for next week? (list each on a new line)</p>
      <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;" />
      <p style="color: #888; font-size: 12px; margin: 0;">
        Reply directly to this email. Do not forward &mdash; the sender address is used to
        identify your workstream automatically.
      </p>
    </div>
    <div style="background-color: #f5f5f5; padding: 16px 24px; font-size: 12px; color: #888;">
      <p style="margin: 0;">Southwest Airlines Waypoint Program &mdash; Automated Status Collection</p>
    </div>
  </div>
</body>
</html>"""

        return {
            "to": to_email,
            "subject": subject,
            "html_body": html_body,
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _extract_workstream_name(self, subject: str) -> str | None:
        """Return the workstream name embedded in *subject*, or None."""
        match = _SUBJECT_WORKSTREAM_RE.search(subject)
        if match:
            return match.group(1).strip()
        return None

    def _extract_section(self, body: str, section: str) -> list[str]:
        """Extract bullet-point items from a named section in *body*.

        Returns a list of non-empty strings, one per detected item. Returns
        an empty list when the section is not present.
        """
        pattern = _SECTION_RE.get(section)
        if pattern is None:
            return []

        match = pattern.search(body)
        if not match:
            return []

        section_text = match.group(1).strip()
        items: list[str] = []
        for line in section_text.split("\n"):
            # Strip bullet markers: "-", "*", "•", numbered "1."
            line = re.sub(r"^[\s\-\*\•\d\.]+", "", line).strip()
            if line:
                items.append(line)

        return items

    def _extract_summary(self, body: str) -> str:
        """Return the progress/summary portion of *body*.

        Tries the structured 'progress' section first; falls back to the full
        cleaned body when no section header is detected.
        """
        progress_items = self._extract_section(body, "progress")
        if progress_items:
            return " ".join(progress_items)

        # Fall back: first non-empty paragraph before any section header.
        paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
        return paragraphs[0] if paragraphs else body.strip()
