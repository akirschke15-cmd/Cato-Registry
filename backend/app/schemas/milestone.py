"""Pydantic schemas for Milestone request/response serialization."""

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel

from app.models.milestone import MilestoneStatus, Priority
from app.schemas.common import PaginationMeta


class MilestoneCreate(BaseModel):
    title: str
    description: Optional[str] = None
    target_date: Optional[date] = None
    priority: Optional[Priority] = Priority.MEDIUM
    dependencies: Optional[list[UUID]] = None


class MilestoneUpdate(BaseModel):
    status: Optional[MilestoneStatus] = None
    actual_completion_date: Optional[date] = None
    target_date: Optional[date] = None
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[Priority] = None


class MilestoneResponse(BaseModel):
    id: UUID
    workstream_id: UUID
    title: str
    description: Optional[str] = None
    status: MilestoneStatus
    target_date: Optional[date] = None
    actual_completion_date: Optional[date] = None
    priority: Priority
    dependencies: Optional[list[UUID]] = None
    created_by_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MilestoneListResponse(BaseModel):
    data: list[MilestoneResponse]
    meta: PaginationMeta
