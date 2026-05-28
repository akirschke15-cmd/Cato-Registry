from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.deps import current_user
from app.db import get_db
from app.models.user import User
from app.repositories import stats as stats_repo
from app.schemas.asset import AssetSummaryOut, AuthorOut
from app.schemas.stats import ContributorOut, HomeStatsOut, Totals

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/dashboard")
def dashboard(
    user: User = Depends(current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    return stats_repo.dashboard_payload(db)


@router.get("/home", response_model=HomeStatsOut, response_model_by_alias=True)
def home(db: Session = Depends(get_db)) -> HomeStatsOut:  # noqa: B008
    totals = stats_repo.home_totals(db)
    featured = stats_repo.featured_assets(db)
    recent = stats_repo.recent_assets(db)
    contributors = stats_repo.top_contributors(db)
    return HomeStatsOut(
        totals=Totals(**totals),
        featured=[AssetSummaryOut.model_validate(a) for a in featured],
        recent=[AssetSummaryOut.model_validate(a) for a in recent],
        top_contributors=[
            ContributorOut(
                author=AuthorOut.model_validate(c["author"]),
                asset_count=c["asset_count"],
                installs_all=c["installs_all"],
            )
            for c in contributors
        ],
    )
