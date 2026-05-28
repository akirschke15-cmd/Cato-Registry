from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.asset import AssetSummaryOut, AuthorOut


class Totals(BaseModel):
    assets: int
    publishers: int
    installs_30d: int = Field(alias="installs30")
    tag_count: int

    model_config = ConfigDict(populate_by_name=True)


class ContributorOut(BaseModel):
    author: AuthorOut
    asset_count: int
    installs_all: int


class HomeStatsOut(BaseModel):
    totals: Totals
    featured: list[AssetSummaryOut]
    recent: list[AssetSummaryOut]
    top_contributors: list[ContributorOut]


class AuthorDetailOut(AuthorOut):
    assets_published_count: int
    total_installs_30d: int
    joined_at: datetime
