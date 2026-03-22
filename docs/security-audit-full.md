# Waypoint Visibility Dashboard — Security Audit

**Date:** 2026-03-22
**Auditors:** 4 parallel security-reviewer agents
**Scope:** Full stack — auth, API, database, client, infrastructure

## Summary

| Severity | Count |
|----------|-------|
| CRITICAL | 5     |
| HIGH     | 14    |
| MEDIUM   | 12    |
| LOW      | 6     |
| INFO     | 3     |
| **TOTAL**| **40**|

---

## CRITICAL Findings (5)

### CRIT-01 — Hardcoded JWT secret key ships as production fallback
- **File:** `backend/app/config.py:18`
- **Description:** `JWT_SECRET_KEY` defaults to `"super-secret-dev-key-change-in-production"`. If the env var is missing at deploy, all JWTs are signed with a publicly-known key. Any attacker can forge admin tokens.
- **Fix:** Remove the default. Add a `field_validator` that rejects this string and enforces minimum 32-char length. App should crash on startup if missing.

### CRIT-02 — Dev-login endpoint registered unconditionally
- **File:** `backend/app/api/auth.py:~127`
- **Description:** `/auth/dev-login` mints arbitrary-role JWTs including admin. It's registered in the router in every environment — only guarded by `if not settings.DEBUG`. One misconfigured env var = full auth bypass.
- **Fix:** Conditionally register the route at router construction time: `if settings.DEBUG: router.add_api_route(...)`. Never include in production router.

### CRIT-03 — Email inbound endpoint has zero authentication
- **File:** `backend/app/api/integrations.py:~204`
- **Description:** `POST /integrations/email/inbound` accepts arbitrary payloads with no auth, no SNS signature verification. Anyone on the internet can inject fake status updates.
- **Fix:** Implement AWS SNS message signature verification, or require API key auth.

### CRIT-04 — No rate limiting on AI endpoints
- **File:** `backend/app/api/ai_summarize.py`, `digest.py`, `risk_scan.py`
- **Description:** AI endpoints call Claude API on every request with no caching or rate limiting. An authenticated user can exhaust the Anthropic API budget in hours.
- **Fix:** Add per-user rate limiting (e.g., slowapi). Implement Redis-based response caching with TTL.

### CRIT-05 — Hardcoded database credentials in committed files
- **File:** `backend/app/config.py:12`, `backend/alembic.ini:59`
- **Description:** Literal `postgresql://postgres:postgres@localhost:5432/waypoint_dev` is committed. While overridden at runtime, it's in git history and misleads deployments.
- **Fix:** Remove defaults. Use env-only configuration. Alembic should use a placeholder like `driver://user:pass@host/db`.

---

## HIGH Findings (14)

| # | Area | File | Issue |
|---|------|------|-------|
| H-01 | Auth | `main.py:21-23` | OpenAPI docs (`/docs`, `/redoc`) exposed in production with no env gate |
| H-02 | Auth | `middleware/auth.py` | No token revocation on logout — JWT remains valid until expiry |
| H-03 | Auth | `main.py:28` | CORS origin hardcoded to `localhost:5173` — production frontend will be blocked |
| H-04 | Auth | `main.py:30-31` | CORS `allow_methods=*` + `allow_headers=*` + `allow_credentials=True` is overly permissive |
| H-05 | API | `workstreams.py`, `milestones.py`, `risks.py` | Lead users can modify ANY workstream — no ownership check (IDOR) |
| H-06 | API | `risks.py` | `GET /workstreams/{id}/risks` has no pagination/LIMIT — DoS vector |
| H-07 | API | `digest.py` | `POST /digest/send` accepts arbitrary recipient list with no domain allowlist or length cap |
| H-08 | API | `slack_events.py` | Signature verification silently skipped when `SLACK_SIGNING_SECRET` is empty but `SLACK_ENABLED=True` |
| H-09 | API | `slack_events.py` | `/integrations/slack/health` reveals secret configuration state without auth |
| H-10 | DB | `status_entry.py`, `milestone.py`, `risk_flag.py` | Missing `ondelete="CASCADE"` on child table FKs — parent delete raises constraint error |
| H-11 | DB | `status_entry.py`, `milestone.py`, `risk_flag.py` | No soft-delete (`deleted_at`) — hard deletes destroy audit trail |
| H-12 | DB | `trends_service.py:36-43` | `get_snapshots_for_workstream` has no LIMIT — unbounded query |
| H-13 | Client | `frontend/index.html`, infrastructure | No Content-Security-Policy header anywhere in the stack |
| H-14 | Client | `backend/Dockerfile` | Container runs as root — no `USER` directive |

---

## MEDIUM Findings (12)

| # | Issue |
|---|-------|
| M-01 | `SameSite=lax` on JWT cookie instead of `strict` — no CSRF protection |
| M-02 | Rate limiting declared in config but not wired to any middleware |
| M-03 | Dual JWT decode paths (middleware + dependency) can diverge |
| M-04 | Logout endpoint is unauthenticated — no user context for audit logging |
| M-05 | No DB-level `CHECK` constraint on `progress_percentage` (0-100) |
| M-06 | `Workstream.name` has no `unique=True` constraint — duplicates possible |
| M-07 | Seed file contains SWA-looking email addresses (`tamara.k@wnco.com`) |
| M-08 | `StatusEntry.status_at` is free-form `String(50)` with no enum constraint |
| M-09 | No startup validator ensures critical secrets are non-empty |
| M-10 | `.env.example` sets `RATE_LIMIT_PER_MINUTE=999` — copied to prod disables limits |
| M-11 | PDF export renders server HTML as blob without sanitization — stored XSS vector |
| M-12 | `frontend/nginx.conf` referenced in Dockerfile but doesn't exist — build will fail |

---

## LOW Findings (6)

| # | Issue |
|---|-------|
| L-01 | `User.assigned_workstreams` ARRAY(UUID) has no FK referential integrity |
| L-02 | `Workstream.owner_id` missing database index |
| L-03 | SAML callback route not yet implemented |
| L-04 | No security response headers (X-Frame-Options, HSTS, X-Content-Type-Options) |
| L-05 | N+1 query patterns in batch operations (aggregator, trends, risk service) |
| L-06 | Alembic offline mode would use hardcoded credential from ini file |

---

## INFO (3)

| # | Issue |
|---|-------|
| I-01 | `python-jose` has permissive version pin — consider switching to `PyJWT` |
| I-02 | `auth.ts` frontend module referenced but doesn't exist |
| I-03 | ServiceNow password stored as plain env var (expected for service accounts) |

---

## Clean Areas Confirmed

- SQLAlchemy ORM used throughout — **no raw SQL injection vectors found**
- JWT algorithm explicitly pinned to HS256 — **no algorithm confusion attacks**
- `hmac.compare_digest` used for Slack signature verification — **timing-safe**
- S3 fully private with OAC — **no public bucket exposure**
- RDS encrypted at rest, not publicly accessible
- IAM roles follow least-privilege with condition constraints
- Secrets fetched from AWS Secrets Manager at ECS task start
- Dev fallback data gated behind `import.meta.env.DEV` — tree-shaken in prod builds
- `.gitignore` correctly excludes all `.env` variants
- `model_dump(exclude_unset=True)` prevents mass-assignment on PATCH endpoints

---

## Recommended Fix Priority

1. **Immediate (pre-deploy):** CRIT-01, CRIT-02, CRIT-03, CRIT-04, CRIT-05, H-01, H-03, H-04, H-13, H-14
2. **Before first user data:** H-05, H-06, H-07, H-10, H-11, M-05, M-12
3. **Before org rollout:** H-02, H-08, H-09, H-12, M-01, M-02, L-04
4. **Backlog:** Everything else
