"""End-to-end smoke tests.

Spins up the real FastAPI application with an in-memory SQLite database seeded
via seed_fixtures.seed(). Each parametrized case hits one read endpoint and
asserts HTTP 200 with a non-empty JSON body.

Run with:  pytest -m e2e tests/e2e -v
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.data.seed_fixtures import seed
from app.db import get_db
from app.main import create_app
from app.models import asset as _asset  # noqa: F401  — registers model metadata
from app.models.base import Base

pytestmark = pytest.mark.e2e


@pytest.fixture(scope="module")
def smoke_client() -> TestClient:  # type: ignore[return]
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    Base.metadata.create_all(bind=engine)

    db = TestingSession()
    seed(db)

    app = create_app()

    def _override() -> TestClient:  # type: ignore[return]
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = _override
    client = TestClient(app)
    yield client  # type: ignore[misc]
    app.dependency_overrides.clear()
    db.close()
    engine.dispose()


READ_ENDPOINTS = [
    "/api/health",
    "/api/meta/types",
    "/api/meta/categories",
    "/api/assets?limit=2",
    "/api/assets/policy-brief-drafter",
    "/api/tags",
    "/api/authors",
    "/api/authors/sgreene",
    "/api/stats/home",
]


@pytest.mark.parametrize("path", READ_ENDPOINTS)
def test_smoke_endpoint(smoke_client: TestClient, path: str) -> None:
    r = smoke_client.get(path)
    assert r.status_code == 200, f"{path} returned {r.status_code}: {r.text[:200]}"
    body = r.json()
    assert body, f"{path} returned empty body"
