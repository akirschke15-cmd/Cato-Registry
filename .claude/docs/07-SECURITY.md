# Waypoint Visibility Dashboard - Security

## Encryption

**At rest**:
- PostgreSQL RDS: AWS-managed AES-256 encryption enabled on all tables
- S3 (frontend): Server-side encryption with S3-managed keys (SSE-S3)
- Redis: ElastiCache encryption at-rest enabled
- Secrets (API keys, SSO creds): AWS Secrets Manager with automatic rotation

**In transit**:
- All API calls: TLS 1.3 via AWS API Gateway
- Frontend (S3/CloudFront): TLS 1.3 enforced, HTTP redirects to HTTPS
- Backend internal: VPC endpoints (no internet exposure)
- Database: RDS encrypted connection (requireSSL=true)

## Authentication

**Strategy**: SWA SSO (SAML 2.0) + JWT session tokens

- User visits `/login` → redirected to SWA identity provider (SAML assertion)
- SWA returns SAML response with user attributes (email, name, groups)
- Backend validates SAML signature, extracts user info
- Backend generates JWT token (RS256 signed, private key in Secrets Manager)
- JWT stored in HttpOnly secure cookie (no JavaScript access)
- Cookie includes: `Secure`, `HttpOnly`, `SameSite=Strict`, `Path=/api`

**Session config**:
- JWT TTL: 15 minutes (short-lived)
- Refresh strategy: SAML re-auth (no refresh token; ask user to login again after 15 min)
- Cookie domain: `.swa.com` (internal network only)
- Session storage: Redis (for instant logout if needed)

**Password policy**: N/A (SSO-only, no local passwords)

## Authorization

**Model**: RBAC (Role-Based Access Control)

Roles:
- **Admin**: Full read/write access to all workstreams, user management, settings
- **Lead**: Read/write on assigned workstream(s), read-only on others
- **Viewer**: Read-only on all workstreams

Roles stored in:
1. SWA AD groups (primary source; synced on login)
2. PostgreSQL User table (cache; updated on every login)

**Implementation**: FastAPI middleware + route guards

```python
# Example middleware
from fastapi import Depends, HTTPException

async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    return current_user

@router.delete("/workstreams/{id}")
async def delete_workstream(id: uuid.UUID, user: User = Depends(require_admin)):
    # Only admin can delete
    ...
```

**Data-level authorization**:
- Non-admin users can only read/update workstreams they're assigned to (checked in service layer)
- Statuses, milestones, risks inherit parent workstream's ownership

## Tenant Isolation

**Not multi-tenant**: Single organization (SWA), single tenant. No cross-tenant concerns.

## AI Security

**Prompt injection defense**:
- All user input (workstream names, status summaries, etc.) sanitized before passing to Claude
- Strip script tags, command delimiters, SYSTEM: prefixes
- Use Pydantic schemas to validate structure
- System prompt is hardcoded (not user-configurable)
- User data passed only in `messages[].content` (separate from system prompt)

Example safe call:
```python
response = client.messages.create(
  system="You are a Waypoint status analyzer.",  # Hardcoded, immutable
  messages=[{"role": "user", "content": f"Analyze: {sanitized_data}"}],  # Sanitized input
  max_tokens=2000
)
```

**Output sanitization**:
- Strip PII from Claude responses before returning to frontend:
  - Remove email addresses (regex: `\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b`)
  - Remove phone numbers
  - Remove SSO IDs, employee IDs
- HTML-escape all rendered text to prevent XSS
- Limit Claude context window (2000 tokens max output) to prevent token-dumping attacks

**Cross-context isolation**:
- Per-workstream context boundaries: Claude only sees data for requested workstreams
- No cross-workstream data mixing in a single prompt
- Each AI call isolated (no conversation history; stateless)

## Data Retention & Deletion

**Retention policy**:
- Workstreams: Keep forever (historical record)
- Status entries: Keep forever (audit trail)
- Milestones: Keep forever
- Risk flags: Keep forever (even after resolved)
- User data: Keep while active; delete 90 days after deactivation

**Deletion process**:
- Soft deletes only (set `is_active=false` or `deleted_at=now()`)
- Physical deletion: Manual admin-only action (export first for archive)
- No cascade deletes (prevent accidental data loss)

**Audit trail**:
- All mutations logged: `created_at`, `updated_at`, `created_by_id`, `deleted_at`
- Workstream status changes tracked in StatusEntry
- Risk resolutions tracked (RiskFlag.resolved_at)

## Compliance Roadmap

**Current**:
- TLS encryption in transit
- At-rest encryption (AWS managed)
- RBAC authorization
- Audit logging

**Planned (Phase 2+)**:
- **SOC 2 Type II**: Add automated security monitoring (CloudWatch alarms)
- **HIPAA**: Not applicable (non-health data)
- **GDPR**: Add data export/deletion features for EU users (if needed)
- **ISO 27001**: Formal security policy documentation

**Monitoring**:
- CloudWatch logs: All API requests, auth failures, AI API calls
- CloudTrail: AWS API calls (Terraform-managed infrastructure)
- Alerts: Critical errors, failed logins, rate limit exceeds
- Regular security audits: Manual code review every phase

## Security Checklist (Before Deploy)

- [ ] No hardcoded secrets in code or config files
- [ ] All environment secrets in AWS Secrets Manager
- [ ] HTTPS enforced everywhere (ALB + CloudFront)
- [ ] Database encryption enabled (RDS)
- [ ] Redis encryption enabled (ElastiCache)
- [ ] JWT signing key in Secrets Manager, rotated quarterly
- [ ] CORS configured correctly (SWA domain only)
- [ ] Rate limiting enabled on all API endpoints
- [ ] SQL injection prevention: parameterized queries (SQLAlchemy ORM)
- [ ] XSS prevention: HTML-escaping on all user-generated content
- [ ] CSRF protection: SameSite=Strict cookies
- [ ] CloudWatch logs retained for 90 days
- [ ] AWS WAF enabled on ALB (optional, high-security config)
