"""SQLAlchemy model for health snapshots.

A health snapshot captures the computed health metrics for a workstream at a
specific point in time. Snapshots are written by the scheduled snapshot job
(POST /workstreams/trends/snapshot) and read by the trends endpoints.

The (workstream_id, snapshot_date) compound index ensures efficient queries
when fetching trend data for a single workstream over a date range.
"""

import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Date, Enum, Float, ForeignKey, Index, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.workstream import HealthColor


class HealthSnapshot(Base):
    __tablename__ = "health_snapshots"

    workstream_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workstreams.id", ondelete="CASCADE"),
        nullable=False,
    )
    health_color: Mapped[HealthColor] = mapped_column(
        Enum(HealthColor), nullable=False
    )
    health_score: Mapped[float] = mapped_column(Float, nullable=False)
    progress_percentage: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    active_risk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    blocker_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)

    __table_args__ = (
        Index("ix_health_snapshots_workstream_date", "workstream_id", "snapshot_date"),
    )
