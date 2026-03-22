# Security Audit: Auth & Sessions

**Auditor:** security-reviewer agent
**Date:** 2026-03-22
**Scope:** Authentication, JWT, cookies, session management
**Mode:** Read-only analysis — no code was modified

---

## Findings

### [CRITICAL] Hardcoded JWT Secret Key Ships as a Fallback Default

- **File:** `backend/app/config.py:18`
- **Description:** `JWT_SECRET_KEY` is defined with the string default `"super-secret-dev-key-change-in-production"`. Because `pydantic-settings` uses this value when the environment variable is absent, any deployment where `JWT_SECRET_KEY` is not explicitly set in the environment will silently use the well-known dev key. An attacker who knows (or guesses) this value can forge arbitrary JWTs, claim any role including `admin`, and authenticate as any user without a valid SSO session. The same default appears verbatim in both `backend/.env.example` (line 3) and the root `.env.example` (line 13), making it trivially guessable.
- **Risk:** Full authentication bypass. Any party can mint a valid signed token for any identity and role.
- **Fix:** Remove the default entirely so the application fails at startup when the variable is missing. Add a `model_validator` or `field_validator` in `Settings` that raises `ValueError` if `JWT_SECRET_KEY` matches the known dev string or is shorter than 32 characters, and enforce this check before accepting requests:

  ```python
  from pydantic import field_validator

  @field_validator("JWT_SECRET_KEY")
  @classmethod
  def jwt_secret_must_be_strong(cls, v: str) -> str:
      weak_defaults = {"super-secret-dev-key-change-in-production", ""}
      if v in weak_defaults or len(v) < 32:
          raise ValueError(
              "JWT_SECRET_KEY must be a randomly generated secret of at least 32 characters."
          )
      return v
  ```

  Also update `.env.example` to replace the literal key with a clear placeholder such as `JWT_SECRET_KEY=<generate with: openssl rand -hex 32>`.

---

### [CRITICAL] `dev-login` Endpoint Relies Solely on a Runtime Flag — No Build-Time Exclusion

- **File:** `backend/app/api/auth.py:127-164`
- **Description:** The `POST /auth/dev-login` route is registered unconditionally in the router and is accessible in every deployment. Its only protection is a runtime check `if not settings.DEBUG: raise HTTP 403`. If `DEBUG` is accidentally set to `True` in a staging or production environment — a common operator mistake — the endpoint immediately accepts arbitrary identity and role assertions, issuing a real signed JWT for any `sso_id`, `email`, and `role` the caller provides. There is no IP allowlist, no secondary secret, and no audit trail beyond a single `INFO` log line.
- **Risk:** A single misconfigured environment variable grants any network-accessible party full `admin` JWT issuance with no SSO challenge.
- **Fix:** Exclude the route entirely at application construction time using a conditional registration, so the endpoint does not exist in the WSGI routing table unless the build target is explicitly `development`:

  ```python
  # In main.py or the router module
  if settings.DEBUG:
      from app.api.auth import dev_login_router
      app.include_router(dev_login_router)
  ```

  Additionally, protect the endpoint with an additional pre-shared dev secret header and log all invocations at `WARNING` level with the originating IP.

---

### [HIGH] Cookie `SameSite` Set to `lax` Instead of `strict` — CSRF Risk on State-Changing Endpoints

- **File:** `backend/app/api/auth.py:99`
- **Description:** The `waypoint_token` cookie is set with `samesite="lax"`. Under `lax`, the browser includes the cookie on top-level navigations triggered by cross-origin links (e.g., a `GET` request following a redirect). More critically, no CSRF token mechanism exists anywhere in the codebase — the design document checklist at `.claude/docs/07-SECURITY.md:156` requires `SameSite=Strict` but the implementation uses `lax`. While state-mutating endpoints (`POST`, `PUT`, `DELETE`) require an authenticated session, `lax` still allows cross-origin form submissions in some browser/framework edge cases, and provides no protection against CSRF on API endpoints that accept `GET` with side effects.
- **Risk:** A malicious site can potentially trigger authenticated state-changing requests on behalf of a logged-in user by abusing cross-origin navigation if any endpoint accepts `GET` with side effects, or if future endpoints relax method restrictions.
- **Fix:** Change `samesite="lax"` to `samesite="strict"` in `_set_auth_cookie`. If `strict` causes issues with the SAML redirect flow (since the IdP callback is cross-origin), implement the double-submit cookie CSRF pattern for mutation endpoints as an additional layer:

  ```python
  response.set_cookie(
      key=COOKIE_NAME,
      value=token,
      httponly=True,
      secure=not settings.DEBUG,
      samesite="strict",
      path="/api",
      max_age=COOKIE_MAX_AGE,
  )
  ```

---

### [HIGH] `delete_cookie` on Logout Does Not Mirror All Original Cookie Attributes

- **File:** `backend/app/api/auth.py:107`
- **Description:** `_clear_auth_cookie` calls `response.delete_cookie(key=COOKIE_NAME, path="/api")` but does not pass `secure`, `samesite`, `httponly`, or `domain`. RFC 6265 requires that a `Set-Cookie` header with `Max-Age=0` must match the original cookie's `Path`, `Domain`, `Secure`, and `SameSite` attributes for browsers to honour the deletion. If the browser does not recognise the deletion directive as applying to the original cookie, the JWT cookie persists after logout, creating a replay window equal to the remaining token lifetime (up to 15 minutes).
- **Risk:** A user who logs out may still have a valid session cookie. If that cookie is later extracted (e.g., from a shared device or browser history), it can be replayed until natural expiry.
- **Fix:** Mirror all attributes on deletion, matching the values used during issuance:

  ```python
  def _clear_auth_cookie(response: Response) -> None:
      response.delete_cookie(
          key=COOKIE_NAME,
          path="/api",
          httponly=True,
          secure=not settings.DEBUG,
          samesite="strict",  # match issuance
      )
  ```

---

### [HIGH] CORS `allow_origins` Is Hardcoded to `localhost` — No Production Origin Configured

- **File:** `backend/app/main.py:28`
- **Description:** `CORSMiddleware` is configured with `allow_origins=["http://localhost:5173"]` as a static list. There is no corresponding `CORS_ALLOWED_ORIGINS` config key in `Settings`, no environment variable override, and no production CloudFront or SWA domain listed. In the most likely deployment path, one of two failure modes occurs: (a) the hardcoded localhost origin is left in place and the API rejects all legitimate browser requests from production users, causing operators to switch to `allow_origins=["*"]` under time pressure; or (b) the list is updated directly in code, bypassing review. `allow_credentials=True` combined with a wildcard origin is explicitly rejected by browsers, but the temptation to reach for `["*"]` is high when the hardcoded value breaks prod.
- **Risk:** Misconfiguration under production deployment pressure could result in a wide-open CORS policy that allows any origin to make credentialed requests to the API.
- **Fix:** Add `CORS_ALLOWED_ORIGINS: list[str]` to `Settings` and read from it at startup:

  ```python
  # config.py
  CORS_ALLOWED_ORIGINS: list[str] = ["http://localhost:5173"]

  # main.py
  app.add_middleware(
      CORSMiddleware,
      allow_origins=settings.CORS_ALLOWED_ORIGINS,
      allow_credentials=True,
      allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
      allow_headers=["Content-Type", "Authorization"],
  )
  ```

  Set `CORS_ALLOWED_ORIGINS=https://waypoint.swa.com` in production and validate it is non-empty at startup.

---

### [HIGH] OpenAPI Docs and Schema Endpoints Are Publicly Accessible in Production

- **File:** `backend/app/main.py:21-23`
- **Description:** `openapi_url`, `docs_url`, and `redoc_url` are all set unconditionally. This exposes the full Swagger UI (`/api/v1/docs`), ReDoc (`/api/v1/redoc`), and raw OpenAPI JSON (`/api/v1/openapi.json`) to any unauthenticated user on the network. These endpoints enumerate all routes, request/response schemas, authentication flows, and parameter names, providing a detailed attack surface map. For an internal SWA dashboard, there is no reason for these to be publicly accessible.
- **Risk:** An unauthenticated attacker can enumerate all API endpoints, learn exact parameter names and types, and identify undocumented or partially-guarded routes without triggering any auth checks.
- **Fix:** Disable all documentation endpoints when not in `DEBUG` mode:

  ```python
  app = FastAPI(
      title=settings.PROJECT_NAME,
      openapi_url=f"{settings.API_V1_PREFIX}/openapi.json" if settings.DEBUG else None,
      docs_url=f"{settings.API_V1_PREFIX}/docs" if settings.DEBUG else None,
      redoc_url=f"{settings.API_V1_PREFIX}/redoc" if settings.DEBUG else None,
  )
  ```

---

### [HIGH] No Token Revocation or Server-Side Session Invalidation

- **File:** `backend/app/api/auth.py:167-172`, `backend/app/middleware/auth.py`
- **Description:** The logout endpoint clears the client-side cookie but does not record the token as revoked anywhere server-side. The JWT is stateless and remains cryptographically valid until its `exp` claim (15 minutes). Any party holding a copy of the cookie — from a session capture, XSS payload, or a shared device — can replay it for the full remaining window after the legitimate user has logged out. There is no blocklist, no Redis-backed revocation store (Redis is already a declared dependency at `config.py:15`), and no `jti` (JWT ID) claim to enable selective revocation.
- **Risk:** Logout does not terminate the session. Stolen tokens remain usable for up to 15 minutes post-logout. This is directly relevant in a corporate SSO context where forced logouts are used to respond to account compromise.
- **Fix:** Add a `jti` claim to every issued JWT and maintain a Redis-backed revocation list. On logout, write the `jti` to Redis with a TTL matching the token's remaining lifetime. In `_decode_token` (or `get_current_user`), check the `jti` against the revocation list before accepting the token.

---

### [MEDIUM] Rate Limiting Config Value Is `999` req/min in Both `.env.example` Files — Effectively Disabled

- **File:** `backend/.env.example:20`, `.env.example:46`
- **Description:** Both example environment files set `RATE_LIMIT_PER_MINUTE=999`. The `Settings` class has a production default of `100` (line 68 of `config.py`), but developers copying the `.env.example` template directly will run with a limit of 999 requests per minute. The `RATE_LIMIT_PER_MINUTE` config key exists but there is no evidence of `slowapi`, `fastapi-limiter`, or any other rate-limiting middleware being applied to the auth endpoints — in particular `POST /auth/dev-login` and `POST /auth/login`. The setting appears to be declared but not yet wired.
- **Risk:** Auth endpoints are vulnerable to brute-force and enumeration attacks. The `dev-login` endpoint with no practical rate limit allows an attacker to rapidly test role and identity combinations if `DEBUG` is accidentally enabled.
- **Fix:** (1) Correct the `.env.example` value to `100` to match the production default. (2) Wire `fastapi-limiter` or `slowapi` to the application and apply stricter limits to auth endpoints (e.g., 10 req/min on `dev-login`, 20 req/min on `login`). (3) Apply the limit per IP address, not per session, since requests to these endpoints are unauthenticated.

---

### [MEDIUM] `SameSite=lax` Cookie + `secure=not settings.DEBUG` Allows Plaintext Cookie Transmission in Dev

- **File:** `backend/app/api/auth.py:98`
- **Description:** The `secure` flag is set to `not settings.DEBUG`, meaning in development (`DEBUG=True`) the JWT cookie is transmitted over plain HTTP without the `Secure` attribute. Both `.env.example` files default `DEBUG=true`, so every developer environment operates with an insecure cookie. While this is a known and intentional trade-off for local HTTP development, it creates risk if a developer accidentally connects to a staging environment over HTTP, or if a developer machine is on an untrusted network.
- **Risk:** Low in local-only dev; moderate if dev-mode settings are used against any networked or shared environment.
- **Fix:** Document this behaviour explicitly in the dev setup guide. Add a startup warning log when `DEBUG=True` and `SECURE_COOKIES` would be off, so developers are aware. Consider using a `DEV_SECURE_COOKIES` override flag that can force `secure=True` even in debug mode for networked dev environments.

---

### [MEDIUM] `POST /auth/logout` Accepts Unauthenticated Requests — Logout Is Not Verified

- **File:** `backend/app/api/auth.py:167-172`
- **Description:** The logout endpoint does not require `get_current_user` as a dependency. Any unauthenticated request to `POST /auth/logout` will receive a 200 response and a `Set-Cookie` header that expires the `waypoint_token` cookie. While clearing a cookie for an unauthenticated user is harmless in isolation, it means: (a) the logout endpoint cannot log which user logged out (the current log on line 171 emits no user identity), and (b) the endpoint provides no confirmation that a valid session was actually terminated, making it useless as an audit trail event.
- **Risk:** Low direct impact, but prevents meaningful security logging of session termination events. Audit trails required for SWA compliance cannot confirm session end.
- **Fix:** Add `get_current_user` as an optional dependency (allow unauthenticated calls to still clear the cookie, but log the identity when available):

  ```python
  @router.post("/logout", response_model=LogoutResponse)
  async def logout(
      response: Response,
      current_user: Annotated[dict | None, Depends(get_optional_user)] = None,
  ) -> LogoutResponse:
      _clear_auth_cookie(response)
      user_id = current_user.get("sub", "unauthenticated") if current_user else "unauthenticated"
      logger.info("User logged out: sub=%s", user_id)
      return LogoutResponse(success=True)
  ```

---

### [MEDIUM] `get_current_user` Falls Back to Re-Decoding the Cookie When Middleware Has Already Rejected It

- **File:** `backend/app/dependencies.py:46-64`
- **Description:** The comment on line 50-51 explains the fallback: "Middleware skipped (e.g. in unit tests without middleware) or the cookie was absent/invalid; attempt a fresh decode here." This means a unit test that bypasses `JWTCookieMiddleware` but injects a raw cookie directly will have its JWT decoded by the dependency layer without going through middleware. This dual-path decoding is not a direct vulnerability, but it means the middleware and the dependency can diverge — if additional validation logic (e.g., `jti` revocation checking) is added only to the middleware, the dependency path will silently bypass it.
- **Risk:** Future security controls added to `JWTCookieMiddleware._decode_token` may not be enforced on the dependency fallback path, creating an exploitable gap if the middleware is bypassed (e.g., via Lambda function URL invocations that skip the WSGI middleware stack).
- **Fix:** Extract all JWT validation logic into a single authoritative function called by both paths. Never allow the dependency to perform a raw `jwt.decode` — it should only read from `request.state.token_payload` and raise 401 if it is `None`:

  ```python
  def get_current_user(request: Request) -> dict[str, Any]:
      payload = getattr(request.state, "token_payload", None)
      if payload is None:
          raise _UNAUTHORIZED
      return payload
  ```

  Tests that need authentication should apply the middleware or pre-populate `request.state.token_payload`.

---

### [MEDIUM] `ServiceNow` Password Stored in Plaintext Environment Variable

- **File:** `backend/app/config.py:56`
- **Description:** `SERVICENOW_PASSWORD: str = ""` stores the ServiceNow integration credential as a plain environment variable string. While using environment variables is correct practice for avoiding hardcoding, for a high-value enterprise integration credential, the preferred SWA pattern (and AWS best practice) is to store secrets in AWS Secrets Manager and retrieve them at runtime, rather than injecting them as environment variables into ECS task definitions where they can appear in task metadata endpoints or CloudTrail logs.
- **Risk:** If ECS task metadata is accessed (e.g., via SSRF), the plaintext password is directly readable. CloudTrail and ECS event logs may also capture env var values depending on logging configuration.
- **Fix:** Retrieve the ServiceNow credential from AWS Secrets Manager at startup using `boto3` and inject it into `settings` programmatically rather than via environment variable. Apply the same pattern to `JIRA_API_TOKEN`, `SLACK_BOT_TOKEN`, and `ANTHROPIC_API_KEY`.

---

### [MEDIUM] `frontend/src/lib/api.ts` — 401 Redirect Suppressed in Dev Mode, Silent Failures Possible

- **File:** `frontend/src/lib/api.ts:16`
- **Description:** The Axios interceptor redirects to `/login` on 401 responses only when `!import.meta.env.DEV`. In development mode, 401 errors are passed through as rejected promises with no redirect and no user notification. This can mask authentication failures during development where the dev-login endpoint is expected to provide a session. If a developer is testing against a staging backend where `DEBUG=False` and the dev cookie is invalid, all API calls silently fail with rejected promises that may not be visually surfaced in the UI.
- **Risk:** Low security impact; higher developer experience and hidden-failure risk. Developers may not notice auth failures in dev mode, leading to untested error states.
- **Fix:** Add explicit error handling for 401 in dev mode — at minimum, log a clear console warning. Consider a unified error handler that surfaces auth failures regardless of environment.

---

### [LOW] `POST /auth/login` Returns a Placeholder SAML Redirect URL That Points to a Non-Existent Route

- **File:** `backend/app/api/auth.py:124`
- **Description:** The login endpoint returns `redirect_url="/api/v1/auth/saml-callback"`, but no `/auth/saml-callback` route is registered in the router. If a frontend or integration test follows this redirect, it will receive a 404. More importantly, this means the SAML authentication flow is entirely unimplemented — all authentication in the current codebase flows through `dev-login`. In production this leaves a gap where real SSO authentication cannot be completed.
- **Risk:** Not directly exploitable, but confirms the production auth flow is absent. Users cannot authenticate via the intended SSO path.
- **Fix:** Register a `/auth/saml-callback` route (even as a stub returning 501 Not Implemented) so the routing is explicit. Track SAML implementation as a blocking pre-production requirement, not a Phase 2 nice-to-have, given the SWA SSO constraint stated in the project requirements.

---

### [LOW] No Security Response Headers Set (X-Frame-Options, CSP, X-Content-Type-Options, HSTS)

- **File:** `backend/app/main.py`
- **Description:** The FastAPI application does not apply any security response headers. There is no middleware for `X-Frame-Options`, `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, or `Strict-Transport-Security`. While CloudFront can be configured to inject these, relying on the CDN layer alone means they are absent in any direct-to-ECS or local access pattern.
- **Risk:** Moderate — `X-Frame-Options: DENY` prevents clickjacking; `X-Content-Type-Options` prevents MIME-sniffing attacks; CSP mitigates XSS injection; HSTS enforces HTTPS. Absence of all of these in the application layer is a defence-in-depth gap.
- **Fix:** Add a security headers middleware. A minimal implementation using Starlette:

  ```python
  from starlette.middleware.base import BaseHTTPMiddleware

  class SecurityHeadersMiddleware(BaseHTTPMiddleware):
      async def dispatch(self, request, call_next):
          response = await call_next(request)
          response.headers["X-Frame-Options"] = "DENY"
          response.headers["X-Content-Type-Options"] = "nosniff"
          response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
          response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
          return response
  ```

---

### [INFO] `python-jose` Version Constraint Is Permissive — Monitor for CVEs

- **File:** `backend/requirements.txt:8`
- **Description:** `python-jose[cryptography]>=3.3.0` pins only a minimum version. `python-jose` has had historical CVEs (notably CVE-2022-29217 regarding algorithm confusion in RS/HS key type handling). The codebase uses HS256 exclusively with symmetric keys, which avoids the RS/HS confusion class of attacks. However, the permissive pin means a future `pip install` could pull in a version with a regression. This is informational given the mitigating factor of symmetric-only usage.
- **Risk:** Low given HS256-only usage; worth monitoring.
- **Fix:** Pin to a specific known-good minor version (e.g., `python-jose[cryptography]==3.3.0`) and track upstream releases. Alternatively, evaluate migrating to `PyJWT` which has a more active maintenance track.

---

### [INFO] `frontend/src/lib/auth.ts` Does Not Exist

- **File:** `frontend/src/lib/auth.ts`
- **Description:** The file does not exist. All frontend authentication state management must therefore be inline in components or in `api.ts`. This is informational — the absence of a dedicated auth module is not inherently a vulnerability, but it means there is no single place to review token handling, role checks, or redirect logic on the frontend.
- **Risk:** None direct. Maintainability concern that may lead to inconsistent auth checks across components.
- **Fix:** Create `frontend/src/lib/auth.ts` as a centralised module for auth state (current user, role checks, redirect logic) when the frontend authentication layer matures.

---

## Summary

**Total findings: 14**

| Severity | Count |
|----------|-------|
| CRITICAL | 2 |
| HIGH | 4 |
| MEDIUM | 5 |
| LOW | 2 |
| INFO | 2 (not actionable) |

### Priority Remediation Order

1. **[CRITICAL] Hardcoded JWT secret default** — Remove the `"super-secret-dev-key-change-in-production"` default and add startup validation. This is a pre-deployment blocker.
2. **[CRITICAL] `dev-login` unconditional registration** — Gate the route at construction time, not only at request time.
3. **[HIGH] OpenAPI docs exposed in production** — Disable Swagger/ReDoc/OpenAPI JSON when `DEBUG=False`.
4. **[HIGH] No token revocation on logout** — Implement `jti`-based Redis revocation using the existing Redis dependency.
5. **[HIGH] CORS hardcoded to localhost** — Move allowed origins to a config variable and set production domain before go-live.
6. **[HIGH] `delete_cookie` attribute mismatch** — Mirror all cookie attributes on logout to ensure reliable browser-side clearing.

### Clean Areas Confirmed

- HttpOnly flag is correctly set on the JWT cookie.
- JWT expiry (`exp`) claim is set and validated by `python-jose` on decode.
- JWT algorithm is explicitly pinned to `HS256` in both encoding and decoding, preventing algorithm confusion (`"none"` / RS-to-HS substitution attacks).
- Role-based access control is enforced via `require_role` dependency factory; role is read from the validated JWT payload, not from user-supplied request data.
- SQL queries appear to use SQLAlchemy ORM (not raw string concatenation) — no SQL injection patterns observed in the reviewed files.
- Slack webhook signature verification is present (`_verify_slack_signature` dependency in `slack_events.py`).
- `.gitignore` correctly excludes `.env`, `.env.local`, `.env.production`, and `.secrets`.
- No actual API keys, passwords, or tokens were found hardcoded in the reviewed source files (only empty defaults and the known dev JWT key).
- `DEBUG` defaults to `False` in `Settings` — the insecure defaults in `.env.example` are contained to developer environments when `.env` is properly gitignored.
