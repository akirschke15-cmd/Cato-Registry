from __future__ import annotations

from typing import Any

import httpx

from app.config import get_settings

AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
TOKEN_URL = "https://github.com/login/oauth/access_token"
USER_URL = "https://api.github.com/user"


def authorize_url(state: str) -> str:
    s = get_settings()
    qs = "&".join(
        f"{k}={v}"
        for k, v in [
            ("client_id", s.github_client_id),
            ("redirect_uri", s.github_oauth_redirect),
            ("scope", "read:user"),
            ("state", state),
        ]
    )
    return f"{AUTHORIZE_URL}?{qs}"


async def exchange_code(code: str) -> str:
    s = get_settings()
    async with httpx.AsyncClient(timeout=10) as http:
        r = await http.post(
            TOKEN_URL,
            data={
                "client_id": s.github_client_id,
                "client_secret": s.github_client_secret,
                "code": code,
            },
            headers={"Accept": "application/json"},
        )
        r.raise_for_status()
        return str(r.json()["access_token"])


async def fetch_user(access_token: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=10) as http:
        r = await http.get(
            USER_URL,
            headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"},
        )
        r.raise_for_status()
        result: dict[str, Any] = r.json()
        return result
