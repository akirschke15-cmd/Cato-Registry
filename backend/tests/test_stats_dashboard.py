import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.auth.session import SessionSerializer
from app.config import get_settings
from app.data.seed_fixtures import seed
from app.models.user import User

_REQUIRED_KEYS = {"top_metrics", "activity", "velocity", "contributors", "top_assets"}
_VELOCITY_BUCKET_KEYS = {"week_start", "publishes", "updates"}
_ACTIVITY_ITEM_KEYS = {"type", "actor", "target_slug", "occurred_at"}


@pytest.fixture
def authed_client(client: TestClient, db_session: Session) -> TestClient:
    """Return a client cookie-authed as arutland (ADMIN)."""
    seed(db_session)
    u = db_session.query(User).filter_by(handle="arutland").one()
    client.cookies.set(
        "session",
        SessionSerializer(get_settings().session_secret).serialize({"uid": str(u.id)}),
    )
    return client


def test_dashboard_requires_auth(client: TestClient) -> None:
    r = client.get("/api/stats/dashboard")
    assert r.status_code == 401


def test_dashboard_payload_shape(authed_client: TestClient) -> None:
    r = authed_client.get("/api/stats/dashboard")
    body = r.json()
    assert r.status_code == 200
    assert set(body.keys()) >= _REQUIRED_KEYS
    assert isinstance(body["top_metrics"], list)


def test_velocity_has_12_buckets(authed_client: TestClient) -> None:
    r = authed_client.get("/api/stats/dashboard")
    assert r.status_code == 200
    velocity = r.json()["velocity"]
    assert len(velocity) == 12
    for bucket in velocity:
        assert set(bucket.keys()) >= _VELOCITY_BUCKET_KEYS
        assert isinstance(bucket["publishes"], int)
        assert isinstance(bucket["updates"], int)
    # All seed assets are created now, so the current week bucket should be non-empty.
    current_week_publishes = sum(b["publishes"] for b in velocity)
    assert current_week_publishes == 24  # 24 seed assets all created this week


def test_activity_has_recent_assets(authed_client: TestClient) -> None:
    r = authed_client.get("/api/stats/dashboard")
    assert r.status_code == 200
    activity = r.json()["activity"]
    assert len(activity) > 0
    for item in activity:
        assert set(item.keys()) >= _ACTIVITY_ITEM_KEYS
        assert item["type"] in ("publish", "update")
    # All seed assets have updated_at == created_at, so all events are "publish".
    assert all(item["type"] == "publish" for item in activity)
