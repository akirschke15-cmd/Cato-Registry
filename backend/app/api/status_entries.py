"""Status entry route handlers.

Endpoints:
    GET  /workstreams/{workstream_id}/status-entries  – paginated list
    POST /workstreams/{workstream_id}/status-entries  – create (lead or admin)
"""

import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, require_lead_or_admin
from app.models.status_entry import StatusEntry
from app.schemas.status_entry import (
    PaginationMeta,
    StatusEntryCreate,
    StatusEntryListResponse,
    StatusEntryResponse,
)
from app.services import workstream_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["status-entries"])


@router.get(
    "/workstreams/{workstream_id}/status-entries",
    response_model=StatusEntryListResponse,
)
async def list_status_entries(
    workstream_id: UUID,
    _current_user: Annotated[dict, Depends(get_current_user)],
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> StatusEntryListResponse:
    """Return paginated status entries for a workstream, newest first."""
    # Verify the workstream exists before querying entries.
    workstream_service.get_workstream(db, workstream_id)

    base_query = select(StatusEntry).where(StatusEntry.workstream_id == workstream_id)

    total = db.scalar(select(func.count()).select_from(base_query.subquery())) or 0

    offset = (page - 1) * limit
    rows = db.scalars(
        base_query.order_by(StatusEntry.created_at.desc()).offset(offset).limit(limit)
    ).all()

    return StatusEntryListResponse(
        data=[StatusEntryResponse.model_validate(row) for row in rows],
        meta=PaginationMeta(total=total, page=page, limit=limit),
    )


@router.post(
    "/workstreams/{workstream_id}/status-entries",
    status_code=status.HTTP_201_CREATED,
    response_model=dict,
)
async def create_status_entry(
    workstream_id: UUID,
    body: StatusEntryCreate,
    current_user: Annotated[dict, Depends(require_lead_or_admin)],
    db: Session = Depends(get_db),
) -> dict:
    """Create a status entry for a workstream. Restricted to leads and admins."""
    # Verify the workstream exists.
    workstream_service.get_workstream(db, workstream_id)

    entry = StatusEntry(
        workstream_id=workstream_id,
        summary=body.summary,
        details=body.details,
        status_at=body.status_at,
        progress_percentage=body.progress_percentage,
        blockers=body.blockers or [],
        next_steps=body.next_steps or [],
        created_by_id=current_user["sub"],
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)

    logger.info(
        "StatusEntry created id=%s workstream=%s by user=%s",
        entry.id,
        workstream_id,
        current_user["sub"],
    )
    return {"data": StatusEntryResponse.model_validate(entry).model_dump(mode="json")}
