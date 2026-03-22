# Waypoint Visibility Dashboard - Task Queue

## How to Use This File

Each task is a single Claude Code session. Start fresh context per task.

**Per-task workflow:**
1. Read the task below
2. Read ONLY the docs/sections listed in `READ:`
3. Check `DEPENDS ON:` - verify those files exist
4. Build what's in `CREATE:` / `MODIFY:`
5. Run the `VALIDATE:` command
6. If clean, task is done. Move to next.

**Rules:**
- Never read all docs at once. Only read what the task says.
- Never modify files outside your `CREATE:` / `MODIFY:` list.
- If a task says "frozen" in a dependency, that file MUST NOT be edited.
- Each task targets <= 200 lines of new code. If you are writing more, stop and check.

**Parallelism:** Tasks with no shared dependencies can run in separate worktrees simultaneously.

---

## Dependency DAG

```
001-scaffolding
  ├── 002-backend-auth
  ├── 003-frontend-layout
  │   └── 004-dashboard-grid
  │       └── 005-workstream-card
  └── 006-database-schema
      └── 007-api-endpoints
          ├── 008-status-aggregation
          └── 009-risk-detection
              └── 010-claude-integration
                  └── 011-notifications
                      └── 012-testing-e2e
                          └── 013-deployment
```

---

## PHASE 0: Foundation

### Task 001 - Project Scaffolding
- **READ:** `docs/01-ARCHITECTURE.md` (tech stack, directory structure), `docs/06-IMPLEMENTATION-PLAN.md` (Phase 0)
- **DEPENDS ON:** Nothing (first task)
- **CREATE:**
  - `package.json` with React 18, Vite, TypeScript dependencies
  - `pyproject.toml` with FastAPI, SQLAlchemy, Pydantic dependencies
  - `tsconfig.json`, `vite.config.ts`, `pytest.ini`
  - Directory structure per architecture doc
  - `.env.example` with AWS, SWA SSO, Claude API keys
  - `docker-compose.yml` for local PostgreSQL + Redis
- **VALIDATE:** `cd backend && python -m pytest && cd ../frontend && npm run typecheck && npm run test`
- **FROZEN AFTER:** Directory structure, config files

<!--
TASK TEMPLATE - Copy for each new task:

### Task NNN - Title
- **READ:** `docs/XX-DOCNAME.md` (specific sections)
- **DEPENDS ON:** NNN (task numbers)
- **CREATE:**
  - `path/to/file1.ts`
  - `path/to/file2.ts`
- **MODIFY:**
  - `path/to/existing.ts` - Add X functionality
- **VALIDATE:** `npm run typecheck && npm run test -- --filter=task-nnn`
- **FROZEN AFTER:** (files that become immutable)

RULES:
- <= 200 lines of new code per task
- One concern per task (do not mix DB + UI + API)
- Every task MUST have a VALIDATE command
- READ should be surgical - specific sections, not whole docs
-->

---

## PHASE 1: Core Features
<!-- Add tasks here -->

---

## PHASE 2: Advanced Features
<!-- Add tasks here -->

---

## PHASE 3: Intelligence / Integration
<!-- Add tasks here -->

---

## PHASE 4: Polish & Ship
<!-- Add tasks here -->
