"""Pydantic schemas for health snapshot request/response serialization."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel

from app.models.workstream import HealthColor


class HealthSnapshotResponse(BaseModel):
    id: UUID
    workstream_id: UUID
    health_color: HealthColor
    health_score: float
    progress_percentage: int
    active_risk_count: int
    blocker_count: int
    snapshot_date: date
    created_at: datetime

    model_config = {"from_attributes": True}


class HealthTrendResponse(BaseModel):
    workstream_id: UUID
    workstream_name: str
    snapshots: list[HealthSnapshotResponse]


class TrendSummaryResponse(BaseModel):
    trends: list[HealthTrendResponse]
    days: int


class SnapshotCaptureResponse(BaseModel):
    captured_count: int
    message: str
