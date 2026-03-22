"""Pydantic schemas for RiskFlag request/response serialization."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel

from app.models.risk_flag import DetectedBy, RiskType, Severity


class RiskFlagCreate(BaseModel):
    risk_type: RiskType
    severity: Severity
    title: str
    description: Optional[str] = None
    mitigation_plan: Optional[str] = None


class RiskFlagUpdate(BaseModel):
    is_active: Optional[bool] = None
    severity: Optional[Severity] = None
    mitigation_plan: Optional[str] = None


class RiskFlagResponse(BaseModel):
    id: UUID
    workstream_id: UUID
    risk_type: RiskType
    severity: Severity
    title: str
    description: Optional[str] = None
    mitigation_plan: Optional[str] = None
    is_active: bool
    detected_by: DetectedBy
    flagged_by_id: Optional[UUID] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class RiskFlagListMeta(BaseModel):
    total: int


class RiskFlagListResponse(BaseModel):
    data: list[RiskFlagResponse]
    meta: RiskFlagListMeta
