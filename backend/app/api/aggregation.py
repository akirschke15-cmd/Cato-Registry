"""Aggregation route handlers for workstream health scores.

Endpoints:
    GET  /workstreams/{workstream_id}/health   – computed health breakdown
    POST /workstreams/refresh-health           – admin-only batch refresh
"""

import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, require_admin
from app.services import status_aggregator

logger = logging.getLogger(__name__)

# Note: no prefix here; the /workstreams prefix is implied by route paths so
# that this router can sit alongside the existing workstreams router without
# a duplicate prefix registration.
router = APIRouter(tags=["aggregation"])


@router.get("/workstreams/{workstream_id}/health", response_model=dict)
async def get_workstream_health(
    workstream_id: UUID,
    _current_user: Annotated[dict, Depends(get_current_user)],
    db: Session = Depends(get_db),
) -> dict:
    """Return the computed health breakdown for a single workstream.

    The breakdown includes the raw component scores and inputs so the caller
    can understand why the workstream received its health colour.

    Raises 404 when the workstream does not exist.
    """
    breakdown = status_aggregator.aggregate_workstream_status(db, workstream_id)
    return {"data": breakdown}


@router.post("/workstreams/refresh-health", response_model=dict)
async def refresh_all_health(
    current_user: Annotated[dict, Depends(require_admin)],
    db: Session = Depends(get_db),
) -> dict:
    """Recompute and persist current_health for all non-complete workstreams.

    Admin-only operation.  Returns a summary of how many workstreams were
    updated and the colour distribution across the fleet.
    """
    result = status_aggregator.refresh_all_health_scores(db)

    logger.info(
        "Health refresh triggered by user=%s result=%s",
        current_user.get("sub"),
        result,
    )
    return {"data": result}
