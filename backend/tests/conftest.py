"""Pytest configuration and shared fixtures for the Waypoint backend test suite.

The models use PostgreSQL-specific column types (UUID, ARRAY, JSONB) that are
not compatible with SQLite. The `test_db` fixture below provides an in-memory
SQLite engine for tests that only use generic SQL types; it intentionally
handles failures gracefully for PostgreSQL-dialect tables that cannot be
represented in SQLite.

Tests requiring full PostgreSQL semantics (ARRAY, JSONB, UUID as native PG
types) should be placed in an integration test module and run against a real
PostgreSQL instance (e.g., via docker-compose in CI).
"""

from collections.abc import Generator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

# Enable DEBUG mode BEFORE importing the app — create_app() validates
# production settings at startup and would reject the insecure JWT default.
from app.config import settings
settings.DEBUG = True

from app.main import app  # noqa: E402 — must be after DEBUG=True


@pytest.fixture
def client() -> TestClient:
    """Return a FastAPI test client bound to the application."""
    return TestClient(app)


@pytest.fixture(scope="session")
def test_db() -> Generator[Session, None, None]:
    """Provide a SQLite in-memory session for lightweight model tests.

    Because the production models use PostgreSQL-specific types (UUID, ARRAY,
    JSONB), creating the full schema on SQLite will fail. This fixture uses a
    best-effort approach so that tables with unsupported type mappings are
    handled gracefully rather than raising an error.

    For full-schema integration tests, run against a PostgreSQL database by
    setting DATABASE_URL in the environment and using the `SessionLocal`
    fixture directly.
    """
    sqlite_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(sqlite_engine, "connect")
    def _enable_fk(dbapi_conn: Any, _: Any) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    # Import Base and register all models on metadata
    from app.db.base import Base  # noqa: PLC0415
    import app.models  # noqa: F401, PLC0415

    try:
        Base.metadata.create_all(bind=sqlite_engine)
    except Exception:
        # PostgreSQL-specific types (UUID, ARRAY, JSONB) are not supported in
        # SQLite. Tests that need actual DB round-trips should use a PostgreSQL
        # integration fixture instead.
        pass

    TestingSession = sessionmaker(
        autocommit=False, autoflush=False, bind=sqlite_engine
    )
    db = TestingSession()

    try:
        yield db
    finally:
        db.close()
        try:
            from app.db.base import Base as _Base  # noqa: PLC0415
            _Base.metadata.drop_all(bind=sqlite_engine)
        except Exception:
            pass
        sqlite_engine.dispose()
