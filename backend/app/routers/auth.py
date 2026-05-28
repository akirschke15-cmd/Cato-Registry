from __future__ import annotations

import secrets
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.deps import current_user
from app.auth.session import SessionSerializer
from app.config import get_settings
from app.db import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.services.github_oauth import authorize_url, exchange_code, fetch_user

router = APIRouter(prefix="/auth", tags=["auth"])

_DEFAULT_COLORS = [
    "oklch(0.55 0.13 30)",
    "oklch(0.50 0.10 240)",
    "oklch(0.55 0.11 50)",
    "oklch(0.48 0.09 200)",
    "oklch(0.45 0.08 60)",
    "oklch(0.52 0.10 140)",
]


class MeOut(BaseModel):
    handle: str
    name: str
    role: str
    av: str
    color: str


@router.get("/github/start")
def github_start() -> RedirectResponse:
    state = secrets.token_urlsafe(16)
    return RedirectResponse(authorize_url(state))


@router.get("/github/callback")
async def github_callback(
    code: str,
    state: str,
    db: Annotated[Session, Depends(get_db)],
) -> RedirectResponse:
    del state  # CSRF state will be verified once we add stored state in C3 hardening
    try:
        access_token = await exchange_code(code)
        gh = await fetch_user(access_token)
    except Exception as e:
        raise HTTPException(status_code=502, detail="oauth_exchange_failed") from e

    user = db.query(User).filter_by(github_id=int(gh["id"])).one_or_none()
    if user is None:
        handle = gh.get("login") or f"user-{uuid4().hex[:6]}"
        display = gh.get("name") or handle
        user = User(
            handle=handle,
            display_name=display,
            github_id=int(gh["id"]),
            github_login=gh.get("login", handle),
            av=(display[:2] if display else "??").upper(),
            color=_DEFAULT_COLORS[int(gh["id"]) % len(_DEFAULT_COLORS)],
            email=gh.get("email"),
            avatar_url=gh.get("avatar_url"),
            role=UserRole.PUBLISHER,
        )
        db.add(user)
        db.commit()

    token = SessionSerializer(get_settings().session_secret).serialize({"uid": str(user.id)})
    resp = RedirectResponse(url="/", status_code=302)
    resp.set_cookie(
        "session",
        token,
        httponly=True,
        samesite="lax",
        secure=get_settings().cookie_secure,
        max_age=60 * 60 * 24 * 30,
    )
    return resp


@router.get("/me", response_model=MeOut)
def me(user: Annotated[User, Depends(current_user)]) -> MeOut:
    return MeOut(
        handle=user.handle, name=user.display_name, role=user.role, av=user.av, color=user.color
    )


@router.post("/logout")
def logout(response: Response) -> dict[str, bool]:
    response.delete_cookie("session")
    return {"ok": True}
