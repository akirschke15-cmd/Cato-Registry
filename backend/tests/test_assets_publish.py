from unittest.mock import AsyncMock, patch

from app.auth.session import SessionSerializer
from app.config import get_settings
from app.data.seed_fixtures import seed
from app.models.user import User


def _sign_in(client, db_session, handle: str = "sgreene") -> None:
    seed(db_session)
    u = db_session.query(User).filter_by(handle=handle).one()
    token = SessionSerializer(get_settings().session_secret).serialize({"uid": str(u.id)})
    client.cookies.set("session", token)


def test_publish_creates_asset(client, db_session) -> None:
    _sign_in(client, db_session)
    r = client.post(
        "/api/assets",
        json={
            "name": "my-new-skill",
            "title": "My New Skill",
            "summary": "Does a thing.",
            "category": "claude_code",
            "type": "skill",
            "tags": ["test"],
            "version": "0.1.0",
            "license": "MIT",
            "language": ["Markdown"],
            "source": "manual",
            "install": {"manual": {"path": ".claude/skills/x.md", "steps": ["a"]}},
        },
    )
    assert r.status_code == 201
    body = r.json()
    assert body["slug"] == "my-new-skill"


def test_publish_requires_auth(client) -> None:
    r = client.post(
        "/api/assets",
        json={
            "name": "x",
            "title": "X",
            "summary": "s",
            "category": "claude_code",
            "type": "skill",
        },
    )
    assert r.status_code == 401


def test_publish_rejects_duplicate_slug(client, db_session) -> None:
    _sign_in(client, db_session)
    r = client.post(
        "/api/assets",
        json={
            "name": "policy-brief-drafter",
            "title": "x",
            "summary": "s",
            "category": "claude_code",
            "type": "skill",
        },
    )
    assert r.status_code == 409


def test_publish_schedules_summary(client, db_session) -> None:
    _sign_in(client, db_session)
    # _write_summary now opens its own session via SessionLocal.  Patch it to return
    # the test's db_session so the background task and the test read the same DB.
    with (
        patch("app.routers.assets.SessionLocal", return_value=db_session),
        patch(
            "app.routers.assets.summarize_asset", new=AsyncMock(return_value="One-line summary.")
        ),
    ):
        r = client.post(
            "/api/assets",
            json={
                "name": "ai-sum-test",
                "title": "T",
                "summary": "S",
                "category": "claude_code",
                "type": "skill",
            },
        )
    assert r.status_code == 201
    # BackgroundTasks runs inline in TestClient — summary should be written by now.
    detail = client.get("/api/assets/ai-sum-test").json()
    assert detail.get("ai_summary") == "One-line summary."


def test_publish_swallows_summary_failure(client, db_session) -> None:
    """A summarize_asset error must not prevent a successful 201 response."""
    _sign_in(client, db_session)
    with (
        patch("app.routers.assets.SessionLocal", return_value=db_session),
        patch(
            "app.routers.assets.summarize_asset",
            new=AsyncMock(side_effect=RuntimeError("api down")),
        ),
    ):
        r = client.post(
            "/api/assets",
            json={
                "name": "fail-sum-asset",
                "title": "Fail Test",
                "summary": "S",
                "category": "claude_code",
                "type": "skill",
            },
        )
    assert r.status_code == 201
    detail = client.get("/api/assets/fail-sum-asset").json()
    # ai_summary must remain null when summarization failed
    assert detail.get("ai_summary") is None
