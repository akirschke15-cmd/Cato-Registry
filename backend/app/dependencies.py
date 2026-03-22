"""FastAPI dependency factories for the Waypoint Visibility Dashboard.

Provides:
- `get_db`              – SQLAlchemy session (from database module)
- `get_current_user`    – extracts and validates JWT from the cookie
- `require_role`        – factory that gates access to specific roles
- `require_admin`       – shorthand for admin-only routes
- `require_lead_or_admin` – shorthand for lead+admin routes
"""

from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request, status
from jose import ExpiredSignatureError, JWTError, jwt

from app.config import settings
from app.db.database import get_db
from app.middleware.auth import COOKIE_NAME

__all__ = [
    "get_db",
    "get_current_user",
    "require_role",
    "require_admin",
    "require_lead_or_admin",
]

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail={"code": "UNAUTHORIZED", "message": "Authentication required"},
)

_FORBIDDEN = HTTPException(
    status_code=status.HTTP_403_FORBIDDEN,
    detail={"code": "FORBIDDEN", "message": "Insufficient permissions"},
)


def get_current_user(request: Request) -> dict[str, Any]:
    """Extract the validated JWT payload from the request cookie.

    Raises 401 when the cookie is absent, the token is invalid, or the
    token has expired. Downstream callers receive the raw payload dict
    keyed by the standard claims: sub, sso_id, email, name, role, exp.
    """
    # The middleware may have already decoded it; use that if available.
    payload = getattr(request.state, "token_payload", None)

    if payload is None:
        # Middleware skipped (e.g. in unit tests without middleware) or the
        # cookie was absent/invalid; attempt a fresh decode here.
        token = request.cookies.get(COOKIE_NAME)
        if not token:
            raise _UNAUTHORIZED
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM],
            )
        except ExpiredSignatureError:
            raise _UNAUTHORIZED
        except JWTError:
            raise _UNAUTHORIZED

    return payload


def require_role(*allowed_roles: str):
    """Return a dependency that enforces the caller holds one of *allowed_roles*.

    Usage::

        @router.delete("/workstreams/{id}")
        async def delete_workstream(
            id: uuid.UUID,
            user: Annotated[dict, Depends(require_role("admin"))],
        ): ...
    """

    def _check(
        current_user: Annotated[dict, Depends(get_current_user)],
    ) -> dict[str, Any]:
        if current_user.get("role") not in allowed_roles:
            raise _FORBIDDEN
        return current_user

    return _check


# Convenience shorthands referenced throughout the route layer.
require_admin = require_role("admin")
require_lead_or_admin = require_role("lead", "admin")
