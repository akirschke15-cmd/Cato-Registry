"""Milestone route handlers.

Endpoints:
    GET   /workstreams/{workstream_id}/milestones              – list (filter by status)
    POST  /workstreams/{workstream_id}/milestones              – create (lead or admin)
    PATCH /workstreams/{workstream_id}/milestones/{id}         – update status
"""

import logging
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, require_lead_or_admin
from app.models.milestone import Milestone, MilestoneStatus
from app.schemas.milestone import (
    MilestoneCreate,
    MilestoneListResponse,
    MilestoneResponse,
    MilestoneUpdate,
    PaginationMeta,
)
from app.services import workstream_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["milestones"])


@router.get(
    "/workstreams/{workstream_id}/milestones",
    response_model=MilestoneListResponse,
)
async def list_milestones(
    workstream_id: UUID,
    _current_user: Annotated[dict, Depends(get_current_user)],
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    status: Optional[MilestoneStatus] = Query(default=None),
    db: Session = Depends(get_db),
) -> MilestoneListResponse:
    """Return milestones for a workstream, optionally filtered by status."""
    workstream_service.get_workstream(db, workstream_id)

    base_query = select(Milestone).where(Milestone.workstream_id == workstream_id)

    if status is not None:
        base_query = base_query.where(Milestone.status == status)

    total = db.scalar(select(func.count()).select_from(base_query.subquery())) or 0

    offset = (page - 1) * limit
    rows = db.scalars(
        base_query.order_by(Milestone.target_date).offset(offset).limit(limit)
    ).all()

    return MilestoneListResponse(
        data=[MilestoneResponse.model_validate(row) for row in rows],
        meta=PaginationMeta(total=total, page=page, limit=limit),
    )


@router.post(
    "/workstreams/{workstream_id}/milestones",
    status_code=status.HTTP_201_CREATED,
    response_model=dict,
)
async def create_milestone(
    workstream_id: UUID,
    body: MilestoneCreate,
    current_user: Annotated[dict, Depends(require_lead_or_admin)],
    db: Session = Depends(get_db),
) -> dict:
    """Create a milestone for a workstream. Restricted to leads and admins."""
    workstream_service.get_workstream(db, workstream_id)

    milestone = Milestone(
        workstream_id=workstream_id,
        title=body.title,
        description=body.description,
        target_date=body.target_date,
        priority=body.priority,
        dependencies=body.dependencies or [],
        created_by_id=current_user["sub"],
    )
    db.add(milestone)
    db.commit()
    db.refresh(milestone)

    logger.info(
        "Milestone created id=%s workstream=%s by user=%s",
        milestone.id,
        workstream_id,
        current_user["sub"],
    )
    return {"data": MilestoneResponse.model_validate(milestone).model_dump(mode="json")}


@router.patch(
    "/workstreams/{workstream_id}/milestones/{milestone_id}",
    response_model=dict,
)
async def update_milestone(
    workstream_id: UUID,
    milestone_id: UUID,
    body: MilestoneUpdate,
    current_user: Annotated[dict, Depends(require_lead_or_admin)],
    db: Session = Depends(get_db),
) -> dict:
    """Update a milestone's status or completion date. Restricted to leads and admins."""
    workstream_service.get_workstream(db, workstream_id)

    milestone = db.get(Milestone, milestone_id)
    if milestone is None or milestone.workstream_id != workstream_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Milestone not found"},
        )

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(milestone, field, value)

    db.commit()
    db.refresh(milestone)

    logger.info("Milestone updated id=%s fields=%s", milestone_id, list(update_data))
    return {"data": MilestoneResponse.model_validate(milestone).model_dump(mode="json")}
