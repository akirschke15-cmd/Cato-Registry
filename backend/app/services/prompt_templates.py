"""Prompt templates for Claude AI integration in the Waypoint Visibility Dashboard.

All system prompts are hardcoded here and are not user-configurable. User-provided
data is passed only through the user message content to prevent prompt injection.

Per 09-PROMPT-VALIDATION.md and 05-AI-PIPELINE.md security guidelines.
"""

import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Maximum length for any user-supplied text field before truncation.
_MAX_TEXT_LENGTH = 2000

# Regex for HTML tags to strip during sanitization.
_HTML_TAG_RE = re.compile(r"<[^>]+>")

# Regex for control characters to strip (excluding normal whitespace \t\n\r).
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

# Dangerous prompt-injection prefixes to strip from user-supplied strings.
_INJECTION_PREFIXES = ["{SYSTEM:", "SYSTEM:", "[[SYSTEM", "[[INST", "[INST]"]


# ---------------------------------------------------------------------------
# System prompts (hardcoded, never user-configurable)
# ---------------------------------------------------------------------------

EXECUTIVE_SUMMARY_SYSTEM_PROMPT: str = (
    "You are a program advisor for Southwest Airlines' Waypoint initiative.\n"
    "Your role is to synthesize status updates from 5 concurrent workstreams and identify:\n"
    "1. Overall program health and progress trajectory\n"
    "2. Critical blockers that threaten milestones\n"
    "3. Cross-workstream dependencies at risk\n"
    "4. Recommendations for the skip-level leader to unblock progress\n\n"
    "Be direct and data-driven. Avoid corporate jargon. Tailor recommendations for someone "
    "with deep technical knowledge who expects 5-minute reads.\n\n"
    "Always respond with valid JSON matching exactly this schema:\n"
    '{"summary": "string", "key_risks": [{"title": "string", "severity": "critical|high|medium", '
    '"impact": "string"}], "recommendations": ["string"], "confidence_score": 0.0}'
)

RISK_DETECTION_SYSTEM_PROMPT: str = (
    "You are a program risk analyst specializing in software delivery.\n"
    "Analyze workstream status for emerging risks:\n"
    "- Schedule pressure (% remaining time vs. % remaining work)\n"
    "- Resource gaps (missing team members, blocked dependencies)\n"
    "- Technical blockers (design issues, vendor delays, infra gaps)\n"
    "- Dependency risks (waiting on external teams, unclear handoffs)\n\n"
    "Focus on NEW risks not already flagged. Avoid duplicating existing risk descriptions.\n"
    "Be conservative with 'critical' severity; reserve it for program-stopping blockers.\n\n"
    "Always respond with valid JSON matching exactly this schema:\n"
    '{"risks_detected": [{"type": "schedule_delay|resource_gap|technical_blocker|dependency_risk|other", '
    '"severity": "critical|high|medium|low", "title": "string", "description": "string", '
    '"mitigation_suggestion": "string"}], "confidence_scores": {"risk_title": 0.0}}'
)

MILESTONE_PREDICTION_SYSTEM_PROMPT: str = (
    "You are a delivery forecasting expert. Predict milestone miss probability based on:\n"
    "- Historical progress rate (velocity)\n"
    "- Days remaining vs. work remaining\n"
    "- Blockers and dependencies\n"
    "- Team bandwidth signals from status entries\n\n"
    "Output a miss_probability: 0.0 (will hit) to 1.0 (will definitely miss).\n"
    "Be realistic; assume linear progress unless stated otherwise.\n\n"
    "Always respond with valid JSON matching exactly this schema:\n"
    '{"milestone_id": "string", "miss_probability": 0.0, "reasoning": "string", "confidence": 0.0}'
)


# ---------------------------------------------------------------------------
# Input sanitization
# ---------------------------------------------------------------------------


def sanitize_input(text: str) -> str:
    """Strip HTML tags, control characters, and injection prefixes from user text.

    Applied to all user-provided data before it is embedded in a prompt.
    Length is capped at _MAX_TEXT_LENGTH to prevent token budget overruns.

    Args:
        text: Raw user-supplied string.

    Returns:
        Sanitized string, safe for inclusion in a Claude user message.
    """
    if not isinstance(text, str):
        text = str(text)

    # Remove HTML tags.
    text = _HTML_TAG_RE.sub("", text)

    # Remove control characters (keep normal whitespace).
    text = _CONTROL_CHAR_RE.sub("", text)

    # Strip known injection prefixes (case-insensitive prefix check).
    for prefix in _INJECTION_PREFIXES:
        if text.upper().startswith(prefix.upper()):
            text = text[len(prefix):]

    # Trim excessive whitespace without collapsing intentional newlines.
    text = text.strip()

    # Hard length cap to respect token budgets.
    if len(text) > _MAX_TEXT_LENGTH:
        text = text[:_MAX_TEXT_LENGTH] + "... [truncated]"

    return text


def _sanitize_dict_values(data: Any) -> Any:
    """Recursively sanitize string values within a nested dict/list structure."""
    if isinstance(data, str):
        return sanitize_input(data)
    if isinstance(data, dict):
        return {k: _sanitize_dict_values(v) for k, v in data.items()}
    if isinstance(data, list):
        return [_sanitize_dict_values(item) for item in data]
    return data


# ---------------------------------------------------------------------------
# User prompt builders
# ---------------------------------------------------------------------------


def build_summary_user_prompt(workstreams_data: list[dict[str, Any]]) -> str:
    """Build the user message for the executive summary generation call.

    Args:
        workstreams_data: List of workstream dicts as described in 09-PROMPT-VALIDATION.md.
                          Each dict is sanitized before embedding.

    Returns:
        Formatted user message string ready to send to Claude.
    """
    sanitized = _sanitize_dict_values(workstreams_data)

    payload = {
        "workstreams": sanitized,
        "program_metadata": _compute_program_metadata(sanitized),
    }

    return (
        "Analyze the following Waypoint workstream status and generate an executive summary:\n\n"
        f"WORKSTREAM DATA:\n{json.dumps(payload, indent=2, default=str)}\n\n"
        "Format your response as JSON matching the output schema."
    )


def build_risk_user_prompt(
    workstream_data: dict[str, Any],
    status_entries: list[dict[str, Any]],
) -> str:
    """Build the user message for the risk detection call.

    Args:
        workstream_data: Single workstream dict.
        status_entries:  Recent status entries (newest first, up to 3).

    Returns:
        Formatted user message string ready to send to Claude.
    """
    ws = _sanitize_dict_values(workstream_data)
    entries = _sanitize_dict_values(status_entries[:3])

    name = ws.get("name", "Unknown")
    phase = ws.get("phase", "Unknown")
    progress = ws.get("progress_percentage", 0)
    days_remaining = ws.get("days_remaining", "Unknown")

    # Flatten existing risk titles for the "avoid duplicates" instruction.
    existing_risks = ws.get("active_risks", [])
    if existing_risks:
        existing_risk_text = "\n".join(
            f"- [{r.get('severity', '?')}] {r.get('title', 'Unnamed risk')}"
            for r in existing_risks
        )
    else:
        existing_risk_text = "None"

    # Flatten recent status entries.
    if entries:
        status_text = "\n".join(
            f"- [{e.get('entry_date', 'unknown date')}] {e.get('summary', '')}"
            for e in entries
        )
        blockers_text = "\n".join(
            blocker
            for e in entries
            for blocker in (e.get("blockers") or [])
            if blocker
        ) or "None mentioned"
    else:
        status_text = "No recent status entries available."
        blockers_text = "None"

    return (
        f"Analyze this workstream for new risks:\n\n"
        f"Workstream: {name}\n"
        f"Phase: {phase}\n"
        f"Progress: {progress}%\n"
        f"Days to deadline: {days_remaining}\n\n"
        f"Recent status updates (last 3):\n{status_text}\n\n"
        f"Existing flagged risks:\n{existing_risk_text}\n\n"
        f"Dependencies and blockers mentioned:\n{blockers_text}\n\n"
        "Identify ONLY NEW risks not in the existing list. For each, explain why it matters "
        "and suggest mitigation.\n"
        "Return JSON matching the output schema."
    )


def build_milestone_user_prompt(
    milestones: list[dict[str, Any]],
    status_entries: list[dict[str, Any]],
) -> str:
    """Build the user message for the milestone health prediction call.

    Args:
        milestones:     List of milestone dicts to predict health for.
        status_entries: Recent status entries providing velocity context.

    Returns:
        Formatted user message string ready to send to Claude.
    """
    sanitized_milestones = _sanitize_dict_values(milestones)
    sanitized_entries = _sanitize_dict_values(status_entries[:7])

    # Velocity signal from status entries.
    if sanitized_entries:
        entry_summaries = "\n".join(
            f"- [{e.get('entry_date', '?')}] {e.get('summary', '')}"
            for e in sanitized_entries
        )
    else:
        entry_summaries = "No recent status entries available."

    milestone_blocks = []
    for ms in sanitized_milestones:
        milestone_blocks.append(
            f"Milestone ID: {ms.get('id', 'unknown')}\n"
            f"Title: {ms.get('title', 'Unnamed')}\n"
            f"Target date: {ms.get('target_date', 'unknown')}\n"
            f"Status: {ms.get('status', 'unknown')}\n"
            f"Description: {ms.get('description', 'No description provided')}"
        )

    milestones_text = "\n\n".join(milestone_blocks) if milestone_blocks else "No milestones provided."

    return (
        "Predict milestone completion risk for the following milestones:\n\n"
        f"{milestones_text}\n\n"
        f"Recent velocity signals (status entries):\n{entry_summaries}\n\n"
        "For each milestone, return JSON with miss_probability (0.0-1.0), reasoning, and confidence score."
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _compute_program_metadata(workstreams: list[dict[str, Any]]) -> dict[str, Any]:
    """Derive program-level metadata from the workstream list for summary prompts."""
    if not workstreams:
        return {"total_progress": 0, "days_remaining": None, "critical_path_milestone": None}

    progresses = [ws.get("progress_percentage", 0) or 0 for ws in workstreams]
    total_progress = int(sum(progresses) / len(progresses)) if progresses else 0

    # Collect days_remaining values (skip None).
    days_list = [ws["days_remaining"] for ws in workstreams if ws.get("days_remaining") is not None]
    min_days = min(days_list) if days_list else None

    # Find the most critical upcoming milestone across all workstreams.
    critical_path: str | None = None
    for ws in workstreams:
        for ms in ws.get("upcoming_milestones", []):
            if ms.get("status") not in ("complete",):
                critical_path = ms.get("title")
                break
        if critical_path:
            break

    return {
        "total_progress": total_progress,
        "days_remaining": min_days,
        "critical_path_milestone": critical_path,
    }
