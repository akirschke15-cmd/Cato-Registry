from typing import Optional

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class StatusEntry(Base):
    __tablename__ = "status_entries"

    workstream_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workstreams.id"), nullable=False, index=True
    )
    summary: Mapped[str] = mapped_column(String(500), nullable=False)
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    progress_percentage: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    blockers: Mapped[Optional[list]] = mapped_column(
        ARRAY(Text), default=list, nullable=True
    )
    next_steps: Mapped[Optional[list]] = mapped_column(
        ARRAY(Text), default=list, nullable=True
    )
    created_by_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
