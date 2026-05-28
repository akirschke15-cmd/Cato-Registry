# CATO Registry Backend

FastAPI service powering the registry. Python 3.11+, SQLAlchemy 2.x, Alembic.

## Quickstart

```bash
cd backend
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
cp .env.example .env                                  # then fill in secrets
alembic upgrade head
python -m app.data.seed_fixtures                      # one-shot seed
uvicorn app.main:app --reload --port 8000
```

## Tests

```bash
pytest                  # unit + integration
pytest tests/e2e -m e2e # end-to-end smoke
ruff check . && mypy app
```
