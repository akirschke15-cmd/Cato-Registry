"""JWT validation middleware for the Waypoint Visibility Dashboard.

Decodes the HttpOnly JWT cookie on each request and attaches the validated
token payload to `request.state.token_payload`. Requests without a valid
token continue unauthenticated; individual route dependencies enforce the
requirement so that public endpoints (e.g. /auth/login) still work.
"""

import logging
from typing import Any

from fastapi import Request, Response
from jose import ExpiredSignatureError, JWTError, jwt
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings

logger = logging.getLogger(__name__)

COOKIE_NAME = "waypoint_token"


def _decode_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT string, raising on any error."""
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )


class JWTCookieMiddleware(BaseHTTPMiddleware):
    """Starlette middleware that extracts the JWT from the cookie jar.

    Attaches `request.state.token_payload` when valid; sets it to None
    otherwise. Route-level dependencies decide whether a missing/invalid
    token is a hard error.
    """

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        token = request.cookies.get(COOKIE_NAME)
        request.state.token_payload = None

        if token:
            try:
                request.state.token_payload = _decode_token(token)
            except ExpiredSignatureError:
                logger.info("JWT expired for request to %s", request.url.path)
            except JWTError as exc:
                logger.warning("Invalid JWT on request to %s: %s", request.url.path, exc)

        return await call_next(request)
