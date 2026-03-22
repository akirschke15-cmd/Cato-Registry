# Security Audit: Client-Side & Configuration Layer

**Project:** Waypoint Visibility Dashboard
**Audit Date:** 2026-03-22
**Auditor:** Security Reviewer Agent (claude-sonnet-4-6)
**Scope:** Frontend source, environment configuration, Docker, Terraform, CI/CD pipelines
**Audit Type:** Read-only static analysis

---

## Executive Summary

The client-side and infrastructure layer is in reasonably sound shape for a project at this stage, with several well-implemented security controls: secrets are pulled from AWS Secrets Manager at runtime (not baked into images), the S3 bucket is fully private with OAC-only access, RDS is encrypted at rest with no public exposure, IAM roles follow least-privilege patterns, and the frontend uses HttpOnly cookies for token storage rather than localStorage. No hardcoded production secrets were found in source files.

However, there are findings that must be addressed before the application reaches production. The most significant are: the FastAPI OpenAPI documentation UI is exposed unconditionally (including in production), CORS `allow_methods=["*"]` and `allow_headers=["*"]` are too permissive, the backend CORS list is hardcoded to localhost and will break in all deployed environments, the backend Docker image runs as root, no Content-Security-Policy header is set anywhere in the stack, and the `.env.example` files contain misleading default values that could slip into a production `.env` if copied blindly.

**Finding Count by Severity:**

| Severity | Count |
|----------|-------|
| HIGH     | 5     |
| MEDIUM   | 7     |
| LOW      | 4     |
| INFO     | 3     |

---

## Findings

---

### FIND-001 — HIGH

**Title:** OpenAPI docs UI enabled unconditionally in production

**File:** `backend/app/main.py`, lines 21-23

**Description:**
`docs_url` and `redoc_url` are configured without any environment gate, meaning `/api/v1/docs` and `/api/v1/redoc` are live and publicly reachable in the production ECS deployment. The OpenAPI schema at `/api/v1/openapi.json` is also exposed. This gives any authenticated (or unauthenticated, depending on route guards) user a full machine-readable inventory of every endpoint, parameter type, and response shape — dramatically reducing the recon cost for an attacker who bypasses SSO.

**Risk:**
An attacker who reaches the API (e.g., through a misconfigured ALB rule or a stolen SWA SSO session) gets a complete attack surface map for free. This is particularly dangerous for an internal tool handling program risk data that is not meant to be public.

**Fix:**
Gate docs on the `ENVIRONMENT` setting. Disable both UIs and the schema in any non-development environment:

```python
is_dev = settings.ENVIRONMENT in ("development", "test")

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json" if is_dev else None,
    docs_url=f"{settings.API_V1_PREFIX}/docs" if is_dev else None,
    redoc_url=f"{settings.API_V1_PREFIX}/redoc" if is_dev else None,
)
```

Add `ENVIRONMENT: str = "production"` as the safe default in `config.py`.

---

### FIND-002 — HIGH

**Title:** CORS origin list hardcoded to localhost — will be absent in all deployed environments

**File:** `backend/app/main.py`, lines 27-32

**Description:**
`allow_origins` is set to the literal string `["http://localhost:5173"]`. This value is never read from configuration. In staging and production deployments, the actual frontend origin will be a CloudFront URL or the custom `var.domain_name` domain. Because no matching origin is in the allowlist, browsers will block all cross-origin API requests from the real frontend. Beyond the availability issue, if someone manually edits this to `["*"]` to "fix" the breakage without understanding the implications, it becomes a critical misconfiguration.

**Risk:**
The application will be non-functional when deployed (CORS preflight failures). The likely emergency fix under pressure — setting `allow_origins=["*"]` — would create a CRITICAL vulnerability allowing any origin to make credentialed requests.

**Fix:**
Drive the CORS origin list from configuration:

```python
# config.py
CORS_ALLOWED_ORIGINS: list[str] = ["http://localhost:5173"]

# main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)
```

Set `CORS_ALLOWED_ORIGINS` in Secrets Manager or environment variables per environment (e.g., `https://waypoint.swa.com` for production).

---

### FIND-003 — HIGH

**Title:** CORS allows all methods and all headers

**File:** `backend/app/main.py`, lines 30-31

**Description:**
`allow_methods=["*"]` and `allow_headers=["*"]` are more permissive than necessary. The frontend only uses GET and POST (with Content-Type: application/json). Permitting DELETE, PUT, PATCH, and arbitrary headers from browser origins widens the attack surface unnecessarily. Combined with `allow_credentials=True`, this means a CSRF-style attack from a permitted origin can issue mutating requests using the victim's cookie.

**Risk:**
MEDIUM-HIGH. Overly broad method and header permissions reduce the defense-in-depth value of CORS as a control, particularly when credentials are included.

**Fix:**
Enumerate only the methods and headers the frontend actually needs:

```python
allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
allow_headers=["Content-Type"],
```

If JWT Bearer tokens are ever used in Authorization headers (not currently the case — the middleware uses cookies), add `"Authorization"` explicitly.

---

### FIND-004 — HIGH

**Title:** No Content-Security-Policy header anywhere in the stack

**File:** `frontend/index.html` (no CSP meta tag); `frontend/Dockerfile` (nginx serves with no security headers); `terraform/s3_cloudfront.tf` (no `response_headers_policy_id` on the CloudFront distribution)

**Description:**
There is no Content-Security-Policy defined at any layer — not in the HTML `<meta>` tag, not in an nginx config, not in a CloudFront response headers policy. CSP is the primary browser-enforced defense against XSS. Without it, if an XSS vector is ever introduced (e.g., in the AI insights rendering path when the backend endpoint is wired), the browser will execute injected scripts with full page access.

**Risk:**
Without CSP, any XSS vulnerability — present or future — has maximum impact. The AI pipeline (Task 009) will render text content returned from Claude's API; if that rendering path is ever changed to accept HTML, the lack of CSP means there is no fallback control.

**Fix:**
Add a CloudFront response headers policy in Terraform:

```hcl
resource "aws_cloudfront_response_headers_policy" "security" {
  name = "${local.name_prefix}-security-headers"

  security_headers_config {
    content_security_policy {
      content_security_policy = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' https://api.waypoint.swa.com; frame-ancestors 'none';"
      override = true
    }
    strict_transport_security {
      access_control_max_age_sec = 31536000
      include_subdomains         = true
      preload                    = true
      override                   = true
    }
    x_content_type_options { override = true }
    x_frame_options {
      frame_option = "DENY"
      override     = true
    }
    referrer_policy {
      referrer_policy = "strict-origin-when-cross-origin"
      override        = true
    }
  }
}
```

Attach it to the CloudFront distribution's `default_cache_behavior` via `response_headers_policy_id`. Also add it to the ALB (backend) via a custom response header or FastAPI middleware for API responses.

---

### FIND-005 — HIGH

**Title:** Backend Docker container runs as root

**File:** `backend/Dockerfile`, lines 1-12

**Description:**
The backend Dockerfile does not create a non-root user. The `uvicorn` process inside the container runs as UID 0 (root). If the application is compromised via a deserialization flaw, path traversal, or any other code execution vulnerability, the attacker has root-level access within the container. While ECS Fargate provides namespace isolation, root-in-container is still a meaningful escalation risk.

**Risk:**
Container breakout techniques and certain Linux kernel exploits are easier to leverage from a root context. Running as root also means any file written by the process (logs, temp files) is owned by root, complicating least-privilege volume mounts.

**Fix:**
Add a non-root user to the Dockerfile:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Create a non-root user for runtime
RUN useradd --create-home --shell /bin/bash appuser

COPY . .
RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

### FIND-006 — MEDIUM

**Title:** Weak default JWT secret key in config.py — dangerous if .env is missing

**File:** `backend/app/config.py`, line 18; `backend/.env.example`, line 3

**Description:**
`JWT_SECRET_KEY` has a hardcoded default value of `"super-secret-dev-key-change-in-production"` in `config.py`. Pydantic-settings loads this default if `JWT_SECRET_KEY` is absent from the environment. If the `.env` file is missing or malformed in a deployed environment (a realistic scenario during initial provisioning), the application silently starts using this well-known weak secret. Any token signed with this key is trivially forgeable by anyone who reads this source code.

**Risk:**
An attacker who can read the source (e.g., via a public repository or leaked artifact) can forge valid JWTs and impersonate any user, including administrators.

**Fix:**
Remove the default value and make the setting required. The application should refuse to start if the secret is absent:

```python
from pydantic import field_validator

class Settings(BaseSettings):
    JWT_SECRET_KEY: str  # No default — required

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def jwt_secret_must_be_strong(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters")
        known_weak = {"super-secret-dev-key-change-in-production", "changeme", "secret"}
        if v in known_weak:
            raise ValueError("JWT_SECRET_KEY is set to a known insecure value")
        return v
```

---

### FIND-007 — MEDIUM

**Title:** .env.example ships with RATE_LIMIT_PER_MINUTE=999 — effectively disables rate limiting

**File:** `backend/.env.example`, line 20; root `.env.example`, line 46

**Description:**
Both `.env.example` files set `RATE_LIMIT_PER_MINUTE=999`. This value, if copied into a production `.env`, functionally disables rate limiting (999 requests per minute per client is indistinguishable from unlimited for most attack scenarios). The `config.py` default is the correct value of 100, but the example file takes precedence when developers copy-and-modify it.

**Risk:**
Brute-force attacks against the `/auth/saml/login` callback, credential stuffing, and automated scraping of program data are all facilitated by absent rate limiting.

**Fix:**
Set `RATE_LIMIT_PER_MINUTE=60` (or a production-appropriate value) in both `.env.example` files. Add a comment making the purpose explicit:

```
# Requests per minute per IP. Set conservatively for production. Default: 60.
RATE_LIMIT_PER_MINUTE=60
```

---

### FIND-008 — MEDIUM

**Title:** ExportButton uses alert() for PowerPoint instructions — information disclosure and UX bypass

**File:** `frontend/src/components/dashboard/ExportButton.tsx`, line 140

**Description:**
The `handleExportPpt` function calls `alert(instructions)` to display PowerPoint export instructions to the user. The `alert()` call is synchronous and blocking, but more importantly it is a development-era placeholder that leaks internal API endpoint details (it includes the text `/api/v1/export/ppt-data`) to the user in a dismissible browser dialog. It also explicitly states "replaced by a modal in production" — indicating this was never intended to ship.

**Risk:**
LOW-MEDIUM. Exposes internal API path structure to users. Browser alert dialogs are also easily triggered by any click, cannot be styled to match the security warning context, and bypass any in-app audit logging.

**Fix:**
Replace with an in-app modal or toast notification. The `instructions` string that includes the internal endpoint path should be replaced with user-facing copy only. Internal API paths must not be embedded in UI strings.

---

### FIND-009 — MEDIUM

**Title:** ExportButton opens a server-generated HTML blob in a new tab without sanitization

**File:** `frontend/src/components/dashboard/ExportButton.tsx`, lines 37-44

**Description:**
`fetchPdfHtml()` retrieves HTML content from `POST /export/generate-pdf` and passes it directly to `new Blob([html], { type: "text/html" })`, which is then opened in a new browser tab via `window.open()`. The HTML content is never sanitized before rendering. If the backend endpoint returns HTML that contains user-supplied data (e.g., workstream names, status summaries, or risk descriptions entered by workstream leads), any stored XSS payload in that data would execute in the user's browser context when the PDF tab opens.

**Risk:**
Stored XSS via the PDF export path. The blob URL opens in a `about:blob:` origin which is isolated from the main app origin, but `window.open()` returns a reference to the new window, and postMessage-based attacks remain possible. More critically, if the backend renders workstream data directly into HTML without escaping, this is a stored XSS vector.

**Fix:**
The backend must HTML-escape all user-supplied content before embedding it in the PDF HTML template. On the frontend, consider using DOMPurify to sanitize the received HTML before blobbing it, as a defense-in-depth measure:

```typescript
import DOMPurify from "dompurify";

function openPdfInBrowser(html: string): void {
  const sanitized = DOMPurify.sanitize(html, { WHOLE_DOCUMENT: true, FORCE_BODY: false });
  const blob = new Blob([sanitized], { type: "text/html" });
  // ...
}
```

The primary fix must be server-side escaping; client-side sanitization is a secondary layer.

---

### FIND-010 — MEDIUM

**Title:** Docker Compose hardcodes database credentials and exposes database port to all interfaces

**File:** `docker-compose.yml`, lines 8-10, 24, 40

**Description:**
Three issues in the Compose file:

1. The PostgreSQL password `postgres` is hardcoded in plaintext in the `environment` block (line 9) and in the `DATABASE_URL` environment variable passed to the backend (line 40).
2. Port 5432 is published to `0.0.0.0:5432` (line 13), making the database accessible from any network interface on the developer's machine, including external network interfaces if the machine is on a shared network (e.g., office Wi-Fi, VPN split tunnel).
3. Redis port 6379 is similarly published to all interfaces (line 24) with no authentication configured.

**Risk:**
MEDIUM for developer machines on shared networks. In a CI environment that uses Docker Compose, the database may be briefly accessible to other processes on the same runner. The hardcoded credentials also set a muscle-memory precedent that increases the risk of copy-paste into a production config.

**Fix:**
Restrict port bindings to localhost and use environment variable references:

```yaml
postgres:
  ports:
    - "127.0.0.1:5432:5432"
  environment:
    POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-postgres}

redis:
  ports:
    - "127.0.0.1:6379:6379"
```

---

### FIND-011 — MEDIUM

**Title:** CloudFront distribution falls back to TLSv1 when no custom domain is set

**File:** `terraform/s3_cloudfront.tf`, line 138

**Description:**
The `viewer_certificate` block sets `minimum_protocol_version = "TLSv1"` when `var.domain_name == ""` (i.e., using the default CloudFront certificate). TLS 1.0 has been deprecated since March 2021 (RFC 8996). Connections using TLS 1.0 or 1.1 are vulnerable to POODLE, BEAST, and other downgrade attacks. During staging deployments where no custom domain is initially configured, users may connect over TLS 1.0.

**Risk:**
MEDIUM. Staging environments with no custom domain (a common early-deployment scenario) will accept TLS 1.0 connections. Sensitive program data transmitted over TLS 1.0 is at risk from network-layer interception.

**Fix:**
Enforce TLS 1.2 regardless of whether a custom domain is configured:

```hcl
viewer_certificate {
  acm_certificate_arn            = var.domain_name != "" ? data.aws_acm_certificate.cloudfront[0].arn : null
  cloudfront_default_certificate = var.domain_name == ""
  ssl_support_method             = var.domain_name != "" ? "sni-only" : null
  minimum_protocol_version       = "TLSv1.2_2021"  # Always enforce TLS 1.2+
}
```

---

### FIND-012 — MEDIUM

**Title:** Missing security headers from nginx serving the frontend container

**File:** `frontend/Dockerfile`, lines 10-16; no `nginx.conf` file found in the repository

**Description:**
The frontend Dockerfile copies a `nginx.conf` from the build context (`COPY nginx.conf /etc/nginx/conf.d/default.conf`), but no `nginx.conf` file exists in the repository at `frontend/nginx.conf`. This means either the Docker build will fail (nginx.conf missing), or the default nginx configuration is used, which does not set any security headers: no `X-Frame-Options`, no `X-Content-Type-Options`, no `Referrer-Policy`, and no `Strict-Transport-Security`. Even when CloudFront response headers are configured (see FIND-004), requests that bypass CloudFront and hit the container directly will have no headers.

**Risk:**
MEDIUM. Clickjacking (missing X-Frame-Options), MIME sniffing attacks (missing X-Content-Type-Options), and referrer leakage (missing Referrer-Policy) are all possible.

**Fix:**
Create `frontend/nginx.conf` with security headers:

```nginx
server {
    listen 80;
    root /usr/share/nginx/html;
    index index.html;

    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Permissions-Policy "geolocation=(), camera=(), microphone=()" always;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff2?)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

Note: The nginx.conf file must be created for the Dockerfile COPY instruction to succeed. This is currently a build-time failure condition.

---

### FIND-013 — LOW

**Title:** CI pipeline stores a test JWT secret in plaintext in the workflow YAML

**File:** `.github/workflows/ci.yml`, line 63

**Description:**
The `pytest` step sets `JWT_SECRET_KEY: "ci-test-secret-key-not-for-production"` as a plaintext environment variable in the workflow file. While this is a test-only secret with no production use, it is committed to source control and will appear in GitHub Actions logs if the step echoes environment variables. The string "not-for-production" in the value name is a good signal, but the pattern of embedding secrets in YAML (even test secrets) normalizes a practice that causes incidents.

**Risk:**
LOW. This specific value has no production impact, but it trains developers to accept secrets in YAML files.

**Fix:**
Move the test JWT secret to a GitHub Actions secret and reference it via `${{ secrets.CI_JWT_SECRET_KEY }}`, or generate it dynamically at test time:

```yaml
- name: Run pytest with coverage
  env:
    JWT_SECRET_KEY: ${{ secrets.CI_JWT_SECRET_KEY }}
```

Alternatively, have the application generate a secure random key if `JWT_SECRET_KEY` is absent in test mode, making the CI YAML value unnecessary.

---

### FIND-014 — LOW

**Title:** Deploy workflow uses long-lived AWS IAM access keys instead of OIDC

**File:** `.github/workflows/deploy.yml`, lines 43-44, 91-92, 143-144

**Description:**
All three jobs in `deploy.yml` authenticate to AWS using `secrets.AWS_ACCESS_KEY_ID` and `secrets.AWS_SECRET_ACCESS_KEY` — long-lived static credentials stored as GitHub secrets. Long-lived AWS credentials are a high-value target: if the GitHub repository's secrets are compromised (e.g., via a malicious dependency in a pull request, a compromised maintainer account, or GitHub's own infrastructure), an attacker obtains credentials that can be used from anywhere, not just GitHub Actions.

**Risk:**
LOW-MEDIUM for the credentials themselves (they are in GitHub secrets, not source). HIGH if the secrets are ever leaked. The impact is significant: the ECR push and ECS deploy permissions could be abused to push a malicious container image.

**Fix:**
Replace static credentials with GitHub OIDC federation. AWS supports this natively:

```yaml
permissions:
  id-token: write
  contents: read

- name: Configure AWS credentials
  uses: aws-actions/configure-aws-credentials@v4
  with:
    role-to-assume: arn:aws:iam::ACCOUNT_ID:role/waypoint-github-deploy-role
    aws-region: ${{ env.AWS_REGION }}
```

Create an IAM OIDC identity provider for `token.actions.githubusercontent.com` and a role with a trust policy scoped to the specific repository and environment. This eliminates the long-lived credential entirely.

---

### FIND-015 — LOW

**Title:** Frontend build injects VITE_ENVIRONMENT into the client bundle

**File:** `.github/workflows/deploy.yml`, line 169; `frontend/.env.example`, line 2

**Description:**
`VITE_ENVIRONMENT` is passed to the Vite build and will be included in the JavaScript bundle as a static string (e.g., `"production"` or `"staging"`). Any `VITE_*` variable is baked into the client bundle and visible to any user who reads the minified source. This specific variable is low-risk (environment name disclosure is informational), but the pattern is worth flagging: developers must understand that any `VITE_` variable is public, including `VITE_API_BASE_URL`.

**Risk:**
LOW. `VITE_API_BASE_URL` (the production API endpoint) and `VITE_ENVIRONMENT` are both visible in the built bundle. Neither is secret by nature, but confirming the API hostname aids reconnaissance.

**Fix:**
No immediate action required for these two variables. However, add a comment to `.env.example` making the public-visibility property explicit:

```
# IMPORTANT: All VITE_* variables are embedded in the public JavaScript bundle.
# Never set VITE_* variables to secrets, tokens, or internal-only information.
VITE_API_BASE_URL=/api/v1
VITE_ENVIRONMENT=development
```

---

### FIND-016 — LOW

**Title:** RDS and Redis security groups permit all outbound traffic

**File:** `terraform/main.tf`, lines 99-105 (RDS egress), lines 126-130 (Redis egress)

**Description:**
Both the RDS and Redis security groups have egress rules allowing all outbound traffic (`protocol = "-1"`, `cidr_blocks = ["0.0.0.0/0"]`). The comments acknowledge this is unnecessary ("No outbound required for RDS"), but the rules remain permissive. If a database-level exploit allows outbound connections (rare but possible), the attacker can reach arbitrary internet endpoints.

**Risk:**
LOW. Databases rarely initiate outbound connections and the ECS task security group already controls the meaningful egress boundary. However, defence in depth recommends restricting data-tier egress.

**Fix:**
Remove the catch-all egress rules from the RDS and Redis security groups entirely, or restrict them to DNS only if required:

```hcl
# RDS security group - no egress rules needed
# (removing the egress block defaults to AWS deny-all)
```

Note that removing an explicit egress rule requires the security group to have no `egress` block, not an empty one — Terraform handles this correctly when the block is omitted.

---

### FIND-017 — INFO

**Title:** Dev fallback data in useWorkstreams.ts and useWorkstreamDetail.ts is correctly gated

**File:** `frontend/src/hooks/useWorkstreams.ts`, lines 7-78; `frontend/src/hooks/useWorkstreamDetail.ts`, lines 15-158

**Description:**
Both hooks include substantial hardcoded fallback datasets for local development. These are correctly gated behind `import.meta.env.DEV`, which Vite replaces with `false` in production builds, and the dead-code elimination in the Vite/Rollup bundler removes the fallback data from the production bundle entirely. This is a safe pattern and is not a vulnerability.

**Action:** None required. Confirmed safe — flagged for completeness.

---

### FIND-018 — INFO

**Title:** api.ts 401 redirect bypassed in DEV mode — intentional but documented

**File:** `frontend/src/lib/api.ts`, line 16

**Description:**
The Axios response interceptor skips the `/login` redirect when `import.meta.env.DEV` is true. This is intentional (allows developers to work against mock data without being redirected) and is correctly gated to dev mode only. Verified that the check uses `!import.meta.env.DEV`, meaning production builds always redirect on 401.

**Action:** None required. Confirmed safe.

---

### FIND-019 — INFO

**Title:** IAM KMS decrypt policy uses resources=["*"] — acceptable with condition constraints

**File:** `terraform/iam.tf`, lines 60-67 (execution role), lines 183-189 (task role)

**Description:**
The KMS `Decrypt` action is granted on `resources = ["*"]` in both the execution and task role policies. This is a common and accepted pattern when the KMS key ARN is not known at Terraform plan time (e.g., the default `aws/secretsmanager` managed key). The condition block `kms:ViaService = secretsmanager.{region}.amazonaws.com` correctly constrains the permission to only decrypt via Secrets Manager, preventing the role from decrypting arbitrary KMS-protected data.

**Action:** None required. The condition constraint is appropriate. If a customer-managed KMS key is used in the future, the resource ARN can be scoped explicitly.

---

## Summary Table

| ID | Severity | File | Issue |
|----|----------|------|-------|
| FIND-001 | HIGH | `backend/app/main.py:21-23` | OpenAPI docs exposed in production |
| FIND-002 | HIGH | `backend/app/main.py:28` | CORS origin hardcoded to localhost |
| FIND-003 | HIGH | `backend/app/main.py:30-31` | CORS allows all methods and headers |
| FIND-004 | HIGH | `frontend/index.html`, `terraform/s3_cloudfront.tf` | No Content-Security-Policy anywhere |
| FIND-005 | HIGH | `backend/Dockerfile:1` | Backend container runs as root |
| FIND-006 | MEDIUM | `backend/app/config.py:18` | Weak default JWT secret with no validation |
| FIND-007 | MEDIUM | `backend/.env.example:20`, `.env.example:46` | RATE_LIMIT_PER_MINUTE=999 in examples |
| FIND-008 | MEDIUM | `frontend/src/components/dashboard/ExportButton.tsx:140` | alert() exposes internal API path |
| FIND-009 | MEDIUM | `frontend/src/components/dashboard/ExportButton.tsx:37-44` | Server HTML blob rendered without sanitization |
| FIND-010 | MEDIUM | `docker-compose.yml:13,24` | DB/Redis ports bound to all interfaces |
| FIND-011 | MEDIUM | `terraform/s3_cloudfront.tf:138` | TLSv1 minimum when no custom domain |
| FIND-012 | MEDIUM | `frontend/Dockerfile:12` | nginx.conf missing; no security headers |
| FIND-013 | LOW | `.github/workflows/ci.yml:63` | Test JWT secret in plaintext YAML |
| FIND-014 | LOW | `.github/workflows/deploy.yml:43-44` | Long-lived AWS IAM keys in CI/CD |
| FIND-015 | LOW | `.github/workflows/deploy.yml:169` | VITE_* variables publicly visible in bundle |
| FIND-016 | LOW | `terraform/main.tf:99-105,126-130` | RDS/Redis security groups allow all egress |
| FIND-017 | INFO | `frontend/src/hooks/useWorkstreams.ts` | Dev fallback data correctly gated — safe |
| FIND-018 | INFO | `frontend/src/lib/api.ts:16` | DEV-mode 401 bypass — intentional and safe |
| FIND-019 | INFO | `terraform/iam.tf:60-67,183-189` | KMS wildcard resource — acceptable with condition |

---

## Remediation Priority

**Before any production deployment:**
- FIND-001: Disable OpenAPI docs in production
- FIND-002: Drive CORS origins from environment config
- FIND-003: Restrict CORS methods and headers
- FIND-004: Add Content-Security-Policy via CloudFront response headers policy
- FIND-005: Add non-root user to backend Dockerfile
- FIND-006: Remove default JWT secret, add startup validation
- FIND-012: Create nginx.conf (currently causes Docker build failure)

**Before staging handoff:**
- FIND-007: Fix rate limit values in .env.example files
- FIND-008: Replace alert() with modal
- FIND-009: Add DOMPurify sanitization to PDF blob rendering
- FIND-010: Restrict Docker Compose port bindings to 127.0.0.1
- FIND-011: Enforce TLSv1.2_2021 unconditionally

**Backlog (low urgency):**
- FIND-013: Move CI test secret to GitHub Secrets
- FIND-014: Migrate to OIDC federation for AWS credentials
- FIND-015: Document VITE_* public-visibility convention
- FIND-016: Restrict RDS/Redis security group egress

---

*This report was generated by static analysis only. Dynamic testing (authenticated API scanning, SAML flow validation, session fixation testing) should be conducted separately before production launch.*
