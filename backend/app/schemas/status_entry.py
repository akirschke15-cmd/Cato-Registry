"""Pydantic schemas for StatusEntry request/response serialization."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import PaginationMeta


class StatusEntryCreate(BaseModel):
    summary: str = Field(max_length=500)
    details: Optional[str] = None
    status_at: Optional[str] = None
    progress_percentage: int = Field(ge=0, le=100)
    blockers: Optional[list[str]] = None
    next_steps: Optional[list[str]] = None


class StatusEntryResponse(BaseModel):
    id: UUID
    workstream_id: UUID
    summary: str
    details: Optional[str] = None
    status_at: Optional[str] = None
    progress_percentage: int
    blockers: Optional[list[str]] = None
    next_steps: Optional[list[str]] = None
    created_by_id: Optional[UUID] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class StatusEntryListResponse(BaseModel):
    data: list[StatusEntryResponse]
    meta: PaginationMeta
