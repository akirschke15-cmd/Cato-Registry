# Waypoint Visibility Dashboard - Data Models

## Schema Overview

PostgreSQL relational schema with 5 core entities: User, Workstream, StatusEntry, Milestone, RiskFlag. All models include audit fields (createdAt, updatedAt, createdBy). Foreign keys enforce referential integrity.

## Entity Relationship Diagram

```
User
├── 1:N ─→ Workstream (assigned_to_user_id)
├── 1:N ─→ StatusEntry (created_by_id)
├── 1:N ─→ Milestone (created_by_id)
└── 1:N ─→ RiskFlag (flagged_by_id)

Workstream
├── 1:N ─→ StatusEntry (workstream_id)
├── 1:N ─→ Milestone (workstream_id)
├── 1:N ─→ RiskFlag (workstream_id)
└── M:N ─→ User (WorkstreamMember join table)

StatusEntry
└── 1:N → RiskFlag (via workstream_id + status context)

Milestone
└── References Workstream
```

## Model Definitions

### User

| Field | Type | Constraints | Notes |
|-------|------|------------|-------|
| id | uuid | PK, default gen | |
| sso_id | string | UNIQUE, NOT NULL | From SWA SAML provider |
| email | string | UNIQUE, NOT NULL | SWA corporate email |
| name | string | NOT NULL | Display name from SAML |
| role | enum | NOT NULL, default 'viewer' | admin, lead, viewer |
| assigned_workstreams | uuid[] | - | Workstream IDs this user leads |
| is_active | boolean | NOT NULL, default true | Soft delete |
| created_at | timestamp | NOT NULL, default now() | Audit |
| updated_at | timestamp | NOT NULL, default now() | Audit |

**Indexes**: UNIQUE(sso_id), UNIQUE(email), (is_active, role)

### Workstream

| Field | Type | Constraints | Notes |
|-------|------|------------|-------|
| id | uuid | PK, default gen | |
| name | string | NOT NULL | E.g., "Agent Design", "Change Management" |
| description | string | - | Rich text, purpose of workstream |
| owner_id | uuid | FK(User.id), NOT NULL | Lead responsible for stream |
| status | enum | NOT NULL, default 'active' | active, at_risk, blocked, complete |
| phase | string | - | E.g., "Phase 0", "Phase 1" |
| start_date | date | NOT NULL | When workstream began |
| target_completion_date | date | - | Expected finish |
| actual_completion_date | date | - | When actually complete |
| current_health | enum | NOT NULL, default 'green' | green, yellow, red |
| health_last_updated | timestamp | NOT NULL, default now() | When health was last recalculated |
| metadata | jsonb | - | Custom fields, constraints, dependencies |
| created_at | timestamp | NOT NULL, default now() | Audit |
| updated_at | timestamp | NOT NULL, default now() | Audit |
| created_by_id | uuid | FK(User.id) | Audit trail |

**Indexes**: (status, health_last_updated), (owner_id, updated_at), (name) for search

### StatusEntry

| Field | Type | Constraints | Notes |
|-------|------|------------|-------|
| id | uuid | PK, default gen | |
| workstream_id | uuid | FK(Workstream.id), NOT NULL | Parent workstream |
| summary | string | NOT NULL | What happened (max 500 chars) |
| details | text | - | Detailed narrative |
| status_at | enum | NOT NULL | Status at time of entry: active, at_risk, blocked, complete |
| progress_percentage | integer | NOT NULL, range 0-100 | Completion % |
| blockers | text[] | - | Array of blocker descriptions |
| next_steps | text[] | - | What happens next |
| created_at | timestamp | NOT NULL, default now() | When entry was created |
| created_by_id | uuid | FK(User.id), NOT NULL | Who made the update |

**Indexes**: (workstream_id, created_at DESC) for fetching recent status, (workstream_id, status_at)

### Milestone

| Field | Type | Constraints | Notes |
|-------|------|------------|-------|
| id | uuid | PK, default gen | |
| workstream_id | uuid | FK(Workstream.id), NOT NULL | Parent workstream |
| title | string | NOT NULL | Milestone name |
| description | string | - | What defines done |
| status | enum | NOT NULL, default 'planned' | planned, in_progress, complete, missed |
| target_date | date | NOT NULL | When milestone should complete |
| actual_completion_date | date | - | When it actually completed |
| priority | enum | NOT NULL, default 'medium' | critical, high, medium, low |
| dependencies | uuid[] | - | IDs of other milestones this depends on |
| created_at | timestamp | NOT NULL, default now() | Audit |
| updated_at | timestamp | NOT NULL, default now() | Audit |
| created_by_id | uuid | FK(User.id) | Audit trail |

**Indexes**: (workstream_id, status, target_date), (workstream_id, updated_at DESC)

### RiskFlag

| Field | Type | Constraints | Notes |
|-------|------|------------|-------|
| id | uuid | PK, default gen | |
| workstream_id | uuid | FK(Workstream.id), NOT NULL | Associated workstream |
| risk_type | enum | NOT NULL | schedule_delay, resource_gap, technical_blocker, dependency_risk, other |
| severity | enum | NOT NULL | critical, high, medium, low |
| title | string | NOT NULL | Brief risk description |
| description | text | - | Detailed narrative |
| mitigation_plan | text | - | How we're addressing it |
| is_active | boolean | NOT NULL, default true | Still applicable? |
| detected_by | enum | NOT NULL | manual, ai_detection | Who flagged it |
| flagged_by_id | uuid | FK(User.id) | If manual, who flagged it |
| created_at | timestamp | NOT NULL, default now() | Audit |
| resolved_at | timestamp | - | When risk was closed |

**Indexes**: (workstream_id, is_active, severity), (created_at DESC) for risk feed, (detected_by)

## Enums

```sql
-- Workstream status lifecycle
CREATE TYPE workstream_status AS ENUM ('active', 'at_risk', 'blocked', 'complete');

-- Health indicator
CREATE TYPE health_status AS ENUM ('green', 'yellow', 'red');

-- Milestone lifecycle
CREATE TYPE milestone_status AS ENUM ('planned', 'in_progress', 'complete', 'missed');

-- Priority levels
CREATE TYPE priority_level AS ENUM ('critical', 'high', 'medium', 'low');

-- Risk types
CREATE TYPE risk_type AS ENUM (
  'schedule_delay',
  'resource_gap',
  'technical_blocker',
  'dependency_risk',
  'other'
);

-- Risk severity
CREATE TYPE risk_severity AS ENUM ('critical', 'high', 'medium', 'low');

-- User roles
CREATE TYPE user_role AS ENUM ('admin', 'lead', 'viewer');

-- Risk source
CREATE TYPE risk_detection_source AS ENUM ('manual', 'ai_detection');
```

## Indexes

| Table | Index | Columns | Reason |
|-------|-------|---------|--------|
| user | UNIQUE(sso_id) | sso_id | Fast SSO lookup, uniqueness constraint |
| user | (is_active, role) | is_active, role | Filter active admins/leads for dashboard |
| workstream | (status, health_last_updated DESC) | status, health_last_updated | Get all "at_risk" streams, newest first |
| workstream | (owner_id, updated_at DESC) | owner_id, updated_at | User's assigned workstreams |
| workstream | (name) | name | Full-text search prep |
| status_entry | (workstream_id, created_at DESC) | workstream_id, created_at | Recent updates for a stream |
| status_entry | (workstream_id, status_at) | workstream_id, status_at | Filter entries by workstream + status |
| milestone | (workstream_id, status, target_date) | workstream_id, status, target_date | Upcoming/overdue milestones |
| milestone | (workstream_id, updated_at DESC) | workstream_id, updated_at | Latest changes |
| risk_flag | (workstream_id, is_active, severity DESC) | workstream_id, is_active, severity | Active risks for workstream, prioritized |
| risk_flag | (created_at DESC) | created_at | Risk feed, newest first |

## Constraints & Triggers

**Workstream**:
- `target_completion_date` must be >= `start_date`
- When `status` changes to 'complete', trigger sets `actual_completion_date = now()`
- Prevent deletion if milestones exist (referential integrity via FK)

**StatusEntry**:
- `progress_percentage` must be 0-100
- Auto-calculate workstream health based on latest 3 status entries

**Milestone**:
- `actual_completion_date` cannot be before `target_date` (if both set)
- Prevent changing to 'complete' if dependent milestones not yet complete

**RiskFlag**:
- When `is_active = false`, auto-set `resolved_at = now()`
- Prevent deletion; instead set `is_active = false`
