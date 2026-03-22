"""Integration tests for Task 012: Full auth flow (dev-login → me → logout → 401).

Exercises the complete request/response cycle through FastAPI TestClient without
mocking the auth layer — JWT issuance, cookie propagation, and role enforcement
are all exercised for real.
"""

from fastapi.testclient import TestClient

from app.middleware.auth import COOKIE_NAME

DEV_LOGIN_URL = "/api/v1/auth/dev-login"
ME_URL = "/api/v1/auth/me"
LOGOUT_URL = "/api/v1/auth/logout"
# Admin-only endpoint used to verify role enforcement end-to-end.
REFRESH_HEALTH_URL = "/api/v1/workstreams/refresh-health"
# Lead+Admin endpoint used to verify lead access.
WORKSTREAMS_URL = "/api/v1/workstreams"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _dev_login_payload(role: str, sso_id: str = "", email: str = "") -> dict:
    sso_id = sso_id or f"USR-{role}"
    email = email or f"{role}@swa.com"
    return {
        "sso_id": sso_id,
        "email": email,
        "name": f"Test {role.title()}",
        "role": role,
    }


# ---------------------------------------------------------------------------
# Complete auth lifecycle: login → me → logout → 401
# ---------------------------------------------------------------------------


def test_full_auth_lifecycle(client: TestClient) -> None:
    """dev-login sets cookie → /auth/me returns user → /auth/logout clears it → /auth/me returns 401."""
    # Step 1: login
    resp = client.post(DEV_LOGIN_URL, json=_dev_login_payload("viewer"))
    assert resp.status_code == 200
    assert COOKIE_NAME in client.cookies

    user_data = resp.json()["data"]
    assert user_data["role"] == "viewer"
    assert user_data["email"] == "viewer@swa.com"

    # Step 2: /auth/me succeeds while cookie is live
    resp = client.get(ME_URL)
    assert resp.status_code == 200
    me = resp.json()
    assert me["role"] == "viewer"
    assert me["sso_id"] == "USR-viewer"
    assert "id" in me

    # Step 3: logout clears the cookie
    resp = client.post(LOGOUT_URL)
    assert resp.status_code == 200
    assert resp.json()["success"] is True

    # Step 4: /auth/me returns 401 now that the cookie is gone
    resp = client.get(ME_URL)
    assert resp.status_code == 401
    assert resp.json()["detail"]["code"] == "UNAUTHORIZED"


# ---------------------------------------------------------------------------
# Admin role can access admin-only endpoint
# ---------------------------------------------------------------------------


def test_admin_can_access_admin_endpoint(client: TestClient) -> None:
    """dev-login as admin → admin-only endpoint succeeds."""
    from unittest.mock import patch

    resp = client.post(DEV_LOGIN_URL, json=_dev_login_payload("admin"))
    assert resp.status_code == 200

    with patch(
        "app.api.aggregation.status_aggregator.refresh_all_health_scores",
        return_value={"updated": 0, "breakdown": {"green": 0, "yellow": 0, "red": 0}},
    ):
        resp = client.post(REFRESH_HEALTH_URL)

    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "updated" in data


# ---------------------------------------------------------------------------
# Viewer role is rejected on admin-only endpoint
# ---------------------------------------------------------------------------


def test_viewer_cannot_access_admin_endpoint(client: TestClient) -> None:
    """dev-login as viewer → admin-only endpoint returns 403."""
    resp = client.post(DEV_LOGIN_URL, json=_dev_login_payload("viewer"))
    assert resp.status_code == 200

    # No mock needed — auth check fires before any service call.
    resp = client.post(REFRESH_HEALTH_URL)
    assert resp.status_code == 403
    assert resp.json()["detail"]["code"] == "FORBIDDEN"


# ---------------------------------------------------------------------------
# Lead role can access lead+admin endpoint (GET workstreams)
# ---------------------------------------------------------------------------


def test_lead_can_access_lead_endpoint(client: TestClient) -> None:
    """dev-login as lead → GET /workstreams (requires auth) returns 200."""
    from unittest.mock import patch

    resp = client.post(DEV_LOGIN_URL, json=_dev_login_payload("lead"))
    assert resp.status_code == 200

    with patch(
        "app.api.workstreams.workstream_service.list_workstreams",
        return_value=([], 0),
    ):
        resp = client.get(WORKSTREAMS_URL)

    assert resp.status_code == 200
    assert resp.json()["data"] == []


# ---------------------------------------------------------------------------
# Lead role is rejected on admin-only endpoint
# ---------------------------------------------------------------------------


def test_lead_cannot_access_admin_endpoint(client: TestClient) -> None:
    """dev-login as lead → admin-only endpoint returns 403."""
    resp = client.post(DEV_LOGIN_URL, json=_dev_login_payload("lead"))
    assert resp.status_code == 200

    resp = client.post(REFRESH_HEALTH_URL)
    assert resp.status_code == 403
    assert resp.json()["detail"]["code"] == "FORBIDDEN"


# ---------------------------------------------------------------------------
# Multiple users can login independently with different roles
# ---------------------------------------------------------------------------


def test_multiple_users_can_login_with_different_roles(client: TestClient) -> None:
    """Sequential dev-logins with different roles each return the correct role claim."""
    for role in ("viewer", "lead", "admin"):
        # Clear any existing cookie before each login to avoid interference.
        client.cookies.clear()

        resp = client.post(DEV_LOGIN_URL, json=_dev_login_payload(role))
        assert resp.status_code == 200, f"dev-login failed for role={role}"

        assert resp.json()["data"]["role"] == role

        # Confirm /auth/me echoes the role from the JWT.
        me_resp = client.get(ME_URL)
        assert me_resp.status_code == 200
        assert me_resp.json()["role"] == role


# ---------------------------------------------------------------------------
# /auth/me returns 401 before any login
# ---------------------------------------------------------------------------


def test_me_without_login_returns_401(client: TestClient) -> None:
    """/auth/me without a prior login returns 401 UNAUTHORIZED."""
    client.cookies.clear()
    resp = client.get(ME_URL)
    assert resp.status_code == 401
    assert resp.json()["detail"]["code"] == "UNAUTHORIZED"


# ---------------------------------------------------------------------------
# dev-login response body includes all expected user fields
# ---------------------------------------------------------------------------


def test_dev_login_returns_full_user_fields(client: TestClient) -> None:
    """dev-login response body must include id, sso_id, email, name, and role."""
    payload = _dev_login_payload("admin", sso_id="USR-ALEX", email="alex@swa.com")
    resp = client.post(DEV_LOGIN_URL, json=payload)
    assert resp.status_code == 200

    data = resp.json()["data"]
    assert data["sso_id"] == "USR-ALEX"
    assert data["email"] == "alex@swa.com"
    assert data["name"] == "Test Admin"
    assert data["role"] == "admin"
    assert "id" in data  # UUID generated server-side
