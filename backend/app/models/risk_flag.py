import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RiskType(str, enum.Enum):
    SCHEDULE_DELAY = "schedule_delay"
    RESOURCE_GAP = "resource_gap"
    TECHNICAL_BLOCKER = "technical_blocker"
    DEPENDENCY_RISK = "dependency_risk"
    OTHER = "other"


class Severity(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class DetectedBy(str, enum.Enum):
    MANUAL = "manual"
    AI_DETECTION = "ai_detection"


class RiskFlag(Base):
    __tablename__ = "risk_flags"

    workstream_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workstreams.id"), nullable=False, index=True
    )
    risk_type: Mapped[RiskType] = mapped_column(Enum(RiskType), nullable=False)
    severity: Mapped[Severity] = mapped_column(Enum(Severity), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mitigation_plan: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    detected_by: Mapped[DetectedBy] = mapped_column(
        Enum(DetectedBy), default=DetectedBy.MANUAL, nullable=False
    )
    flagged_by_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
