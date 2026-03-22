"""Slack event and interaction endpoints for the Waypoint Visibility Dashboard.

Endpoints:
    POST /integrations/slack/commands     - Receive Slack slash commands
    POST /integrations/slack/events       - Receive Slack event API callbacks
    POST /integrations/slack/interactive  - Receive interactive component payloads
    GET  /integrations/slack/health       - Health check for Slack integration

All inbound requests from Slack are verified using HMAC-SHA256 signature
validation against SLACK_SIGNING_SECRET before any processing occurs.

When SLACK_ENABLED is False every endpoint returns 503 immediately so the
router is safely deployable in environments where the integration has not yet
been configured.

Per 07-SECURITY.md: signing secret must be stored in Secrets Manager and
loaded via SLACK_SIGNING_SECRET environment variable.
"""

import hashlib
import hmac
import json
import logging
import time
from typing import Annotated, Any
from urllib.parse import unquote_plus

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.config import settings
from app.dependencies import get_current_user
from app.integrations.slack_bot import SlackBotHandler

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/integrations/slack", tags=["slack"])

# Slack requires requests to be processed within 5 minutes of the timestamp
# header to prevent replay attacks.
_MAX_REQUEST_AGE_SECONDS = 300


# ---------------------------------------------------------------------------
# Dependency: Slack-enabled gate
# ---------------------------------------------------------------------------


def _require_slack_enabled() -> None:
    """Raise 503 when SLACK_ENABLED is False.

    Used as a FastAPI dependency on every Slack endpoint so routes that are
    not yet configured fail fast with a clear status code rather than with
    an obscure runtime error.
    """
    if not settings.SLACK_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Slack integration is not enabled.",
        )


# ---------------------------------------------------------------------------
# Dependency: request signature verification
# ---------------------------------------------------------------------------


async def _verify_slack_signature(
    request: Request,
    x_slack_request_timestamp: Annotated[str | None, Header()] = None,
    x_slack_signature: Annotated[str | None, Header()] = None,
) -> bytes:
    """Verify the Slack HMAC-SHA256 request signature.

    Slack signs every inbound request with the app's signing secret.
    The signature is computed over "v0:{timestamp}:{raw_body}" and included
    as the X-Slack-Signature header in the format "v0={hex_digest}".

    Args:
        request:                    FastAPI Request object.
        x_slack_request_timestamp:  Value of the X-Slack-Request-Timestamp header.
        x_slack_signature:          Value of the X-Slack-Signature header.

    Returns:
        The raw request body bytes (consumed once; returned for callers).

    Raises:
        HTTPException 400 when required headers are absent.
        HTTPException 401 when the signature is invalid or the request is stale.
    """
    if not x_slack_request_timestamp or not x_slack_signature:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing Slack signature headers.",
        )

    # Reject stale requests to prevent replay attacks
    try:
        request_ts = int(x_slack_request_timestamp)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid X-Slack-Request-Timestamp value.",
        )

    age_seconds = abs(int(time.time()) - request_ts)
    if age_seconds > _MAX_REQUEST_AGE_SECONDS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Slack request timestamp is too old; possible replay attack.",
        )

    raw_body: bytes = await request.body()

    if not settings.SLACK_SIGNING_SECRET:
        # No signing secret configured — skip verification in dev/test.
        # This branch is only reached when SLACK_ENABLED=True without a secret,
        # which should not happen in production (07-SECURITY.md).
        logger.warning(
            "SLACK_SIGNING_SECRET is empty; skipping signature verification. "
            "This must be configured before production deployment."
        )
        return raw_body

    sig_base = f"v0:{x_slack_request_timestamp}:{raw_body.decode('utf-8')}"
    computed = (
        "v0="
        + hmac.new(
            settings.SLACK_SIGNING_SECRET.encode("utf-8"),
            sig_base.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
    )

    if not hmac.compare_digest(computed, x_slack_signature):
        logger.warning(
            "Slack signature verification failed. "
            "Check SLACK_SIGNING_SECRET matches the Slack app configuration."
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Slack request signature.",
        )

    return raw_body


# ---------------------------------------------------------------------------
# Handler singleton
# ---------------------------------------------------------------------------


def _get_slack_bot_handler() -> SlackBotHandler:
    """Return a SlackBotHandler instance. Suitable as a FastAPI dependency."""
    return SlackBotHandler()


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    response_model=dict,
)
async def slack_health(
    _current_user: Annotated[dict, Depends(get_current_user)],
) -> dict[str, Any]:
    """Return the configuration health of the Slack integration (auth required).

    Does not require SLACK_ENABLED to be True; returns current config state
    so operators can verify the integration is properly wired before enabling.
    Does NOT reveal secret values — only whether they are configured.
    """
    return {
        "data": {
            "slack_enabled": settings.SLACK_ENABLED,
            "signing_secret_configured": bool(settings.SLACK_SIGNING_SECRET),
            "bot_token_configured": bool(settings.SLACK_BOT_TOKEN),
            "status_channel_configured": bool(settings.SLACK_STATUS_CHANNEL_ID),
            "webhook_configured": bool(settings.SLACK_WEBHOOK_URL),
        }
    }


@router.post(
    "/commands",
    status_code=status.HTTP_200_OK,
    response_model=dict,
    dependencies=[Depends(_require_slack_enabled)],
)
async def receive_slash_command(
    request: Request,
    raw_body: Annotated[bytes, Depends(_verify_slack_signature)],
    handler: Annotated[SlackBotHandler, Depends(_get_slack_bot_handler)],
) -> dict[str, Any]:
    """Receive and process a /waypoint-status slash command.

    Slack sends slash commands as application/x-www-form-urlencoded. This
    endpoint decodes the body, routes to SlackBotHandler, and returns the
    Block Kit response that Slack will display to the invoking user.

    The response_type "ephemeral" means only the invoking user sees it.
    """
    body_str = raw_body.decode("utf-8")
    payload = _parse_form_body(body_str)

    logger.info(
        "Slack slash command: command=%r user=%r text=%r",
        payload.get("command"),
        payload.get("user_name"),
        payload.get("text"),
    )

    return handler.handle_slash_command(payload)


@router.post(
    "/events",
    status_code=status.HTTP_200_OK,
    response_model=dict,
    dependencies=[Depends(_require_slack_enabled)],
)
async def receive_event(
    request: Request,
    raw_body: Annotated[bytes, Depends(_verify_slack_signature)],
) -> dict[str, Any]:
    """Receive Slack event API callbacks.

    Handles:
        url_verification - Slack challenge handshake (required during app setup)
        message          - DM or channel message events (future: status extraction)

    All other event types are acknowledged with 200 and discarded, per Slack's
    requirement to respond within 3 seconds.
    """
    try:
        event_payload: dict = json.loads(raw_body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        logger.error("Failed to parse Slack event JSON: %r", exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON in Slack event payload.",
        )

    event_type = event_payload.get("type")

    # Respond to Slack's URL verification challenge during app configuration
    if event_type == "url_verification":
        challenge = event_payload.get("challenge", "")
        logger.info("Responding to Slack URL verification challenge.")
        return {"challenge": challenge}

    logger.info(
        "Slack event received: type=%r event_type=%r",
        event_type,
        event_payload.get("event", {}).get("type"),
    )

    # Acknowledge all other events; detailed processing belongs in a background job
    return {"ok": True}


@router.post(
    "/interactive",
    status_code=status.HTTP_200_OK,
    response_model=dict,
    dependencies=[Depends(_require_slack_enabled)],
)
async def receive_interactive(
    request: Request,
    raw_body: Annotated[bytes, Depends(_verify_slack_signature)],
    handler: Annotated[SlackBotHandler, Depends(_get_slack_bot_handler)],
) -> dict[str, Any]:
    """Receive interactive component payloads (button clicks, select menus).

    Slack sends interactive payloads as application/x-www-form-urlencoded
    with a single "payload" field containing a JSON string.
    """
    body_str = raw_body.decode("utf-8")
    form_data = _parse_form_body(body_str)
    payload_json = form_data.get("payload", "{}")

    try:
        payload: dict = json.loads(payload_json)
    except (json.JSONDecodeError, ValueError) as exc:
        logger.error("Failed to parse Slack interactive payload JSON: %r", exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON in interactive payload field.",
        )

    logger.info(
        "Slack interactive action: type=%r user=%r",
        payload.get("type"),
        payload.get("user", {}).get("username"),
    )

    return handler.handle_interactive_action(payload)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _parse_form_body(body: str) -> dict[str, str]:
    """Parse application/x-www-form-urlencoded body into a dict.

    Slack encodes slash command and interactive payloads as URL-encoded form
    data. This avoids pulling in a full form-parsing library for a simple KV
    structure.

    Args:
        body: Raw URL-encoded string from the request body.

    Returns:
        Dict of decoded key-value pairs.
    """
    result: dict[str, str] = {}
    for pair in body.split("&"):
        if "=" not in pair:
            continue
        key, _, value = pair.partition("=")
        result[unquote_plus(key)] = unquote_plus(value)
    return result
