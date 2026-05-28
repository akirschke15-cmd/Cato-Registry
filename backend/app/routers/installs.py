import hashlib
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.rate_limit import limiter
from app.repositories.assets import get_asset_by_slug
from app.repositories.installs import record_install

router = APIRouter(prefix="/installs", tags=["installs"])


class InstallIn(BaseModel):
    method: str


def _anon_token(request: Request, ua: str) -> str:
    ip = request.client.host if request.client else "anon"
    return hashlib.sha256(f"{ip}|{ua}".encode()).hexdigest()[:32]


@router.post("/{slug}", status_code=status.HTTP_202_ACCEPTED)
@limiter.limit("20/minute")
def install(
    slug: str,
    payload: InstallIn,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user_agent: Annotated[str, Header(alias="User-Agent")] = "",
) -> dict[str, str]:
    asset = get_asset_by_slug(db, slug)
    if asset is None:
        raise HTTPException(404, f"Asset '{slug}' not found")
    record_install(db, asset.id, _anon_token(request, user_agent))
    return {"status": "recorded", "method": payload.method}
