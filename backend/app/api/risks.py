"""Risk flag route handlers.

Endpoints:
    GET   /workstreams/{workstream_id}/risks           – list (filter by is_active, severity)
    POST  /workstreams/{workstream_id}/risks           – create (lead or admin)
    PATCH /workstreams/{workstream_id}/risks/{id}      – update
"""

import logging
from datetime import datetime, timezone
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, require_lead_or_admin
from app.models.risk_flag import DetectedBy, RiskFlag, Severity
from app.schemas.risk_flag import (
    RiskFlagCreate,
    RiskFlagListMeta,
    RiskFlagListResponse,
    RiskFlagResponse,
    RiskFlagUpdate,
)
from app.services import workstream_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["risks"])


@router.get(
    "/workstreams/{workstream_id}/risks",
    response_model=RiskFlagListResponse,
)
async def list_risks(
    workstream_id: UUID,
    _current_user: Annotated[dict, Depends(get_current_user)],
    is_active: Optional[bool] = Query(default=None),
    severity: Optional[Severity] = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> RiskFlagListResponse:
    """Return risk flags for a workstream, optionally filtered by is_active or severity."""
    workstream_service.get_workstream(db, workstream_id)

    base_query = select(RiskFlag).where(RiskFlag.workstream_id == workstream_id)

    if is_active is not None:
        base_query = base_query.where(RiskFlag.is_active == is_active)

    if severity is not None:
        base_query = base_query.where(RiskFlag.severity == severity)

    total = db.scalar(select(func.count()).select_from(base_query.subquery())) or 0
    offset = (page - 1) * limit
    rows = db.scalars(
        base_query.order_by(RiskFlag.created_at.desc()).offset(offset).limit(limit)
    ).all()

    return RiskFlagListResponse(
        data=[RiskFlagResponse.model_validate(row) for row in rows],
        meta=RiskFlagListMeta(total=total),
    )


@router.post(
    "/workstreams/{workstream_id}/risks",
    status_code=status.HTTP_201_CREATED,
    response_model=dict,
)
async def create_risk(
    workstream_id: UUID,
    body: RiskFlagCreate,
    current_user: Annotated[dict, Depends(require_lead_or_admin)],
    db: Session = Depends(get_db),
) -> dict:
    """Create a risk flag for a workstream. Restricted to leads and admins."""
    workstream_service.get_workstream(db, workstream_id)

    risk = RiskFlag(
        workstream_id=workstream_id,
        risk_type=body.risk_type,
        severity=body.severity,
        title=body.title,
        description=body.description,
        mitigation_plan=body.mitigation_plan,
        is_active=True,
        detected_by=DetectedBy.MANUAL,
        flagged_by_id=current_user["sub"],
    )
    db.add(risk)
    db.commit()
    db.refresh(risk)

    logger.info(
        "RiskFlag created id=%s workstream=%s by user=%s",
        risk.id,
        workstream_id,
        current_user["sub"],
    )
    return {"data": RiskFlagResponse.model_validate(risk).model_dump(mode="json")}


@router.patch(
    "/workstreams/{workstream_id}/risks/{risk_id}",
    response_model=dict,
)
async def update_risk(
    workstream_id: UUID,
    risk_id: UUID,
    body: RiskFlagUpdate,
    current_user: Annotated[dict, Depends(require_lead_or_admin)],
    db: Session = Depends(get_db),
) -> dict:
    """Update a risk flag. Closing a risk (is_active=False) auto-sets resolved_at."""
    workstream_service.get_workstream(db, workstream_id)

    risk = db.get(RiskFlag, risk_id)
    if risk is None or risk.workstream_id != workstream_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Risk flag not found"},
        )

    update_data = body.model_dump(exclude_unset=True)

    # When closing a risk, record the resolution timestamp.
    if update_data.get("is_active") is False and risk.resolved_at is None:
        risk.resolved_at = datetime.now(tz=timezone.utc)

    for field, value in update_data.items():
        setattr(risk, field, value)

    db.commit()
    db.refresh(risk)

    logger.info("RiskFlag updated id=%s fields=%s", risk_id, list(update_data))
    return {"data": RiskFlagResponse.model_validate(risk).model_dump(mode="json")}
