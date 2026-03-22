"""Claude AI integration service for the Waypoint Visibility Dashboard.

Provides three core AI operations:
1. generate_executive_summary  – cross-workstream program status narrative
2. detect_ai_risks             – emerging risk identification for a single workstream
3. predict_milestone_health    – miss probability for upcoming milestones

Per 05-AI-PIPELINE.md and 09-PROMPT-VALIDATION.md:
- System prompts are hardcoded (not user-configurable).
- User-supplied data is sanitized before embedding in prompts.
- Retry logic: max 3 attempts with exponential backoff on API errors.
- Timeout: 30 seconds per call.
- Token counts are logged for cost monitoring.
- When ANTHROPIC_API_KEY is empty or ENABLE_AI_SUMMARIZATION is False,
  stub responses are returned without contacting the API.
"""

import json
import logging
import time
from typing import Any

from app.config import settings
from app.services.prompt_templates import (
    EXECUTIVE_SUMMARY_SYSTEM_PROMPT,
    MILESTONE_PREDICTION_SYSTEM_PROMPT,
    RISK_DETECTION_SYSTEM_PROMPT,
    build_milestone_user_prompt,
    build_risk_user_prompt,
    build_summary_user_prompt,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Anthropic SDK import with graceful fallback
# ---------------------------------------------------------------------------

try:
    import anthropic as _anthropic_sdk

    _SDK_AVAILABLE = True
except ImportError:
    _anthropic_sdk = None  # type: ignore[assignment]
    _SDK_AVAILABLE = False
    logger.warning(
        "anthropic SDK is not installed or failed to import. "
        "AI features will return stub responses."
    )

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_MAX_RETRIES = 3
_INITIAL_BACKOFF_SECONDS = 1.0
_CALL_TIMEOUT_SECONDS = 30
_MAX_TOKENS_SUMMARY = 2000
_MAX_TOKENS_RISK = 1000
_MAX_TOKENS_MILESTONE = 800

# Stub responses returned when AI is disabled or the API key is missing.
_STUB_SUMMARY: dict[str, Any] = {
    "summary": "AI summarization is currently disabled. Please enable ENABLE_AI_SUMMARIZATION and provide a valid ANTHROPIC_API_KEY.",
    "key_risks": [],
    "recommendations": [],
    "confidence_score": 0.0,
}

_STUB_RISKS: dict[str, Any] = {
    "risks_detected": [],
    "confidence_scores": {},
}


def _stub_milestone_prediction(milestones: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "milestone_id": ms.get("id", ""),
            "miss_probability": 0.0,
            "reasoning": "AI milestone prediction is disabled.",
            "confidence": 0.0,
        }
        for ms in milestones
    ]


# ---------------------------------------------------------------------------
# AIService
# ---------------------------------------------------------------------------


class AIService:
    """Thin wrapper around the Anthropic Messages API for Waypoint AI features.

    Args:
        api_key: Anthropic API key. When empty, all methods return stub responses.
        model:   Claude model identifier (e.g. claude-3-5-sonnet-20241022).
    """

    def __init__(self, api_key: str, model: str) -> None:
        self._api_key = api_key
        self._model = model
        self._client: Any = None  # Lazy-initialised on first real call.

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_executive_summary(
        self,
        workstreams_data: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Generate a cross-workstream executive summary narrative.

        Args:
            workstreams_data: List of workstream dicts as described in
                              09-PROMPT-VALIDATION.md.

        Returns:
            Dict with keys: summary, key_risks, recommendations, confidence_score.
            Returns a stub when AI is disabled.
        """
        if not self._ai_enabled():
            logger.info("AI summarization disabled or API key missing; returning stub.")
            return dict(_STUB_SUMMARY)

        user_prompt = build_summary_user_prompt(workstreams_data)
        raw = self._call_claude_with_retry(
            system_prompt=EXECUTIVE_SUMMARY_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            max_tokens=_MAX_TOKENS_SUMMARY,
            operation="executive_summary",
        )
        return self._parse_summary_response(raw)

    def detect_ai_risks(
        self,
        workstream_data: dict[str, Any],
        status_entries: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Identify emerging risks for a single workstream using Claude.

        Args:
            workstream_data:  Single workstream dict.
            status_entries:   Recent status entries (newest first).

        Returns:
            Dict with keys: risks_detected (list), confidence_scores (dict).
            Returns an empty risks stub when AI is disabled.
        """
        if not self._ai_enabled():
            logger.info("AI risk detection disabled or API key missing; returning stub.")
            return dict(_STUB_RISKS)

        user_prompt = build_risk_user_prompt(workstream_data, status_entries)
        raw = self._call_claude_with_retry(
            system_prompt=RISK_DETECTION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            max_tokens=_MAX_TOKENS_RISK,
            operation="risk_detection",
        )
        return self._parse_risk_response(raw)

    def predict_milestone_health(
        self,
        milestones: list[dict[str, Any]],
        status_entries: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Predict miss probability for each supplied milestone.

        Args:
            milestones:     Milestone dicts (each must have an "id" field).
            status_entries: Recent status entries providing velocity context.

        Returns:
            List of dicts with keys: milestone_id, miss_probability, reasoning, confidence.
            Returns zeroed stub entries when AI is disabled.
        """
        if not self._ai_enabled():
            logger.info("AI milestone prediction disabled or API key missing; returning stub.")
            return _stub_milestone_prediction(milestones)

        if not milestones:
            return []

        user_prompt = build_milestone_user_prompt(milestones, status_entries)
        raw = self._call_claude_with_retry(
            system_prompt=MILESTONE_PREDICTION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            max_tokens=_MAX_TOKENS_MILESTONE,
            operation="milestone_prediction",
        )
        return self._parse_milestone_response(raw, milestones)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _ai_enabled(self) -> bool:
        """Return True only when the API key is set and the feature flag is on."""
        return bool(self._api_key) and settings.ENABLE_AI_SUMMARIZATION

    def _get_client(self) -> Any:
        """Return (or initialise) the Anthropic client."""
        if not _SDK_AVAILABLE:
            raise RuntimeError("anthropic SDK is not available.")
        if self._client is None:
            self._client = _anthropic_sdk.Anthropic(
                api_key=self._api_key,
                timeout=_CALL_TIMEOUT_SECONDS,
            )
        return self._client

    def _call_claude_with_retry(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int,
        operation: str,
    ) -> str:
        """Call the Claude API with exponential backoff on transient errors.

        Args:
            system_prompt: Hardcoded system context.
            user_prompt:   Sanitized user message.
            max_tokens:    Output token budget for this operation type.
            operation:     Label for logging (e.g. "executive_summary").

        Returns:
            Raw text content from Claude's first content block.

        Raises:
            RuntimeError: When all retry attempts are exhausted.
        """
        client = self._get_client()
        last_exception: Exception | None = None

        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                logger.debug(
                    "Claude API call attempt=%d operation=%s model=%s",
                    attempt,
                    operation,
                    self._model,
                )
                response = client.messages.create(
                    model=self._model,
                    max_tokens=max_tokens,
                    system=system_prompt,
                    messages=[{"role": "user", "content": user_prompt}],
                )

                # Log token budget for cost monitoring.
                usage = getattr(response, "usage", None)
                if usage:
                    logger.info(
                        "Claude token usage operation=%s input=%d output=%d",
                        operation,
                        getattr(usage, "input_tokens", 0),
                        getattr(usage, "output_tokens", 0),
                    )

                content = response.content[0].text
                logger.debug(
                    "Claude response received operation=%s attempt=%d chars=%d",
                    operation,
                    attempt,
                    len(content),
                )
                return content

            except Exception as exc:
                last_exception = exc
                if attempt < _MAX_RETRIES:
                    backoff = _INITIAL_BACKOFF_SECONDS * (2 ** (attempt - 1))
                    logger.warning(
                        "Claude API error on attempt=%d operation=%s error=%r; "
                        "retrying in %.1fs",
                        attempt,
                        operation,
                        exc,
                        backoff,
                    )
                    # TODO: This method is synchronous because it uses the blocking
                    # Anthropic SDK client. Both this sleep and the client.messages.create
                    # call above block the event loop. The entire method should be
                    # converted to async (using httpx or the async Anthropic client)
                    # in a future iteration.
                    time.sleep(backoff)
                else:
                    logger.error(
                        "Claude API failed after %d attempts operation=%s error=%r",
                        _MAX_RETRIES,
                        operation,
                        exc,
                    )

        raise RuntimeError(
            f"Claude API call failed after {_MAX_RETRIES} attempts for {operation}"
        ) from last_exception

    # ------------------------------------------------------------------
    # Response parsers
    # ------------------------------------------------------------------

    def _parse_summary_response(self, raw: str) -> dict[str, Any]:
        """Parse the raw Claude text into the executive summary schema.

        Falls back to a low-confidence partial response when JSON is invalid.
        """
        try:
            parsed = json.loads(self._extract_json(raw))
            return {
                "summary": str(parsed.get("summary", raw)),
                "key_risks": list(parsed.get("key_risks", [])),
                "recommendations": list(parsed.get("recommendations", [])),
                "confidence_score": float(parsed.get("confidence_score", 0.8)),
            }
        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            logger.warning("Failed to parse executive summary JSON: %r", exc)
            return {
                "summary": raw,
                "key_risks": [],
                "recommendations": [],
                "confidence_score": 0.3,
            }

    def _parse_risk_response(self, raw: str) -> dict[str, Any]:
        """Parse the raw Claude text into the risk detection schema.

        Returns an empty risks dict on parse failure (fail-safe per spec).
        """
        try:
            parsed = json.loads(self._extract_json(raw))
            return {
                "risks_detected": list(parsed.get("risks_detected", [])),
                "confidence_scores": dict(parsed.get("confidence_scores", {})),
            }
        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            logger.warning(
                "Failed to parse risk detection JSON; returning empty risks: %r", exc
            )
            return dict(_STUB_RISKS)

    def _parse_milestone_response(
        self,
        raw: str,
        original_milestones: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Parse the raw Claude text into a list of milestone health predictions.

        Handles both a single-milestone JSON object and a list of objects.
        Falls back to zero-probability stubs on parse failure.
        """
        try:
            extracted = self._extract_json(raw)
            parsed = json.loads(extracted)

            # Claude may return a single object or a list.
            if isinstance(parsed, dict):
                parsed = [parsed]

            results: list[dict[str, Any]] = []
            for item in parsed:
                results.append(
                    {
                        "milestone_id": str(item.get("milestone_id", "")),
                        "miss_probability": float(item.get("miss_probability", 0.0)),
                        "reasoning": str(item.get("reasoning", "")),
                        "confidence": float(item.get("confidence", 0.0)),
                    }
                )
            return results

        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            logger.warning(
                "Failed to parse milestone prediction JSON; returning stubs: %r", exc
            )
            return _stub_milestone_prediction(original_milestones)

    @staticmethod
    def _extract_json(text: str) -> str:
        """Extract a JSON block from Claude's response text.

        Claude sometimes wraps JSON in markdown code fences. This method strips
        those fences so json.loads receives clean JSON.

        Args:
            text: Raw Claude response text.

        Returns:
            Cleaned string suitable for json.loads.
        """
        text = text.strip()
        # Strip markdown code fences: ```json ... ``` or ``` ... ```
        if text.startswith("```"):
            lines = text.splitlines()
            # Drop opening fence (```json or ```)
            lines = lines[1:]
            # Drop closing fence if present
            if lines and lines[-1].strip().startswith("```"):
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        return text


# ---------------------------------------------------------------------------
# Module-level singleton factory
# ---------------------------------------------------------------------------


def get_ai_service() -> AIService:
    """Return an AIService instance configured from application settings.

    Suitable for use as a FastAPI dependency.
    """
    return AIService(
        api_key=settings.ANTHROPIC_API_KEY,
        model=settings.ANTHROPIC_MODEL,
    )
