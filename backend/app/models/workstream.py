import enum
from datetime import date
from typing import Optional

from sqlalchemy import Date, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class WorkstreamStatus(str, enum.Enum):
    ACTIVE = "active"
    AT_RISK = "at_risk"
    BLOCKED = "blocked"
    COMPLETE = "complete"


class HealthColor(str, enum.Enum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"


class Workstream(Base):
    __tablename__ = "workstreams"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    owner_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    status: Mapped[WorkstreamStatus] = mapped_column(
        Enum(WorkstreamStatus), default=WorkstreamStatus.ACTIVE, nullable=False
    )
    phase: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    target_completion_date: Mapped[Optional[date]] = mapped_column(
        Date, nullable=True
    )
    actual_completion_date: Mapped[Optional[date]] = mapped_column(
        Date, nullable=True
    )
    current_health: Mapped[HealthColor] = mapped_column(
        Enum(HealthColor), default=HealthColor.GREEN, nullable=False
    )
    metadata_: Mapped[Optional[dict]] = mapped_column(
        "metadata", JSONB, nullable=True
    )
