"""Trend endpoints for workstream health over time.

Endpoints:
    GET  /workstreams/{id}/trends?days=30    – snapshots for a single workstream
    GET  /workstreams/trends/summary?days=30 – all workstreams' trend data
    POST /workstreams/trends/snapshot        – admin only, capture snapshot now
"""

import logging
from datetime import date, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, require_admin
from app.models.health_snapshot import HealthSnapshot
from app.models.workstream import Workstream
from app.schemas.health_snapshot import (
    HealthSnapshotResponse,
    HealthTrendResponse,
    SnapshotCaptureResponse,
    TrendSummaryResponse,
)
from app.services import trends_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["trends"])


@router.get(
    "/workstreams/trends/summary",
    response_model=TrendSummaryResponse,
)
async def get_trends_summary(
    _current_user: Annotated[dict, Depends(get_current_user)],
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
) -> TrendSummaryResponse:
    """Return health trend data for all workstreams over the requested window."""
    since = date.today() - timedelta(days=days)
    workstreams = db.scalars(select(Workstream)).all()

    trends = []
    for ws in workstreams:
        snapshots = trends_service.get_snapshots_for_workstream(
            db=db, workstream_id=ws.id, since=since
        )
        trends.append(
            HealthTrendResponse(
                workstream_id=ws.id,
                workstream_name=ws.name,
                snapshots=[HealthSnapshotResponse.model_validate(s) for s in snapshots],
            )
        )

    return TrendSummaryResponse(trends=trends, days=days)


@router.get(
    "/workstreams/{workstream_id}/trends",
    response_model=HealthTrendResponse,
)
async def get_workstream_trends(
    workstream_id: UUID,
    _current_user: Annotated[dict, Depends(get_current_user)],
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
) -> HealthTrendResponse:
    """Return health snapshots for a single workstream over the requested window."""
    workstream = db.get(Workstream, workstream_id)
    if workstream is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Workstream not found"},
        )

    since = date.today() - timedelta(days=days)
    snapshots = trends_service.get_snapshots_for_workstream(
        db=db, workstream_id=workstream_id, since=since
    )

    return HealthTrendResponse(
        workstream_id=workstream_id,
        workstream_name=workstream.name,
        snapshots=[HealthSnapshotResponse.model_validate(s) for s in snapshots],
    )


@router.post(
    "/workstreams/trends/snapshot",
    response_model=SnapshotCaptureResponse,
    status_code=status.HTTP_201_CREATED,
)
async def capture_snapshot(
    current_user: Annotated[dict, Depends(require_admin)],
    db: Session = Depends(get_db),
) -> SnapshotCaptureResponse:
    """Trigger an immediate health snapshot for all active workstreams.

    Restricted to admin users. Intended for scheduled invocation or manual
    admin intervention when an on-demand snapshot is needed outside the
    normal scheduled window.
    """
    captured_count = trends_service.capture_all_snapshots(db=db)
    logger.info(
        "Snapshot captured for %d workstreams by admin=%s",
        captured_count,
        current_user.get("sub"),
    )
    return SnapshotCaptureResponse(
        captured_count=captured_count,
        message=f"Captured health snapshot for {captured_count} workstream(s).",
    )
