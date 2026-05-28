from fastapi.testclient import TestClient
from limits.storage import MemoryStorage

from app.data.seed_fixtures import seed
from app.rate_limit import limiter


def _reset_limiter() -> None:
    """Clear all rate-limit counters so tests don't bleed into each other."""
    storage = limiter._storage  # type: ignore[attr-defined]
    if isinstance(storage, MemoryStorage):
        storage.reset()


def test_install_rate_limited_after_20(client: TestClient, db_session) -> None:  # type: ignore[no-untyped-def]
    _reset_limiter()
    seed(db_session)
    for i in range(20):
        r = client.post("/api/installs/policy-brief-drafter", json={"method": "cli"})
        assert r.status_code == 202, f"request {i + 1} expected 202, got {r.status_code}"
    r21 = client.post("/api/installs/policy-brief-drafter", json={"method": "cli"})
    assert r21.status_code == 429
