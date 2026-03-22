# Waypoint Visibility Dashboard - Implementation Plan

## Phase Overview

| Phase | Name | Duration | Focus |
|-------|------|----------|-------|
| 0 | Foundation | 3 days | Scaffolding, DB schema, design system, auth setup |
| 1 | Core Dashboard | 1 week | Workstream list, status cards, basic detail view, API endpoints |
| 2 | AI Aggregation | 1 week | Claude integration, status summarization, risk detection |
| 3 | Notifications & Polish | 1 week | Email alerts, risk notification, edge cases, error handling |
| 4 | Testing & Deploy | 3 days | E2E tests, AWS deployment, smoke tests, documentation |

## File Structure

```
waypoint-dashboard/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI entry point
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── workstream.py          # SQLAlchemy Workstream model
│   │   │   ├── status_entry.py        # StatusEntry model
│   │   │   ├── milestone.py           # Milestone model
│   │   │   ├── risk_flag.py           # RiskFlag model
│   │   │   └── user.py                # User model
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── workstream.py          # Pydantic schemas
│   │   │   ├── status_entry.py
│   │   │   ├── milestone.py
│   │   │   ├── risk_flag.py
│   │   │   └── user.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── router.py              # Main router, includes all sub-routers
│   │   │   ├── workstreams.py         # GET /workstreams, POST, PUT, GET {id}
│   │   │   ├── status_entries.py      # POST /workstreams/{id}/status-entries
│   │   │   ├── milestones.py          # GET/POST /workstreams/{id}/milestones
│   │   │   ├── risks.py               # GET/POST /workstreams/{id}/risks
│   │   │   ├── auth.py                # POST /auth/login, /auth/refresh, /auth/logout
│   │   │   ├── users.py               # GET /users/me
│   │   │   └── ai_summarize.py        # POST /workstreams/summarize
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── workstream_service.py  # CRUD + business logic
│   │   │   ├── ai_service.py          # Claude API integration
│   │   │   └── risk_detector.py       # Risk detection logic
│   │   ├── middleware/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                # JWT validation
│   │   │   ├── cors.py                # CORS setup
│   │   │   └── logging.py             # Request/response logging
│   │   ├── db/
│   │   │   ├── __init__.py
│   │   │   ├── database.py            # SQLAlchemy session setup
│   │   │   ├── base.py                # Base model class
│   │   │   └── seed.py                # Local dev seed data
│   │   ├── config.py                  # Settings (Pydantic BaseSettings)
│   │   └── dependencies.py            # Dependency injection (get_db, get_current_user)
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py                # pytest fixtures
│   │   ├── test_auth.py
│   │   ├── test_workstreams.py
│   │   ├── test_status_entries.py
│   │   ├── test_milestones.py
│   │   ├── test_risks.py
│   │   └── test_ai_service.py
│   ├── migrations/                     # Alembic migration files
│   │   ├── versions/
│   │   │   ├── 001_initial_schema.py
│   │   │   └── ...
│   │   ├── env.py
│   │   └── script.py.mako
│   ├── requirements.txt
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── pytest.ini
│   ├── .env.example
│   ├── docker-compose.override.yml    # Local only, for DB
│   ├── Dockerfile
│   └── README.md
├── frontend/
│   ├── src/
│   │   ├── main.tsx                   # Vite entry point
│   │   ├── App.tsx                    # Root component
│   │   ├── pages/
│   │   │   ├── LoginPage.tsx
│   │   │   ├── DashboardPage.tsx
│   │   │   ├── WorkstreamListPage.tsx
│   │   │   ├── WorkstreamDetailPage.tsx
│   │   │   ├── SettingsPage.tsx
│   │   │   └── NotFoundPage.tsx
│   │   ├── components/
│   │   │   ├── ui/
│   │   │   │   ├── Button.tsx
│   │   │   │   ├── Card.tsx
│   │   │   │   ├── Badge.tsx
│   │   │   │   ├── Modal.tsx
│   │   │   │   ├── Input.tsx
│   │   │   │   ├── Select.tsx
│   │   │   │   ├── ProgressBar.tsx
│   │   │   │   ├── Spinner.tsx
│   │   │   │   ├── Avatar.tsx
│   │   │   │   └── Tooltip.tsx
│   │   │   ├── layout/
│   │   │   │   ├── MainLayout.tsx
│   │   │   │   ├── Sidebar.tsx
│   │   │   │   ├── Header.tsx
│   │   │   │   └── UserMenu.tsx
│   │   │   ├── dashboard/
│   │   │   │   ├── DashboardGrid.tsx
│   │   │   │   ├── WorkstreamCard.tsx
│   │   │   │   ├── HealthSummary.tsx
│   │   │   │   ├── ExecutiveSummary.tsx
│   │   │   │   └── RecentActivities.tsx
│   │   │   ├── workstream/
│   │   │   │   ├── WorkstreamHeader.tsx
│   │   │   │   ├── WorkstreamTabs.tsx
│   │   │   │   ├── MilestoneList.tsx
│   │   │   │   ├── RiskList.tsx
│   │   │   │   ├── StatusTimeline.tsx
│   │   │   │   └── AIInsights.tsx
│   │   │   └── common/
│   │   │       ├── LoadingState.tsx
│   │   │       ├── ErrorState.tsx
│   │   │       ├── EmptyState.tsx
│   │   │       └── Toast.tsx
│   │   ├── hooks/
│   │   │   ├── useWorkstreams.ts
│   │   │   ├── useAuth.ts
│   │   │   ├── useWorkstreamDetail.ts
│   │   │   ├── useFetch.ts
│   │   │   └── useLocalStorage.ts
│   │   ├── lib/
│   │   │   ├── api.ts                 # Axios instance + interceptors
│   │   │   ├── auth.ts                # SSO/JWT token handling
│   │   │   ├── colors.ts              # Design token exports
│   │   │   └── utils.ts               # Helper functions
│   │   ├── types/
│   │   │   ├── workstream.ts
│   │   │   ├── user.ts
│   │   │   ├── api.ts                 # API response types
│   │   │   └── ui.ts                  # UI component prop types
│   │   ├── styles/
│   │   │   ├── global.css             # Global styles + design tokens
│   │   │   ├── tailwind.css           # Tailwind imports
│   │   │   └── fonts.css              # Font imports
│   │   └── vite-env.d.ts
│   ├── tests/
│   │   ├── setup.ts                   # Vitest setup
│   │   ├── DashboardPage.test.tsx
│   │   ├── WorkstreamCard.test.tsx
│   │   ├── hooks/
│   │   │   └── useWorkstreams.test.ts
│   │   └── lib/
│   │       └── api.test.ts
│   ├── public/
│   │   ├── favicon.ico
│   │   ├── logo.svg                   # SWA logo
│   │   └── robots.txt
│   ├── .env.example
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── vitest.config.ts
│   ├── tailwind.config.js
│   ├── Dockerfile
│   └── README.md
├── terraform/
│   ├── main.tf                        # ECS cluster, ALB, security groups
│   ├── rds.tf                         # PostgreSQL RDS
│   ├── s3_cloudfront.tf               # S3 bucket + CloudFront distribution
│   ├── iam.tf                         # IAM roles for ECS tasks
│   ├── variables.tf
│   ├── outputs.tf
│   ├── terraform.tfvars.example
│   └── README.md
├── docker-compose.yml                 # Local dev: FastAPI + React + Postgres + Redis
├── .env.example
├── .gitignore
├── README.md
└── DEPLOYMENT.md
```

## Backend Dependencies (requirements.txt)

```
fastapi==0.104.1
uvicorn==0.24.0
sqlalchemy==2.0.23
alembic==1.12.1
pydantic==2.5.0
pydantic-settings==2.1.0
psycopg2-binary==2.9.9
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6
httpx==0.25.2
anthropic==0.7.1
python-dotenv==1.0.0
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-cov==4.1.0
black==23.12.0
ruff==0.1.8
mypy==1.7.1
```

## Frontend Dependencies (package.json)

```json
{
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.20.1",
    "axios": "^1.6.2",
    "zod": "^3.22.4",
    "@hookform/resolvers": "^3.3.4",
    "react-hook-form": "^7.48.0",
    "zustand": "^4.4.1",
    "clsx": "^2.0.0",
    "date-fns": "^2.30.0"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4.2.1",
    "typescript": "^5.3.3",
    "vite": "^5.0.8",
    "vitest": "^1.1.0",
    "@testing-library/react": "^14.1.2",
    "@testing-library/jest-dom": "^6.1.5",
    "tailwindcss": "^3.3.6",
    "autoprefixer": "^10.4.16",
    "postcss": "^8.4.32",
    "eslint": "^8.55.0",
    "prettier": "^3.1.1"
  }
}
```
