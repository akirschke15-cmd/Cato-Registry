from __future__ import annotations

from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine.interfaces import Dialect
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON, TypeDecorator

from app.models.base import Base, TimestampMixin
from app.models.enums import AssetType, Category, SourceKind


class _JsonType(TypeDecorator[Any]):
    """JSONB on Postgres, JSON elsewhere."""

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect: Dialect) -> Any:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB())
        return dialect.type_descriptor(JSON())


class Asset(Base, TimestampMixin):
    __tablename__ = "assets"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(96), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    summary: Mapped[str] = mapped_column(String(320), nullable=False)
    ai_summary: Mapped[str | None] = mapped_column(String(320), nullable=True)
    description_markdown: Mapped[str] = mapped_column(nullable=False, default="")

    category: Mapped[Category] = mapped_column(
        SAEnum(Category, native_enum=False), nullable=False, index=True
    )
    type: Mapped[AssetType] = mapped_column(
        SAEnum(AssetType, native_enum=False), nullable=False, index=True
    )

    tags: Mapped[list[str]] = mapped_column(_JsonType, nullable=False, default=list)
    author_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    author = relationship("User")

    version: Mapped[str] = mapped_column(String(32), nullable=False, default="0.0.1")
    license: Mapped[str] = mapped_column(String(64), nullable=False, default="MIT")
    language: Mapped[list[str]] = mapped_column(_JsonType, nullable=False, default=list)

    github: Mapped[str | None] = mapped_column(String(128), nullable=True)
    source: Mapped[SourceKind] = mapped_column(
        SAEnum(SourceKind, native_enum=False), nullable=False, default=SourceKind.MANUAL
    )
    size: Mapped[str] = mapped_column(String(64), nullable=False, default="")

    install: Mapped[dict[str, Any]] = mapped_column(_JsonType, nullable=False, default=dict)
    sparkline: Mapped[list[int]] = mapped_column(_JsonType, nullable=False, default=list)

    featured: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
