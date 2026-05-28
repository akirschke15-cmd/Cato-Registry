import respx
from httpx import Response

from app.data.seed_fixtures import seed


@respx.mock
def test_callback_creates_user_and_sets_cookie(client, db_session, monkeypatch) -> None:
    seed(db_session)
    monkeypatch.setenv("GITHUB_CLIENT_ID", "id")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "secret")

    respx.post("https://github.com/login/oauth/access_token").mock(
        return_value=Response(200, json={"access_token": "tok", "token_type": "bearer"})
    )
    respx.get("https://api.github.com/user").mock(
        return_value=Response(
            200, json={"id": 9999, "login": "newcomer", "name": "New Comer", "avatar_url": ""}
        )
    )

    r = client.get("/api/auth/github/callback?code=abc&state=state_value", follow_redirects=False)
    assert r.status_code == 302
    assert "session" in r.cookies


def test_me_returns_user_when_signed_in(client, db_session) -> None:
    seed(db_session)
    from app.auth.session import SessionSerializer
    from app.config import get_settings
    from app.models.user import User

    u = db_session.query(User).filter_by(handle="sgreene").one()
    s = SessionSerializer(get_settings().session_secret)
    client.cookies.set("session", s.serialize({"uid": str(u.id)}))
    r = client.get("/api/auth/me")
    assert r.status_code == 200
    assert r.json()["handle"] == "sgreene"


def test_me_returns_401_when_anonymous(client) -> None:
    r = client.get("/api/auth/me")
    assert r.status_code == 401
