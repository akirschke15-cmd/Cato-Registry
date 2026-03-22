# Waypoint Visibility Dashboard - System Architecture

> Tech stack, deployment model, directory structure, RBAC, AWS infrastructure

## Overview

**Waypoint Visibility Dashboard** is a cross-workstream observability platform for Southwest Airlines' Waypoint program. Built to give Tamara (skip-level leader) real-time visibility into 5 concurrent workstreams (Change Management, Agent Design, Governance Alignment, AgentOps, Platform) with AI-powered status aggregation and risk detection.

**Backend**: FastAPI 0.104+ (Python 3.11+) running on AWS ECS Fargate, with PostgreSQL 15 on RDS for persistence and Redis for caching/sessions.

**Frontend**: React 18 with Vite bundler, TypeScript 5+, deployed to S3/CloudFront CDN. Authentication via SWA SSO (SAML) with JWT session tokens (15-min TTL).

**AI Layer**: Claude 3.5 Sonnet via Anthropic API for status aggregation, risk detection, and executive summary generation.

**Observability**: CloudWatch for logs/metrics, optional Grafana dashboards for operational visibility.

**Deployment**: AWS ECS (backend), S3/CloudFront (frontend), RDS (PostgreSQL), API Gateway (request routing).

## Details

### Directory Structure

```
waypoint-dashboard/
├── backend/                    # FastAPI application
│   ├── app/
│   │   ├── main.py            # FastAPI app initialization
│   │   ├── models/            # SQLAlchemy models
│   │   │   ├── workstream.py
│   │   │   ├── status_entry.py
│   │   │   ├── milestone.py
│   │   │   ├── risk_flag.py
│   │   │   └── user.py
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── api/               # API route handlers
│   │   │   ├── workstreams.py
│   │   │   ├── statuses.py
│   │   │   ├── milestones.py
│   │   │   ├── risks.py
│   │   │   └── ai_summarize.py
│   │   ├── services/          # Business logic
│   │   │   ├── workstream_service.py
│   │   │   ├── ai_service.py  # Claude API integration
│   │   │   └── risk_detector.py
│   │   ├── middleware/        # Auth, CORS, logging
│   │   ├── db/                # Database setup
│   │   └── config.py          # Settings (env vars)
│   ├── tests/                 # pytest test files
│   ├── migrations/            # Alembic DB migrations
│   ├── requirements.txt
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/                   # React/Vite application
│   ├── src/
│   │   ├── main.tsx           # React entry point
│   │   ├── App.tsx
│   │   ├── pages/             # Page components
│   │   │   ├── DashboardPage.tsx
│   │   │   ├── WorkstreamDetail.tsx
│   │   │   └── LoginPage.tsx
│   │   ├── components/        # Reusable components
│   │   │   ├── ui/            # Design system (Button, Input, Card, etc.)
│   │   │   ├── DashboardGrid.tsx
│   │   │   ├── WorkstreamCard.tsx
│   │   │   ├── RiskBadge.tsx
│   │   │   └── Header.tsx
│   │   ├── hooks/             # React hooks
│   │   │   ├── useWorkstreams.ts
│   │   │   └── useAuth.ts
│   │   ├── lib/               # Utilities
│   │   │   ├── api.ts         # API client (axios/fetch)
│   │   │   ├── auth.ts        # SSO/JWT handling
│   │   │   └── colors.ts      # Design tokens
│   │   ├── types/             # Shared TypeScript types
│   │   └── styles/            # Global CSS
│   ├── public/                # Static assets
│   ├── tests/                 # Vitest test files
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── Dockerfile
├── terraform/                 # AWS infrastructure as code
│   ├── main.tf                # ECS, ALB, CloudFront
│   ├── rds.tf                 # PostgreSQL RDS
│   ├── iam.tf                 # IAM roles/policies
│   └── variables.tf
├── docker-compose.yml         # Local dev environment
├── .env.example
└── README.md
```

### Tech Stack

| Layer | Technology | Version | Purpose |
|-------|-----------|---------|---------|
| **Frontend** | React | 18.2+ | UI framework |
| | Vite | 5.0+ | Build tooling |
| | TypeScript | 5.3+ | Type safety |
| | TailwindCSS | 3.3+ | Styling |
| | Axios | 1.6+ | HTTP client |
| **Backend** | FastAPI | 0.104+ | API framework |
| | SQLAlchemy | 2.0+ | ORM |
| | Pydantic | 2.0+ | Validation |
| | python-jose | 3.3+ | JWT |
| | httpx | 0.25+ | Async HTTP |
| **Database** | PostgreSQL | 15 | Primary datastore |
| | Alembic | 1.12+ | Migrations |
| **Cache/Session** | Redis | 7.0+ | Session store, caching |
| **AI** | Anthropic API | v1 | Claude 3.5 Sonnet |
| **Deployment** | AWS ECS | Fargate | Compute |
| | AWS RDS | PostgreSQL | Managed database |
| | AWS S3 | - | Static asset hosting |
| | AWS CloudFront | - | CDN |
| | AWS API Gateway | - | Request routing |
| | AWS CloudWatch | - | Observability |

### Key Architectural Decisions

**1. Monorepo structure**: Single repo with `/backend` and `/frontend` for tight coupling during development, easy local iteration.

**2. Fastapi over Django**: Lightweight, async-native, better performance for real-time workstream updates.

**3. React SPA with server-rendered layout**: Frontend is a Vite SPA for interactive updates, but critical layout is pre-rendered for SEO and fast first paint.

**4. Claude API for status aggregation**: Instead of hardcoded business logic, Claude internalizes the complexity of multi-stream cross-correlation, anomaly detection, and executive summary generation.

**5. JWT + SSO over session-only auth**: SWA SSO (SAML) handles enterprise identity, JWT provides stateless API authentication with short TTL (15 min) for security.

**6. PostgreSQL for strong consistency**: Waypoint status is mission-critical. Postgres guarantees ACID compliance and proper referential integrity (unlike NoSQL).

**7. Redis for session storage**: JWT stored server-side in Redis for instant logout capability if needed; also enables cross-region session failover.

**8. ECS Fargate over Lambda**: Persistent background jobs (risk detection polling, metric aggregation) are easier with ECS. Lambda would require Step Functions complexity.

### Multi-tenancy & RBAC

**Not multi-tenant**: This is an internal SWA tool. Single organization, single tenant.

**RBAC Model**:
- **Admin**: Full access to all workstreams, settings, risk management
- **Lead**: Read/write on assigned workstream(s), read-only on others
- **Viewer**: Read-only on all workstreams (for read-only stakeholders)

Roles are fetched from SWA SSO directory during SAML login.

### Deployment Pipeline

```
Local (docker-compose)
  ↓ (git push)
CI/CD (GitHub Actions)
  ├── Run backend tests (pytest)
  ├── Run frontend tests (vitest)
  ├── Type check (mypy, tsc)
  ├── Lint (black, eslint)
  ├── Build Docker images
  └── Push to ECR
     ↓
AWS ECS
  ├── Update task definition
  ├── Deploy to Fargate
  └── Run smoke tests
     ↓
AWS CloudFront
  ├── Upload frontend bundle
  └── Invalidate cache
```
