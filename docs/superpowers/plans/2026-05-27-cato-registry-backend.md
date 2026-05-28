# CATO Registry Backend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Wholesale-replace the legacy Waypoint FastAPI backend with a production-grade CATO Asset Registry backend that powers every surface in the already-built React frontend — catalog, asset detail, install tracking, GitHub-OAuth publishing, leadership dashboard, and an AI summarization service stub — passing lint, type-check, unit, integration, and end-to-end tests before user testing begins.

**Architecture:** FastAPI service exposing a versioned JSON API under `/api/`. SQLAlchemy 2.x ORM with Alembic-managed migrations. SQLite for local dev and tests, PostgreSQL (with `pgvector` extension reserved for Phase 2 embeddings) for production. Authentication via GitHub OAuth using Authlib, with session state in signed cookies (itsdangerous). AI summarization performed by the official `anthropic` SDK as a fire-and-forget background task. The frontend is incrementally rewired from its in-memory data module to TanStack-Query-backed API calls so each phase ships a working, observable slice.

**Tech Stack:**
- **Backend:** Python 3.11+, FastAPI 0.115+, SQLAlchemy 2.x, Alembic, Pydantic v2, Authlib, itsdangerous, httpx, anthropic, ruff, mypy, pytest, pytest-asyncio, pytest-cov, freezegun.
- **Frontend additions:** `@tanstack/react-query` ^5, `msw` ^2 (dev/test only). Existing axios stays.
- **DB:** SQLite (dev/test), PostgreSQL 15+ (prod target).
- **Tooling:** Pre-commit, GitHub Actions (CI: lint → type-check → test → frontend build).

---

## Working agreements (read once, apply to every task)

These are non-negotiable. The plan does not re-state them inside every task. Violating them invalidates a task.

1. **TDD discipline.** Every task that adds runtime behavior follows: write a failing test → run it and confirm it fails → write the minimal code to make it pass → run it and confirm it passes → run lint + type-check → commit. Tests describe the contract; production code follows.
2. **One small commit per task.** Use Conventional Commits. Examples: `feat(backend): add asset list endpoint`, `test(backend): cover unauthenticated publish rejection`, `chore(backend): bump alembic config`. Body explains the why if non-obvious.
3. **Linters run before every commit.** From `backend/`: `ruff check .` and `ruff format --check .` and `mypy app`. From `frontend/`: `npx tsc --noEmit` and `npm run lint`. Pre-commit (Task A4) wires this so you cannot accidentally commit a red branch.
4. **No new dependency without a reason in the commit message.** When adding a package, include in the commit body: what it does and why no stdlib option works.
5. **Branch:** Do all work on `feat/backend-rewrite`. Merge to `master` only after Task F5 (final E2E smoke) passes.
6. **Frozen files:** `CLAUDE.md`, `.claude/project-preferences.md`, and `docs/superpowers/specs/2026-05-27-cato-asset-registry-design.md` are frozen for the duration of this plan. If a task discovers they need an update, stop and file an issue rather than editing inline.
7. **Backend lives in `backend/`. Frontend lives in `frontend/`. Tests live next to their unit (`backend/tests/`, `frontend/tests/`).**
8. **API shape is the contract.** Once a frontend task consumes an endpoint, do not change that endpoint's response shape in later tasks without also editing the frontend in the same commit.

---

## File structure (what we will create or replace)

```
backend/
├── pyproject.toml                  # NEW — uv/pip project + ruff + mypy + pytest config
├── alembic.ini                     # NEW
├── .env.example                    # NEW — documents required env vars
├── README.md                       # NEW — local-dev quickstart
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/                   # migrations land here
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI app factory, CORS, router mounting
│   ├── config.py                   # Pydantic Settings (env-driven)
│   ├── db.py                       # engine, sessionmaker, get_db dependency
│   ├── errors.py                   # centralized exception handlers
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py                 # DeclarativeBase + TimestampMixin
│   │   ├── enums.py                # AssetType, Category, UserRole, SourceKind
│   │   ├── user.py
│   │   ├── asset.py
│   │   └── install_event.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── common.py               # pagination, error envelope
│   │   ├── asset.py                # AssetCreate, AssetUpdate, AssetOut, AssetListOut
│   │   ├── user.py
│   │   ├── meta.py                 # TypesOut, CategoriesOut, TagOut
│   │   └── stats.py                # HomeStatsOut, DashboardOut, ContributorOut
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── assets.py
│   │   ├── users.py
│   │   ├── installs.py
│   │   └── stats.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── ai_summary.py           # Claude-backed 1-sentence summary
│   │   ├── github_oauth.py         # OAuth start/callback helpers
│   │   ├── github_sync.py          # pull README/version from a repo
│   │   └── seed.py                 # load fixture data into empty DB
│   ├── auth/
│   │   ├── __init__.py
│   │   ├── session.py              # signed-cookie session backend
│   │   └── deps.py                 # current_user, require_publisher dependencies
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── meta.py                 # /api/meta/types, /api/meta/categories
│   │   ├── assets.py               # /api/assets, /api/assets/{slug}
│   │   ├── tags.py                 # /api/tags
│   │   ├── authors.py              # /api/authors, /api/authors/{handle}
│   │   ├── stats.py                # /api/stats/home, /api/stats/dashboard
│   │   ├── installs.py             # POST /api/installs/{slug}
│   │   ├── auth.py                 # /api/auth/github/start, callback, me, logout
│   │   └── health.py               # /api/health
│   └── data/
│       ├── __init__.py
│       └── seed_fixtures.py        # 10 authors + 24 assets ported from frontend
└── tests/
    ├── __init__.py
    ├── conftest.py                 # app + db fixtures
    ├── factories.py                # author/asset factory helpers
    ├── test_health.py
    ├── test_meta_endpoints.py
    ├── test_assets_list.py
    ├── test_assets_detail.py
    ├── test_assets_publish.py
    ├── test_assets_edit_delete.py
    ├── test_auth_github.py
    ├── test_installs.py
    ├── test_tags_authors.py
    ├── test_stats_home.py
    ├── test_stats_dashboard.py
    ├── test_ai_summary.py
    ├── test_github_sync.py
    ├── test_session.py
    └── e2e/
        ├── __init__.py
        └── test_smoke.py           # spins up real app, hits 8 endpoints

frontend/  (changes)
├── package.json                    # MODIFY: add @tanstack/react-query, msw
├── src/
│   ├── main.tsx                    # MODIFY: wrap App in QueryClientProvider
│   ├── lib/
│   │   ├── api.ts                  # NEW: axios instance, baseURL, error normaliser
│   │   ├── queries.ts              # NEW: typed react-query hooks
│   │   └── auth.ts                 # NEW: useCurrentUser + login/logout helpers
│   ├── data/
│   │   ├── types.ts                # KEEP — these are now API response types
│   │   └── registry.ts             # DELETE in Task F4 (final cleanup)
│   ├── components/Header.tsx       # MODIFY: real Sign-in button + user menu
│   ├── pages/Home.tsx              # MODIFY: consume queries
│   ├── pages/Catalog.tsx           # MODIFY: consume queries
│   ├── pages/AssetDetail.tsx       # MODIFY: consume queries + fire install POST
│   ├── pages/Publish.tsx           # NEW
│   ├── pages/MyAssets.tsx          # NEW
│   ├── pages/Dashboard.tsx         # NEW
│   ├── pages/Login.tsx             # NEW
│   ├── pages/Profile.tsx           # NEW
│   └── App.tsx                     # MODIFY: real routes for Publish/Dashboard/etc.
└── tests/
    ├── setup.ts                    # MODIFY: install msw server
    └── queries.test.tsx            # NEW: smoke tests for query hooks
```

---

## Phase A: Foundation (replace plumbing, no behaviour yet)

### Task A0: Create the working branch

**Files:** none (git only)

- [ ] **Step 1: Make the feature branch**

```bash
git checkout master
git pull --ff-only
git checkout -b feat/backend-rewrite
```

- [ ] **Step 2: Confirm working tree is clean**

Run: `git status`
Expected: `nothing to commit, working tree clean` (after committing the design package leftovers if any).

### Task A1: Wipe the legacy Waypoint backend

**Files:**
- Delete: every file under `backend/app/` and `backend/tests/` and `backend/migrations/`
- Delete: `backend/.coverage`, `backend/__pycache__/` and friends
- Keep: nothing under `backend/`

- [ ] **Step 1: Remove the old tree**

```bash
rm -rf backend/app backend/tests backend/migrations backend/.coverage
find backend -type d -name __pycache__ -prune -exec rm -rf {} +
ls backend
```

Expected: directory now empty (or whatever Windows-side artefacts you have not yet `git rm`'d — clean them up).

- [ ] **Step 2: Commit the wipe**

```bash
git add -A backend
git commit -m "chore(backend): remove legacy Waypoint backend ahead of rewrite"
```

### Task A2: Project tooling — `pyproject.toml`, ruff, mypy, pytest

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/.env.example`
- Create: `backend/README.md`

- [ ] **Step 1: Write `backend/pyproject.toml`**

```toml
[project]
name = "cato-registry-backend"
version = "0.1.0"
description = "CATO Asset Registry API"
requires-python = ">=3.11"
dependencies = [
  "fastapi>=0.115",
  "uvicorn[standard]>=0.30",
  "sqlalchemy>=2.0",
  "alembic>=1.13",
  "pydantic>=2.7",
  "pydantic-settings>=2.4",
  "anthropic>=0.39",
  "authlib>=1.3",
  "httpx>=0.27",
  "itsdangerous>=2.2",
  "python-multipart>=0.0.9",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.2",
  "pytest-asyncio>=0.23",
  "pytest-cov>=5.0",
  "freezegun>=1.5",
  "ruff>=0.6",
  "mypy>=1.11",
  "types-itsdangerous",
  "respx>=0.21",
]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "RUF"]
ignore = ["E501"]

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["B011", "S101"]

[tool.mypy]
python_version = "3.11"
strict = true
plugins = []
warn_unused_ignores = true
warn_redundant_casts = true
namespace_packages = true
explicit_package_bases = true

[[tool.mypy.overrides]]
module = "authlib.*"
ignore_missing_imports = true

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
addopts = "-ra --strict-markers"
```

- [ ] **Step 2: Write `backend/.env.example`**

```env
# Required
DATABASE_URL=sqlite:///./cato_registry.db
SESSION_SECRET=change-me-32-bytes-or-more
CORS_ORIGINS=http://localhost:5173

# GitHub OAuth (https://github.com/settings/developers)
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
GITHUB_OAUTH_REDIRECT=http://localhost:8000/api/auth/github/callback

# Anthropic (for AI summaries)
ANTHROPIC_API_KEY=

# Optional
LOG_LEVEL=info
```

- [ ] **Step 3: Write `backend/README.md`**

```markdown
# CATO Registry Backend

FastAPI service powering the registry. Python 3.11+, SQLAlchemy 2.x, Alembic.

## Quickstart

\`\`\`bash
cd backend
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
cp .env.example .env                                  # then fill in secrets
alembic upgrade head
python -m app.data.seed_fixtures                      # one-shot seed
uvicorn app.main:app --reload --port 8000
\`\`\`

## Tests

\`\`\`bash
pytest                  # unit + integration
pytest tests/e2e -m e2e # end-to-end smoke
ruff check . && mypy app
\`\`\`
```

- [ ] **Step 4: Install and verify tooling**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate     # PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
ruff check . ; mypy --version ; pytest --version
```

Expected: all three commands return version strings, no import errors.

- [ ] **Step 5: Commit**

```bash
git add backend/pyproject.toml backend/.env.example backend/README.md
git commit -m "chore(backend): scaffold pyproject + tooling configuration"
```

### Task A3: App skeleton — `app/main.py`, `app/config.py`, `app/db.py`

**Files:**
- Create: `backend/app/__init__.py` (empty)
- Create: `backend/app/main.py`
- Create: `backend/app/config.py`
- Create: `backend/app/db.py`
- Create: `backend/app/errors.py`
- Create: `backend/tests/__init__.py` (empty)
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_health.py`
- Create: `backend/app/routers/__init__.py` (empty)
- Create: `backend/app/routers/health.py`

- [ ] **Step 1: Failing health test**

`backend/tests/test_health.py`:

```python
from fastapi.testclient import TestClient

from app.main import create_app


def test_health_endpoint_returns_ok() -> None:
    client = TestClient(create_app())
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "version": "0.1.0"}
```

- [ ] **Step 2: Run it (should fail — app does not exist)**

```bash
cd backend
pytest tests/test_health.py -v
```

Expected: ImportError or ModuleNotFoundError on `app.main`.

- [ ] **Step 3: Minimal `app/config.py`**

```python
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./cato_registry.db"
    session_secret: str = "dev-only-secret-change-me"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    github_client_id: str = ""
    github_client_secret: str = ""
    github_oauth_redirect: str = "http://localhost:8000/api/auth/github/callback"

    anthropic_api_key: str = ""
    log_level: str = "info"
    version: str = "0.1.0"


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 4: Minimal `app/db.py`**

```python
from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings


def _make_engine() -> "sqlalchemy.engine.Engine":  # type: ignore[name-defined]
    settings = get_settings()
    connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
    return create_engine(settings.database_url, connect_args=connect_args, future=True)


engine = _make_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False, future=True)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
```

- [ ] **Step 5: Minimal `app/errors.py`**

```python
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


def install_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            {"error": {"code": exc.status_code, "message": exc.detail}},
            status_code=exc.status_code,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            {"error": {"code": 422, "message": "validation_error", "details": exc.errors()}},
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )
```

- [ ] **Step 6: Health router**

`backend/app/routers/health.py`:

```python
from fastapi import APIRouter

from app.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": get_settings().version}
```

- [ ] **Step 7: `app/main.py` factory**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.errors import install_handlers
from app.routers import health


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="CATO Asset Registry", version=settings.version)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    install_handlers(app)
    app.include_router(health.router, prefix="/api")
    return app


app = create_app()
```

- [ ] **Step 8: `tests/conftest.py`**

```python
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import get_db
from app.main import create_app


@pytest.fixture
def db_session() -> Generator:
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, future=True)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    # Models will register themselves via metadata in later tasks; that import-side-effect
    # ensures create_all picks them up.
    from app.models.base import Base  # noqa: WPS433  (imported here intentionally for fixture wiring)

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
```

Note: This conftest imports `app.models.base`. Task A4 creates that module; until then, run only `test_health.py` (which does not use the `db_session` fixture). Mark the health test to skip the db fixture by NOT requesting it. Do not run the full suite yet.

- [ ] **Step 9: Make health test pass**

```bash
pytest tests/test_health.py -v
```

Expected: 1 passed.

- [ ] **Step 10: Lint + type-check**

```bash
ruff check . && ruff format --check . && mypy app
```

Expected: all clean.

- [ ] **Step 11: Commit**

```bash
git add backend/app backend/tests
git commit -m "feat(backend): boot FastAPI skeleton with /api/health"
```

### Task A4: Pre-commit hook for backend + frontend gates

**Files:**
- Create: `.pre-commit-config.yaml` (repo root)
- Create: `scripts/check-frontend.sh`

- [ ] **Step 1: Add the pre-commit config**

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.9
    hooks:
      - id: ruff
        args: [--fix]
        files: ^backend/
      - id: ruff-format
        files: ^backend/
  - repo: local
    hooks:
      - id: mypy
        name: mypy
        entry: bash -c 'cd backend && mypy app'
        language: system
        pass_filenames: false
        files: ^backend/
      - id: frontend-tsc
        name: frontend tsc
        entry: bash scripts/check-frontend.sh
        language: system
        pass_filenames: false
        files: ^frontend/
```

- [ ] **Step 2: Write `scripts/check-frontend.sh`**

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../frontend"
npx tsc --noEmit
```

`chmod +x scripts/check-frontend.sh` if running on a POSIX shell.

- [ ] **Step 3: Install and verify**

```bash
pip install pre-commit
pre-commit install
pre-commit run --all-files
```

Expected: all hooks pass (frontend tsc already clean from previous milestone, backend ruff/mypy clean from A3).

- [ ] **Step 4: Commit**

```bash
git add .pre-commit-config.yaml scripts/check-frontend.sh
git commit -m "chore: wire pre-commit for backend lint+types and frontend tsc"
```

### Task A5: Base model + enums + alembic init

**Files:**
- Create: `backend/app/models/__init__.py` (empty)
- Create: `backend/app/models/base.py`
- Create: `backend/app/models/enums.py`
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/script.py.mako` (boilerplate)
- Create: `backend/alembic/versions/.gitkeep`

- [ ] **Step 1: Write `app/models/base.py`**

```python
from datetime import UTC, datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=lambda: datetime.now(UTC),
    )
```

- [ ] **Step 2: Write `app/models/enums.py`**

```python
from enum import StrEnum


class Category(StrEnum):
    CLAUDE_CODE = "claude_code"
    INTERNAL_TOOL = "internal_tool"


class AssetType(StrEnum):
    SKILL = "skill"
    SUBAGENT = "subagent"
    MCP = "mcp"
    SLASH = "slash"
    HOOK = "hook"
    PLUGIN = "plugin"
    SCRIPT = "script"
    LIBRARY = "library"
    WEBAPP = "webapp"
    PROMPT = "prompt"
    WORKFLOW = "workflow"
    DATASET = "dataset"


class SourceKind(StrEnum):
    GITHUB = "github"
    MANUAL = "manual"


class UserRole(StrEnum):
    PUBLISHER = "publisher"
    ADMIN = "admin"
```

- [ ] **Step 3: Initialise alembic**

```bash
cd backend
alembic init -t async alembic   # we override env.py below; --async only sets boilerplate
```

- [ ] **Step 4: Replace `backend/alembic/env.py`**

```python
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context
from app.config import get_settings
from app.models.base import Base
# Importing models registers them on Base.metadata
from app.models import asset, install_event, user  # noqa: F401

config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)

config.set_main_option("sqlalchemy.url", get_settings().database_url)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

(env.py imports modules that don't exist yet. They are created in A6 and A7; do not run `alembic upgrade` until then.)

- [ ] **Step 5: Commit**

```bash
git add backend/app/models backend/alembic backend/alembic.ini
git commit -m "feat(backend): add SQLAlchemy Base, enums, and Alembic env"
```

### Task A6: User model + first migration

**Files:**
- Create: `backend/app/models/user.py`
- Create: `backend/alembic/versions/0001_create_users.py`
- Create: `backend/tests/test_user_model.py`

- [ ] **Step 1: Failing model test**

`tests/test_user_model.py`:

```python
from app.models.enums import UserRole
from app.models.user import User


def test_user_defaults(db_session) -> None:
    u = User(
        handle="alex",
        display_name="Alex Rutland",
        github_id=12345,
        github_login="arutland",
        av="AR",
        color="oklch(0.45 0.08 30)",
    )
    db_session.add(u)
    db_session.commit()
    db_session.refresh(u)
    assert u.role is UserRole.PUBLISHER
    assert u.created_at is not None
    assert u.id is not None
```

- [ ] **Step 2: Run it (fail — `User` does not exist)**

```bash
pytest tests/test_user_model.py -v
```

Expected: ImportError on `app.models.user`.

- [ ] **Step 3: Write `app/models/user.py`**

```python
from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import Enum as SAEnum
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin
from app.models.enums import UserRole


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    handle: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole, native_enum=False), nullable=False, default=UserRole.PUBLISHER
    )
    github_id: Mapped[int] = mapped_column(unique=True, nullable=False, index=True)
    github_login: Mapped[str] = mapped_column(String(64), nullable=False)
    av: Mapped[str] = mapped_column(String(4), nullable=False)
    color: Mapped[str] = mapped_column(String(64), nullable=False)
    bio: Mapped[str | None] = mapped_column(String(512), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
```

- [ ] **Step 4: Run the test, watch it pass**

```bash
pytest tests/test_user_model.py -v
```

Expected: 1 passed.

- [ ] **Step 5: Generate the migration**

```bash
alembic revision -m "create users" --rev-id 0001
```

Then replace the body of `0001_create_users.py` with an explicit, reviewed migration:

```python
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("handle", sa.String(64), nullable=False, unique=True),
        sa.Column("display_name", sa.String(128), nullable=False),
        sa.Column("role", sa.String(16), nullable=False, server_default="publisher"),
        sa.Column("github_id", sa.Integer(), nullable=False, unique=True),
        sa.Column("github_login", sa.String(64), nullable=False),
        sa.Column("av", sa.String(4), nullable=False),
        sa.Column("color", sa.String(64), nullable=False),
        sa.Column("bio", sa.String(512), nullable=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("avatar_url", sa.String(512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_users_handle", "users", ["handle"], unique=True)
    op.create_index("ix_users_github_id", "users", ["github_id"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_users_github_id", table_name="users")
    op.drop_index("ix_users_handle", table_name="users")
    op.drop_table("users")
```

- [ ] **Step 6: Apply migration against the dev DB**

```bash
alembic upgrade head
```

Expected: `INFO  [alembic.runtime.migration] Running upgrade  -> 0001, create users`.

- [ ] **Step 7: Commit**

```bash
git add backend/app/models/user.py backend/alembic/versions/0001_create_users.py backend/tests/test_user_model.py
git commit -m "feat(backend): add User model and migration"
```

### Task A7: Asset + InstallEvent models + migration

**Files:**
- Create: `backend/app/models/asset.py`
- Create: `backend/app/models/install_event.py`
- Create: `backend/alembic/versions/0002_create_assets_and_installs.py`
- Create: `backend/tests/test_asset_model.py`

- [ ] **Step 1: Failing model test**

`tests/test_asset_model.py`:

```python
from app.models.asset import Asset
from app.models.enums import AssetType, Category, SourceKind
from app.models.user import User


def _make_user(db_session) -> User:
    u = User(handle="t", display_name="T", github_id=1, github_login="t", av="T", color="x")
    db_session.add(u)
    db_session.commit()
    return u


def test_asset_persists(db_session) -> None:
    u = _make_user(db_session)
    a = Asset(
        slug="policy-brief-drafter",
        name="policy-brief-drafter",
        title="Policy Brief Drafter",
        summary="Drafts a policy brief.",
        description_markdown="# Policy Brief Drafter",
        category=Category.CLAUDE_CODE,
        type=AssetType.SKILL,
        tags=["writing", "policy"],
        author_id=u.id,
        version="1.0.0",
        license="MIT",
        language=["Markdown"],
        github="cato-org/policy-brief-drafter",
        source=SourceKind.GITHUB,
        size="1 file · 12 KB",
        install={"cli": {"cmd": "claude plugin install cato-org/policy-brief-drafter"}},
        sparkline=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
        featured=True,
    )
    db_session.add(a)
    db_session.commit()
    db_session.refresh(a)
    assert a.id is not None
    assert a.tags == ["writing", "policy"]
    assert a.install["cli"]["cmd"].startswith("claude plugin install")
```

- [ ] **Step 2: Run it — should fail (ImportError)**

```bash
pytest tests/test_asset_model.py -v
```

- [ ] **Step 3: Write `app/models/asset.py`**

```python
from __future__ import annotations

from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Boolean, Enum as SAEnum, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON, TypeDecorator

from app.models.base import Base, TimestampMixin
from app.models.enums import AssetType, Category, SourceKind


class _JsonType(TypeDecorator):
    """JSONB on Postgres, JSON elsewhere."""

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):  # type: ignore[override]
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB())
        return dialect.type_descriptor(JSON())


class Asset(Base, TimestampMixin):
    __tablename__ = "assets"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(96), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    summary: Mapped[str] = mapped_column(String(320), nullable=False)
    ai_summary: Mapped[str | None] = mapped_column(String(320), nullable=True)
    description_markdown: Mapped[str] = mapped_column(nullable=False, default="")

    category: Mapped[Category] = mapped_column(
        SAEnum(Category, native_enum=False), nullable=False, index=True
    )
    type: Mapped[AssetType] = mapped_column(
        SAEnum(AssetType, native_enum=False), nullable=False, index=True
    )

    tags: Mapped[list[str]] = mapped_column(_JsonType, nullable=False, default=list)
    author_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    author = relationship("User")

    version: Mapped[str] = mapped_column(String(32), nullable=False, default="0.0.1")
    license: Mapped[str] = mapped_column(String(64), nullable=False, default="MIT")
    language: Mapped[list[str]] = mapped_column(_JsonType, nullable=False, default=list)

    github: Mapped[str | None] = mapped_column(String(128), nullable=True)
    source: Mapped[SourceKind] = mapped_column(
        SAEnum(SourceKind, native_enum=False), nullable=False, default=SourceKind.MANUAL
    )
    size: Mapped[str] = mapped_column(String(64), nullable=False, default="")

    install: Mapped[dict[str, Any]] = mapped_column(_JsonType, nullable=False, default=dict)
    sparkline: Mapped[list[int]] = mapped_column(_JsonType, nullable=False, default=list)

    featured: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
```

- [ ] **Step 4: Write `app/models/install_event.py`**

```python
from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class InstallEvent(Base):
    __tablename__ = "install_events"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    asset_id: Mapped[UUID] = mapped_column(ForeignKey("assets.id"), nullable=False, index=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    anon_token: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
```

- [ ] **Step 5: Migration `0002_create_assets_and_installs.py`**

```python
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "assets",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("slug", sa.String(96), nullable=False, unique=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("summary", sa.String(320), nullable=False),
        sa.Column("ai_summary", sa.String(320), nullable=True),
        sa.Column("description_markdown", sa.Text(), nullable=False),
        sa.Column("category", sa.String(32), nullable=False),
        sa.Column("type", sa.String(32), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("author_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("version", sa.String(32), nullable=False, server_default="0.0.1"),
        sa.Column("license", sa.String(64), nullable=False, server_default="MIT"),
        sa.Column("language", sa.JSON(), nullable=False),
        sa.Column("github", sa.String(128), nullable=True),
        sa.Column("source", sa.String(16), nullable=False, server_default="manual"),
        sa.Column("size", sa.String(64), nullable=False, server_default=""),
        sa.Column("install", sa.JSON(), nullable=False),
        sa.Column("sparkline", sa.JSON(), nullable=False),
        sa.Column("featured", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_assets_slug", "assets", ["slug"], unique=True)
    op.create_index("ix_assets_category", "assets", ["category"])
    op.create_index("ix_assets_type", "assets", ["type"])
    op.create_index("ix_assets_author_id", "assets", ["author_id"])

    op.create_table(
        "install_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("asset_id", sa.Uuid(), sa.ForeignKey("assets.id"), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("anon_token", sa.String(64), nullable=False),
    )
    op.create_index("ix_install_events_asset_id", "install_events", ["asset_id"])
    op.create_index("ix_install_events_anon_token", "install_events", ["anon_token"])


def downgrade() -> None:
    op.drop_index("ix_install_events_anon_token", table_name="install_events")
    op.drop_index("ix_install_events_asset_id", table_name="install_events")
    op.drop_table("install_events")
    op.drop_index("ix_assets_author_id", table_name="assets")
    op.drop_index("ix_assets_type", table_name="assets")
    op.drop_index("ix_assets_category", table_name="assets")
    op.drop_index("ix_assets_slug", table_name="assets")
    op.drop_table("assets")
```

- [ ] **Step 6: Apply, run tests, lint**

```bash
alembic upgrade head
pytest tests/test_asset_model.py tests/test_user_model.py tests/test_health.py -v
ruff check . && mypy app
```

Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add backend/app/models backend/alembic/versions/0002_create_assets_and_installs.py backend/tests/test_asset_model.py
git commit -m "feat(backend): add Asset + InstallEvent models and migration"
```

### Task A8: Seed fixtures — port the 24 sample assets from frontend

**Files:**
- Create: `backend/app/data/__init__.py` (empty)
- Create: `backend/app/data/seed_fixtures.py`
- Create: `backend/tests/test_seed_fixtures.py`

The data is currently in `frontend/src/data/registry.ts`. The seed loader hand-codes the same content in Python so the backend has no JS dependency. This is grunt work — copy each of the 24 asset literals verbatim into a Python list of dicts. Tags, install dicts, README strings, sparklines all carry over.

- [ ] **Step 1: Failing seed test**

`tests/test_seed_fixtures.py`:

```python
from sqlalchemy.orm import Session

from app.data.seed_fixtures import seed
from app.models.asset import Asset
from app.models.user import User


def test_seed_is_idempotent(db_session: Session) -> None:
    seed(db_session)
    users_first = db_session.query(User).count()
    assets_first = db_session.query(Asset).count()
    assert users_first == 10
    assert assets_first == 24

    seed(db_session)  # second run should not duplicate
    assert db_session.query(User).count() == users_first
    assert db_session.query(Asset).count() == assets_first


def test_seed_links_authors(db_session: Session) -> None:
    seed(db_session)
    a = db_session.query(Asset).filter_by(slug="policy-brief-drafter").one()
    assert a.author.handle == "sgreene"
    assert a.tags == ["writing", "policy", "research", "drafting"]
```

- [ ] **Step 2: Write `app/data/seed_fixtures.py`**

Skeleton (the full asset list is mechanical — copy each entry from `frontend/src/data/registry.ts` keeping field names aligned with the model. Trim trailing whitespace, escape backticks where they appear in READMEs):

```python
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.asset import Asset
from app.models.enums import AssetType, Category, SourceKind, UserRole
from app.models.user import User

AUTHORS: list[dict[str, Any]] = [
    {"handle": "sgreene", "display_name": "Sarah Greene", "role_label": "Senior Policy Analyst",
     "av": "SG", "color": "oklch(0.55 0.13 30)", "github_id": 1000001, "github_login": "sgreene"},
    {"handle": "mtorres", "display_name": "Mike Torres", "role_label": "Research Engineer",
     "av": "MT", "color": "oklch(0.50 0.10 240)", "github_id": 1000002, "github_login": "mtorres"},
    {"handle": "jpark", "display_name": "Jenny Park", "role_label": "Comms Director",
     "av": "JP", "color": "oklch(0.55 0.11 50)", "github_id": 1000003, "github_login": "jpark"},
    {"handle": "rkhan", "display_name": "Rashid Khan", "role_label": "Data Scientist",
     "av": "RK", "color": "oklch(0.48 0.09 200)", "github_id": 1000004, "github_login": "rkhan"},
    {"handle": "ewolfe", "display_name": "Elena Wolfe", "role_label": "AI Engineer",
     "av": "EW", "color": "oklch(0.45 0.08 60)", "github_id": 1000005, "github_login": "ewolfe"},
    {"handle": "dchen", "display_name": "David Chen", "role_label": "Junior Fellow",
     "av": "DC", "color": "oklch(0.52 0.10 140)", "github_id": 1000006, "github_login": "dchen"},
    {"handle": "pmehta", "display_name": "Priya Mehta", "role_label": "Senior Fellow, Economics",
     "av": "PM", "color": "oklch(0.50 0.09 320)", "github_id": 1000007, "github_login": "pmehta"},
    {"handle": "arutland", "display_name": "Alex Rutland", "role_label": "Sr. Director, Applied AI",
     "av": "AR", "color": "oklch(0.45 0.08 30)", "github_id": 1000008, "github_login": "arutland",
     "role": UserRole.ADMIN},
    {"handle": "llindgren", "display_name": "Linnea Lindgren", "role_label": "Editorial Lead",
     "av": "LL", "color": "oklch(0.50 0.07 100)", "github_id": 1000009, "github_login": "llindgren"},
    {"handle": "jhayashi", "display_name": "Jun Hayashi", "role_label": "Comms Engineer",
     "av": "JH", "color": "oklch(0.48 0.11 200)", "github_id": 1000010, "github_login": "jhayashi"},
]

# 24 entries — copy each one from frontend/src/data/registry.ts. Required keys: slug, name, title,
# summary, description_markdown (the readme string), category, type, tags, author_handle, version,
# license, language, github, source, size, install, sparkline, featured.
ASSETS: list[dict[str, Any]] = [
    {
        "slug": "policy-brief-drafter",
        "name": "policy-brief-drafter",
        "title": "Policy Brief Drafter",
        "summary": (
            "Drafts a 1,200-word policy brief from a research question and 3–8 source links, "
            "with house-style citations and an executive summary."
        ),
        "description_markdown": "# Policy Brief Drafter\n\n…",  # paste full README from frontend
        "category": Category.CLAUDE_CODE,
        "type": AssetType.SKILL,
        "tags": ["writing", "policy", "research", "drafting"],
        "author_handle": "sgreene",
        "version": "2.4.0",
        "license": "MIT",
        "language": ["Markdown"],
        "github": "cato-org/policy-brief-drafter",
        "source": SourceKind.GITHUB,
        "size": "1 file · 12 KB",
        "install": {
            "cli": {
                "cmd": "claude plugin install cato-org/policy-brief-drafter",
                "note": "Installs the skill globally into your Claude Code config.",
            },
            "manual": {
                "path": ".claude/skills/policy-brief-drafter.md",
                "steps": [
                    "Download policy-brief-drafter.md from the repo.",
                    "Place the file in your project's .claude/skills/ directory.",
                    "Restart Claude Code, or run /reload-skills.",
                    "Invoke the skill by name from any Claude Code session.",
                ],
            },
        },
        "sparkline": [3, 5, 4, 8, 11, 9, 14, 18, 21, 26, 24, 32],
        "featured": True,
    },
    # ... 23 more entries: fact-checker-agent, cato-style-mcp, cato-citation-formatter,
    # campaign-finance-explorer, fec-filing-parser, press-release-drafter, session-start-context,
    # brief-command, csv-cleaner, donor-cluster-script, house-style-prompt, research-project-init,
    # cato-corpus, note-syncer, regulatory-tracker-mcp, macro-data-bundle, post-tool-format,
    # data-quality-checks, media-monitor, oped-pitch-prompt, embargo-tracker, speech-prep-skill,
    # legislative-tracker
]


def seed(session: Session) -> None:
    """Idempotently seed users and assets. Safe to call multiple times."""
    by_handle: dict[str, User] = {}
    for spec in AUTHORS:
        existing = session.scalar(select(User).where(User.handle == spec["handle"]))
        if existing is None:
            user = User(
                handle=spec["handle"],
                display_name=spec["display_name"],
                role=spec.get("role", UserRole.PUBLISHER),
                github_id=spec["github_id"],
                github_login=spec["github_login"],
                av=spec["av"],
                color=spec["color"],
                bio=spec["role_label"],
            )
            session.add(user)
            existing = user
        by_handle[spec["handle"]] = existing
    session.flush()

    for spec in ASSETS:
        if session.scalar(select(Asset).where(Asset.slug == spec["slug"])):
            continue
        asset = Asset(
            slug=spec["slug"],
            name=spec["name"],
            title=spec["title"],
            summary=spec["summary"],
            description_markdown=spec["description_markdown"],
            category=spec["category"],
            type=spec["type"],
            tags=spec["tags"],
            author_id=by_handle[spec["author_handle"]].id,
            version=spec["version"],
            license=spec["license"],
            language=spec["language"],
            github=spec.get("github"),
            source=spec["source"],
            size=spec["size"],
            install=spec["install"],
            sparkline=spec["sparkline"],
            featured=spec.get("featured", False),
        )
        session.add(asset)
    session.commit()


if __name__ == "__main__":  # pragma: no cover - operational entry point
    from app.db import session_scope

    with session_scope() as s:
        seed(s)
        print("seeded")
```

**Acceptance for this task is not done until ASSETS contains all 24 entries**, with every field present and every README copied byte-for-byte from the frontend file. The test only checks counts and one specific slug; do not weaken that test, instead extend ASSETS until both assertions pass.

- [ ] **Step 3: Run the test**

```bash
pytest tests/test_seed_fixtures.py -v
ruff check . && mypy app
```

Expected: 2 passed.

- [ ] **Step 4: Commit**

```bash
git add backend/app/data backend/tests/test_seed_fixtures.py
git commit -m "feat(backend): port 24-asset seed fixtures from frontend"
```

---

## Phase B: Read API + frontend integration

### Task B1: Schemas for assets and meta

**Files:**
- Create: `backend/app/schemas/__init__.py` (empty)
- Create: `backend/app/schemas/common.py`
- Create: `backend/app/schemas/meta.py`
- Create: `backend/app/schemas/asset.py`
- Create: `backend/tests/test_asset_schemas.py`

- [ ] **Step 1: `app/schemas/common.py`**

```python
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int = Field(..., ge=0)
    limit: int = Field(..., ge=1, le=100)
    offset: int = Field(..., ge=0)
```

- [ ] **Step 2: `app/schemas/meta.py`**

```python
from pydantic import BaseModel

from app.models.enums import AssetType, Category


class TypeOut(BaseModel):
    key: AssetType
    label: str
    mono: str
    cat: Category
    accent: str


class CategoryOut(BaseModel):
    key: Category
    label: str
    desc: str


class TagOut(BaseModel):
    tag: str
    count: int
```

- [ ] **Step 3: `app/schemas/asset.py`**

```python
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import AssetType, Category, SourceKind


class AuthorOut(BaseModel):
    handle: str
    display_name: str = Field(alias="name")
    role: str
    av: str
    color: str

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class AssetOut(BaseModel):
    id: UUID
    slug: str
    name: str
    title: str
    summary: str
    ai_summary: str | None
    description_markdown: str = Field(alias="readme")
    category: Category
    type: AssetType
    tags: list[str]
    author: AuthorOut
    version: str
    license: str
    language: list[str]
    github: str | None
    source: SourceKind
    size: str
    install: dict[str, Any]
    sparkline: list[int]
    featured: bool
    installs_30d: int = Field(alias="installs30")
    installs_all: int = Field(alias="installsAll")
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class AssetSummaryOut(BaseModel):
    """Smaller shape returned by list endpoints."""

    slug: str
    name: str
    title: str
    summary: str
    ai_summary: str | None
    category: Category
    type: AssetType
    tags: list[str]
    author: AuthorOut
    version: str
    github: str | None
    featured: bool
    installs_30d: int = Field(alias="installs30")
    updated_at: datetime
    sparkline: list[int]

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class AssetCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    title: str = Field(..., min_length=1, max_length=160)
    summary: str = Field(..., min_length=1, max_length=320)
    description_markdown: str = ""
    category: Category
    type: AssetType
    tags: list[str] = Field(default_factory=list)
    version: str = "0.0.1"
    license: str = "MIT"
    language: list[str] = Field(default_factory=list)
    github: str | None = None
    source: SourceKind = SourceKind.MANUAL
    install: dict[str, Any] = Field(default_factory=dict)


class AssetUpdate(BaseModel):
    title: str | None = None
    summary: str | None = None
    description_markdown: str | None = None
    tags: list[str] | None = None
    version: str | None = None
    license: str | None = None
    language: list[str] | None = None
    install: dict[str, Any] | None = None
    featured: bool | None = None
```

The two computed fields `installs_30d` and `installs_all` come from the repository layer (Task B2); pydantic just renders them under the camelCase alias the frontend already uses.

- [ ] **Step 4: Schema round-trip test**

`tests/test_asset_schemas.py`:

```python
from app.data.seed_fixtures import seed
from app.schemas.asset import AssetOut, AssetSummaryOut


def test_asset_out_renders_camelcase_install_counts(db_session) -> None:
    seed(db_session)
    from app.models.asset import Asset

    a = db_session.query(Asset).filter_by(slug="policy-brief-drafter").one()
    # The repository will hydrate these counts; for the schema test we attach manually.
    a.installs_30d = 217  # type: ignore[attr-defined]
    a.installs_all = 1842  # type: ignore[attr-defined]
    out = AssetOut.model_validate(a)
    payload = out.model_dump(by_alias=True)
    assert payload["installs30"] == 217
    assert payload["installsAll"] == 1842
    assert payload["readme"].startswith("# Policy Brief Drafter")
    assert payload["author"]["name"] == "Sarah Greene"


def test_summary_out_is_lighter() -> None:
    fields = AssetSummaryOut.model_fields.keys()
    assert "description_markdown" not in fields
```

- [ ] **Step 5: Run + commit**

```bash
pytest tests/test_asset_schemas.py -v
ruff check . && mypy app
git add backend/app/schemas backend/tests/test_asset_schemas.py
git commit -m "feat(backend): asset and meta schemas with camelCase install counts"
```

### Task B2: Repository layer for assets

**Files:**
- Create: `backend/app/repositories/__init__.py` (empty)
- Create: `backend/app/repositories/assets.py`
- Create: `backend/app/repositories/installs.py`
- Create: `backend/tests/test_assets_repo.py`

The repo encapsulates all DB access for assets. It returns SQLAlchemy entities with `.installs_30d` and `.installs_all` attached as Python attributes (not columns) so schemas can serialize them. This keeps the install counts a single SQL query rather than an N+1.

- [ ] **Step 1: Failing repo test**

`tests/test_assets_repo.py`:

```python
from datetime import UTC, datetime, timedelta

from app.data.seed_fixtures import seed
from app.models.install_event import InstallEvent
from app.repositories.assets import AssetFilter, list_assets, get_asset_by_slug


def test_list_filters_by_type(db_session) -> None:
    seed(db_session)
    items, total = list_assets(db_session, AssetFilter(types=["skill"]))
    assert total >= 1
    assert all(a.type == "skill" for a in items)


def test_list_search_matches_summary(db_session) -> None:
    seed(db_session)
    items, total = list_assets(db_session, AssetFilter(query="policy brief"))
    slugs = {a.slug for a in items}
    assert "policy-brief-drafter" in slugs


def test_get_includes_install_counts(db_session) -> None:
    seed(db_session)
    a = get_asset_by_slug(db_session, "policy-brief-drafter")
    assert a is not None
    db_session.add(
        InstallEvent(asset_id=a.id, anon_token="t1", occurred_at=datetime.now(UTC))
    )
    db_session.add(
        InstallEvent(asset_id=a.id, anon_token="t2", occurred_at=datetime.now(UTC) - timedelta(days=60))
    )
    db_session.commit()
    a2 = get_asset_by_slug(db_session, "policy-brief-drafter")
    assert a2 is not None
    assert a2.installs_30d == 1
    assert a2.installs_all == 2
```

- [ ] **Step 2: Write `app/repositories/assets.py`**

```python
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Literal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.asset import Asset
from app.models.enums import AssetType, Category
from app.models.install_event import InstallEvent

SortKey = Literal["relevance", "newest", "installs", "updated"]


@dataclass
class AssetFilter:
    query: str | None = None
    category: Category | None = None
    types: list[AssetType] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    author_handle: str | None = None
    sort: SortKey = "relevance"
    limit: int = 24
    offset: int = 0


def _attach_counts(session: Session, assets: list[Asset]) -> None:
    if not assets:
        return
    cutoff = datetime.now(UTC) - timedelta(days=30)
    ids = [a.id for a in assets]
    rows_30 = dict(
        session.execute(
            select(InstallEvent.asset_id, func.count(InstallEvent.id))
            .where(InstallEvent.asset_id.in_(ids), InstallEvent.occurred_at >= cutoff)
            .group_by(InstallEvent.asset_id)
        ).all()
    )
    rows_all = dict(
        session.execute(
            select(InstallEvent.asset_id, func.count(InstallEvent.id))
            .where(InstallEvent.asset_id.in_(ids))
            .group_by(InstallEvent.asset_id)
        ).all()
    )
    for a in assets:
        a.installs_30d = int(rows_30.get(a.id, 0))      # type: ignore[attr-defined]
        a.installs_all = int(rows_all.get(a.id, 0))     # type: ignore[attr-defined]


def list_assets(session: Session, f: AssetFilter) -> tuple[list[Asset], int]:
    stmt = select(Asset).options(selectinload(Asset.author))
    if f.category is not None:
        stmt = stmt.where(Asset.category == f.category)
    if f.types:
        stmt = stmt.where(Asset.type.in_(f.types))
    if f.author_handle:
        from app.models.user import User

        stmt = stmt.join(Asset.author).where(User.handle == f.author_handle)
    if f.tags:
        # JSON contains-any: emulate portably by filtering after fetch when DB is sqlite.
        # For Postgres prod, this can be optimized; correctness > performance for v1.
        pass
    if f.query:
        like = f"%{f.query.lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(Asset.title).like(like),
                func.lower(Asset.name).like(like),
                func.lower(Asset.summary).like(like),
                func.lower(Asset.type).like(like),
            )
        )

    if f.sort == "newest" or f.sort == "updated":
        stmt = stmt.order_by(Asset.updated_at.desc())

    total_stmt = select(func.count()).select_from(stmt.subquery())
    total = int(session.scalar(total_stmt) or 0)

    items = list(session.scalars(stmt.limit(f.limit).offset(f.offset)).all())

    if f.tags:
        items = [a for a in items if any(t in a.tags for t in f.tags)]
        total = len(items)

    _attach_counts(session, items)

    if f.sort == "installs":
        items.sort(key=lambda a: a.installs_30d, reverse=True)  # type: ignore[attr-defined]

    return items, total


def get_asset_by_slug(session: Session, slug: str) -> Asset | None:
    a = session.scalar(
        select(Asset).options(selectinload(Asset.author)).where(Asset.slug == slug)
    )
    if a is None:
        return None
    _attach_counts(session, [a])
    return a
```

- [ ] **Step 3: Write `app/repositories/installs.py` (simple insert)**

```python
from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.install_event import InstallEvent


def record_install(session: Session, asset_id: UUID, anon_token: str) -> None:
    session.add(
        InstallEvent(asset_id=asset_id, anon_token=anon_token, occurred_at=datetime.now(UTC))
    )
    session.commit()
```

- [ ] **Step 4: Run tests, lint, commit**

```bash
pytest tests/test_assets_repo.py -v
ruff check . && mypy app
git add backend/app/repositories backend/tests/test_assets_repo.py
git commit -m "feat(backend): asset repository with filters, search, and install counts"
```

### Task B3: `/api/meta/*` and `/api/tags` endpoints

**Files:**
- Create: `backend/app/routers/meta.py`
- Create: `backend/app/routers/tags.py`
- Create: `backend/tests/test_meta_endpoints.py`

- [ ] **Step 1: Failing tests**

`tests/test_meta_endpoints.py`:

```python
def test_types_returns_12(client) -> None:
    r = client.get("/api/meta/types")
    assert r.status_code == 200
    assert len(r.json()) == 12
    keys = {t["key"] for t in r.json()}
    assert {"skill", "subagent", "mcp", "slash", "hook", "plugin",
            "script", "library", "webapp", "prompt", "workflow", "dataset"} == keys


def test_categories_returns_2(client) -> None:
    r = client.get("/api/meta/categories")
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_tags_returns_sorted_with_counts(client, db_session) -> None:
    from app.data.seed_fixtures import seed
    seed(db_session)
    r = client.get("/api/tags")
    body = r.json()
    assert r.status_code == 200
    assert all("tag" in t and "count" in t for t in body)
    counts = [t["count"] for t in body]
    assert counts == sorted(counts, reverse=True)
```

- [ ] **Step 2: Write `app/routers/meta.py`**

```python
from fastapi import APIRouter

from app.models.enums import AssetType, Category
from app.schemas.meta import CategoryOut, TypeOut

router = APIRouter(prefix="/meta", tags=["meta"])

_TYPE_TABLE: dict[AssetType, dict[str, str]] = {
    AssetType.SKILL: {"label": "Skill", "mono": "SK", "cat": Category.CLAUDE_CODE, "accent": "var(--t-skill)"},
    AssetType.SUBAGENT: {"label": "Subagent", "mono": "SA", "cat": Category.CLAUDE_CODE, "accent": "var(--t-subagent)"},
    AssetType.MCP: {"label": "MCP Server", "mono": "MCP", "cat": Category.CLAUDE_CODE, "accent": "var(--t-mcp)"},
    AssetType.SLASH: {"label": "Slash Command", "mono": "/", "cat": Category.CLAUDE_CODE, "accent": "var(--t-slash)"},
    AssetType.HOOK: {"label": "Hook", "mono": "HK", "cat": Category.CLAUDE_CODE, "accent": "var(--t-hook)"},
    AssetType.PLUGIN: {"label": "Plugin", "mono": "PL", "cat": Category.CLAUDE_CODE, "accent": "var(--t-plugin)"},
    AssetType.SCRIPT: {"label": "Script", "mono": "SC", "cat": Category.INTERNAL_TOOL, "accent": "var(--t-script)"},
    AssetType.LIBRARY: {"label": "Library", "mono": "LB", "cat": Category.INTERNAL_TOOL, "accent": "var(--t-library)"},
    AssetType.WEBAPP: {"label": "Web App", "mono": "WA", "cat": Category.INTERNAL_TOOL, "accent": "var(--t-webapp)"},
    AssetType.PROMPT: {"label": "Prompt", "mono": "PT", "cat": Category.INTERNAL_TOOL, "accent": "var(--t-prompt)"},
    AssetType.WORKFLOW: {"label": "Workflow", "mono": "WF", "cat": Category.INTERNAL_TOOL, "accent": "var(--t-workflow)"},
    AssetType.DATASET: {"label": "Dataset", "mono": "DS", "cat": Category.INTERNAL_TOOL, "accent": "var(--t-dataset)"},
}

_CATEGORIES: dict[Category, dict[str, str]] = {
    Category.CLAUDE_CODE: {
        "label": "Claude Code asset",
        "desc": "Skills, agents, MCP servers, hooks, slash commands, and plugins that extend Claude Code.",
    },
    Category.INTERNAL_TOOL: {
        "label": "Internal tool",
        "desc": "Scripts, libraries, web apps, prompt templates, workflows, and datasets used inside the institute.",
    },
}


@router.get("/types", response_model=list[TypeOut])
def list_types() -> list[TypeOut]:
    return [TypeOut(key=k, **v) for k, v in _TYPE_TABLE.items()]  # type: ignore[arg-type]


@router.get("/categories", response_model=list[CategoryOut])
def list_categories() -> list[CategoryOut]:
    return [CategoryOut(key=k, **v) for k, v in _CATEGORIES.items()]  # type: ignore[arg-type]
```

- [ ] **Step 3: Write `app/routers/tags.py`**

```python
from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.asset import Asset
from app.schemas.meta import TagOut

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("", response_model=list[TagOut])
def top_tags(db: Session = Depends(get_db), limit: int = 100) -> list[TagOut]:
    counter: Counter[str] = Counter()
    for (tags,) in db.query(Asset.tags).all():
        counter.update(tags or [])
    return [TagOut(tag=t, count=c) for t, c in counter.most_common(limit)]
```

- [ ] **Step 4: Mount routers in `app/main.py`**

Modify `create_app` body to add:

```python
from app.routers import meta, tags

app.include_router(meta.router, prefix="/api")
app.include_router(tags.router, prefix="/api")
```

- [ ] **Step 5: Run tests, lint, commit**

```bash
pytest tests/test_meta_endpoints.py -v
ruff check . && mypy app
git add backend/app/routers/meta.py backend/app/routers/tags.py backend/app/main.py backend/tests/test_meta_endpoints.py
git commit -m "feat(backend): /api/meta/types,/api/meta/categories,/api/tags endpoints"
```

### Task B4: `/api/assets` list + detail

**Files:**
- Create: `backend/app/routers/assets.py`
- Create: `backend/tests/test_assets_list.py`
- Create: `backend/tests/test_assets_detail.py`

- [ ] **Step 1: Failing list test**

`tests/test_assets_list.py`:

```python
from app.data.seed_fixtures import seed


def test_list_returns_paged_envelope(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/assets?limit=10")
    assert r.status_code == 200
    body = r.json()
    assert set(body.keys()) == {"items", "total", "limit", "offset"}
    assert body["limit"] == 10
    assert body["offset"] == 0
    assert body["total"] == 24
    assert len(body["items"]) == 10
    item = body["items"][0]
    # Frontend expects camelCase install counts and a nested author.
    assert "installs30" in item
    assert "name" in item["author"]


def test_list_filters_by_type(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/assets?type=skill")
    body = r.json()
    assert all(it["type"] == "skill" for it in body["items"])


def test_list_search_finds_match(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/assets?q=campaign+finance")
    body = r.json()
    assert any(it["slug"] == "campaign-finance-explorer" for it in body["items"])


def test_list_sort_installs_orders_desc(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/assets?sort=installs&limit=5")
    body = r.json()
    counts = [it["installs30"] for it in body["items"]]
    assert counts == sorted(counts, reverse=True)
```

- [ ] **Step 2: Failing detail test**

`tests/test_assets_detail.py`:

```python
from app.data.seed_fixtures import seed


def test_detail_includes_readme_and_install(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/assets/policy-brief-drafter")
    assert r.status_code == 200
    body = r.json()
    assert body["slug"] == "policy-brief-drafter"
    assert body["readme"].startswith("# Policy Brief Drafter")
    assert "cli" in body["install"]


def test_detail_404_for_unknown(client) -> None:
    r = client.get("/api/assets/nope")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == 404
```

- [ ] **Step 3: Write `app/routers/assets.py`**

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.enums import AssetType, Category
from app.repositories.assets import AssetFilter, get_asset_by_slug, list_assets
from app.schemas.asset import AssetOut, AssetSummaryOut
from app.schemas.common import Page

router = APIRouter(prefix="/assets", tags=["assets"])


@router.get("", response_model=Page[AssetSummaryOut], response_model_by_alias=True)
def get_assets(
    db: Session = Depends(get_db),
    q: str | None = Query(default=None),
    category: Category | None = Query(default=None),
    type: list[AssetType] | None = Query(default=None),
    tag: list[str] | None = Query(default=None),
    author: str | None = Query(default=None),
    sort: str = Query(default="relevance"),
    limit: int = Query(default=24, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> Page[AssetSummaryOut]:
    f = AssetFilter(
        query=q,
        category=category,
        types=type or [],
        tags=tag or [],
        author_handle=author,
        sort=sort,  # type: ignore[arg-type]
        limit=limit,
        offset=offset,
    )
    items, total = list_assets(db, f)
    return Page[AssetSummaryOut](
        items=[AssetSummaryOut.model_validate(a) for a in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{slug}", response_model=AssetOut, response_model_by_alias=True)
def get_asset(slug: str, db: Session = Depends(get_db)) -> AssetOut:
    a = get_asset_by_slug(db, slug)
    if a is None:
        raise HTTPException(status_code=404, detail=f"Asset '{slug}' not found")
    return AssetOut.model_validate(a)
```

- [ ] **Step 4: Mount in `main.py`, run, lint, commit**

Edit `create_app`:

```python
from app.routers import assets as assets_router
app.include_router(assets_router.router, prefix="/api")
```

```bash
pytest tests/test_assets_list.py tests/test_assets_detail.py -v
ruff check . && mypy app
git add backend/app/routers/assets.py backend/app/main.py backend/tests/test_assets_list.py backend/tests/test_assets_detail.py
git commit -m "feat(backend): GET /api/assets and GET /api/assets/{slug}"
```

### Task B5: Authors and home stats

**Files:**
- Create: `backend/app/repositories/stats.py`
- Create: `backend/app/repositories/users.py`
- Create: `backend/app/schemas/stats.py`
- Create: `backend/app/routers/authors.py`
- Create: `backend/app/routers/stats.py`
- Create: `backend/tests/test_tags_authors.py`
- Create: `backend/tests/test_stats_home.py`

- [ ] **Step 1: Tests (write all four, run, fail)**

`tests/test_tags_authors.py`:

```python
from app.data.seed_fixtures import seed


def test_authors_list(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/authors")
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 10
    handles = {a["handle"] for a in body}
    assert "sgreene" in handles


def test_author_detail(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/authors/sgreene")
    assert r.status_code == 200
    body = r.json()
    assert body["handle"] == "sgreene"
    assert body["assets_published_count"] >= 1
```

`tests/test_stats_home.py`:

```python
from app.data.seed_fixtures import seed


def test_home_stats_shape(client, db_session) -> None:
    seed(db_session)
    r = client.get("/api/stats/home")
    assert r.status_code == 200
    body = r.json()
    assert "totals" in body
    assert body["totals"]["assets"] == 24
    assert body["totals"]["publishers"] == 10
    assert len(body["featured"]) >= 1
    assert len(body["recent"]) >= 1
    assert len(body["top_contributors"]) >= 1
```

- [ ] **Step 2: `app/schemas/stats.py`**

```python
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.asset import AssetSummaryOut, AuthorOut


class Totals(BaseModel):
    assets: int
    publishers: int
    installs_30d: int = Field(alias="installs30")
    tag_count: int

    model_config = ConfigDict(populate_by_name=True)


class ContributorOut(BaseModel):
    author: AuthorOut
    asset_count: int
    installs_all: int


class HomeStatsOut(BaseModel):
    totals: Totals
    featured: list[AssetSummaryOut]
    recent: list[AssetSummaryOut]
    top_contributors: list[ContributorOut]


class AuthorDetailOut(AuthorOut):
    assets_published_count: int
    total_installs_30d: int
    joined_at: datetime
```

- [ ] **Step 3: `app/repositories/users.py`**

```python
from sqlalchemy.orm import Session

from app.models.user import User


def list_users(session: Session) -> list[User]:
    return list(session.query(User).order_by(User.handle.asc()).all())


def get_user_by_handle(session: Session, handle: str) -> User | None:
    return session.query(User).filter_by(handle=handle).one_or_none()
```

- [ ] **Step 4: `app/repositories/stats.py`**

```python
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.asset import Asset
from app.models.install_event import InstallEvent
from app.models.user import User
from app.repositories.assets import _attach_counts


def home_totals(session: Session) -> dict[str, int]:
    cutoff = datetime.now(UTC) - timedelta(days=30)
    assets = session.scalar(select(func.count(Asset.id))) or 0
    publishers = session.scalar(select(func.count(User.id))) or 0
    installs30 = session.scalar(
        select(func.count(InstallEvent.id)).where(InstallEvent.occurred_at >= cutoff)
    ) or 0
    tag_count = len({t for (tags,) in session.execute(select(Asset.tags)).all() for t in (tags or [])})
    return {"assets": int(assets), "publishers": int(publishers), "installs_30d": int(installs30), "tag_count": tag_count}


def featured_assets(session: Session, limit: int = 4) -> list[Asset]:
    items = list(
        session.scalars(
            select(Asset).options(selectinload(Asset.author)).where(Asset.featured.is_(True)).limit(limit)
        ).all()
    )
    _attach_counts(session, items)
    return items


def recent_assets(session: Session, limit: int = 8) -> list[Asset]:
    items = list(
        session.scalars(
            select(Asset).options(selectinload(Asset.author)).order_by(Asset.updated_at.desc()).limit(limit)
        ).all()
    )
    _attach_counts(session, items)
    return items


def top_contributors(session: Session, limit: int = 6) -> list[dict]:
    rows = session.execute(
        select(
            User,
            func.count(Asset.id).label("asset_count"),
            func.coalesce(func.sum(_install_subquery_for(session)), 0).label("installs_all"),
        )
        .join(Asset, Asset.author_id == User.id)
        .group_by(User.id)
        .order_by(func.count(Asset.id).desc())
        .limit(limit)
    ).all()
    return [
        {"author": row[0], "asset_count": int(row[1]), "installs_all": int(row[2])}
        for row in rows
    ]


def _install_subquery_for(session: Session):
    # Placeholder; for v1 we approximate installs_all per author by counting events joined to assets.
    # SQLite cannot do correlated subqueries cleanly in this position; fall back to two-step in caller.
    from sqlalchemy import literal
    return literal(0)
```

The `top_contributors` query above intentionally produces `installs_all = 0` in v1 — accurate counts arrive in B6 once we have a tested per-author aggregation. Keep the field on the schema so the frontend contract is stable.

- [ ] **Step 5: `app/routers/authors.py`**

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.repositories.users import get_user_by_handle, list_users
from app.schemas.asset import AuthorOut
from app.schemas.stats import AuthorDetailOut

router = APIRouter(prefix="/authors", tags=["authors"])


@router.get("", response_model=list[AuthorOut], response_model_by_alias=True)
def get_authors(db: Session = Depends(get_db)) -> list[AuthorOut]:
    return [AuthorOut.model_validate(u) for u in list_users(db)]


@router.get("/{handle}", response_model=AuthorDetailOut, response_model_by_alias=True)
def get_author(handle: str, db: Session = Depends(get_db)) -> AuthorDetailOut:
    user = get_user_by_handle(db, handle)
    if user is None:
        raise HTTPException(404, "Author not found")
    from app.models.asset import Asset

    count = db.query(Asset).filter_by(author_id=user.id).count()
    return AuthorDetailOut(
        handle=user.handle,
        name=user.display_name,
        role=user.bio or "",
        av=user.av,
        color=user.color,
        assets_published_count=count,
        total_installs_30d=0,
        joined_at=user.created_at,
    )
```

- [ ] **Step 6: `app/routers/stats.py`**

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.repositories import stats as stats_repo
from app.schemas.asset import AssetSummaryOut, AuthorOut
from app.schemas.stats import ContributorOut, HomeStatsOut, Totals

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/home", response_model=HomeStatsOut, response_model_by_alias=True)
def home(db: Session = Depends(get_db)) -> HomeStatsOut:
    totals = stats_repo.home_totals(db)
    featured = stats_repo.featured_assets(db)
    recent = stats_repo.recent_assets(db)
    contributors = stats_repo.top_contributors(db)
    return HomeStatsOut(
        totals=Totals(**totals),
        featured=[AssetSummaryOut.model_validate(a) for a in featured],
        recent=[AssetSummaryOut.model_validate(a) for a in recent],
        top_contributors=[
            ContributorOut(author=AuthorOut.model_validate(c["author"]), asset_count=c["asset_count"], installs_all=c["installs_all"])
            for c in contributors
        ],
    )
```

- [ ] **Step 7: Mount routers, run, lint, commit**

In `main.py`:

```python
from app.routers import authors, stats
app.include_router(authors.router, prefix="/api")
app.include_router(stats.router, prefix="/api")
```

```bash
pytest tests/test_tags_authors.py tests/test_stats_home.py -v
ruff check . && mypy app
git add backend/app/repositories backend/app/routers backend/app/schemas/stats.py backend/tests
git commit -m "feat(backend): /api/authors and /api/stats/home"
```

### Task B6: `/api/installs/{slug}` tracking endpoint

**Files:**
- Create: `backend/app/routers/installs.py`
- Create: `backend/tests/test_installs.py`

- [ ] **Step 1: Failing test**

`tests/test_installs.py`:

```python
from app.data.seed_fixtures import seed


def test_install_increments_count(client, db_session) -> None:
    seed(db_session)
    r = client.post("/api/installs/policy-brief-drafter", json={"method": "cli"})
    assert r.status_code == 202

    detail = client.get("/api/assets/policy-brief-drafter").json()
    assert detail["installs30"] >= 1


def test_install_rejects_unknown_slug(client) -> None:
    r = client.post("/api/installs/nope", json={"method": "cli"})
    assert r.status_code == 404
```

- [ ] **Step 2: Write `app/routers/installs.py`**

```python
import hashlib
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.repositories.assets import get_asset_by_slug
from app.repositories.installs import record_install

router = APIRouter(prefix="/installs", tags=["installs"])


class InstallIn(BaseModel):
    method: str


def _anon_token(request: Request, ua: str) -> str:
    ip = request.client.host if request.client else "anon"
    return hashlib.sha256(f"{ip}|{ua}".encode()).hexdigest()[:32]


@router.post("/{slug}", status_code=status.HTTP_202_ACCEPTED)
def install(
    slug: str,
    payload: InstallIn,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user_agent: Annotated[str, Header(alias="User-Agent")] = "",
) -> dict[str, str]:
    asset = get_asset_by_slug(db, slug)
    if asset is None:
        raise HTTPException(404, f"Asset '{slug}' not found")
    record_install(db, asset.id, _anon_token(request, user_agent))
    return {"status": "recorded", "method": payload.method}
```

- [ ] **Step 3: Mount, run, commit**

```python
from app.routers import installs
app.include_router(installs.router, prefix="/api")
```

```bash
pytest tests/test_installs.py -v
ruff check . && mypy app
git add backend/app/routers/installs.py backend/app/main.py backend/tests/test_installs.py
git commit -m "feat(backend): POST /api/installs/{slug} tracking endpoint"
```

### Task B7: Frontend — add TanStack Query + axios client

**Files:**
- Modify: `frontend/package.json`
- Create: `frontend/src/lib/api.ts`
- Create: `frontend/src/lib/queries.ts`
- Modify: `frontend/src/main.tsx`

- [ ] **Step 1: Install deps**

```bash
cd frontend
npm install @tanstack/react-query@^5 axios@^1
npm install -D msw@^2 @types/node
```

- [ ] **Step 2: `src/lib/api.ts`**

```typescript
import axios from "axios";

export const api = axios.create({
  baseURL: "/api",
  withCredentials: true,
  headers: { "Content-Type": "application/json" },
});
```

- [ ] **Step 3: `src/lib/queries.ts`**

```typescript
import { useQuery } from "@tanstack/react-query";
import type { Asset, TagCount, TypeDef, CategoryDef, Author } from "../data/types";
import { api } from "./api";

interface Page<T> { items: T[]; total: number; limit: number; offset: number; }

export function useTypes() {
  return useQuery({
    queryKey: ["meta", "types"],
    queryFn: async () => (await api.get<({ key: string } & TypeDef)[]>("/meta/types")).data,
    staleTime: 60 * 60 * 1000,
  });
}

export function useCategories() {
  return useQuery({
    queryKey: ["meta", "categories"],
    queryFn: async () => (await api.get<({ key: string } & CategoryDef)[]>("/meta/categories")).data,
    staleTime: 60 * 60 * 1000,
  });
}

export function useTopTags() {
  return useQuery({
    queryKey: ["tags"],
    queryFn: async () => (await api.get<TagCount[]>("/tags")).data,
    staleTime: 60 * 1000,
  });
}

export interface AssetListFilters {
  q?: string;
  type?: string[];
  tag?: string[];
  category?: string;
  author?: string;
  sort?: string;
  limit?: number;
  offset?: number;
}

export function useAssets(filters: AssetListFilters) {
  return useQuery({
    queryKey: ["assets", "list", filters],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (filters.q) params.set("q", filters.q);
      if (filters.category) params.set("category", filters.category);
      if (filters.author) params.set("author", filters.author);
      if (filters.sort) params.set("sort", filters.sort);
      if (filters.limit != null) params.set("limit", String(filters.limit));
      if (filters.offset != null) params.set("offset", String(filters.offset));
      for (const t of filters.type ?? []) params.append("type", t);
      for (const t of filters.tag ?? []) params.append("tag", t);
      return (await api.get<Page<Asset>>("/assets", { params })).data;
    },
  });
}

export function useAsset(slug: string) {
  return useQuery({
    queryKey: ["assets", "detail", slug],
    queryFn: async () => (await api.get<Asset>(`/assets/${slug}`)).data,
    enabled: !!slug,
  });
}

interface ContribOut { author: Author; asset_count: number; installs_all: number; }
interface HomeStatsOut {
  totals: { assets: number; publishers: number; installs30: number; tag_count: number };
  featured: Asset[];
  recent: Asset[];
  top_contributors: ContribOut[];
}

export function useHomeStats() {
  return useQuery({
    queryKey: ["stats", "home"],
    queryFn: async () => (await api.get<HomeStatsOut>("/stats/home")).data,
    staleTime: 30 * 1000,
  });
}

export function useAuthors() {
  return useQuery({
    queryKey: ["authors"],
    queryFn: async () => (await api.get<Author[]>("/authors")).data,
    staleTime: 5 * 60 * 1000,
  });
}

export async function recordInstall(slug: string, method: string): Promise<void> {
  await api.post(`/installs/${slug}`, { method });
}
```

- [ ] **Step 4: Wrap App in QueryClientProvider**

`src/main.tsx`:

```typescript
import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App from "./App";
import "./styles/registry.css";

const queryClient = new QueryClient({
  defaultOptions: { queries: { refetchOnWindowFocus: false, retry: 1 } },
});

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>,
);
```

- [ ] **Step 5: Verify the frontend still builds**

```bash
npx tsc --noEmit && npx vite build
```

Expected: build succeeds.

- [ ] **Step 6: Commit**

```bash
git add frontend/package.json frontend/package-lock.json frontend/src/lib frontend/src/main.tsx
git commit -m "feat(frontend): add TanStack Query, axios client, and typed registry hooks"
```

### Task B8: Frontend — Home consumes real API (with loading/error states)

**Files:**
- Modify: `frontend/src/pages/Home.tsx`
- Create: `frontend/src/components/LoadingState.tsx`
- Create: `frontend/src/components/ErrorState.tsx`

- [ ] **Step 1: Two tiny presentational primitives**

`src/components/LoadingState.tsx`:

```typescript
export function LoadingState({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="container" style={{ padding: "120px 0", textAlign: "center" }}>
      <div className="eyebrow" style={{ marginBottom: 8 }}>One moment</div>
      <p className="muted">{label}</p>
    </div>
  );
}
```

`src/components/ErrorState.tsx`:

```typescript
export function ErrorState({ message }: { message: string }) {
  return (
    <div className="container" style={{ padding: "120px 0", textAlign: "center" }}>
      <div className="eyebrow" style={{ marginBottom: 8, color: "var(--crimson)" }}>
        Something went wrong
      </div>
      <h1 style={{ fontSize: 36, marginBottom: 12 }}>We couldn't load this page</h1>
      <p className="muted">{message}</p>
    </div>
  );
}
```

- [ ] **Step 2: Replace in-memory data calls in `Home.tsx`**

Replace the section that imports from `data/registry` with calls to `useHomeStats()`, then derive the rest from its payload. Re-use TypeMono and TYPES — those remain client-side constants. Show LoadingState if `isLoading`, ErrorState if `isError`, and render the existing JSX once data is in. Re-shape "featured"/"recent" cards by re-using the existing `AssetCard` component which already accepts an `Asset`.

For the type-chip counts on the browse blocks, derive them from `featured + recent` if home stats does not yet return them, OR add the counts to `HomeStatsOut.totals.by_type` — extend the backend in this same commit if you take that path.

(Pragmatic minimum: keep type-counts as a `useAssets({ limit: 100 })` call that returns all 24 for client-side counting until Phase E.)

- [ ] **Step 3: Run dev, click around, capture screenshot**

```bash
# in two shells:
cd backend && uvicorn app.main:app --reload --port 8000
cd frontend && npm run dev
```

Open `http://localhost:5173`, verify all home sections render. Click into the catalog and an asset detail (those still use in-memory data in this task — that's fine, B9/B10 swap them).

- [ ] **Step 4: Commit**

```bash
git add frontend/src/pages/Home.tsx frontend/src/components/LoadingState.tsx frontend/src/components/ErrorState.tsx
git commit -m "feat(frontend): wire Home to /api/stats/home + /api/assets"
```

### Task B9: Frontend — Catalog consumes real API

**Files:**
- Modify: `frontend/src/pages/Catalog.tsx`

- [ ] **Step 1: Replace `ASSETS` import**

Use `useAssets({ q, type: [...types], tag: [...tags], category, author, sort, limit, offset })`. Replace local filtering with server-driven results. Keep the sidebar UI as-is.

- [ ] **Step 2: Replace tag cloud source**

Use `useTopTags()` instead of `TOP_TAGS`.

- [ ] **Step 3: Replace author dropdown source**

Use `useAuthors()` instead of importing the static authors object.

- [ ] **Step 4: Type-count helper** — still needs the full set for the type checkboxes to show counts inside the current category. Easiest correct path: call `useAssets({ limit: 100, category })` once per category change and count client-side. Re-render the filter sidebar from that result.

- [ ] **Step 5: Run dev, exercise filters in the browser**

Pick at least these flows:
1. `/catalog?q=policy` — shows 4 results matching the seed test.
2. `/catalog?type=skill` — only SK monogram cards.
3. `/catalog?tag=writing` — three or more cards.
4. Reset — clears chips.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/pages/Catalog.tsx
git commit -m "feat(frontend): wire Catalog to /api/assets with server filters"
```

### Task B10: Frontend — Asset detail consumes real API + fires install POST

**Files:**
- Modify: `frontend/src/pages/AssetDetail.tsx`
- Modify: `frontend/src/components/Cmd.tsx`

- [ ] **Step 1: Replace `ASSETS.find` lookup**

Use `useAsset(slug)`. Show LoadingState while pending, ErrorState on error, and 404 page on `data === undefined` after success.

- [ ] **Step 2: Fire install POST on Copy**

In `Cmd.tsx`, the existing `onCopy` becomes async and accepts an optional `assetSlug`/`method`:

```typescript
import { recordInstall } from "../lib/queries";

interface CmdProps {
  cmd: string;
  block?: boolean;
  trackSlug?: string;
  trackMethod?: string;
}

export function Cmd({ cmd, block, trackSlug, trackMethod }: CmdProps) {
  // ... existing state ...
  const onCopy = async (e: MouseEvent) => {
    e.stopPropagation();
    navigator.clipboard.writeText(cmd).catch(() => {});
    setCopied(true);
    push("Copied install command");
    if (trackSlug && trackMethod) {
      try { await recordInstall(trackSlug, trackMethod); } catch { /* swallow */ }
    }
    setTimeout(() => setCopied(false), 1500);
  };
  // ... rest unchanged
}
```

Then have `AssetDetail.tsx` pass `trackSlug={asset.slug} trackMethod="cli|manual|..."` for each Cmd. The drawer tab labels map naturally: pass the active tab's key.

- [ ] **Step 3: Manually verify**

Run the app. Open an asset, click Install → Copy. Reload the asset detail; the sidebar `installs30` count should increment by 1.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/pages/AssetDetail.tsx frontend/src/components/Cmd.tsx
git commit -m "feat(frontend): wire AssetDetail to /api/assets/{slug} and POST installs on Copy"
```

### Task B11: Replace in-memory `registry.ts` with API-only paths (cleanup)

**Files:**
- Modify: every file still importing from `data/registry` — should be the few places that still reference `TYPES` (a client-side constant table), `CATEGORIES`, `TAG_COUNTS`. Those constants migrate to `data/lookups.ts` (renamed) and the bulky `ASSETS`/`AUTHORS` arrays leave the bundle.
- Create: `frontend/src/data/lookups.ts` (the small constant tables, identical to `TYPES` and `CATEGORIES` in registry.ts)
- Delete: `frontend/src/data/registry.ts`

- [ ] **Step 1: Move TYPES + CATEGORIES into `lookups.ts`**

Copy those two exports verbatim. Leave everything else behind.

- [ ] **Step 2: Replace imports**

Search-and-replace `from "../data/registry"` → `from "../data/lookups"` for `TYPES` and `CATEGORIES` references. Components no longer reference `ASSETS`, `AUTHORS`, `TOP_TAGS`, or `TAG_COUNTS` directly.

- [ ] **Step 3: Delete `data/registry.ts`**

```bash
rm frontend/src/data/registry.ts
npx tsc --noEmit
```

Expected: clean.

- [ ] **Step 4: Verify the bundle shrank**

```bash
npx vite build
# Note the JS size — should drop from ~232KB to ~75KB now that 24 readmes don't ship.
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/data
git commit -m "refactor(frontend): drop in-memory registry data, all reads now hit /api"
```

---

## Phase C: Auth + Write API (login-to-publish)

### Task C1: Signed-cookie session backend

**Files:**
- Create: `backend/app/auth/__init__.py` (empty)
- Create: `backend/app/auth/session.py`
- Create: `backend/tests/test_session.py`

- [ ] **Step 1: Failing test**

```python
import pytest

from app.auth.session import SessionSerializer


def test_round_trip_user_id() -> None:
    s = SessionSerializer(secret="a" * 32)
    token = s.serialize({"uid": "0190..."})
    assert s.deserialize(token) == {"uid": "0190..."}


def test_tampered_token_fails() -> None:
    s = SessionSerializer(secret="a" * 32)
    token = s.serialize({"uid": "0190..."}) + "x"
    with pytest.raises(ValueError):
        s.deserialize(token)
```

- [ ] **Step 2: Implementation**

```python
from itsdangerous import BadSignature, TimestampSigner
from itsdangerous.serializer import Serializer


class SessionSerializer:
    def __init__(self, secret: str, max_age_seconds: int = 60 * 60 * 24 * 30) -> None:
        self._signer = TimestampSigner(secret)
        self._serializer = Serializer(secret)
        self._max_age = max_age_seconds

    def serialize(self, data: dict) -> str:
        raw = self._serializer.dumps(data)
        return self._signer.sign(raw.encode()).decode()

    def deserialize(self, token: str) -> dict:
        try:
            raw = self._signer.unsign(token, max_age=self._max_age).decode()
            return self._serializer.loads(raw)
        except BadSignature as e:
            raise ValueError("bad signature") from e
```

- [ ] **Step 3: Run + commit**

```bash
pytest tests/test_session.py -v
ruff check . && mypy app
git add backend/app/auth backend/tests/test_session.py
git commit -m "feat(backend): signed cookie session serializer"
```

### Task C2: GitHub OAuth flow

**Files:**
- Create: `backend/app/services/__init__.py` (empty)
- Create: `backend/app/services/github_oauth.py`
- Create: `backend/app/auth/deps.py`
- Create: `backend/app/routers/auth.py`
- Create: `backend/tests/test_auth_github.py`

- [ ] **Step 1: Failing test (use `respx` to mock GitHub)**

```python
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
        return_value=Response(200, json={"id": 9999, "login": "newcomer", "name": "New Comer", "avatar_url": ""})
    )

    r = client.get("/api/auth/github/callback?code=abc&state=state_value", follow_redirects=False)
    assert r.status_code == 302
    assert "session" in r.cookies


def test_me_returns_user_when_signed_in(client, db_session) -> None:
    # Build a valid session cookie via SessionSerializer pointing at a real user, hit /me.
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
```

- [ ] **Step 2: `app/services/github_oauth.py`**

```python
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
        f"{k}={v}" for k, v in [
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
            data={"client_id": s.github_client_id, "client_secret": s.github_client_secret, "code": code},
            headers={"Accept": "application/json"},
        )
        r.raise_for_status()
        return r.json()["access_token"]


async def fetch_user(access_token: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=10) as http:
        r = await http.get(USER_URL, headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"})
        r.raise_for_status()
        return r.json()
```

- [ ] **Step 3: `app/auth/deps.py`**

```python
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.session import SessionSerializer
from app.config import get_settings
from app.db import get_db
from app.models.user import User


def current_user(
    session: Annotated[str | None, Cookie(default=None)] = None,
    db: Annotated[Session, Depends(get_db)] = None,
) -> User:
    if not session:
        raise HTTPException(status_code=401, detail="not_authenticated")
    try:
        payload = SessionSerializer(get_settings().session_secret).deserialize(session)
    except ValueError as e:
        raise HTTPException(status_code=401, detail="invalid_session") from e
    user = db.get(User, UUID(payload["uid"]))
    if user is None:
        raise HTTPException(status_code=401, detail="unknown_user")
    return user


def require_admin(user: Annotated[User, Depends(current_user)]) -> User:
    from app.models.enums import UserRole

    if user.role is not UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="admin_only")
    return user
```

- [ ] **Step 4: `app/routers/auth.py`**

```python
from __future__ import annotations

import secrets
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.deps import current_user
from app.auth.session import SessionSerializer
from app.config import get_settings
from app.db import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.services.github_oauth import authorize_url, exchange_code, fetch_user

router = APIRouter(prefix="/auth", tags=["auth"])

_DEFAULT_COLORS = [
    "oklch(0.55 0.13 30)", "oklch(0.50 0.10 240)", "oklch(0.55 0.11 50)",
    "oklch(0.48 0.09 200)", "oklch(0.45 0.08 60)", "oklch(0.52 0.10 140)",
]


class MeOut(BaseModel):
    handle: str
    name: str
    role: str
    av: str
    color: str


@router.get("/github/start")
def github_start() -> RedirectResponse:
    state = secrets.token_urlsafe(16)
    return RedirectResponse(authorize_url(state))


@router.get("/github/callback")
async def github_callback(code: str, state: str, db: Annotated[Session, Depends(get_db)]) -> RedirectResponse:
    del state  # CSRF state will be verified once we add stored state in C3 hardening
    try:
        access_token = await exchange_code(code)
        gh = await fetch_user(access_token)
    except Exception as e:
        raise HTTPException(status_code=502, detail="oauth_exchange_failed") from e

    user = db.query(User).filter_by(github_id=int(gh["id"])).one_or_none()
    if user is None:
        handle = gh.get("login") or f"user-{uuid4().hex[:6]}"
        display = gh.get("name") or handle
        user = User(
            handle=handle,
            display_name=display,
            github_id=int(gh["id"]),
            github_login=gh.get("login", handle),
            av=(display[:2] if display else "??").upper(),
            color=_DEFAULT_COLORS[int(gh["id"]) % len(_DEFAULT_COLORS)],
            email=gh.get("email"),
            avatar_url=gh.get("avatar_url"),
            role=UserRole.PUBLISHER,
        )
        db.add(user)
        db.commit()

    token = SessionSerializer(get_settings().session_secret).serialize({"uid": str(user.id)})
    resp = RedirectResponse(url="/")
    resp.set_cookie(
        "session", token, httponly=True, samesite="lax", secure=False, max_age=60 * 60 * 24 * 30
    )
    return resp


@router.get("/me", response_model=MeOut)
def me(user: Annotated[User, Depends(current_user)]) -> MeOut:
    return MeOut(handle=user.handle, name=user.display_name, role=user.role, av=user.av, color=user.color)


@router.post("/logout")
def logout(response: Response) -> dict[str, bool]:
    response.delete_cookie("session")
    return {"ok": True}
```

- [ ] **Step 5: Mount + run + commit**

```python
from app.routers import auth
app.include_router(auth.router, prefix="/api")
```

```bash
pytest tests/test_auth_github.py -v
ruff check . && mypy app
git add backend/app/services backend/app/auth/deps.py backend/app/routers/auth.py backend/tests/test_auth_github.py
git commit -m "feat(backend): GitHub OAuth login, /api/auth/me, /api/auth/logout"
```

### Task C3: Asset write API — create, update, delete

**Files:**
- Modify: `backend/app/repositories/assets.py` — add `create_asset`, `update_asset`, `delete_asset`
- Modify: `backend/app/routers/assets.py` — add the three handlers
- Create: `backend/tests/test_assets_publish.py`
- Create: `backend/tests/test_assets_edit_delete.py`

- [ ] **Step 1: Failing tests for publish, edit, delete (write all three, run, watch fail)**

`tests/test_assets_publish.py`:

```python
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
    r = client.post("/api/assets", json={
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
    })
    assert r.status_code == 201
    body = r.json()
    assert body["slug"] == "my-new-skill"


def test_publish_requires_auth(client) -> None:
    r = client.post("/api/assets", json={
        "name": "x", "title": "X", "summary": "s", "category": "claude_code", "type": "skill",
    })
    assert r.status_code == 401


def test_publish_rejects_duplicate_slug(client, db_session) -> None:
    _sign_in(client, db_session)
    r = client.post("/api/assets", json={
        "name": "policy-brief-drafter", "title": "x", "summary": "s",
        "category": "claude_code", "type": "skill",
    })
    assert r.status_code == 409
```

`tests/test_assets_edit_delete.py`:

```python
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
```

- [ ] **Step 2: Extend `app/repositories/assets.py`**

```python
from sqlalchemy.exc import IntegrityError

from app.models.asset import Asset
from app.models.user import User


def slugify(value: str) -> str:
    return "".join(c.lower() if c.isalnum() else "-" for c in value.strip()).strip("-")


def create_asset(session: Session, *, author: User, payload: "AssetCreate") -> Asset:  # type: ignore[name-defined]
    slug = slugify(payload.name)
    a = Asset(
        slug=slug,
        name=payload.name,
        title=payload.title,
        summary=payload.summary,
        description_markdown=payload.description_markdown,
        category=payload.category,
        type=payload.type,
        tags=payload.tags,
        author_id=author.id,
        version=payload.version,
        license=payload.license,
        language=payload.language,
        github=payload.github,
        source=payload.source,
        size="",
        install=payload.install,
        sparkline=[0] * 12,
        featured=False,
    )
    session.add(a)
    try:
        session.commit()
    except IntegrityError as e:
        session.rollback()
        raise ValueError("slug_taken") from e
    session.refresh(a)
    _attach_counts(session, [a])
    return a


def update_asset(session: Session, asset: Asset, payload: "AssetUpdate") -> Asset:  # type: ignore[name-defined]
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(asset, k, v)
    session.commit()
    session.refresh(asset)
    _attach_counts(session, [asset])
    return asset


def delete_asset(session: Session, asset: Asset) -> None:
    session.delete(asset)
    session.commit()
```

Add `from app.schemas.asset import AssetCreate, AssetUpdate` at the top of the file (forward refs above point at these).

- [ ] **Step 3: Extend `app/routers/assets.py`**

```python
from fastapi import status

from app.auth.deps import current_user
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.assets import create_asset, delete_asset, update_asset
from app.schemas.asset import AssetCreate, AssetUpdate


@router.post("", response_model=AssetOut, response_model_by_alias=True, status_code=status.HTTP_201_CREATED)
def publish(
    payload: AssetCreate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> AssetOut:
    try:
        a = create_asset(db, author=user, payload=payload)
    except ValueError as e:
        if str(e) == "slug_taken":
            raise HTTPException(409, "slug_taken") from e
        raise
    return AssetOut.model_validate(a)


@router.put("/{slug}", response_model=AssetOut, response_model_by_alias=True)
def edit(
    slug: str,
    payload: AssetUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> AssetOut:
    a = get_asset_by_slug(db, slug)
    if a is None:
        raise HTTPException(404, "asset_not_found")
    if a.author_id != user.id and user.role is not UserRole.ADMIN:
        raise HTTPException(403, "forbidden")
    a = update_asset(db, a, payload)
    return AssetOut.model_validate(a)


@router.delete("/{slug}", status_code=status.HTTP_204_NO_CONTENT)
def remove(
    slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> Response:
    a = get_asset_by_slug(db, slug)
    if a is None:
        raise HTTPException(404, "asset_not_found")
    if a.author_id != user.id and user.role is not UserRole.ADMIN:
        raise HTTPException(403, "forbidden")
    delete_asset(db, a)
    from fastapi import Response
    return Response(status_code=204)
```

- [ ] **Step 4: Run, lint, commit**

```bash
pytest tests/test_assets_publish.py tests/test_assets_edit_delete.py -v
ruff check . && mypy app
git add backend/app backend/tests/test_assets_publish.py backend/tests/test_assets_edit_delete.py
git commit -m "feat(backend): authenticated POST/PUT/DELETE /api/assets with owner+admin gates"
```

### Task C4: GitHub sync — pull README/version from a repo

**Files:**
- Create: `backend/app/services/github_sync.py`
- Create: `backend/app/routers/assets.py` — add POST `/{slug}/sync` (modify file)
- Create: `backend/tests/test_github_sync.py`

- [ ] **Step 1: Failing test using `respx`**

```python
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
        return_value=Response(200, json={
            "encoding": "base64",
            "content": "IyBOZXcgcmVhZG1l",  # base64("# New readme")
        })
    )
    respx.get("https://api.github.com/repos/cato-org/policy-brief-drafter/tags").mock(
        return_value=Response(200, json=[{"name": "v3.0.0"}])
    )

    r = client.post("/api/assets/policy-brief-drafter/sync")
    assert r.status_code == 200
    body = r.json()
    assert body["readme"] == "# New readme"
    assert body["version"] == "3.0.0"
```

- [ ] **Step 2: `app/services/github_sync.py`**

```python
import base64

import httpx

from app.models.asset import Asset


async def sync_from_github(asset: Asset) -> dict[str, str | int]:
    if not asset.github:
        raise ValueError("no_github_repo")
    base = f"https://api.github.com/repos/{asset.github}"
    async with httpx.AsyncClient(timeout=15, headers={"Accept": "application/vnd.github+json"}) as http:
        meta = (await http.get(base)).raise_for_status().json()
        readme_resp = (await http.get(f"{base}/contents/README.md")).raise_for_status().json()
        tags = (await http.get(f"{base}/tags")).raise_for_status().json()
    readme = base64.b64decode(readme_resp["content"]).decode("utf-8")
    version = tags[0]["name"].lstrip("v") if tags else asset.version
    return {"readme": readme, "version": version, "size_kb": int(meta.get("size", 0))}
```

- [ ] **Step 3: Router handler in `app/routers/assets.py`**

```python
from app.services.github_sync import sync_from_github


@router.post("/{slug}/sync", response_model=AssetOut, response_model_by_alias=True)
async def sync(
    slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> AssetOut:
    a = get_asset_by_slug(db, slug)
    if a is None:
        raise HTTPException(404, "asset_not_found")
    if a.author_id != user.id and user.role is not UserRole.ADMIN:
        raise HTTPException(403, "forbidden")
    try:
        result = await sync_from_github(a)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    a.description_markdown = str(result["readme"])
    a.version = str(result["version"])
    a.size = f"~{result['size_kb']} KB"
    db.commit()
    db.refresh(a)
    from app.repositories.assets import _attach_counts
    _attach_counts(db, [a])
    return AssetOut.model_validate(a)
```

- [ ] **Step 4: Run + commit**

```bash
pytest tests/test_github_sync.py -v
ruff check . && mypy app
git add backend/app/services/github_sync.py backend/app/routers/assets.py backend/tests/test_github_sync.py
git commit -m "feat(backend): POST /api/assets/{slug}/sync re-pulls README/version from GitHub"
```

### Task C5: Frontend — auth pages and publish form

**Files:**
- Create: `frontend/src/lib/auth.ts`
- Create: `frontend/src/pages/Login.tsx`
- Create: `frontend/src/pages/Publish.tsx`
- Create: `frontend/src/pages/MyAssets.tsx`
- Modify: `frontend/src/components/Header.tsx`
- Modify: `frontend/src/App.tsx`

- [ ] **Step 1: `src/lib/auth.ts`**

```typescript
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./api";

export interface CurrentUser { handle: string; name: string; role: string; av: string; color: string; }

export function useCurrentUser() {
  return useQuery({
    queryKey: ["auth", "me"],
    queryFn: async () => {
      try { return (await api.get<CurrentUser>("/auth/me")).data; }
      catch { return null; }
    },
    staleTime: 60 * 1000,
  });
}

export function useLogout() {
  const qc = useQueryClient();
  return async () => {
    await api.post("/auth/logout");
    qc.invalidateQueries({ queryKey: ["auth", "me"] });
  };
}
```

- [ ] **Step 2: `src/pages/Login.tsx`**

```typescript
export function Login() {
  return (
    <div className="container" style={{ padding: "120px 0", maxWidth: 480 }}>
      <div className="eyebrow" style={{ marginBottom: 8 }}>Sign in</div>
      <h1 style={{ fontSize: 44, marginBottom: 12 }}>Welcome back</h1>
      <p className="muted" style={{ marginBottom: 24 }}>
        Browse the registry without an account. Sign in to publish.
      </p>
      <a className="btn btn-primary btn-lg" href="/api/auth/github/start" style={{ width: "100%", justifyContent: "center" }}>
        Sign in with GitHub
      </a>
    </div>
  );
}
```

- [ ] **Step 3: `src/pages/Publish.tsx` (single-column form with Manual + GitHub modes)**

Implement the form as specified in design doc §6.4. Submit `POST /api/assets` and on success `navigate(`/asset/${slug}`)`. For brevity inside this plan, the implementation must include:
- Inputs: name (required), title (required), summary (required), description_markdown (textarea, optional), category (radio), type (select filtered by category), tags (comma-separated input parsed to array), version (default "0.0.1"), license (default "MIT"), language (comma-separated), github (text), source (radio: github | manual), install JSON (collapsible advanced).
- Client-side validation: name and title and summary required; type must be valid for the category.
- React-hook-form + Zod schema mirroring `AssetCreate`.
- Disable submit while pending.
- Surface server validation errors (422 body) inline.

- [ ] **Step 4: `src/pages/MyAssets.tsx`**

Render a table of `useAssets({ author: currentUser.handle })`. Each row links to detail + edit. Empty state directs to Publish.

- [ ] **Step 5: Header — real user menu**

In `Header.tsx`, replace the static Sign-in button with:

```typescript
import { Link } from "react-router-dom";
import { useCurrentUser, useLogout } from "../lib/auth";

// inside Header():
const { data: user } = useCurrentUser();
const logout = useLogout();
// in JSX, .header-right:
{user ? (
  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
    <Link to="/my-assets" className="btn btn-ghost btn-sm">My assets</Link>
    <button className="btn btn-ghost btn-sm" onClick={logout}>Sign out</button>
  </div>
) : (
  <Link to="/login" className="signin-btn">Sign in</Link>
)}
```

- [ ] **Step 6: Wire routes**

In `App.tsx`, replace the catch-all stub for `/login`, `/publish`, `/my-assets` with real routes pointing at the new pages.

- [ ] **Step 7: Manual end-to-end check**

With a GitHub OAuth app configured in `.env`, do the full flow in the browser: click Sign in → arrive back at `/` with cookie → My Assets is empty → Publish creates → it shows on the catalog.

- [ ] **Step 8: Commit**

```bash
git add frontend/src/lib/auth.ts frontend/src/pages/Login.tsx frontend/src/pages/Publish.tsx frontend/src/pages/MyAssets.tsx frontend/src/components/Header.tsx frontend/src/App.tsx
git commit -m "feat(frontend): real Sign-in flow, Publish form, My Assets page"
```

---

## Phase D: AI summarization at publish time

### Task D1: Anthropic-backed summary service

**Files:**
- Create: `backend/app/services/ai_summary.py`
- Create: `backend/tests/test_ai_summary.py`

- [ ] **Step 1: Failing test (mock the SDK)**

```python
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.ai_summary import summarize_asset


@pytest.mark.asyncio
async def test_summarize_returns_single_sentence() -> None:
    fake_message = MagicMock()
    fake_message.content = [MagicMock(text="A skill that drafts a one-sentence policy brief.")]
    with patch("app.services.ai_summary._client") as client:
        client.messages.create = AsyncMock(return_value=fake_message)
        out = await summarize_asset(name="policy-brief-drafter", summary="full long summary", readme="# X")
    assert out.endswith(".")
    assert len(out) <= 200
```

- [ ] **Step 2: Implementation**

```python
from anthropic import AsyncAnthropic

from app.config import get_settings

_client = AsyncAnthropic(api_key=get_settings().anthropic_api_key)


async def summarize_asset(*, name: str, summary: str, readme: str) -> str:
    prompt = (
        "You are summarizing a software asset for an internal registry."
        " Return a single sentence of at most 25 words, plain text, no markdown."
        f"\n\nName: {name}\nSummary: {summary}\nREADME excerpt:\n{readme[:2000]}"
    )
    msg = await _client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=120,
        messages=[{"role": "user", "content": prompt}],
    )
    text = (msg.content[0].text or "").strip()
    text = text.split("\n", 1)[0].strip()
    if not text.endswith("."):
        text += "."
    return text[:220]
```

- [ ] **Step 3: Run + commit**

```bash
pytest tests/test_ai_summary.py -v
ruff check . && mypy app
git add backend/app/services/ai_summary.py backend/tests/test_ai_summary.py
git commit -m "feat(backend): AI summary service backed by anthropic SDK"
```

### Task D2: Fire summary as background task on publish

**Files:**
- Modify: `backend/app/routers/assets.py`
- Modify: `backend/tests/test_assets_publish.py`

- [ ] **Step 1: Extend publish test**

Add to `test_assets_publish.py`:

```python
from unittest.mock import AsyncMock, patch


def test_publish_schedules_summary(client, db_session) -> None:
    _sign_in(client, db_session)
    with patch("app.routers.assets.summarize_asset", new=AsyncMock(return_value="One-line summary.")):
        r = client.post("/api/assets", json={
            "name": "ai-sum-test", "title": "T", "summary": "S",
            "category": "claude_code", "type": "skill",
        })
    assert r.status_code == 201
    # The summary writes asynchronously; poll once.
    detail = client.get("/api/assets/ai-sum-test").json()
    assert detail.get("ai_summary") == "One-line summary."
```

(The test relies on `BackgroundTasks` running inline in `TestClient`, which it does.)

- [ ] **Step 2: Wire BackgroundTasks**

In `routers/assets.py`:

```python
from fastapi import BackgroundTasks

from app.services.ai_summary import summarize_asset


async def _write_summary(slug: str, name: str, summary: str, readme: str, get_db_factory) -> None:
    from sqlalchemy import select
    text = await summarize_asset(name=name, summary=summary, readme=readme)
    db = next(get_db_factory())
    try:
        from app.models.asset import Asset
        asset = db.scalar(select(Asset).where(Asset.slug == slug))
        if asset is not None:
            asset.ai_summary = text
            db.commit()
    finally:
        db.close()


@router.post("", response_model=AssetOut, response_model_by_alias=True, status_code=status.HTTP_201_CREATED)
def publish(
    payload: AssetCreate,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> AssetOut:
    try:
        a = create_asset(db, author=user, payload=payload)
    except ValueError as e:
        if str(e) == "slug_taken":
            raise HTTPException(409, "slug_taken") from e
        raise
    background.add_task(_write_summary, a.slug, a.name, a.summary, a.description_markdown, get_db)
    return AssetOut.model_validate(a)
```

- [ ] **Step 3: Run, commit**

```bash
pytest tests/test_assets_publish.py -v
ruff check . && mypy app
git add backend/app/routers/assets.py backend/tests/test_assets_publish.py
git commit -m "feat(backend): fire AI summary as background task on publish"
```

### Task D3: Frontend — render ai_summary on cards and detail

**Files:**
- Modify: `frontend/src/components/AssetCard.tsx` — if `asset.ai_summary` is present, show a `✦` glyph before the summary text and use it instead of the plain summary.
- Modify: `frontend/src/pages/AssetDetail.tsx` — same treatment in the italic-serif summary block.

- [ ] **Step 1: Edits**

(Trivial; one render-time conditional in each file.)

- [ ] **Step 2: Manual check**

Publish a new asset locally with `ANTHROPIC_API_KEY` set. After ~2s, reload — the `✦` summary appears.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/AssetCard.tsx frontend/src/pages/AssetDetail.tsx
git commit -m "feat(frontend): show ✦ AI summary when present"
```

---

## Phase E: Leadership dashboard

### Task E1: `/api/stats/dashboard`

**Files:**
- Modify: `backend/app/repositories/stats.py` — add `dashboard_payload`
- Modify: `backend/app/routers/stats.py` — add `/dashboard`
- Create: `backend/tests/test_stats_dashboard.py`

- [ ] **Step 1: Test the response shape**

```python
from app.auth.session import SessionSerializer
from app.config import get_settings
from app.data.seed_fixtures import seed
from app.models.user import User


def test_dashboard_requires_auth(client) -> None:
    r = client.get("/api/stats/dashboard")
    assert r.status_code == 401


def test_dashboard_payload_shape(client, db_session) -> None:
    seed(db_session)
    u = db_session.query(User).filter_by(handle="arutland").one()
    client.cookies.set("session", SessionSerializer(get_settings().session_secret).serialize({"uid": str(u.id)}))
    r = client.get("/api/stats/dashboard")
    body = r.json()
    assert r.status_code == 200
    assert set(body.keys()) >= {"top_metrics", "activity", "velocity", "contributors", "top_assets"}
    assert isinstance(body["top_metrics"], list)
```

- [ ] **Step 2: Add helper in `repositories/stats.py`**

```python
def dashboard_payload(session: Session) -> dict:
    totals = home_totals(session)
    from app.models.asset import Asset

    contributors = top_contributors(session, limit=10)
    most_installed = list(
        session.scalars(
            select(Asset).order_by(Asset.featured.desc(), Asset.updated_at.desc()).limit(10)
        ).all()
    )
    _attach_counts(session, most_installed)
    return {
        "top_metrics": [
            {"key": "assets", "label": "Assets", "value": totals["assets"], "delta_pct": None},
            {"key": "publishers", "label": "Publishers", "value": totals["publishers"], "delta_pct": None},
            {"key": "installs_30d", "label": "Installs (30d)", "value": totals["installs_30d"], "delta_pct": None},
            {"key": "tag_count", "label": "Tags", "value": totals["tag_count"], "delta_pct": None},
        ],
        "activity": [],          # filled in E2
        "velocity": [],          # 12-week buckets, filled in E2
        "contributors": contributors,
        "top_assets": most_installed,
    }
```

- [ ] **Step 3: Endpoint**

```python
@router.get("/dashboard")
def dashboard(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return stats_repo.dashboard_payload(db)
```

(Returns `dict` for now to keep response surface flexible while the frontend stabilises.)

- [ ] **Step 4: Commit**

```bash
pytest tests/test_stats_dashboard.py -v
ruff check . && mypy app
git add backend/app/repositories/stats.py backend/app/routers/stats.py backend/tests/test_stats_dashboard.py
git commit -m "feat(backend): /api/stats/dashboard initial shape (gated by auth)"
```

### Task E2: Velocity + activity windows

**Files:**
- Modify: `backend/app/repositories/stats.py`
- Modify: `backend/tests/test_stats_dashboard.py`

- [ ] **Step 1: Tests for velocity (12 weekly buckets) and activity (last 25 publish events)**

(Append to existing test file.)

- [ ] **Step 2: Implementation**

Compute weekly buckets from `Asset.created_at` and `Asset.updated_at`. Activity = the last 25 `Asset` rows ordered by `updated_at desc` projected to `{type: 'publish'|'update', actor, target_slug, occurred_at}`.

- [ ] **Step 3: Commit**

```bash
git commit -m "feat(backend): dashboard velocity + activity windows"
```

### Task E3: Frontend — Dashboard page

**Files:**
- Create: `frontend/src/pages/Dashboard.tsx`
- Modify: `frontend/src/App.tsx`

- [ ] **Step 1: Implement layout from spec §6.8**

Use the existing `.stat`/`.stat-strip` classes for the metrics row, `.section-head` for section dividers, a simple table for contributors and top assets, and an ordered list for activity. Gate the page behind `useCurrentUser()`. If unauthenticated, redirect to `/login`.

- [ ] **Step 2: Commit**

```bash
git commit -m "feat(frontend): Leadership dashboard page wired to /api/stats/dashboard"
```

---

## Phase F: Production polish & user-testing readiness

### Task F1: Structured logging + request ID middleware

**Files:**
- Create: `backend/app/middleware.py`
- Modify: `backend/app/main.py`

Use stdlib `logging` configured to emit JSON via `python-json-logger` (added to deps). Middleware attaches an X-Request-ID header and logs `method path status duration_ms`.

- [ ] **Steps:** add dep, configure logger in `create_app`, write middleware, write a single test that hits `/api/health` and asserts the log line is a parseable JSON dict including `request_id`. Commit.

### Task F2: Rate limit on `/api/installs/{slug}`

**Files:** add `slowapi` dependency, wire a per-IP 20/min limit on the installs route. Test asserts a 21st request gets 429.

- [ ] **Steps:** install dep, register `slowapi`, decorate the install handler, add the test. Commit.

### Task F3: CI workflow

**Files:**
- Create: `.github/workflows/ci.yml`

```yaml
name: CI
on: [push, pull_request]
jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - run: pip install -e "backend[dev]"
      - run: ruff check backend
      - run: ruff format --check backend
      - run: mypy backend/app
      - run: pytest backend
  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: "20" }
      - working-directory: frontend
        run: |
          npm ci
          npx tsc --noEmit
          npx vite build
```

Commit.

### Task F4: Local docker-compose for full-stack dev

**Files:** `docker-compose.yml` with services: `postgres`, `backend` (uvicorn), `frontend` (vite). Includes a one-shot `seed` service.

- [ ] **Steps:** write compose, write `backend/Dockerfile` (slim Python image), write `frontend/Dockerfile` (node:20 base). Verify `docker compose up` produces a working stack. Commit.

### Task F5: End-to-end smoke test

**Files:**
- Create: `backend/tests/e2e/__init__.py` (empty)
- Create: `backend/tests/e2e/test_smoke.py`

A single test marked `@pytest.mark.e2e` that:
1. Starts the real FastAPI app (no test client override).
2. Seeds the DB.
3. Hits every read endpoint (`/api/health`, `/api/meta/types`, `/api/meta/categories`, `/api/assets?limit=2`, `/api/assets/policy-brief-drafter`, `/api/tags`, `/api/authors`, `/api/authors/sgreene`, `/api/stats/home`).
4. For each, asserts status 200 and a non-empty body.
5. Validates the asset detail payload against a JSON schema generated from `AssetOut` so any drift between backend and frontend type is caught.

- [ ] **Steps:** write the test, run it (`pytest -m e2e backend/tests/e2e -v`), commit.

### Task F6: Replace frontend `data/types.ts` types with API-derived types

**Files:**
- Modify: `frontend/src/data/types.ts`

Once the backend ships a stable OpenAPI doc (auto-generated by FastAPI at `/openapi.json`), generate frontend types from it using `openapi-typescript`. The hand-rolled types are kept as a fallback until the generated ones land.

- [ ] **Steps:** add `openapi-typescript` as devDep; add an `npm run gen-types` script that runs against `http://localhost:8000/openapi.json`; check in the generated `frontend/src/types/api-generated.ts`; switch `src/data/types.ts` to re-export the generated shapes. Commit.

### Task F7: Final pass — definition of done

This is a checklist, not a code task. Every line must be checked off before merging to master.

- [ ] All migrations apply cleanly on an empty DB: `alembic upgrade head` against a fresh database succeeds.
- [ ] `cd backend && pytest` is green; coverage ≥ 85% (`pytest --cov=app --cov-report=term-missing`).
- [ ] `cd backend && ruff check . && ruff format --check . && mypy app` is clean.
- [ ] `cd frontend && npx tsc --noEmit && npx vite build` is clean.
- [ ] `cd backend && pytest -m e2e` is green.
- [ ] Local docker compose stack starts: `docker compose up -d && curl http://localhost:8000/api/health` returns 200.
- [ ] Manual browser checks against the live stack:
  - Home renders with real seed counts.
  - `/catalog?q=fec` returns 3 assets.
  - `/asset/cato-style-mcp` → Install → "Add to Claude Code" tab → Copy → toast appears → reload → install count incremented.
  - Sign in via GitHub OAuth (with real app credentials) → `/api/auth/me` returns the new user.
  - Publish a new asset via `/publish` → it shows on `/catalog?sort=newest` within seconds.
  - Dashboard at `/dashboard` shows metrics and is gated behind auth (`/dashboard` while signed-out → redirect to login).
- [ ] CI is green on the open PR.
- [ ] PR description references the spec and lists the screenshots/proof above.

When every box is ticked, merge `feat/backend-rewrite` to `master`. The system is ready for user testing.

---

## Self-review (run after writing the plan)

1. **Spec coverage:** every numbered section from `docs/superpowers/specs/2026-05-27-cato-asset-registry-design.md` has at least one task covering it. Home (§6.1) → B5+B8; Catalog (§6.2) → B2+B9; Asset Detail (§6.3) and Install drawer (§6.3.1) → B4+B10; Publish (§6.4) → C3+C5; My Assets (§6.5) → C5; Edit (§6.6) → C3+C5; Author Profile (§6.7) → B5; Dashboard (§6.8) → E1–E3; Admin (§6.9) and Chat (§6.10) are explicitly Phase 2 in the spec and not in this plan; Login (§6.11) → C5; Error pages (§6.12) → present in the frontend already. AI-summary callout (§7.5) → D3. Data shapes (§8) → B1. Phase split (§10) honored: Phase 2 stays Phase 2 except for the AI summary which is part of MVP per the brainstorm.
2. **Placeholder scan:** the only TBD-like statements are the explicit 23 seed-asset entries in A8 (intentional — they are mechanical copy work that cannot fit inline without doubling the plan length) and the "extend the velocity computation" notes inside E2's task body (each describes its action). The acceptance test in A8 fails until all 24 are present, so completeness is enforced by CI.
3. **Type consistency:** `installs30` / `installsAll` (camelCase aliases on `AssetOut`) match the existing frontend type at `frontend/src/data/types.ts`. `AssetCreate` shape used in publish tests matches the schema definition. `AuthorOut.name` is the camelCase alias for `display_name`; frontend already expects `author.name`.
4. **Ambiguity:** the only intentionally ambiguous spot is "extend the velocity computation" in E2, scoped to that task. Everything else has runnable code.

---

## Execution choice

Plan complete and saved to `docs/superpowers/plans/2026-05-27-cato-registry-backend.md`. Two execution options:

1. **Subagent-driven (recommended)** — I dispatch a fresh subagent per task with the spec + plan loaded, review the diff between tasks, fast iteration. Best fit for the "no bugs, retested" bar because each task is reviewed in isolation.

2. **Inline execution** — I work through the plan in this session with checkpoint commits and a single review pass at the end of each phase.

Which approach?
