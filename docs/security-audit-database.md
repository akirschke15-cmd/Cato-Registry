# Security Audit: Database & Models Layer

**Project:** Waypoint Visibility Dashboard
**Audit Date:** 2026-03-22
**Auditor:** Security Reviewer Agent (claude-sonnet-4-6)
**Scope:** Database configuration, ORM models, seed data, service layer, migration tooling
**Mode:** READ-ONLY — no files were modified during this audit

---

## Executive Summary

The database and models layer is generally well-structured and avoids the most serious categories of vulnerability. SQLAlchemy ORM is used consistently, preventing raw SQL injection. No real secrets or production credentials were found in the seed data. However, **two CRITICAL issues require immediate remediation** before any production deployment: hardcoded fallback credentials in `config.py` and `alembic.ini`, and absent cascade delete rules on most foreign keys pointing at `workstreams`. Several HIGH and MEDIUM issues also require attention.

---

## Findings

### CRITICAL-01 — Hardcoded JWT Secret Key in `config.py`

**Severity:** CRITICAL
**File:** `backend/app/config.py:18`

**Description:**
The `JWT_SECRET_KEY` setting carries the string literal `"super-secret-dev-key-change-in-production"` as its default value.

```python
JWT_SECRET_KEY: str = "super-secret-dev-key-change-in-production"
```

If the environment variable is not set at startup — through misconfiguration, an incomplete `.env` file, or a container launched without secrets injection — the application will silently accept this default and issue fully valid JWTs signed with a publicly-known key. An attacker who reads this source file (via a public repository, a leaked build artifact, or a source-code disclosure) can forge tokens for any user, including `ADMIN`-role accounts.

**Risk:** Complete authentication bypass. Any user can mint admin-level JWTs without valid credentials.

**Fix:** Remove the default value so Pydantic raises a `ValidationError` at startup if the variable is absent. Use a `@field_validator` to enforce a minimum length and reject the well-known dev string in non-debug mode.

```python
from pydantic import field_validator

JWT_SECRET_KEY: str  # No default — startup fails fast if unset

@field_validator("JWT_SECRET_KEY")
@classmethod
def jwt_secret_must_be_strong(cls, v: str, info) -> str:
    if v == "super-secret-dev-key-change-in-production":
        raise ValueError("JWT_SECRET_KEY must not use the default dev value in production")
    if len(v) < 32:
        raise ValueError("JWT_SECRET_KEY must be at least 32 characters")
    return v
```

---

### CRITICAL-02 — Hardcoded Database Credentials in Two Committed Files

**Severity:** CRITICAL
**Files:**
- `backend/app/config.py:12` — `DATABASE_URL` default
- `backend/alembic.ini:59` — `sqlalchemy.url`

**Description:**
Both files contain the literal connection string `postgresql://postgres:postgres@localhost:5432/waypoint_dev` committed into source control.

In `config.py`:
```python
DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/waypoint_dev"
```

In `alembic.ini`:
```
sqlalchemy.url = postgresql://postgres:postgres@localhost:5432/waypoint_dev
```

The `alembic.ini` value is particularly dangerous because `migrations/env.py` overrides it at runtime with `settings.DATABASE_URL` — meaning the `alembic.ini` value is functionally dead for normal operation, but it is still committed into source control and could be mistaken for a live credential by any developer or automated scanner. The `config.py` default also poses a silent fallback risk identical to CRITICAL-01: if `DATABASE_URL` is not injected, the app connects to the local dev database with no warning.

**Risk:** Credential exposure in version control history; silent connection to unintended database if environment variables are not injected correctly.

**Fix:**
- In `config.py`: remove the default so startup fails if `DATABASE_URL` is not set.
- In `alembic.ini`: replace the literal with a placeholder that cannot be mistaken for a real credential.

```ini
# alembic.ini
sqlalchemy.url = OVERRIDDEN_BY_ENV_PY
```

Also add the following comment above the `alembic.ini` line so the intent is explicit:
```
# This value is always overridden by migrations/env.py via app.config.settings.DATABASE_URL.
# It must not contain real credentials.
```

---

### HIGH-01 — Missing Cascade Delete Rules on Four Foreign Keys

**Severity:** HIGH
**Files:**
- `backend/app/models/status_entry.py:13-15`
- `backend/app/models/milestone.py:29-31`
- `backend/app/models/risk_flag.py:35-37`
- `backend/app/models/workstream.py:30-32` (owner_id → users.id)

**Description:**
`HealthSnapshot` is the only model that declares `ondelete="CASCADE"` on its `workstream_id` foreign key. The remaining child tables — `status_entries`, `milestones`, and `risk_flags` — use plain `ForeignKey("workstreams.id")` with no cascade rule.

If a `Workstream` row is deleted (whether via an admin API call, a migration, or a manual database operation), PostgreSQL will raise a foreign key violation rather than removing the orphaned children, unless the application manually deletes children first. This creates two concrete risks:

1. **Denial of service / data integrity:** An admin who attempts to delete a workstream through a future delete endpoint will get an unhandled 500-level database error unless the service layer deletes child rows in the correct order — an implicit coupling that is not enforced or documented.
2. **Orphaned data:** If `ON DELETE SET NULL` is intended instead of `CASCADE`, orphaned status entries and risk flags could remain in the database after a workstream is removed, invisible to the application but accessible to a direct database query, creating a data leakage surface.

Additionally, `Workstream.owner_id` → `users.id` has no cascade or nullification rule, so deleting a user who owns a workstream also raises a constraint violation.

**Risk:** Application errors on delete operations; potential orphaned data exposure; hard to audit which workstreams a deleted user owned.

**Fix:** Decide on the correct policy per child table and make it explicit:

```python
# status_entry.py — orphaned entries are meaningless without a workstream
workstream_id: Mapped[str] = mapped_column(
    UUID(as_uuid=True), ForeignKey("workstreams.id", ondelete="CASCADE"), nullable=False, index=True
)

# milestone.py — same rationale
workstream_id: Mapped[str] = mapped_column(
    UUID(as_uuid=True), ForeignKey("workstreams.id", ondelete="CASCADE"), nullable=False, index=True
)

# risk_flag.py — same rationale
workstream_id: Mapped[str] = mapped_column(
    UUID(as_uuid=True), ForeignKey("workstreams.id", ondelete="CASCADE"), nullable=False, index=True
)

# workstream.py — nullify owner reference when a user is deleted
owner_id: Mapped[Optional[str]] = mapped_column(
    UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
)
```

Each change requires a corresponding Alembic migration.

---

### HIGH-02 — No Soft-Delete on Audit-Critical Records

**Severity:** HIGH
**Files:**
- `backend/app/models/status_entry.py`
- `backend/app/models/milestone.py`
- `backend/app/models/risk_flag.py`

**Description:**
`StatusEntry`, `Milestone`, and `RiskFlag` all support hard deletion (via the PostgreSQL cascade or direct ORM delete). None of these models carries a `deleted_at` timestamp or `is_deleted` flag. According to `07-SECURITY.md` (referenced in `CLAUDE.md`), the system must maintain an audit trail.

Status entries and risk flags are audit-critical data for a governance dashboard: deleting them permanently destroys the evidence of what was reported and when. A malicious or mistaken delete via an API call or a direct database command leaves no forensic trace.

`RiskFlag` does have `is_active` and `resolved_at` fields, which serve a similar purpose for the resolved/open lifecycle, but there is no protection against physical deletion of the row itself.

**Risk:** Permanent, unrecoverable loss of compliance-relevant records; inability to audit who reported what risk and when.

**Fix:** Add a `deleted_at` column (nullable timestamp) to `StatusEntry`, `Milestone`, and `RiskFlag`. All service-layer queries must filter on `deleted_at IS NULL`. Expose a soft-delete API endpoint rather than issuing ORM `session.delete()`. If physical deletion is ever required, gate it behind a separate, admin-only, audited endpoint.

---

### HIGH-03 — Unbounded Query in `get_snapshots_for_workstream`

**Severity:** HIGH
**File:** `backend/app/services/trends_service.py:36-43`

**Description:**
The `get_snapshots_for_workstream` function queries all `HealthSnapshot` rows for a workstream on or after a caller-supplied `since` date, with no `LIMIT` clause:

```python
stmt = (
    select(HealthSnapshot)
    .where(
        HealthSnapshot.workstream_id == workstream_id,
        HealthSnapshot.snapshot_date >= since,
    )
    .order_by(HealthSnapshot.snapshot_date.asc())
)
return list(db.scalars(stmt).all())
```

If `since` is set to a very early date (e.g., `1970-01-01`), or if the snapshot job runs more frequently than intended, this query returns every snapshot ever recorded for the workstream in a single database round-trip. As snapshots accumulate over months and years, this will: (a) consume large amounts of database memory materialising the full result set, (b) transmit large payloads to the application layer, and (c) allow a caller to trigger high database load on demand.

**Risk:** Database resource exhaustion; denial of service for other queries during large result materialisation.

**Fix:** Add a `LIMIT` parameter to the query. The route handler that calls this function should enforce a maximum window (e.g., 90 days) and a maximum row count:

```python
MAX_SNAPSHOT_ROWS = 365

stmt = (
    select(HealthSnapshot)
    .where(
        HealthSnapshot.workstream_id == workstream_id,
        HealthSnapshot.snapshot_date >= since,
    )
    .order_by(HealthSnapshot.snapshot_date.asc())
    .limit(MAX_SNAPSHOT_ROWS)
)
```

---

### HIGH-04 — N+1 Query Pattern in `refresh_all_health_scores`

**Severity:** HIGH
**File:** `backend/app/services/status_aggregator.py:139-187`

**Description:**
`refresh_all_health_scores` fetches all non-complete workstreams in one query (line 149), then calls `aggregate_workstream_status` for each workstream individually inside a loop (line 157). `aggregate_workstream_status` itself issues two additional queries per workstream: one for the latest `StatusEntry` (`_latest_status_entry`) and one for active `RiskFlag` rows (`_active_risks`). The same N+1 pattern is replicated in `capture_all_snapshots` in `trends_service.py` (lines 78-92) and `scan_all_workstreams` in `risk_service.py` (lines 104-127).

With 5 workstreams today this is benign. As workstreams scale to tens or hundreds, each admin refresh or scheduled cron job issues `1 + (N * 2)` database queries. At 50 workstreams that is 101 queries per cron tick.

**Risk:** Proportionally increasing database load per cron cycle; potential for cron jobs to cause query saturation at scale.

**Fix:** Use a single query with `joinedload` or a manual JOIN to fetch each workstream's latest status entry and active risk count in a single round-trip, then compute health scores in Python from the preloaded data. Alternatively, batch the sub-queries into two `IN (workstream_ids)` queries rather than per-workstream selects.

---

### MEDIUM-01 — Missing Model-Level Constraint on `progress_percentage`

**Severity:** MEDIUM
**File:** `backend/app/models/status_entry.py:19-21`

**Description:**
The `StatusEntry.progress_percentage` column is defined as a plain `Integer` with no database-level check constraint:

```python
progress_percentage: Mapped[int] = mapped_column(
    Integer, default=0, nullable=False
)
```

The Pydantic schema (`schemas/status_entry.py:14`) correctly validates `ge=0, le=100`, but this validation only applies to the API request path. Direct writes through the seed script, migration scripts, internal service calls (e.g., `seed.py` line 617), or any future bypass of the schema layer can persist values outside `[0, 100]` into the database without error. A value of `-5` or `150` would silently corrupt health score calculations.

**Risk:** Silent data corruption in health scoring; score calculations depend on this value being bounded but the database does not enforce it.

**Fix:** Add a `CheckConstraint` at the model level:

```python
from sqlalchemy import CheckConstraint, Integer
from sqlalchemy.orm import Mapped, mapped_column

progress_percentage: Mapped[int] = mapped_column(
    Integer, default=0, nullable=False
)

__table_args__ = (
    CheckConstraint("progress_percentage >= 0 AND progress_percentage <= 100",
                    name="ck_status_entry_progress_pct_range"),
)
```

The same constraint should be applied to `HealthSnapshot.progress_percentage` (`health_snapshot.py:35`).

---

### MEDIUM-02 — Missing Uniqueness Constraint on `Workstream.name`

**Severity:** MEDIUM
**File:** `backend/app/models/workstream.py:28`

**Description:**
`Workstream.name` is defined as `String(255), nullable=False` with no `unique=True` constraint:

```python
name: Mapped[str] = mapped_column(String(255), nullable=False)
```

The seed script (`seed.py:561`) uses name as the deduplication key (`Workstream.name == data["name"]`), assuming names are unique. Without a database-level constraint, a race condition or a direct insert can create two workstreams with identical names. The seed deduplication logic then silently picks whichever row `.first()` returns, and a dashboard user or API consumer would see ambiguous or duplicate entries.

**Risk:** Data integrity violation; seed idempotency guarantee is undermined; dashboard may show duplicate workstream entries.

**Fix:** Add `unique=True` to the column definition:

```python
name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
```

---

### MEDIUM-03 — Seed Data Contains Partially Real PII (Internal Email Addresses)

**Severity:** MEDIUM
**File:** `backend/app/db/seed.py:33-54`

**Description:**
The seed file contains what appear to be real internal Southwest Airlines employee email addresses and names:

```python
SEED_USERS = [
    {"sso_id": "tamara.k@wnco.com", "email": "tamara.k@wnco.com", "name": "Tamara K.", ...},
    {"sso_id": "alex.m@wnco.com",   "email": "alex.m@wnco.com",   "name": "Alex M.", ...},
    {"sso_id": "isaac.r@wnco.com",  "email": "isaac.r@wnco.com",  "name": "Isaac R.", ...},
]
```

Even though these are abbreviated names and not full surnames, committing internal corporate email addresses into source code creates several risks:
- If this repository is ever made public or shared with a vendor, internal user identity is exposed.
- The email domain `wnco.com` (Southwest Airlines' corporate domain) identifies these as real accounts.
- Phishing attacks or social engineering against these individuals are made easier.

No passwords, tokens, or credentials are present — this is not a credential leak — but the PII exposure warrants remediation.

**Risk:** Internal employee identity exposure; PII committed into version-controlled seed data.

**Fix:** Replace real-looking email addresses with clearly fictional ones:

```python
SEED_USERS = [
    {"sso_id": "tamara.lead@waypoint.example.com", "email": "tamara.lead@waypoint.example.com", "name": "Tamara (Lead)", ...},
    {"sso_id": "alex.dev@waypoint.example.com",    "email": "alex.dev@waypoint.example.com",    "name": "Alex (Dev)", ...},
    {"sso_id": "isaac.viewer@waypoint.example.com","email": "isaac.viewer@waypoint.example.com","name": "Isaac (Viewer)", ...},
]
```

The `.example.com` domain is reserved by RFC 2606 and cannot be a real corporate domain.

---

### MEDIUM-04 — `status_at` Field Has No Enum Constraint at Model or Schema Level

**Severity:** MEDIUM
**File:** `backend/app/models/status_entry.py:18`, `backend/app/schemas/status_entry.py:13`

**Description:**
`StatusEntry.status_at` is a free-form `String(50)` at both the database level and in the Pydantic schema:

```python
# model
status_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

# schema
status_at: Optional[str] = None
```

The seed data writes values like `"active"`, `"at_risk"`, and `"blocked"` — the same values used in `WorkstreamStatus` — but neither the model nor the schema enforces this. Any string of up to 50 characters can be persisted. Consumers of this field (including AI prompt templates and health calculations) receive an unconstrained value they cannot safely switch on.

**Risk:** Unexpected values silently stored; AI prompt logic or status aggregation logic may behave unpredictably for unknown `status_at` values.

**Fix:** Either use the existing `WorkstreamStatus` enum as the column type, or add an explicit `CheckConstraint` listing the allowed values:

```python
from sqlalchemy import CheckConstraint, Enum
from app.models.workstream import WorkstreamStatus

# Option A: proper enum column
status_at: Mapped[Optional[WorkstreamStatus]] = mapped_column(
    Enum(WorkstreamStatus), nullable=True
)

# Option B: check constraint on the string column
__table_args__ = (
    CheckConstraint(
        "status_at IN ('active', 'at_risk', 'blocked', 'complete')",
        name="ck_status_entry_status_at_values",
    ),
)
```

---

### MEDIUM-05 — Missing Index on `users.sso_id` and `users.email`

**Severity:** MEDIUM
**File:** `backend/app/models/user.py:19-20`

**Description:**
`User.sso_id` and `User.email` are declared `unique=True`, which causes PostgreSQL to create a unique index automatically. However, no explicit index is documented or declared in the model definition. This is correct behaviour in PostgreSQL (a unique constraint implies a unique index), but the absence of an explicit `Index(...)` declaration in `__table_args__` means that:

1. There is no clear signal in the code that these are indexed — future developers may add queries that filter on these columns and not realise they are indexed.
2. If the schema were ever ported to a database backend that does not implicitly create indexes for unique constraints, queries on `sso_id` during SSO authentication (which is the hot path) would be full-table scans.

Additionally, `Workstream.owner_id` (a foreign key used in `list_workstreams` as a filter condition) has no index:

```python
# workstream.py:30-32 — no index=True
owner_id: Mapped[Optional[str]] = mapped_column(
    UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
)
```

**Risk:** Potential full-table scan on `workstreams` when filtering by `owner_id`; implicit index dependency on PostgreSQL-specific behavior for `sso_id`/`email` lookups.

**Fix:** Add explicit index markers:

```python
# user.py — document intent explicitly
sso_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)

# workstream.py — add index to foreign key used as a filter
owner_id: Mapped[Optional[str]] = mapped_column(
    UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
)
```

---

### MEDIUM-06 — No Startup Validation that `JWT_SECRET_KEY` and `DATABASE_URL` Are Set

**Severity:** MEDIUM
**File:** `backend/app/config.py:12-18`

**Description:**
Pydantic `BaseSettings` will happily instantiate `Settings()` at module import time with all default values if no environment variables are provided. There is no startup guard that verifies critical secrets are non-empty before the application begins accepting requests. This means a misconfigured deployment — one missing a `.env` file or secrets manager injection — starts successfully, signs JWTs with the dev key, and connects to the localhost database, with no error surfaced until a runtime failure occurs.

**Risk:** Silent misconfiguration in production; no fail-fast behaviour on missing secrets.

**Fix:** In addition to removing defaults (CRITICAL-01 and CRITICAL-02), add validators for other secrets that must not be empty strings in non-debug mode:

```python
@field_validator("ANTHROPIC_API_KEY", "SAML_IDP_CERT", "SAML_ENTITY_ID", mode="after")
@classmethod
def must_be_set_in_production(cls, v: str, info) -> str:
    # Accessed via info.data after all fields are set
    debug = info.data.get("DEBUG", False)
    if not debug and not v:
        raise ValueError(f"{info.field_name} must be set in production (DEBUG=False)")
    return v
```

---

### LOW-01 — `assigned_workstreams` Column on `User` Model is Denormalized and Unvalidated

**Severity:** LOW
**File:** `backend/app/models/user.py:25-27`

**Description:**
`User.assigned_workstreams` is stored as a PostgreSQL `ARRAY(UUID)` column rather than a proper join table:

```python
assigned_workstreams: Mapped[list] = mapped_column(
    ARRAY(UUID(as_uuid=True)), default=list, nullable=False
)
```

This creates two security-adjacent concerns:
1. **No referential integrity:** The UUIDs stored in this array are not foreign-keyed to `workstreams.id`. If a workstream is deleted, stale UUIDs remain in the array indefinitely. There is no cascade or trigger to clean them up.
2. **No access control via database:** Authorization checks that compare a user's `assigned_workstreams` to a requested workstream ID rely on application logic reading this array. If the array contains a stale UUID that was reassigned, the authorization check could produce incorrect results.

**Risk:** Stale authorization data; potential access control bypass if UUID reuse were possible (UUIDs are astronomically unlikely to collide but the design creates a structural gap).

**Fix:** Replace the array column with a proper many-to-many association table `user_workstream_assignments` with foreign key constraints to both `users.id` and `workstreams.id`. This eliminates stale references and enables database-level integrity.

---

### LOW-02 — `alembic.ini` Will Expose Credentials if Offline Migration SQL is Generated

**Severity:** LOW
**File:** `backend/alembic.ini:59`, `backend/migrations/env.py:44-48`

**Description:**
`run_migrations_offline()` in `env.py` reads the `sqlalchemy.url` option from the Alembic config:

```python
url = config.get_main_option("sqlalchemy.url")
```

At this point in the offline execution path, `config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)` on line 34 has already been called, so the runtime value comes from `settings.DATABASE_URL`. However, the hardcoded fallback in `alembic.ini` means that if `env.py` is ever run in a context where `app.config` cannot be imported (e.g., a standalone SQL generation script), the raw credential from `alembic.ini` is used. Additionally, Alembic's offline mode writes the connection URL into the generated SQL file, which could then be committed to version control.

**Risk:** Credential exposure in generated migration SQL artifacts; reliance on import order for credential safety.

**Fix:** This is resolved by fixing CRITICAL-02 (replacing the literal with a non-credential placeholder). Additionally, document in `env.py` that offline migration SQL should never be committed without scrubbing the URL comment that Alembic prepends.

---

## Summary Table

| ID | Severity | File | Issue |
|----|----------|------|-------|
| CRITICAL-01 | CRITICAL | `config.py:18` | Hardcoded JWT secret key as default value |
| CRITICAL-02 | CRITICAL | `config.py:12`, `alembic.ini:59` | Hardcoded database credentials in two committed files |
| HIGH-01 | HIGH | `status_entry.py`, `milestone.py`, `risk_flag.py`, `workstream.py` | Missing cascade delete rules on four foreign keys |
| HIGH-02 | HIGH | `status_entry.py`, `milestone.py`, `risk_flag.py` | No soft-delete on audit-critical records |
| HIGH-03 | HIGH | `trends_service.py:36-43` | Unbounded query in `get_snapshots_for_workstream` |
| HIGH-04 | HIGH | `status_aggregator.py:139-187` | N+1 query pattern in batch health refresh and scan loops |
| MEDIUM-01 | MEDIUM | `status_entry.py:19-21`, `health_snapshot.py:35` | Missing CHECK constraint on `progress_percentage` |
| MEDIUM-02 | MEDIUM | `workstream.py:28` | Missing uniqueness constraint on `Workstream.name` |
| MEDIUM-03 | MEDIUM | `seed.py:33-54` | Internal email addresses (partial PII) in committed seed data |
| MEDIUM-04 | MEDIUM | `status_entry.py:18`, `schemas/status_entry.py:13` | `status_at` field has no enum or check constraint |
| MEDIUM-05 | MEDIUM | `workstream.py:30-32`, `user.py:19-20` | Missing explicit index on `owner_id`; implicit index dependency |
| MEDIUM-06 | MEDIUM | `config.py:12-18` | No startup validation for required secrets |
| LOW-01 | LOW | `user.py:25-27` | Denormalized `assigned_workstreams` array lacks referential integrity |
| LOW-02 | LOW | `alembic.ini:59`, `migrations/env.py:44-48` | Offline migration path falls back to hardcoded credential |

---

## Items Reviewed and Not Flagged

- **SQL injection:** All queries use SQLAlchemy ORM parameterized statements or `select()` constructs. No raw `text()` or string interpolation was found in the audited files. The two `db.execute(stmt)` calls in `export_service.py` use fully parameterized `select()` statements. No injection risk found.
- **Seed data credentials:** No passwords, API tokens, or secret keys appear in `seed.py`. All credential fields are resolved from environment at runtime.
- **Sensitive field encryption:** The data stored (workstream statuses, milestone titles, risk descriptions) is internal program management data, not PII fields that would require field-level encryption under typical compliance frameworks. If regulatory requirements change, revisit fields like `User.email`.
- **`pool_pre_ping=True`:** Correctly set in `database.py` to detect stale connections.
- **Transaction handling:** `get_db()` uses a `try/finally` pattern ensuring session close on all paths. Seed script wraps all inserts in a single transaction with rollback on failure.
- **Enum columns:** `WorkstreamStatus`, `HealthColor`, `MilestoneStatus`, `Priority`, `RiskType`, `Severity`, `DetectedBy`, and `UserRole` are all proper `Enum(...)` columns, enforced at the database level.

---

## Recommended Remediation Order

1. **Immediately (before any production deployment):**
   - CRITICAL-01: Remove JWT secret default; add startup validator
   - CRITICAL-02: Remove database credential defaults from `config.py` and `alembic.ini`

2. **Before first user data is written:**
   - HIGH-02: Add soft-delete to `StatusEntry`, `Milestone`, `RiskFlag`
   - HIGH-01: Add cascade rules via Alembic migration
   - MEDIUM-03: Replace real email addresses in seed data

3. **Within the next sprint:**
   - MEDIUM-01: Add CHECK constraints to `progress_percentage`
   - MEDIUM-02: Add unique constraint to `Workstream.name`
   - MEDIUM-04: Constrain `status_at` to valid enum values
   - MEDIUM-05: Add index to `owner_id`; document existing indexes
   - MEDIUM-06: Add startup validators for all required secrets
   - HIGH-03: Add LIMIT to snapshot query

4. **Backlog (low urgency, high value long-term):**
   - HIGH-04: Batch queries in health refresh and risk scan loops
   - LOW-01: Migrate `assigned_workstreams` to a proper join table
   - LOW-02: Resolved by CRITICAL-02
