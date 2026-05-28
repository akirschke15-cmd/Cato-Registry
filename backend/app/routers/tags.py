from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.asset import Asset
from app.schemas.meta import TagOut

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("", response_model=list[TagOut])
def top_tags(db: Session = Depends(get_db), limit: int = 100) -> list[TagOut]:  # noqa: B008
    counter: Counter[str] = Counter()
    for (tags,) in db.execute(select(Asset.tags)).all():
        counter.update(tags or [])
    return [TagOut(tag=t, count=c) for t, c in counter.most_common(limit)]
