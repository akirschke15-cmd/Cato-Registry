"""Tests for EmailInboundHandler (Task: email reply-to-update integration).

Covers:
- parse_inbound_email extracts sender and body correctly
- strip_email_signature removes common signature patterns
- strip_email_signature removes quoted reply lines
- generate_status_prompt_email returns the correct envelope format
"""

import pytest

from app.integrations.email_inbound import EmailInboundHandler


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def handler() -> EmailInboundHandler:
    return EmailInboundHandler()


# ---------------------------------------------------------------------------
# parse_inbound_email
# ---------------------------------------------------------------------------


def test_parse_email_extracts_sender(handler: EmailInboundHandler) -> None:
    """parse_inbound_email returns the sender email address."""
    raw = {
        "sender": "alice@swa.com",
        "subject": "Re: Weekly Status Update - Agent Design",
        "body": "Progress this week was good.",
    }
    result = handler.parse_inbound_email(raw)
    assert result["user_email"] == "alice@swa.com"


def test_parse_email_extracts_workstream_from_subject(handler: EmailInboundHandler) -> None:
    """parse_inbound_email parses the workstream name from the subject line."""
    raw = {
        "sender": "bob@swa.com",
        "subject": "Re: Weekly Status Update - Change Management",
        "body": "All good this week.",
    }
    result = handler.parse_inbound_email(raw)
    assert result["workstream_name"] == "Change Management"


def test_parse_email_workstream_none_on_unrecognised_subject(
    handler: EmailInboundHandler,
) -> None:
    """workstream_name is None when the subject does not match the template."""
    raw = {
        "sender": "carol@swa.com",
        "subject": "Hello there",
        "body": "Just a regular email.",
    }
    result = handler.parse_inbound_email(raw)
    assert result["workstream_name"] is None


def test_parse_email_extracts_body_summary(handler: EmailInboundHandler) -> None:
    """parse_inbound_email returns a non-empty summary from the body."""
    raw = {
        "sender": "dave@swa.com",
        "subject": "Re: Weekly Status Update - Platform",
        "body": "We deployed the new auth service.\n\nBlockers:\n- None this week.",
    }
    result = handler.parse_inbound_email(raw)
    assert isinstance(result["summary"], str)
    assert len(result["summary"]) > 0


def test_parse_email_extracts_blockers(handler: EmailInboundHandler) -> None:
    """parse_inbound_email returns a list of blockers from a structured body."""
    raw = {
        "sender": "eve@swa.com",
        "subject": "Re: Weekly Status Update - Governance Alignment",
        "body": (
            "Progress:\nCompleted governance review.\n\n"
            "Blockers:\n- Waiting on legal sign-off\n- Missing stakeholder approval\n\n"
            "Next Steps:\n- Schedule follow-up call"
        ),
    }
    result = handler.parse_inbound_email(raw)
    assert len(result["blockers"]) == 2
    assert "Waiting on legal sign-off" in result["blockers"]


def test_parse_email_extracts_next_steps(handler: EmailInboundHandler) -> None:
    """parse_inbound_email returns a list of next steps from a structured body."""
    raw = {
        "sender": "frank@swa.com",
        "subject": "Re: Weekly Status Update - Ops/AgentOps",
        "body": (
            "Progress:\nMonitoring dashboards updated.\n\n"
            "Blockers:\n- None\n\n"
            "Next Steps:\n- Deploy new agent version\n- Review SLOs"
        ),
    }
    result = handler.parse_inbound_email(raw)
    assert "Deploy new agent version" in result["next_steps"]
    assert "Review SLOs" in result["next_steps"]


def test_parse_email_returns_all_required_keys(handler: EmailInboundHandler) -> None:
    """parse_inbound_email always returns a dict with all required keys."""
    result = handler.parse_inbound_email({"sender": "", "subject": "", "body": ""})
    assert set(result.keys()) == {
        "user_email",
        "workstream_name",
        "summary",
        "blockers",
        "next_steps",
    }


# ---------------------------------------------------------------------------
# strip_email_signature
# ---------------------------------------------------------------------------


def test_strip_signature_removes_double_dash_separator(
    handler: EmailInboundHandler,
) -> None:
    """strip_email_signature removes content after a '-- ' separator."""
    body = "Good update this week.\n\n-- \nAlice Smith\nalice@swa.com"
    cleaned = handler.strip_email_signature(body)
    assert "Alice Smith" not in cleaned
    assert "Good update this week." in cleaned


def test_strip_signature_removes_sent_from_my(handler: EmailInboundHandler) -> None:
    """strip_email_signature removes 'Sent from my iPhone' lines."""
    body = "Looks good.\nSent from my iPhone"
    cleaned = handler.strip_email_signature(body)
    assert "Sent from my iPhone" not in cleaned
    assert "Looks good." in cleaned


def test_strip_signature_removes_best_regards(handler: EmailInboundHandler) -> None:
    """strip_email_signature removes content after 'Best regards'."""
    body = "Progress was strong this week.\n\nBest regards,\nBob"
    cleaned = handler.strip_email_signature(body)
    assert "Bob" not in cleaned
    assert "Progress was strong" in cleaned


def test_strip_signature_removes_regards(handler: EmailInboundHandler) -> None:
    """strip_email_signature removes content after a bare 'Regards,'."""
    body = "Completed milestone on time.\n\nRegards,\nCarol"
    cleaned = handler.strip_email_signature(body)
    assert "Carol" not in cleaned


def test_strip_signature_removes_quoted_reply_lines(
    handler: EmailInboundHandler,
) -> None:
    """strip_email_signature strips lines beginning with '>'."""
    body = (
        "My update: all green.\n"
        "> On Mon, Mar 18, wrote:\n"
        "> Please reply with your status.\n"
        "> Thanks"
    )
    cleaned = handler.strip_email_signature(body)
    assert ">" not in cleaned
    assert "My update: all green." in cleaned


def test_strip_signature_handles_body_with_no_signature(
    handler: EmailInboundHandler,
) -> None:
    """strip_email_signature returns the original body when there is no signature."""
    body = "Short clean update with no signature."
    cleaned = handler.strip_email_signature(body)
    assert cleaned == body


def test_strip_signature_returns_stripped_whitespace(
    handler: EmailInboundHandler,
) -> None:
    """strip_email_signature returns a string stripped of leading/trailing whitespace."""
    body = "  update content   "
    cleaned = handler.strip_email_signature(body)
    assert cleaned == cleaned.strip()


# ---------------------------------------------------------------------------
# generate_status_prompt_email
# ---------------------------------------------------------------------------


def test_generate_prompt_email_subject_format(handler: EmailInboundHandler) -> None:
    """generate_status_prompt_email returns the correct subject format."""
    result = handler.generate_status_prompt_email(
        workstream_name="Agent Design",
        current_health="GREEN",
        to_email="lead@swa.com",
    )
    assert result["subject"] == "Weekly Status Update - Agent Design"


def test_generate_prompt_email_to_field(handler: EmailInboundHandler) -> None:
    """generate_status_prompt_email sets the 'to' field to the provided address."""
    result = handler.generate_status_prompt_email(
        workstream_name="Platform",
        current_health="YELLOW",
        to_email="platform-lead@swa.com",
    )
    assert result["to"] == "platform-lead@swa.com"


def test_generate_prompt_email_html_body_present(handler: EmailInboundHandler) -> None:
    """generate_status_prompt_email returns a non-empty html_body string."""
    result = handler.generate_status_prompt_email(
        workstream_name="Change Management",
        current_health="RED",
        to_email="cm-lead@swa.com",
    )
    assert "html_body" in result
    assert len(result["html_body"]) > 100


def test_generate_prompt_email_contains_workstream_name(
    handler: EmailInboundHandler,
) -> None:
    """generate_status_prompt_email embeds the workstream name in the HTML body."""
    result = handler.generate_status_prompt_email(
        workstream_name="Ops/AgentOps",
        current_health="GREEN",
        to_email="ops@swa.com",
    )
    assert "Ops/AgentOps" in result["html_body"]


def test_generate_prompt_email_contains_health_indicator(
    handler: EmailInboundHandler,
) -> None:
    """generate_status_prompt_email embeds the current health status in the HTML body."""
    result = handler.generate_status_prompt_email(
        workstream_name="Governance Alignment",
        current_health="YELLOW",
        to_email="gov@swa.com",
    )
    assert "YELLOW" in result["html_body"]


def test_generate_prompt_email_returns_three_keys(handler: EmailInboundHandler) -> None:
    """generate_status_prompt_email returns exactly the keys: to, subject, html_body."""
    result = handler.generate_status_prompt_email(
        workstream_name="Platform",
        current_health="GREEN",
        to_email="p@swa.com",
    )
    assert set(result.keys()) == {"to", "subject", "html_body"}
