from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import get_db
from app.main import create_app


@pytest.fixture
def db_session() -> Generator:
    # StaticPool forces all connections to share the same in-memory SQLite database.
    # Without it, each checkout from the pool gets a fresh (empty) connection.
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    # Import all models so their metadata is registered before create_all.
    # Side-effect imports: register model metadata before create_all.
    from app.models import asset as _asset  # noqa: F401
    from app.models.base import Base

    Base.metadata.create_all(bind=engine)
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()
        engine.dispose()


@pytest.fixture
def client(db_session) -> Generator[TestClient, None, None]:
    app = create_app()

    def _override() -> Generator:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override
    yield TestClient(app)
    app.dependency_overrides.clear()
