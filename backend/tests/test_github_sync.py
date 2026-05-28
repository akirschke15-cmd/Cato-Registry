import respx
from httpx import Response

from app.auth.session import SessionSerializer
from app.config import get_settings
from app.data.seed_fixtures import seed
from app.models.user import User


@respx.mock
def test_sync_replaces_readme_and_version(client, db_session) -> None:
    seed(db_session)
    u = db_session.query(User).filter_by(handle="sgreene").one()
    token = SessionSerializer(get_settings().session_secret).serialize({"uid": str(u.id)})
    client.cookies.set("session", token)

    respx.get("https://api.github.com/repos/cato-org/policy-brief-drafter").mock(
        return_value=Response(200, json={"default_branch": "main", "size": 14})
    )
    respx.get("https://api.github.com/repos/cato-org/policy-brief-drafter/contents/README.md").mock(
        return_value=Response(
            200,
            json={
                "encoding": "base64",
                "content": "IyBOZXcgcmVhZG1l",  # base64("# New readme")
            },
        )
    )
    respx.get("https://api.github.com/repos/cato-org/policy-brief-drafter/tags").mock(
        return_value=Response(200, json=[{"name": "v3.0.0"}])
    )

    r = client.post("/api/assets/policy-brief-drafter/sync")
    assert r.status_code == 200
    body = r.json()
    assert body["readme"] == "# New readme"
    assert body["version"] == "3.0.0"
