# Waypoint Visibility Dashboard - API Contracts

## API Overview

- **Base URL**: `/api/v1`
- **Auth**: SWA SSO (SAML) + JWT session tokens (15-min TTL, HttpOnly secure cookies)
- **Rate Limits**: 100 requests/min per authenticated user (429 on exceed)

## Response Format

```typescript
// Success
{ data: T }

// Error
{ error: { code: string, message: string, details?: unknown } }
```

## Endpoints

### Workstreams

#### `GET /api/v1/workstreams`

**Auth**: Required (any role)
**Query params**: `?page=1&limit=20&status=active&owner_id=uuid`

```typescript
// Response 200
interface WorkstreamListResponse {
  data: Workstream[];
  meta: { total: number; page: number; limit: number };
}

interface Workstream {
  id: string;
  name: string;
  description: string;
  owner_id: string;
  status: 'active' | 'at_risk' | 'blocked' | 'complete';
  phase: string;
  current_health: 'green' | 'yellow' | 'red';
  start_date: string; // ISO 8601
  target_completion_date: string | null;
  actual_completion_date: string | null;
  health_last_updated: string;
  created_at: string;
  updated_at: string;
}
```

#### `GET /api/v1/workstreams/{id}`

**Auth**: Required (read own or all if admin)
**Response 200**: Single Workstream object

#### `POST /api/v1/workstreams`

**Auth**: Required (admin only)

```typescript
// Request
interface CreateWorkstreamRequest {
  name: string;
  description?: string;
  owner_id: string; // UUID of lead user
  phase: string;
  start_date: string; // ISO 8601
  target_completion_date?: string;
}

// Response 201
interface CreateWorkstreamResponse {
  data: Workstream;
}
```

#### `PUT /api/v1/workstreams/{id}`

**Auth**: Required (admin or workstream owner)

```typescript
// Request
interface UpdateWorkstreamRequest {
  name?: string;
  description?: string;
  status?: 'active' | 'at_risk' | 'blocked' | 'complete';
  phase?: string;
  target_completion_date?: string;
}

// Response 200
interface UpdateWorkstreamResponse {
  data: Workstream;
}
```

### Status Entries

#### `GET /api/v1/workstreams/{workstream_id}/status-entries`

**Auth**: Required
**Query params**: `?page=1&limit=50`

```typescript
// Response 200
interface StatusEntryListResponse {
  data: StatusEntry[];
  meta: { total: number; page: number; limit: number };
}

interface StatusEntry {
  id: string;
  workstream_id: string;
  summary: string;
  details: string | null;
  status_at: 'active' | 'at_risk' | 'blocked' | 'complete';
  progress_percentage: number; // 0-100
  blockers: string[];
  next_steps: string[];
  created_at: string;
  created_by_id: string;
}
```

#### `POST /api/v1/workstreams/{workstream_id}/status-entries`

**Auth**: Required (lead or admin)

```typescript
// Request
interface CreateStatusEntryRequest {
  summary: string;
  details?: string;
  progress_percentage: number;
  blockers?: string[];
  next_steps?: string[];
}

// Response 201
interface CreateStatusEntryResponse {
  data: StatusEntry;
}
```

### Milestones

#### `GET /api/v1/workstreams/{workstream_id}/milestones`

**Auth**: Required
**Query params**: `?page=1&limit=20&status=planned`

```typescript
// Response 200
interface MilestoneListResponse {
  data: Milestone[];
  meta: { total: number; page: number; limit: number };
}

interface Milestone {
  id: string;
  workstream_id: string;
  title: string;
  description: string | null;
  status: 'planned' | 'in_progress' | 'complete' | 'missed';
  target_date: string;
  actual_completion_date: string | null;
  priority: 'critical' | 'high' | 'medium' | 'low';
  dependencies: string[];
  created_at: string;
  updated_at: string;
}
```

#### `POST /api/v1/workstreams/{workstream_id}/milestones`

**Auth**: Required (lead or admin)

```typescript
// Request
interface CreateMilestoneRequest {
  title: string;
  description?: string;
  target_date: string;
  priority: 'critical' | 'high' | 'medium' | 'low';
  dependencies?: string[];
}

// Response 201
interface CreateMilestoneResponse {
  data: Milestone;
}
```

#### `PATCH /api/v1/workstreams/{workstream_id}/milestones/{id}`

**Auth**: Required (lead or admin)

```typescript
// Request
interface UpdateMilestoneRequest {
  status?: 'planned' | 'in_progress' | 'complete' | 'missed';
  target_date?: string;
}

// Response 200
interface UpdateMilestoneResponse {
  data: Milestone;
}
```

### Risk Flags

#### `GET /api/v1/workstreams/{workstream_id}/risks`

**Auth**: Required
**Query params**: `?is_active=true&severity=critical`

```typescript
// Response 200
interface RiskFlagListResponse {
  data: RiskFlag[];
  meta: { total: number };
}

interface RiskFlag {
  id: string;
  workstream_id: string;
  risk_type: 'schedule_delay' | 'resource_gap' | 'technical_blocker' | 'dependency_risk' | 'other';
  severity: 'critical' | 'high' | 'medium' | 'low';
  title: string;
  description: string | null;
  mitigation_plan: string | null;
  is_active: boolean;
  detected_by: 'manual' | 'ai_detection';
  created_at: string;
  resolved_at: string | null;
}
```

#### `POST /api/v1/workstreams/{workstream_id}/risks`

**Auth**: Required (lead or admin)

```typescript
// Request
interface CreateRiskFlagRequest {
  risk_type: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
  title: string;
  description?: string;
  mitigation_plan?: string;
}

// Response 201
interface CreateRiskFlagResponse {
  data: RiskFlag;
}
```

#### `PATCH /api/v1/workstreams/{workstream_id}/risks/{id}`

**Auth**: Required (lead or admin)

```typescript
// Request
interface UpdateRiskFlagRequest {
  is_active?: boolean;
  mitigation_plan?: string;
  severity?: string;
}

// Response 200
interface UpdateRiskFlagResponse {
  data: RiskFlag;
}
```

### AI Summarization

#### `POST /api/v1/workstreams/summarize`

**Auth**: Required (admin or lead only)

```typescript
// Request
interface SummarizeWorkstreamRequest {
  workstream_ids: string[]; // Up to 5 workstreams
  include_risks: boolean; // Default true
  tone: 'executive' | 'technical'; // Default 'executive'
}

// Response 200
interface SummarizeResponse {
  data: {
    summary: string; // Claude-generated narrative
    key_risks: { title: string; severity: string }[];
    recommendations: string[];
    confidence_score: number; // 0.0-1.0
  };
}
```

#### `GET /api/v1/workstreams/{id}/executive-summary`

**Auth**: Required (admin or workstream owner)

Cached AI summary for a single workstream. Response 200 with same structure as `/summarize`.

### Authentication

#### `POST /api/v1/auth/login`

**Auth**: Not required (redirects to SWA SSO)

```typescript
// Initiates SAML handshake with SWA identity provider
// Redirects to: /auth/saml-callback
```

#### `GET /api/v1/auth/saml-callback`

**Auth**: SAML assertion from SWA
**Query params**: `?SAMLResponse=...&RelayState=...`

```typescript
// Response 302 redirect to dashboard
// Sets secure HttpOnly cookie with JWT token
// Cookie name: waypoint_token
// TTL: 15 minutes
```

#### `POST /api/v1/auth/refresh`

**Auth**: Valid JWT in cookie

```typescript
// Request: (empty body)

// Response 200
interface RefreshResponse {
  success: boolean;
  expires_in: number; // seconds
}
```

#### `POST /api/v1/auth/logout`

**Auth**: Valid JWT

```typescript
// Response 200
interface LogoutResponse {
  success: boolean;
}
// Clears secure cookie
```

### Users

#### `GET /api/v1/users/me`

**Auth**: Required

```typescript
// Response 200
interface CurrentUserResponse {
  data: {
    id: string;
    sso_id: string;
    email: string;
    name: string;
    role: 'admin' | 'lead' | 'viewer';
    assigned_workstreams: string[];
  };
}
```

## Error Responses

All errors follow this format:

```typescript
interface ErrorResponse {
  error: {
    code: string; // 'INVALID_INPUT', 'UNAUTHORIZED', 'NOT_FOUND', 'RATE_LIMIT', etc.
    message: string; // Human-readable error
    details?: unknown; // Field-level validation errors
  };
}
```

**Common Status Codes**:
- `200 OK` - Success
- `201 Created` - Resource created
- `204 No Content` - Success, no body
- `400 Bad Request` - Invalid input (e.g., `INVALID_INPUT`)
- `401 Unauthorized` - Missing/invalid JWT (`UNAUTHORIZED`)
- `403 Forbidden` - Permission denied (`FORBIDDEN`)
- `404 Not Found` - Resource doesn't exist (`NOT_FOUND`)
- `429 Too Many Requests` - Rate limit exceeded (`RATE_LIMIT`)
- `500 Internal Server Error` - Server error (`INTERNAL_ERROR`)
