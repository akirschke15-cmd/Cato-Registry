"""Pydantic schemas for Workstream request/response serialization."""

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel

from app.models.workstream import HealthColor, WorkstreamStatus
from app.schemas.common import PaginationMeta


class WorkstreamCreate(BaseModel):
    name: str
    description: Optional[str] = None
    owner_id: Optional[UUID] = None
    status: Optional[WorkstreamStatus] = WorkstreamStatus.ACTIVE
    phase: Optional[str] = None
    start_date: Optional[date] = None
    target_completion_date: Optional[date] = None


class WorkstreamUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    owner_id: Optional[UUID] = None
    status: Optional[WorkstreamStatus] = None
    phase: Optional[str] = None
    start_date: Optional[date] = None
    target_completion_date: Optional[date] = None
    actual_completion_date: Optional[date] = None
    current_health: Optional[HealthColor] = None


class WorkstreamResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str] = None
    owner_id: Optional[UUID] = None
    status: WorkstreamStatus
    phase: Optional[str] = None
    start_date: Optional[date] = None
    target_completion_date: Optional[date] = None
    actual_completion_date: Optional[date] = None
    current_health: HealthColor
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WorkstreamListResponse(BaseModel):
    data: list[WorkstreamResponse]
    meta: PaginationMeta
