"""Integration management endpoints for the Waypoint Visibility Dashboard.

Exposes:
    GET  /integrations/status                       – which integrations are enabled
    POST /integrations/jira/sync/{workstream_id}    – trigger Jira sync (admin)
    POST /integrations/servicenow/sync/{workstream_id} – trigger ServiceNow sync (admin)
    POST /integrations/email/inbound               – SES/SNS inbound email webhook
    POST /integrations/jira/test                   – test Jira connectivity (admin)

All admin-gated routes use the standard ``require_admin`` dependency so that
role enforcement is consistent with the rest of the API.
"""

from __future__ import annotations

import hmac
import logging
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field

from app.config import settings
from app.dependencies import get_current_user, require_admin
from app.integrations.email_inbound import EmailInboundHandler
from app.integrations.jira_client import JiraClient, get_jira_client
from app.integrations.servicenow_client import ServiceNowClient, get_servicenow_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/integrations", tags=["integrations"])


# ---------------------------------------------------------------------------
# Pydantic request / response schemas
# ---------------------------------------------------------------------------


class IntegrationStatusResponse(BaseModel):
    """Reports which integration features are currently enabled."""

    jira_enabled: bool
    servicenow_enabled: bool
    email_inbound_enabled: bool
    ses_enabled: bool
    slack_enabled: bool


class SyncRequest(BaseModel):
    """Optional parameters for a manual sync trigger."""

    project_key: str = Field(
        default="",
        description="Override the default project/assignment-group key for this sync.",
    )


class SyncResponse(BaseModel):
    """Result summary returned after a sync operation."""

    workstream_id: str
    status_entries_created: int
    milestones_updated: int
    source: str


class InboundEmailPayload(BaseModel):
    """Minimal inbound email fields forwarded from the SES/SNS webhook.

    SES wraps the notification in an SNS envelope. The Lambda/API Gateway
    integration should JSON-decode the SNS Message and forward the relevant
    fields here.
    """

    sender: str = Field(..., description="Sender email address.")
    subject: str = Field(..., description="Email subject line.")
    body: str = Field(..., description="Plain-text email body.")


class InboundEmailResponse(BaseModel):
    """Parsed result returned from the inbound email endpoint."""

    user_email: str
    workstream_name: str | None
    summary: str
    blockers: list[str]
    next_steps: list[str]


class JiraTestResponse(BaseModel):
    """Result of a Jira connectivity test."""

    connected: bool
    project_key: str
    message: str


# ---------------------------------------------------------------------------
# Route handlers
# ---------------------------------------------------------------------------


@router.get("/status", response_model=IntegrationStatusResponse)
async def get_integration_status(
    _current_user: Annotated[dict, Depends(get_current_user)],
) -> IntegrationStatusResponse:
    """Return the enabled/disabled state for all integration features.

    Any authenticated user can query this; no admin required since the
    response contains no sensitive credentials — only boolean flags.
    """
    return IntegrationStatusResponse(
        jira_enabled=settings.JIRA_ENABLED,
        servicenow_enabled=settings.SERVICENOW_ENABLED,
        email_inbound_enabled=settings.EMAIL_INBOUND_ENABLED,
        ses_enabled=settings.SES_ENABLED,
        slack_enabled=settings.SLACK_ENABLED,
    )


@router.post(
    "/jira/sync/{workstream_id}",
    response_model=SyncResponse,
    status_code=status.HTTP_200_OK,
)
async def sync_jira(
    workstream_id: str,
    body: SyncRequest,
    _admin: Annotated[dict, Depends(require_admin)],
    jira: JiraClient = Depends(get_jira_client),
) -> SyncResponse:
    """Trigger a Jira sync for the given workstream (admin only).

    When JIRA_ENABLED=False this returns zero counts immediately; no Jira
    API call is made.
    """
    project_key = body.project_key or settings.JIRA_PROJECT_KEY
    if not project_key:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "MISSING_PROJECT_KEY",
                "message": (
                    "No project_key provided and JIRA_PROJECT_KEY is not configured."
                ),
            },
        )

    logger.info(
        "Jira sync triggered: workstream_id=%r project_key=%r",
        workstream_id,
        project_key,
    )

    result = jira.sync_workstream_from_jira(
        workstream_id=workstream_id,
        project_key=project_key,
    )

    return SyncResponse(
        workstream_id=workstream_id,
        status_entries_created=result["status_entries_created"],
        milestones_updated=result["milestones_updated"],
        source="jira",
    )


@router.post(
    "/servicenow/sync/{workstream_id}",
    response_model=SyncResponse,
    status_code=status.HTTP_200_OK,
)
async def sync_servicenow(
    workstream_id: str,
    body: SyncRequest,
    _admin: Annotated[dict, Depends(require_admin)],
    snow: ServiceNowClient = Depends(get_servicenow_client),
) -> SyncResponse:
    """Trigger a ServiceNow sync for the given workstream (admin only).

    When SERVICENOW_ENABLED=False this returns zero counts immediately.
    """
    assignment_group = body.project_key  # reuse project_key field as group name

    logger.info(
        "ServiceNow sync triggered: workstream_id=%r assignment_group=%r",
        workstream_id,
        assignment_group,
    )

    result = snow.sync_workstream_from_servicenow(
        workstream_id=workstream_id,
        assignment_group=assignment_group,
    )

    return SyncResponse(
        workstream_id=workstream_id,
        status_entries_created=result["status_entries_created"],
        milestones_updated=result["milestones_updated"],
        source="servicenow",
    )


def _verify_inbound_webhook_token(
    x_webhook_token: str = Header(default="", alias="X-Webhook-Token"),
) -> None:
    """Verify the inbound webhook carries a valid pre-shared token.

    The SNS Lambda shim must include this header when forwarding emails.
    Rejects unauthenticated requests with 401.
    """
    expected = settings.EMAIL_INBOUND_WEBHOOK_TOKEN
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "NOT_CONFIGURED", "message": "Email inbound webhook token not configured"},
        )
    if not hmac.compare_digest(x_webhook_token, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Invalid webhook token"},
        )


@router.post(
    "/email/inbound",
    response_model=InboundEmailResponse,
    status_code=status.HTTP_200_OK,
)
async def receive_inbound_email(
    payload: InboundEmailPayload,
    _auth: None = Depends(_verify_inbound_webhook_token),
) -> InboundEmailResponse:
    """Accept an inbound email forwarded from SES → SNS → API Gateway.

    Authenticated via X-Webhook-Token header (pre-shared secret stored in
    Secrets Manager). The SNS Lambda shim must include this header.

    When EMAIL_INBOUND_ENABLED=False the payload is still parsed and
    returned — the calling infrastructure decides whether to act on it.
    """
    if not settings.EMAIL_INBOUND_ENABLED:
        logger.info(
            "EMAIL_INBOUND_ENABLED=False; processing inbound email in dry-run mode "
            "from sender=%r",
            payload.sender,
        )

    handler = EmailInboundHandler()
    parsed = handler.parse_inbound_email(
        {
            "sender": payload.sender,
            "subject": payload.subject,
            "body": payload.body,
        }
    )

    return InboundEmailResponse(
        user_email=parsed["user_email"],
        workstream_name=parsed["workstream_name"],
        summary=parsed["summary"],
        blockers=parsed["blockers"],
        next_steps=parsed["next_steps"],
    )


@router.post(
    "/jira/test",
    response_model=JiraTestResponse,
    status_code=status.HTTP_200_OK,
)
async def test_jira_connection(
    _admin: Annotated[dict, Depends(require_admin)],
    jira: JiraClient = Depends(get_jira_client),
) -> JiraTestResponse:
    """Test Jira connectivity by fetching progress from the default project (admin only).

    Returns a connected=False response (not a 5xx) when JIRA_ENABLED=False or
    when the API call fails, so the frontend can surface a clear status message.
    """
    if not settings.JIRA_ENABLED:
        return JiraTestResponse(
            connected=False,
            project_key=settings.JIRA_PROJECT_KEY,
            message="JIRA_ENABLED is False; no connection attempted.",
        )

    try:
        progress = jira.get_project_progress(settings.JIRA_PROJECT_KEY)
        return JiraTestResponse(
            connected=True,
            project_key=settings.JIRA_PROJECT_KEY,
            message=(
                f"Connected. Found {progress['total_issues']} issues "
                f"({progress['completed']} completed)."
            ),
        )
    except Exception as exc:
        logger.error("Jira test connection failed: %r", exc)
        return JiraTestResponse(
            connected=False,
            project_key=settings.JIRA_PROJECT_KEY,
            message="Connection failed. Check Jira credentials and network connectivity.",
        )
