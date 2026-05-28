from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.asset import Asset
from app.repositories.users import get_user_by_handle, list_users
from app.schemas.asset import AuthorOut
from app.schemas.stats import AuthorDetailOut

router = APIRouter(prefix="/authors", tags=["authors"])


@router.get("", response_model=list[AuthorOut], response_model_by_alias=True)
def get_authors(db: Session = Depends(get_db)) -> list[AuthorOut]:  # noqa: B008
    return [AuthorOut.model_validate(u) for u in list_users(db)]


@router.get("/{handle}", response_model=AuthorDetailOut, response_model_by_alias=True)
def get_author(handle: str, db: Session = Depends(get_db)) -> AuthorDetailOut:  # noqa: B008
    user = get_user_by_handle(db, handle)
    if user is None:
        raise HTTPException(404, "Author not found")
    count = db.scalar(select(func.count(Asset.id)).where(Asset.author_id == user.id)) or 0
    return AuthorDetailOut(
        handle=user.handle,
        name=user.display_name,
        role=user.bio or "",
        av=user.av,
        color=user.color,
        assets_published_count=count,
        total_installs_30d=0,
        joined_at=user.created_at,
    )
