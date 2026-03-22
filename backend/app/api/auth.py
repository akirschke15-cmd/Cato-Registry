"""Authentication route handlers.

Covers:
- POST /auth/login       – redirect initiator for SWA SSO (SAML)
- POST /auth/dev-login   – dev-only shortcut; returns a real JWT cookie
- POST /auth/logout      – clears the JWT cookie
- GET  /auth/me          – returns the current user's token payload

The `waypoint_token` HttpOnly cookie is the sole session carrier. No
refresh-token flow is implemented in this phase; users re-authenticate via
SSO when the 15-minute session expires.
"""

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from jose import jwt
from pydantic import BaseModel, EmailStr

from app.config import settings
from app.dependencies import get_current_user
from app.middleware.auth import COOKIE_NAME
from app.models.user import UserRole

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])

COOKIE_MAX_AGE = settings.JWT_EXPIRATION_MINUTES * 60  # seconds


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class DevLoginRequest(BaseModel):
    """Payload for the dev-only login shortcut."""

    sso_id: str
    email: EmailStr
    name: str
    role: UserRole = UserRole.VIEWER


class MeResponse(BaseModel):
    """Subset of the JWT payload returned by GET /auth/me."""

    id: str
    sso_id: str
    email: str
    name: str
    role: str


class LoginResponse(BaseModel):
    """Redirect URL for SWA SSO login."""

    redirect_url: str


class LogoutResponse(BaseModel):
    """Confirmation of successful logout."""

    success: bool


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _create_jwt(user_id: str, sso_id: str, email: str, name: str, role: str) -> str:
    """Encode a signed JWT with standard Waypoint claims."""
    now = datetime.now(tz=timezone.utc)
    expiry = now + timedelta(minutes=settings.JWT_EXPIRATION_MINUTES)
    payload = {
        "sub": user_id,
        "sso_id": sso_id,
        "email": email,
        "name": name,
        "role": role,
        "iat": now,
        "exp": expiry,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def _set_auth_cookie(response: Response, token: str) -> None:
    """Attach the JWT as a secure, HttpOnly cookie to *response*."""
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=not settings.DEBUG,  # Secure=False in dev to allow HTTP
        samesite="strict",
        path="/api",
        max_age=COOKIE_MAX_AGE,
    )


def _clear_auth_cookie(response: Response) -> None:
    """Remove the JWT cookie by expiring it immediately."""
    response.delete_cookie(key=COOKIE_NAME, path="/api")


# ---------------------------------------------------------------------------
# Route handlers
# ---------------------------------------------------------------------------


@router.post("/login", response_model=LoginResponse)
async def login() -> LoginResponse:
    """Return the SWA SSO redirect URL.

    In production this would initiate a SAML handshake. The frontend should
    redirect the browser to `redirect_url` to begin the IdP flow.
    """
    # TODO (Phase 2): build a real SAML AuthnRequest and redirect.
    # For now, surface a placeholder so the contract is established.
    return LoginResponse(redirect_url="/api/v1/auth/saml-callback")


async def _dev_login_handler(
    body: DevLoginRequest,
    response: Response,
) -> dict:
    """Issue a JWT cookie directly without SSO – dev/test environments only.

    This handler is only registered when DEBUG=True at startup time.
    It does NOT exist in the router in production — no runtime guard needed.
    """
    user_id = str(uuid.uuid4())
    token = _create_jwt(
        user_id=user_id,
        sso_id=body.sso_id,
        email=str(body.email),
        name=body.name,
        role=body.role.value,
    )
    _set_auth_cookie(response, token)

    logger.info("dev-login issued token for sso_id=%s role=%s", body.sso_id, body.role)
    return {
        "data": {
            "id": user_id,
            "sso_id": body.sso_id,
            "email": str(body.email),
            "name": body.name,
            "role": body.role.value,
        }
    }


# Only register the dev-login route when DEBUG is True at import time.
# In production, this route simply does not exist in the router.
if settings.DEBUG:
    router.post("/dev-login")(_dev_login_handler)


@router.post("/logout", response_model=LogoutResponse)
async def logout(response: Response) -> LogoutResponse:
    """Clear the JWT cookie and end the session."""
    _clear_auth_cookie(response)
    logger.info("User logged out")
    return LogoutResponse(success=True)


@router.get("/me", response_model=MeResponse)
async def me(
    current_user: Annotated[dict, Depends(get_current_user)],
) -> MeResponse:
    """Return the authenticated user's identity from the JWT payload."""
    return MeResponse(
        id=current_user["sub"],
        sso_id=current_user["sso_id"],
        email=current_user["email"],
        name=current_user["name"],
        role=current_user["role"],
    )
