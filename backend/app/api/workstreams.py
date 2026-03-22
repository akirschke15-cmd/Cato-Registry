"""Workstream route handlers.

Endpoints:
    GET  /workstreams              – paginated list with optional filters
    GET  /workstreams/{id}         – single workstream
    POST /workstreams              – create (admin only)
    PUT  /workstreams/{id}         – update (admin or owner)
"""

import logging
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, require_admin, require_lead_or_admin
from app.models.workstream import WorkstreamStatus
from app.schemas.workstream import (
    PaginationMeta,
    WorkstreamCreate,
    WorkstreamListResponse,
    WorkstreamResponse,
    WorkstreamUpdate,
)
from app.services import workstream_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/workstreams", tags=["workstreams"])


@router.get("", response_model=WorkstreamListResponse)
async def list_workstreams(
    _current_user: Annotated[dict, Depends(get_current_user)],
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    status: Optional[WorkstreamStatus] = Query(default=None),
    owner_id: Optional[UUID] = Query(default=None),
    db: Session = Depends(get_db),
) -> WorkstreamListResponse:
    """Return a paginated list of workstreams, optionally filtered by status or owner."""
    items, total = workstream_service.list_workstreams(
        db=db,
        page=page,
        limit=limit,
        status_filter=status,
        owner_id=owner_id,
    )
    return WorkstreamListResponse(
        data=[WorkstreamResponse.model_validate(ws) for ws in items],
        meta=PaginationMeta(total=total, page=page, limit=limit),
    )


@router.get("/{workstream_id}", response_model=dict)
async def get_workstream(
    workstream_id: UUID,
    _current_user: Annotated[dict, Depends(get_current_user)],
    db: Session = Depends(get_db),
) -> dict:
    """Return a single workstream by ID."""
    workstream = workstream_service.get_workstream(db, workstream_id)
    return {"data": WorkstreamResponse.model_validate(workstream).model_dump(mode="json")}


@router.post("", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_workstream(
    body: WorkstreamCreate,
    current_user: Annotated[dict, Depends(require_admin)],
    db: Session = Depends(get_db),
) -> dict:
    """Create a new workstream. Restricted to admin users."""
    workstream = workstream_service.create_workstream(
        db=db, data=body, user_id=current_user["sub"]
    )
    return {"data": WorkstreamResponse.model_validate(workstream).model_dump(mode="json")}


@router.put("/{workstream_id}", response_model=dict)
async def update_workstream(
    workstream_id: UUID,
    body: WorkstreamUpdate,
    current_user: Annotated[dict, Depends(require_lead_or_admin)],
    db: Session = Depends(get_db),
) -> dict:
    """Update an existing workstream. Restricted to leads and admins."""
    workstream = workstream_service.update_workstream(
        db=db, workstream_id=workstream_id, data=body
    )
    return {"data": WorkstreamResponse.model_validate(workstream).model_dump(mode="json")}
