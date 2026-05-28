from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.session import SessionSerializer
from app.config import get_settings
from app.db import get_db
from app.models.user import User


def current_user(
    session: Annotated[str | None, Cookie()] = None,
    db: Annotated[Session, Depends(get_db)] = None,  # type: ignore[assignment]
) -> User:
    if not session:
        raise HTTPException(status_code=401, detail="not_authenticated")
    try:
        payload = SessionSerializer(get_settings().session_secret).deserialize(session)
    except ValueError as e:
        raise HTTPException(status_code=401, detail="invalid_session") from e
    user = db.get(User, UUID(payload["uid"]))
    if user is None:
        raise HTTPException(status_code=401, detail="unknown_user")
    return user


def require_admin(user: Annotated[User, Depends(current_user)]) -> User:
    from app.models.enums import UserRole

    if user.role is not UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="admin_only")
    return user
