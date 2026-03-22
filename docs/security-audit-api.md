# Security Audit: API Routes Layer

**Project:** Waypoint Visibility Dashboard
**Audit Date:** 2026-03-22
**Auditor:** Security Reviewer (Claude Sonnet 4.6)
**Scope:** All API route handlers and their supporting schemas under `backend/app/api/` and `backend/app/schemas/`
**Mode:** READ-ONLY — no code was modified

---

## Executive Summary

The API layer is well-structured and follows many security best practices: JWT auth via HttpOnly cookies, role-based access control via `require_admin` / `require_lead_or_admin` dependencies, Pydantic validation on all request bodies, and UUID path parameters that prevent trivial enumeration. However, the audit identified **3 CRITICAL** and **7 HIGH** severity findings that must be addressed before production deployment.

The most serious issue is an **unauthenticated public webhook endpoint** (`POST /integrations/email/inbound`) that accepts and processes arbitrary email payloads from the internet with no signature verification enforced at the application layer. A second critical finding is the **absence of rate limiting** across all API endpoints, which exposes expensive AI summarization and digest operations to denial-of-service or cost-exhaustion abuse. A third critical finding is that the **`/auth/dev-login` endpoint depends solely on a runtime `DEBUG` flag** to block privileged token issuance, with no defense-in-depth such as IP allow-listing or build-time exclusion.

---

## Findings

### CRITICAL

---

#### CRIT-01: Unauthenticated Inbound Email Webhook Accepts Arbitrary Payloads

| Field | Detail |
|-------|--------|
| **Severity** | CRITICAL |
| **File:Line** | `backend/app/api/integrations.py:204-245` |
| **Category** | Missing Authentication / Injection Surface |

**Description**

`POST /integrations/email/inbound` has no authentication dependency whatsoever. The handler comment acknowledges this and states that the "calling infrastructure" (an SNS Lambda shim) is responsible for verifying the SNS message signature before forwarding. However, the application itself performs no such verification. Any unauthenticated party on the internet can POST to this endpoint with a crafted `sender`, `subject`, and `body` and have it parsed by `EmailInboundHandler`.

```python
# integrations.py line 208
async def receive_inbound_email(
    payload: InboundEmailPayload,
) -> InboundEmailResponse:
    # No auth dependency — open to the internet
```

**Risk**

An attacker can submit arbitrary email payloads, potentially injecting malicious content into the status aggregation pipeline. If the parsed output is ever stored to the database or fed to the AI pipeline, this becomes a stored injection vector. Even in its current "parse and return" form, repeated large payloads can exhaust CPU.

**Fix**

Implement at least one of the following, in order of preference:

1. Add SNS message signature verification inside the endpoint (AWS provides `x-amz-sns-message-type` and `x-amz-sns-message-signature` headers that must be validated against the SNS certificate).
2. Restrict the endpoint via an IP allowlist at the API Gateway / ALB layer and document that constraint explicitly in `07-SECURITY.md`.
3. Add a shared webhook secret: require the SNS Lambda shim to include a pre-shared token in a custom header and validate it in a FastAPI dependency.

```python
# Minimal fix: add HMAC-based webhook secret dependency
async def _verify_webhook_secret(
    x_webhook_secret: Annotated[str | None, Header()] = None,
) -> None:
    expected = settings.EMAIL_WEBHOOK_SECRET
    if not expected or not hmac.compare_digest(x_webhook_secret or "", expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, ...)
```

---

#### CRIT-02: No Rate Limiting on Any Endpoint — AI and Digest Routes Especially Exposed

| Field | Detail |
|-------|--------|
| **Severity** | CRITICAL |
| **File:Line** | `backend/app/api/ai_summarize.py:84,148,182`, `backend/app/api/digest.py:27,51,96`, `backend/app/api/risk_scan.py:27,64` |
| **Category** | Missing Rate Limiting / Denial of Service / Cost Exhaustion |

**Description**

No rate limiting middleware or per-endpoint throttle exists anywhere in the reviewed code. This affects every route, but the following are particularly dangerous because they trigger external API calls or heavy computation:

- `POST /workstreams/summarize` — calls Claude API (billed per token)
- `GET /workstreams/{id}/executive-summary` — calls Claude API on every request (cache is explicitly noted as not implemented)
- `POST /workstreams/{id}/predict-milestones` — calls Claude API
- `POST /digest/send` — triggers bulk SES email delivery
- `POST /workstreams/scan-all-risks` — runs detectors against every workstream

An authenticated user (or a compromised session) can loop these endpoints to exhaust the Anthropic API budget or trigger mass email delivery. The comment in `ai_summarize.py` explicitly acknowledges the cache is absent: "The cache layer is omitted here because Redis is not a hard requirement for the Phase 1 delivery scope."

**Risk**

Financial: Anthropic API costs scale with request volume. A 100 req/min loop on the summarize endpoint can generate thousands of dollars in API costs within hours. Operational: bulk email from the digest endpoint can get the SES account flagged for abuse.

**Fix**

Add `slowapi` (Starlette-compatible `limits` integration) or AWS API Gateway usage plans. At minimum, apply tight per-user-per-minute limits to all AI and digest endpoints:

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@router.post("/workstreams/summarize")
@limiter.limit("5/minute")
async def summarize_workstreams(...):
    ...
```

For production, per-user keying (using the JWT `sub` claim) is preferable to per-IP so that NAT-shared IPs are not over-restricted.

---

#### CRIT-03: `POST /auth/dev-login` Protected Only by a Runtime Flag — No Defense in Depth

| Field | Detail |
|-------|--------|
| **Severity** | CRITICAL |
| **File:Line** | `backend/app/api/auth.py:127-164` |
| **Category** | Broken Authentication / Privilege Escalation |

**Description**

The `/auth/dev-login` endpoint issues a fully valid, role-arbitrary JWT — including `role: admin` — to any caller who can reach it, provided `settings.DEBUG` is `True`. The endpoint is registered unconditionally in `router.py` regardless of environment; the only protection is the runtime settings check.

```python
# auth.py line 135-143
if not settings.DEBUG:
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        ...
    )
```

A misconfiguration (e.g. `DEBUG=True` accidentally set in a staging environment that shares a production database, or a `.env` file committed with `DEBUG=True`) would expose this endpoint and allow any unauthenticated actor to mint admin-role tokens.

**Risk**

Complete authentication bypass: an attacker who can reach the endpoint and knows to call it can escalate to admin, create workstreams, trigger bulk operations, and exfiltrate all dashboard data.

**Fix**

Apply defense-in-depth:

1. At build time, exclude the `/dev-login` route from production Docker images using a conditional router include or a separate `main_dev.py` entrypoint.
2. Add an IP allowlist dependency in addition to the DEBUG check (e.g. only loopback or VPN CIDR).
3. At minimum, add a startup assertion that fails hard if `DEBUG=True` and a non-development database URL is detected.

```python
# In router.py, only include if DEBUG
if settings.DEBUG:
    api_router.include_router(auth.dev_router)
```

---

### HIGH

---

#### HIGH-01: Missing Authorization Ownership Check on Workstream Update (IDOR Risk)

| Field | Detail |
|-------|--------|
| **Severity** | HIGH |
| **File:Line** | `backend/app/api/workstreams.py:80-91` |
| **Category** | Broken Access Control / IDOR |

**Description**

`PUT /workstreams/{workstream_id}` is gated to `require_lead_or_admin`, but a `lead`-role user can update **any** workstream, not just the ones they own. The handler passes the request to `workstream_service.update_workstream` without comparing `current_user["sub"]` to the workstream's `owner_id` or `created_by_id`.

```python
# workstreams.py lines 80-91
async def update_workstream(
    workstream_id: UUID,
    body: WorkstreamUpdate,
    current_user: Annotated[dict, Depends(require_lead_or_admin)],
    db: Session = Depends(get_db),
) -> dict:
    workstream = workstream_service.update_workstream(...)
    # No check: is current_user the owner of workstream_id?
```

A lead-role user for the Change Management workstream can update the Platform workstream's status, health color, or owner.

**Risk**

Horizontal privilege escalation between workstream leads. In a dashboard used by executive stakeholders, a malicious or compromised lead account can corrupt peer workstream data, inject false statuses, or reassign ownership.

**Fix**

In the service or handler, verify ownership before allowing a non-admin update:

```python
if current_user.get("role") != "admin":
    if str(workstream.owner_id) != current_user["sub"]:
        raise HTTPException(status_code=403, detail="Cannot update a workstream you do not own.")
```

---

#### HIGH-02: Missing Ownership Check on Milestone and Risk Flag Updates (IDOR Risk)

| Field | Detail |
|-------|--------|
| **Severity** | HIGH |
| **File:Line** | `backend/app/api/milestones.py:102-131`, `backend/app/api/risks.py:105-139` |
| **Category** | Broken Access Control / IDOR |

**Description**

`PATCH /workstreams/{workstream_id}/milestones/{milestone_id}` and `PATCH /workstreams/{workstream_id}/risks/{risk_id}` both verify that the resource belongs to the specified workstream (workstream_id cross-check is present), but neither verifies that the requesting lead-role user is the owner of that workstream. The same cross-workstream lateral movement described in HIGH-01 applies: a lead from any workstream can patch milestones and risk flags in workstreams they do not own.

**Risk**

A compromised or malicious lead can close critical risk flags on a peer's workstream, mark milestones as completed, or alter target dates — all actions that would misrepresent program health to executive stakeholders.

**Fix**

Apply the same ownership guard described in HIGH-01, extracted to a shared service helper to avoid repetition. Alternatively, implement a `require_workstream_owner_or_admin` dependency factory:

```python
def require_workstream_owner_or_admin(workstream_id: UUID, ...):
    workstream = workstream_service.get_workstream(db, workstream_id)
    if role != "admin" and str(workstream.owner_id) != current_user["sub"]:
        raise _FORBIDDEN
```

---

#### HIGH-03: Unbounded Risk List Query — No Pagination (Potential DoS)

| Field | Detail |
|-------|--------|
| **Severity** | HIGH |
| **File:Line** | `backend/app/api/risks.py:56-63` |
| **Category** | Missing Pagination Limit / Denial of Service |

**Description**

`GET /workstreams/{workstream_id}/risks` fetches **all** matching risk flags from the database without any `LIMIT` clause, regardless of how many rows exist:

```python
# risks.py lines 57-63
rows = db.scalars(
    base_query.order_by(RiskFlag.created_at.desc())
).all()   # No .limit() call
```

Compare this to `milestones.py` and `status_entries.py`, which both apply proper `.offset(offset).limit(limit)` with a maximum of 100 rows per page. The risks endpoint is the only list endpoint without this protection.

**Risk**

A workstream with a large number of risk flags (e.g. from repeated auto-scan runs) will serialize the entire table subset into memory and over the wire. This can spike memory and response time, degrading the service for other users.

**Fix**

Apply pagination consistently with the other list endpoints:

```python
page: int = Query(default=1, ge=1),
limit: int = Query(default=20, ge=1, le=100),
# ...
offset = (page - 1) * limit
rows = db.scalars(
    base_query.order_by(RiskFlag.created_at.desc()).offset(offset).limit(limit)
).all()
```

Update `RiskFlagListMeta` to include `page` and `limit` fields to match `PaginationMeta` in the other schemas.

---

#### HIGH-04: AI Summarize Endpoint Fetches Up to 100 Workstreams Without Enforcing a Hard Cap

| Field | Detail |
|-------|--------|
| **Severity** | HIGH |
| **File:Line** | `backend/app/api/ai_summarize.py:108-110` |
| **Category** | Missing Pagination Limit / Cost Exhaustion |

**Description**

When `workstream_ids` is empty in `POST /workstreams/summarize`, the handler fetches "all active" workstreams using a hardcoded `limit=100`:

```python
# ai_summarize.py lines 108-110
items, _ = workstream_service.list_workstreams(db=db, page=1, limit=100)
workstreams = items
```

All 100 workstream records are then serialized and sent in a single prompt to the Claude API. If the application grows to 100 workstreams, this constructs an extremely large prompt, incurring high token costs and potentially hitting Claude's context window limits with no error handling. There is also no upper-bound validation on the length of `workstream_ids` in `SummarizeRequest`.

**Risk**

Cost amplification: each open-ended summarize call with many workstreams multiplies token cost. A prompt failure from context-window overflow would surface as an unhandled exception with no graceful degradation.

**Fix**

1. Add a `max_items` cap and validate `workstream_ids` length in `SummarizeRequest`:

```python
workstream_ids: list[str] = Field(default_factory=list, max_length=20)
```

2. Paginate the fallback "all active" query to a safe maximum (e.g. 20) and document the cap.
3. Add a try/except around `ai_service.generate_executive_summary(...)` to catch context-limit errors and return a structured error response.

---

#### HIGH-05: `POST /digest/send` Accepts Arbitrary Email Recipient List Without Validation

| Field | Detail |
|-------|--------|
| **Severity** | HIGH |
| **File:Line** | `backend/app/api/digest.py:51-93` |
| **Category** | Input Validation / Abuse of Notification Channel |

**Description**

`POST /digest/send` accepts an arbitrary `recipients` list from the request body with no validation beyond "at least one item." There is no check that recipient addresses belong to the SWA domain (`@wnco.com` or equivalent), no cap on the number of recipients, and no check that recipients are registered users:

```python
# digest.py lines 60-83
recipients: list[str] = Body(
    ...,
    description="List of recipient email addresses.",
    embed=True,
)
if not recipients:
    raise HTTPException(...)
# No domain validation, no length cap, no allowlist check
```

**Risk**

An admin account (compromised or insider threat) can use this endpoint to send bulk SWA-branded emails to arbitrary external addresses, which constitutes an email abuse vector and could get the SES domain flagged or result in phishing misuse.

**Fix**

1. Validate that all addresses conform to an allowed domain:

```python
ALLOWED_DOMAINS = {"wnco.com", "southwest.com"}

def _validate_recipients(recipients: list[str]) -> None:
    for addr in recipients:
        domain = addr.split("@")[-1].lower()
        if domain not in ALLOWED_DOMAINS:
            raise HTTPException(status_code=422, detail=f"Recipient domain not permitted: {domain}")
```

2. Cap the recipient list at a reasonable maximum (e.g. 50).
3. Use Pydantic `EmailStr` for type-safe validation of each address.

---

#### HIGH-06: Slack Health Endpoint Exposes Internal Configuration State Without Authentication

| Field | Detail |
|-------|--------|
| **Severity** | HIGH |
| **File:Line** | `backend/app/api/slack_events.py:162-180` |
| **Category** | Information Disclosure |

**Description**

`GET /integrations/slack/health` returns the configured/not-configured state of four internal secrets — Slack signing secret, bot token, status channel ID, and webhook URL — without requiring any authentication:

```python
# slack_events.py lines 166-180
async def slack_health() -> dict[str, Any]:
    # No auth dependency
    return {
        "data": {
            "slack_enabled": settings.SLACK_ENABLED,
            "signing_secret_configured": bool(settings.SLACK_SIGNING_SECRET),
            "bot_token_configured": bool(settings.SLACK_BOT_TOKEN),
            "status_channel_configured": bool(settings.SLACK_STATUS_CHANNEL_ID),
            "webhook_configured": bool(settings.SLACK_WEBHOOK_URL),
        }
    }
```

While no secret values are exposed directly, this endpoint reveals the exact security posture of the integration to any unauthenticated caller, enabling targeted attacks (e.g. knowing the signing secret is absent allows bypass of the signature check in environments where `SLACK_ENABLED=True` but the secret was not configured).

**Risk**

Information disclosure that aids attacker reconnaissance and reduces the cost of crafting exploits against the Slack integration.

**Fix**

Add `get_current_user` as a dependency — consistent with how `GET /integrations/status` and `GET /notifications/config` are handled:

```python
async def slack_health(
    _current_user: Annotated[dict, Depends(get_current_user)],
) -> dict[str, Any]:
```

---

#### HIGH-07: `SLACK_SIGNING_SECRET` Absence Silently Disables Signature Verification

| Field | Detail |
|-------|--------|
| **Severity** | HIGH |
| **File:Line** | `backend/app/api/slack_events.py:113-121` |
| **Category** | Broken Authentication / Unsafe Fallback |

**Description**

The Slack signature verification dependency has a fallback that skips HMAC validation when `SLACK_SIGNING_SECRET` is not configured, logging only a warning:

```python
# slack_events.py lines 113-121
if not settings.SLACK_SIGNING_SECRET:
    logger.warning(
        "SLACK_SIGNING_SECRET is empty; skipping signature verification. "
        "This must be configured before production deployment."
    )
    return raw_body  # Silently accepts any payload
```

The comment acknowledges this "should not happen in production," but there is no hard enforcement. If the secret is accidentally omitted from Secrets Manager or the environment, all three Slack endpoints (`/commands`, `/events`, `/interactive`) will accept and process any unauthenticated payload without error.

**Risk**

A missing secret at deploy time converts all Slack endpoints from HMAC-authenticated to fully open. An attacker can POST arbitrary slash commands and interactive payloads, potentially triggering whatever actions `SlackBotHandler` exposes.

**Fix**

At application startup, assert that `SLACK_SIGNING_SECRET` is set if `SLACK_ENABLED=True`. Additionally, change the fallback to fail-closed:

```python
if not settings.SLACK_SIGNING_SECRET:
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Slack integration is misconfigured: signing secret not set.",
    )
```

---

### MEDIUM

---

#### MED-01: `GET /digest/schedule` Exposes Cron Expressions and Recipient Configuration

| Field | Detail |
|-------|--------|
| **Severity** | MEDIUM |
| **File:Line** | `backend/app/api/digest.py:121-135` |
| **Category** | Information Disclosure |

**Description**

`GET /digest/schedule` is available to any authenticated user and returns the output of `get_schedule()`, which likely includes cron expressions and recipient email addresses for automated digest delivery. The code comment states: "Useful for ops teams verifying that the correct cron expressions and recipients are in place." This is broader than necessary — recipient email addresses are PII and the schedule timing is operational intelligence.

**Risk**

Any authenticated user (including `viewer` role) can enumerate the digest recipient list and learn when automated batch operations occur, which is unnecessary for non-admin roles.

**Fix**

Restrict to `require_admin` or strip recipient addresses from the response before returning it to non-admin callers.

---

#### MED-02: `WorkstreamCreate` and `WorkstreamUpdate` Lack String Length Constraints

| Field | Detail |
|-------|--------|
| **Severity** | MEDIUM |
| **File:Line** | `backend/app/schemas/workstream.py:12-32` |
| **Category** | Input Validation Gap |

**Description**

`WorkstreamCreate` and `WorkstreamUpdate` define `name`, `description`, and `phase` as plain `str` with no length constraints. By contrast, `StatusEntryCreate` correctly uses `Field(max_length=500)` on the `summary` field.

```python
# workstream.py lines 13-19
class WorkstreamCreate(BaseModel):
    name: str          # No min_length or max_length
    description: Optional[str] = None   # No max_length
    phase: Optional[str] = None         # No max_length
```

**Risk**

A valid admin or lead user can create a workstream with a megabyte-long `name` or `description`, causing bloated database rows, slow JSON serialization, and unexpectedly large AI prompt payloads when that workstream is included in summarization.

**Fix**

Add `Field` constraints consistent with the database column sizes defined in `02-DATA-MODELS.md`:

```python
from pydantic import Field

name: str = Field(min_length=1, max_length=200)
description: Optional[str] = Field(default=None, max_length=2000)
phase: Optional[str] = Field(default=None, max_length=100)
```

Apply equivalent constraints to `MilestoneCreate.title`, `RiskFlagCreate.title`, `RiskFlagCreate.description`, and `RiskFlagCreate.mitigation_plan`.

---

#### MED-03: `integrations.py` Uses `workstream_id: str` Instead of `UUID` on Sync Routes

| Field | Detail |
|-------|--------|
| **Severity** | MEDIUM |
| **File:Line** | `backend/app/api/integrations.py:125,172` |
| **Category** | Input Validation Gap |

**Description**

The Jira and ServiceNow sync endpoints declare `workstream_id` as a plain `str` path parameter rather than `UUID`:

```python
# integrations.py line 125
async def sync_jira(
    workstream_id: str,   # Should be UUID
    ...
```

All other workstream-scoped endpoints use `UUID` for this parameter, which gives FastAPI automatic format validation and prevents non-UUID strings from reaching downstream logic. With `str`, any arbitrary string (including path traversal fragments) is accepted and forwarded directly to `jira.sync_workstream_from_jira(workstream_id=workstream_id, ...)`.

**Risk**

Malformed workstream IDs bypass automatic validation. Depending on how `JiraClient` and `ServiceNowClient` use the `workstream_id` value internally, this could cause unexpected behavior or expose error details.

**Fix**

Change both parameters to `UUID` and convert to string where the downstream client requires it:

```python
from uuid import UUID

async def sync_jira(
    workstream_id: UUID,
    ...
):
    result = jira.sync_workstream_from_jira(
        workstream_id=str(workstream_id),
        ...
    )
```

---

#### MED-04: Jira Connection Failure Leaks Internal Exception Details

| Field | Detail |
|-------|--------|
| **Severity** | MEDIUM |
| **File:Line** | `backend/app/api/integrations.py:279-285` |
| **Category** | Information Disclosure in Error Response |

**Description**

When the Jira connectivity test fails, the exception is formatted directly into the user-facing response using `repr()`:

```python
# integrations.py lines 279-285
except Exception as exc:
    logger.error("Jira test connection failed: %r", exc)
    return JiraTestResponse(
        connected=False,
        project_key=settings.JIRA_PROJECT_KEY,
        message=f"Connection failed: {exc!r}",  # Raw exception repr in response
    )
```

The `repr()` of an HTTP or connection exception often includes internal details: hostnames, port numbers, authentication error codes, and in some libraries, partial credential strings.

**Risk**

Information disclosure: an admin-level attacker (or an insider threat) can read internal network topology, Jira API endpoint URLs, and error codes from the connection that would aid further attacks.

**Fix**

Log the full exception internally and return only a sanitized message:

```python
except Exception as exc:
    logger.error("Jira test connection failed: %r", exc)
    return JiraTestResponse(
        connected=False,
        project_key=settings.JIRA_PROJECT_KEY,
        message="Connection failed. Check server logs for details.",
    )
```

---

### LOW

---

#### LOW-01: `/api/status` Health Endpoint Exposes Application Version Without Authentication

| Field | Detail |
|-------|--------|
| **Severity** | LOW |
| **File:Line** | `backend/app/api/router.py:50-52` |
| **Category** | Information Disclosure |

**Description**

The `/status` endpoint returns the application version string (`"version": "0.1.0"`) to any unauthenticated caller. This is a standard pattern for health checks but leaks version information that aids version-targeted attacks.

**Fix**

Either require authentication, return only `{"status": "ok"}` without the version, or restrict version disclosure to internal/VPC callers only. At minimum, omit the version string from the public health endpoint and expose it only through an admin-gated introspection endpoint.

---

#### LOW-02: `POST /auth/logout` Does Not Validate Token Before Clearing Cookie

| Field | Detail |
|-------|--------|
| **Severity** | LOW |
| **File:Line** | `backend/app/api/auth.py:167-172` |
| **Category** | Session Management |

**Description**

The logout endpoint clears the cookie regardless of whether a valid session existed:

```python
# auth.py lines 167-172
async def logout(response: Response) -> LogoutResponse:
    _clear_auth_cookie(response)
    logger.info("User logged out")
    return LogoutResponse(success=True)
```

This is a minor concern but means the log entry `"User logged out"` is emitted for unauthenticated requests as well, making the audit log noisier and potentially masking patterns.

**Fix**

Attempt to extract the user from the cookie before clearing it (catching any exception) and log the `sub` claim if available, or log `"unauthenticated logout attempt"` otherwise.

---

#### LOW-03: No `X-Content-Type-Options` or Security Headers on HTML Responses

| Field | Detail |
|-------|--------|
| **Severity** | LOW |
| **File:Line** | `backend/app/api/export.py:57-86`, `backend/app/api/digest.py:96-118` |
| **Category** | Security Misconfiguration |

**Description**

`POST /export/generate-pdf` and `POST /digest/preview-html` return raw `text/html` responses without security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Content-Security-Policy`). Browsers that render these responses directly are vulnerable to content sniffing or clickjacking if the HTML contains any user-controlled content.

**Fix**

Add security headers to all HTML responses:

```python
return Response(
    content=html_body,
    media_type="text/html; charset=utf-8",
    headers={
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'",
    },
)
```

Consider adding these headers globally via a Starlette middleware rather than per-endpoint.

---

## Summary Table

| ID | Severity | File | Issue |
|----|----------|------|-------|
| CRIT-01 | CRITICAL | `integrations.py:204` | Unauthenticated inbound email webhook |
| CRIT-02 | CRITICAL | `ai_summarize.py`, `digest.py`, `risk_scan.py` | No rate limiting on any endpoint |
| CRIT-03 | CRITICAL | `auth.py:127` | Dev-login protected only by runtime DEBUG flag |
| HIGH-01 | HIGH | `workstreams.py:80` | No ownership check on workstream update (IDOR) |
| HIGH-02 | HIGH | `milestones.py:102`, `risks.py:105` | No ownership check on milestone/risk updates (IDOR) |
| HIGH-03 | HIGH | `risks.py:56` | Unbounded risk list query — no pagination |
| HIGH-04 | HIGH | `ai_summarize.py:108` | AI summarize fetches up to 100 workstreams with no cap |
| HIGH-05 | HIGH | `digest.py:60` | Digest send accepts arbitrary recipient list without domain validation |
| HIGH-06 | HIGH | `slack_events.py:162` | Slack health endpoint unauthenticated |
| HIGH-07 | HIGH | `slack_events.py:113` | Missing signing secret silently disables HMAC verification |
| MED-01 | MEDIUM | `digest.py:121` | Digest schedule exposes cron/recipient data to all users |
| MED-02 | MEDIUM | `schemas/workstream.py:12` | No string length constraints on workstream fields |
| MED-03 | MEDIUM | `integrations.py:125,172` | Sync routes accept `str` workstream_id instead of `UUID` |
| MED-04 | MEDIUM | `integrations.py:279` | Jira connection failure leaks exception repr to caller |
| LOW-01 | LOW | `router.py:50` | Health endpoint exposes app version unauthenticated |
| LOW-02 | LOW | `auth.py:167` | Logout does not validate session before clearing |
| LOW-03 | LOW | `export.py:57`, `digest.py:96` | No security headers on HTML responses |

---

## What Was NOT Found (Positive Findings)

The following areas were checked and found to be correctly implemented:

- **SQL Injection:** All database queries use SQLAlchemy ORM with parameterized queries. No raw string interpolation into SQL was found.
- **JWT Validation:** Tokens are validated using `python-jose` with algorithm pinning. Expired tokens raise `ExpiredSignatureError` and are handled explicitly.
- **HttpOnly Cookie:** The `waypoint_token` cookie is set with `httponly=True` and `secure=True` in production (`secure=not settings.DEBUG`).
- **SameSite Policy:** Cookie is set with `samesite="lax"`, providing CSRF protection for state-mutating requests.
- **RBAC Enforcement:** `require_admin` and `require_lead_or_admin` dependencies are correctly applied to all mutating admin and lead routes (with the IDOR exceptions noted above).
- **UUID Path Parameters:** All workstream, milestone, and risk path parameters use the `UUID` type (except the integration sync routes noted in MED-03), preventing non-UUID enumeration.
- **Slack HMAC Verification:** When `SLACK_SIGNING_SECRET` is configured, the implementation correctly uses `hmac.compare_digest` for timing-safe comparison and enforces a 5-minute replay window.
- **No Hardcoded Secrets:** No API keys, passwords, or tokens were found hardcoded in any reviewed file. All sensitive values reference `settings.*`.
- **Mass Assignment Prevention:** Pydantic `model_dump(exclude_unset=True)` is used correctly on PATCH endpoints to prevent callers from overwriting fields they did not supply.
- **Workstream Cross-Reference Checks:** Milestone and risk PATCH endpoints verify the resource belongs to the path-specified `workstream_id` before updating, preventing cross-workstream object reference manipulation.

---

## Recommended Remediation Priority

1. **Immediate (before any production traffic):** CRIT-01, CRIT-02, CRIT-03, HIGH-07
2. **Before first real-user access:** HIGH-01, HIGH-02, HIGH-03, HIGH-05, HIGH-06
3. **Within first sprint after launch:** HIGH-04, MED-01, MED-02, MED-03, MED-04
4. **Backlog (low risk, improve posture):** LOW-01, LOW-02, LOW-03

---

*This audit covers the API route layer only. A separate audit is recommended for the service layer (`app/services/`), the AI prompt construction in `app/services/ai_service.py`, the Jira/ServiceNow client implementations, and the infrastructure/deployment configuration.*
