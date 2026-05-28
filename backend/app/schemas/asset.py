from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import AssetType, Category, SourceKind


class AuthorOut(BaseModel):
    handle: str
    display_name: str = Field(alias="name")
    role: str
    av: str
    color: str

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class AssetOut(BaseModel):
    id: UUID
    slug: str
    name: str
    title: str
    summary: str
    ai_summary: str | None
    description_markdown: str = Field(alias="readme")
    category: Category
    type: AssetType
    tags: list[str]
    author: AuthorOut
    version: str
    license: str
    language: list[str]
    github: str | None
    source: SourceKind
    size: str
    install: dict[str, Any]
    sparkline: list[int]
    featured: bool
    installs_30d: int = Field(alias="installs30")
    installs_all: int = Field(alias="installsAll")
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class AssetSummaryOut(BaseModel):
    """Smaller shape returned by list endpoints."""

    slug: str
    name: str
    title: str
    summary: str
    ai_summary: str | None
    category: Category
    type: AssetType
    tags: list[str]
    author: AuthorOut
    version: str
    github: str | None
    featured: bool
    installs_30d: int = Field(alias="installs30")
    updated_at: datetime
    sparkline: list[int]

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class AssetCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    title: str = Field(..., min_length=1, max_length=160)
    summary: str = Field(..., min_length=1, max_length=320)
    description_markdown: str = ""
    category: Category
    type: AssetType
    tags: list[str] = Field(default_factory=list)
    version: str = "0.0.1"
    license: str = "MIT"
    language: list[str] = Field(default_factory=list)
    github: str | None = None
    source: SourceKind = SourceKind.MANUAL
    install: dict[str, Any] = Field(default_factory=dict)


class AssetUpdate(BaseModel):
    title: str | None = None
    summary: str | None = None
    description_markdown: str | None = None
    tags: list[str] | None = None
    version: str | None = None
    license: str | None = None
    language: list[str] | None = None
    install: dict[str, Any] | None = None
    featured: bool | None = None
