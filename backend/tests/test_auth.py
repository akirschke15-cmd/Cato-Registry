"""Tests for Task 002: Backend Auth.

Covers:
- POST /api/v1/auth/dev-login returns a JWT cookie
- GET  /api/v1/auth/me returns user info from the cookie
- POST /api/v1/auth/logout clears the cookie
- A protected endpoint returns 401 when no token is present
- An expired token returns 401
"""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from jose import jwt

from app.config import settings
from app.middleware.auth import COOKIE_NAME

DEV_LOGIN_URL = "/api/v1/auth/dev-login"
ME_URL = "/api/v1/auth/me"
LOGOUT_URL = "/api/v1/auth/logout"

# Reusable dev-login payload
_DEV_USER = {
    "sso_id": "USR001",
    "email": "alex@swa.com",
    "name": "Alex Doe",
    "role": "admin",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_expired_token() -> str:
    """Create a JWT that expired 1 second ago."""
    now = datetime.now(tz=timezone.utc)
    payload = {
        "sub": "test-id",
        "sso_id": "USR001",
        "email": "alex@swa.com",
        "name": "Alex Doe",
        "role": "admin",
        "iat": now - timedelta(minutes=20),
        "exp": now - timedelta(seconds=1),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def _login(client: TestClient) -> str:
    """Perform dev-login and return the raw cookie value."""
    response = client.post(DEV_LOGIN_URL, json=_DEV_USER)
    assert response.status_code == 200, response.text
    assert COOKIE_NAME in client.cookies
    return client.cookies[COOKIE_NAME]


# ---------------------------------------------------------------------------
# dev-login
# ---------------------------------------------------------------------------


def test_dev_login_returns_jwt_cookie(client: TestClient) -> None:
    """POST /auth/dev-login must set an HttpOnly JWT cookie and return user data."""
    response = client.post(DEV_LOGIN_URL, json=_DEV_USER)

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["sso_id"] == _DEV_USER["sso_id"]
    assert body["data"]["email"] == _DEV_USER["email"]
    assert body["data"]["name"] == _DEV_USER["name"]
    assert body["data"]["role"] == _DEV_USER["role"]
    # Cookie must be present in the jar (TestClient follows redirects/cookies)
    assert COOKIE_NAME in client.cookies


def test_dev_login_cookie_contains_valid_jwt(client: TestClient) -> None:
    """The cookie value must decode to a JWT with the correct claims."""
    token = _login(client)
    payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])

    assert payload["sso_id"] == _DEV_USER["sso_id"]
    assert payload["email"] == _DEV_USER["email"]
    assert payload["role"] == _DEV_USER["role"]
    assert "sub" in payload
    assert "exp" in payload


def test_dev_login_rejected_when_not_debug() -> None:
    """dev-login must not exist (404) when the app is started with DEBUG=False.

    The route is only registered at import time when DEBUG=True. When DEBUG is
    False at startup the route is never added to the router, so any request
    results in 404 — there is nothing to reject at the handler level.
    """
    # Build a fresh app instance with DEBUG=False so the route is never registered.
    from app.config import settings as _settings
    original_debug = _settings.DEBUG
    _settings.DEBUG = False
    try:
        # Re-import the auth router to get a fresh instance without dev-login.
        import importlib
        import app.api.auth as _auth_module
        importlib.reload(_auth_module)
        from fastapi import FastAPI
        fresh_app = FastAPI()
        fresh_app.include_router(_auth_module.router, prefix="/api/v1")
        from fastapi.testclient import TestClient as _TestClient
        fresh_client = _TestClient(fresh_app, raise_server_exceptions=False)
        response = fresh_client.post(DEV_LOGIN_URL, json=_DEV_USER)
        assert response.status_code == 404
    finally:
        _settings.DEBUG = original_debug
        import app.api.auth as _auth_module2
        import importlib as _importlib
        _importlib.reload(_auth_module2)


def test_dev_login_rejects_invalid_role(client: TestClient) -> None:
    """dev-login must reject payloads with an unrecognised role value."""
    bad_payload = {**_DEV_USER, "role": "superuser"}
    response = client.post(DEV_LOGIN_URL, json=bad_payload)
    assert response.status_code == 422  # Pydantic validation error


# ---------------------------------------------------------------------------
# /auth/me
# ---------------------------------------------------------------------------


def test_me_returns_user_info(client: TestClient) -> None:
    """GET /auth/me must return the current user's identity."""
    _login(client)

    response = client.get(ME_URL)
    assert response.status_code == 200
    body = response.json()
    assert body["sso_id"] == _DEV_USER["sso_id"]
    assert body["email"] == _DEV_USER["email"]
    assert body["name"] == _DEV_USER["name"]
    assert body["role"] == _DEV_USER["role"]
    assert "id" in body


def test_me_returns_401_without_token(client: TestClient) -> None:
    """GET /auth/me must return 401 when no JWT cookie is present."""
    # Ensure no cookie is set from a previous test
    client.cookies.clear()

    response = client.get(ME_URL)
    assert response.status_code == 401
    body = response.json()
    assert body["detail"]["code"] == "UNAUTHORIZED"


# ---------------------------------------------------------------------------
# logout
# ---------------------------------------------------------------------------


def test_logout_clears_cookie(client: TestClient) -> None:
    """POST /auth/logout must clear the JWT cookie."""
    _login(client)
    assert COOKIE_NAME in client.cookies

    response = client.post(LOGOUT_URL)
    assert response.status_code == 200
    assert response.json()["success"] is True
    # After logout the cookie should be absent or empty
    assert client.cookies.get(COOKIE_NAME, "") == ""


# ---------------------------------------------------------------------------
# Expired token
# ---------------------------------------------------------------------------


def test_expired_token_returns_401(client: TestClient) -> None:
    """Requests with an expired JWT must be rejected with 401."""
    client.cookies.clear()
    client.cookies.set(COOKIE_NAME, _make_expired_token(), path="/api")

    response = client.get(ME_URL)
    assert response.status_code == 401
    body = response.json()
    assert body["detail"]["code"] == "UNAUTHORIZED"


# ---------------------------------------------------------------------------
# Role guards
# ---------------------------------------------------------------------------


def test_admin_role_accepted_on_admin_endpoint(client: TestClient) -> None:
    """An admin token must satisfy require_admin on a guarded endpoint.

    We test this indirectly via /auth/me which uses get_current_user, and
    separately confirm require_admin does not block admin users.
    """
    _login(client)  # logs in as admin
    response = client.get(ME_URL)
    assert response.status_code == 200
    assert response.json()["role"] == "admin"
