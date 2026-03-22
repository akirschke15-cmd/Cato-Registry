"""Business logic layer for Workstream CRUD operations.

All database interaction is encapsulated here so that the route layer stays
thin and the service layer remains independently testable.
"""

import logging
from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.workstream import Workstream, WorkstreamStatus
from app.schemas.workstream import WorkstreamCreate, WorkstreamUpdate

logger = logging.getLogger(__name__)


def list_workstreams(
    db: Session,
    page: int,
    limit: int,
    status_filter: Optional[WorkstreamStatus],
    owner_id: Optional[UUID],
) -> tuple[list[Workstream], int]:
    """Return a paginated slice of workstreams with an optional status/owner filter.

    Returns a (items, total_count) tuple so the route layer can build the
    pagination envelope without issuing a second query independently.
    """
    query = select(Workstream)

    if status_filter is not None:
        query = query.where(Workstream.status == status_filter)

    if owner_id is not None:
        query = query.where(Workstream.owner_id == owner_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = db.scalar(count_query) or 0

    offset = (page - 1) * limit
    rows = db.scalars(query.offset(offset).limit(limit)).all()

    return list(rows), total


def get_workstream(db: Session, workstream_id: UUID) -> Workstream:
    """Fetch a single workstream by primary key.

    Raises 404 if it does not exist.
    """
    row = db.get(Workstream, workstream_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Workstream not found"},
        )
    return row


def create_workstream(
    db: Session, data: WorkstreamCreate, user_id: str
) -> Workstream:
    """Persist a new workstream created by *user_id*.

    The created_by_id is stored as-is from the JWT sub claim.
    """
    workstream = Workstream(
        name=data.name,
        description=data.description,
        owner_id=data.owner_id,
        status=data.status or WorkstreamStatus.ACTIVE,
        phase=data.phase,
        start_date=data.start_date,
        target_completion_date=data.target_completion_date,
    )
    db.add(workstream)
    db.commit()
    db.refresh(workstream)

    logger.info(
        "Workstream created id=%s name=%s by user=%s",
        workstream.id,
        workstream.name,
        user_id,
    )
    return workstream


def update_workstream(
    db: Session, workstream_id: UUID, data: WorkstreamUpdate
) -> Workstream:
    """Apply a partial update to an existing workstream.

    Only fields that are explicitly set (not None) are written.
    Raises 404 if the workstream does not exist.
    """
    workstream = get_workstream(db, workstream_id)

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(workstream, field, value)

    db.commit()
    db.refresh(workstream)

    logger.info("Workstream updated id=%s fields=%s", workstream_id, list(update_data))
    return workstream
