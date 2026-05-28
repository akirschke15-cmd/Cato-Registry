from app.auth.session import SessionSerializer
from app.config import get_settings
from app.data.seed_fixtures import seed
from app.models.asset import Asset
from app.models.user import User


def _sign_in_as(client, db_session, handle: str) -> User:
    seed(db_session)
    u = db_session.query(User).filter_by(handle=handle).one()
    token = SessionSerializer(get_settings().session_secret).serialize({"uid": str(u.id)})
    client.cookies.set("session", token)
    return u


def test_update_succeeds_for_owner(client, db_session) -> None:
    _sign_in_as(client, db_session, "sgreene")  # owner of policy-brief-drafter
    r = client.put("/api/assets/policy-brief-drafter", json={"summary": "new summary"})
    assert r.status_code == 200
    assert r.json()["summary"] == "new summary"


def test_update_forbidden_for_non_owner(client, db_session) -> None:
    _sign_in_as(client, db_session, "mtorres")  # not the owner
    r = client.put("/api/assets/policy-brief-drafter", json={"summary": "evil"})
    assert r.status_code == 403


def test_admin_can_update_anyone(client, db_session) -> None:
    _sign_in_as(client, db_session, "arutland")  # admin
    r = client.put("/api/assets/policy-brief-drafter", json={"summary": "admin update"})
    assert r.status_code == 200


def test_delete_succeeds_for_owner(client, db_session) -> None:
    _sign_in_as(client, db_session, "sgreene")
    r = client.delete("/api/assets/policy-brief-drafter")
    assert r.status_code == 204
    assert db_session.query(Asset).filter_by(slug="policy-brief-drafter").one_or_none() is None


def test_delete_forbidden_for_non_owner(client, db_session) -> None:
    _sign_in_as(client, db_session, "mtorres")  # not the owner of policy-brief-drafter
    r = client.delete("/api/assets/policy-brief-drafter")
    assert r.status_code == 403


def test_admin_can_delete_anyone(client, db_session) -> None:
    _sign_in_as(client, db_session, "arutland")  # admin
    r = client.delete("/api/assets/policy-brief-drafter")
    assert r.status_code == 204
    assert db_session.query(Asset).filter_by(slug="policy-brief-drafter").one_or_none() is None
