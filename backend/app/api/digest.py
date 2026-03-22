"""Digest endpoint handlers for the Waypoint Visibility Dashboard.

Endpoints:
    POST /digest/generate      – Admin only; generate and return digest as JSON
    POST /digest/send          – Admin only; generate and send to recipients
    POST /digest/preview-html  – Admin only; return rendered HTML for browser preview
    GET  /digest/schedule      – Return current scheduled task configurations

All mutating endpoints are admin-only to prevent accidental bulk email delivery.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, require_admin
from app.services.digest_service import DigestService, get_digest_service
from app.services.scheduler import get_schedule

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/digest", tags=["digest"])


@router.post(
    "/generate",
    status_code=status.HTTP_200_OK,
    response_model=dict,
)
async def generate_digest(
    current_user: Annotated[dict, Depends(require_admin)],
    db: Session = Depends(get_db),
    digest_service: DigestService = Depends(get_digest_service),
) -> dict:
    """Generate and return the weekly digest as a JSON payload.

    Does not send any email. Use POST /digest/send to deliver to recipients.
    Admin-only to control when digests are triggered manually.
    """
    logger.info(
        "Digest generate triggered by admin user=%s",
        current_user.get("sub"),
    )

    digest_data = digest_service.generate_weekly_digest(db)
    return {"data": digest_data}


@router.post(
    "/send",
    status_code=status.HTTP_200_OK,
    response_model=dict,
)
async def send_digest(
    current_user: Annotated[dict, Depends(require_admin)],
    db: Session = Depends(get_db),
    digest_service: DigestService = Depends(get_digest_service),
    recipients: list[str] = Body(
        ...,
        description="List of recipient email addresses.",
        embed=True,
    ),
) -> dict:
    """Generate and send the weekly digest to the specified recipients.

    Admin-only endpoint. The caller must supply at least one recipient address.

    Args (body JSON):
        recipients: Non-empty list of email address strings.
    """
    if not recipients:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_RECIPIENTS", "message": "At least one recipient is required."},
        )

    logger.info(
        "Digest send triggered by admin user=%s recipients=%s",
        current_user.get("sub"),
        recipients,
    )

    sent = digest_service.send_weekly_digest(db, recipients)

    return {
        "data": {
            "sent": sent,
            "recipients": recipients,
            "recipient_count": len(recipients),
        }
    }


@router.post(
    "/preview-html",
    status_code=status.HTTP_200_OK,
)
async def preview_digest_html(
    current_user: Annotated[dict, Depends(require_admin)],
    db: Session = Depends(get_db),
    digest_service: DigestService = Depends(get_digest_service),
) -> Response:
    """Generate and return the rendered HTML email body for browser preview.

    Returns a text/html response so the caller can render the digest template
    directly in a browser without sending an email. Admin-only.
    """
    logger.info(
        "Digest HTML preview triggered by admin user=%s",
        current_user.get("sub"),
    )

    digest_data = digest_service.generate_weekly_digest(db)
    html_body = digest_service.build_digest_html(digest_data)

    return Response(content=html_body, media_type="text/html")


@router.get(
    "/schedule",
    status_code=status.HTTP_200_OK,
    response_model=dict,
)
async def get_digest_schedule(
    _current_user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    """Return the configured schedule for all automated background tasks.

    Available to any authenticated user. Useful for ops teams verifying
    that the correct cron expressions and recipients are in place.
    """
    schedule = get_schedule()
    return {"data": schedule}
