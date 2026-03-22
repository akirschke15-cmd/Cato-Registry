# Waypoint Visibility Dashboard - Integrations

## Email

**Provider**: AWS SES (Simple Email Service)

**Templates**:
- `risk_critical_alert.html` - Critical risk notification (leads + Tamara)
- `risk_resolved_notification.html` - Risk marked resolved
- `milestone_overdue_warning.html` - Milestone past target_date
- `milestone_at_risk.html` - Claude predicts >70% miss probability
- `daily_executive_summary.html` - 7am EST digest for Tamara
- `weekly_risk_report.html` - Monday 9am EST all risks + recommendations
- `status_update_digest.html` - Daily or on-demand for workstream subscribers (optional)

**Configuration**:
```python
# backend/app/config.py
SMTP_SERVER = "email-smtp.us-east-1.amazonaws.com"
SMTP_PORT = 587
SMTP_USERNAME = os.getenv("SES_SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SES_SMTP_PASSWORD")
FROM_EMAIL = "waypoint-alerts@swa.com"
FROM_NAME = "Waypoint Visibility Dashboard"
```

**Template Variables**:
- `{{WORKSTREAM_NAME}}` - Workstream name
- `{{RISK_TITLE}}` - Risk title
- `{{RISK_DESCRIPTION}}` - Risk description
- `{{RISK_SEVERITY}}` - critical/high/medium/low
- `{{MILESTONE_TITLE}}` - Milestone name
- `{{DAYS_OVERDUE}}` - Number of days past target
- `{{DASHBOARD_URL}}` - Link to dashboard
- `{{EXEC_SUMMARY}}` - AI-generated summary text
- `{{KEY_RISKS}}` - Bulleted list of risks
- `{{RECOMMENDATIONS}}` - Bulleted list of recommendations

**Sending Logic**:
- Critical risk → immediate email (within 1 min)
- Milestone overdue warning → batch nightly at 6pm EST
- Daily summary → scheduled 7am EST via Celery/APScheduler
- Weekly report → scheduled Monday 9am EST

## Webhooks (Optional - Future)

**Signing**: HMAC-SHA256

**Retry logic**: 3 retries with exponential backoff (1s, 4s, 16s). Stop after 16s wait if still failing.

**Events** (if implemented):
- `workstream.created` - New workstream
- `workstream.status_changed` - Status transition
- `risk.critical_flagged` - Critical risk detected
- `milestone.missed` - Milestone marked missed
- `summary.generated` - Executive summary available

**Payload signature verification**:
```python
import hmac
import hashlib

# Webhook header: X-Waypoint-Signature
# Calculation: hmac-sha256(secret, body_json)

def verify_webhook(request_body: str, signature: str, secret: str) -> bool:
    expected = hmac.new(
        secret.encode(),
        request_body.encode(),
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
```

## SSO / SAML

**Provider**: SWA Identity Provider (Azure AD or Okta, TBD)

**Protocol**: SAML 2.0

**Assertion Attributes**:
- `nameID` → user SSO ID (e.g., "alex.kirschke@swa.com")
- `email` → corporate email
- `givenName` + `surname` → full name
- `memberOf` → AD groups (e.g., "WAYPOINT_ADMINS", "WAYPOINT_LEADS")

**Configuration**:
```python
# backend/app/config.py
SAML_ENTITY_ID = "waypoint.swa.com"
SAML_ACS_URL = "https://waypoint.swa.com/api/v1/auth/saml-callback"
SAML_IDP_ENTITY_ID = "https://swa.okta.com"  # or Azure AD equivalent
SAML_IDP_SSO_URL = "https://swa.okta.com/app/.../sso/saml"
SAML_IDP_CERT = os.getenv("SAML_IDP_CERT")  # Public cert from IdP
```

**Integration**:
- Use `python3-saml` library (python3-saml 1.14.0+)
- Validate signature on every assertion
- Check NotBefore/NotOnOrAfter timestamps
- Map groups → roles:
  - `WAYPOINT_ADMINS` → role='admin'
  - `WAYPOINT_LEADS` → role='lead'
  - Default → role='viewer'

## Third-Party APIs

| Service | Purpose | Auth Method | Rate Limit |
|---------|---------|-------------|-----------|
| Anthropic Claude API | Status aggregation, risk detection, milestone prediction | API Key (x-api-key header) | 50 req/min |
| AWS SES | Email sending | IAM role (EC2/ECS task role) | 14 per second |
| AWS Secrets Manager | Secret storage (JWT key, SAML cert, API keys) | IAM role | No limit |
| AWS CloudWatch | Logging, metrics, alarms | IAM role | Built-in |
| AWS RDS PostgreSQL | Database | Security group + DB password | Connection pool: 20 |
| AWS ElastiCache Redis | Session store, caching | Security group | Connection pool: 10 |
| SWA AD / Okta | User identity, groups | SAML 2.0 | Unlimited |

## Slack Integration (Optional - Future)

**Webhook URL**: Stored in Secrets Manager as `SLACK_WEBHOOK_URL`

**Messages**:
- Critical risk → post to #waypoint-alerts immediately
- Milestone overdue → post to #waypoint-milestones daily at 6pm
- Weekly summary → post to #waypoint-program-status Monday 9am

**Message Format**:
```json
{
  "blocks": [
    {
      "type": "header",
      "text": { "type": "plain_text", "text": "🚨 Critical Risk: Agent Design" }
    },
    {
      "type": "section",
      "text": { "type": "mrkdwn", "text": "*Risk:* Platform team delay\n*Impact:* LangGraph integration blocked\n*Mitigation:* Escalate to Peter" }
    },
    {
      "type": "actions",
      "elements": [
        { "type": "button", "text": { "type": "plain_text", "text": "View in Dashboard" }, "url": "https://waypoint.swa.com/workstreams/uuid" }
      ]
    }
  ]
}
```

## Environment Variables

```env
# DATABASE
DATABASE_URL=postgresql://user:password@rds.us-east-1.rds.amazonaws.com:5432/waypoint_db
REDIS_URL=redis://elasticache.us-east-1.cache.amazonaws.com:6379

# AUTH & SECRETS
JWT_SECRET_KEY=<from AWS Secrets Manager>
JWT_ALGORITHM=HS256
JWT_EXPIRATION_MINUTES=15
SAML_IDP_CERT=<from AWS Secrets Manager>
SAML_ENTITY_ID=waypoint.swa.com
SAML_IDP_ENTITY_ID=https://swa.okta.com

# ANTHROPIC API
ANTHROPIC_API_KEY=<from AWS Secrets Manager>
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022

# AWS
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=<from IAM role if local dev>
AWS_SECRET_ACCESS_KEY=<from IAM role if local dev>
S3_BUCKET_NAME=waypoint-frontend-prod
CLOUDFRONT_DISTRIBUTION_ID=<CloudFront dist ID>

# EMAIL
SES_SMTP_USERNAME=<from AWS Secrets Manager>
SES_SMTP_PASSWORD=<from AWS Secrets Manager>
FROM_EMAIL=waypoint-alerts@swa.com

# INTEGRATIONS (Optional)
SLACK_WEBHOOK_URL=<from AWS Secrets Manager>
SLACK_ENABLED=true

# OBSERVABILITY
CLOUDWATCH_LOG_GROUP=/ecs/waypoint-backend
CLOUDWATCH_LOG_STREAM=prod
LOG_LEVEL=INFO

# FEATURE FLAGS
ENABLE_AI_SUMMARIZATION=true
ENABLE_RISK_DETECTION=true
ENABLE_EMAIL_ALERTS=true
ENABLE_SLACK_ALERTS=false  # Enable when Slack integration ready

# RATE LIMITS
RATE_LIMIT_PER_MINUTE=100
RATE_LIMIT_WINDOW_SECONDS=60

# FRONTEND
VITE_API_BASE_URL=https://waypoint.swa.com/api/v1
VITE_ENVIRONMENT=production
```

### Local Development (.env.local)

```env
# Local overrides - Postgres in docker-compose
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/waypoint_dev
REDIS_URL=redis://localhost:6379

# Use test keys (not production)
JWT_SECRET_KEY=super-secret-dev-key-change-in-prod
ANTHROPIC_API_KEY=sk-ant-xxxxxxx  # Your test key

# Other local settings
LOG_LEVEL=DEBUG
ENABLE_AI_SUMMARIZATION=true
RATE_LIMIT_PER_MINUTE=999  # Unlimited for dev
```

### Secrets Manager Secret Names (AWS)

Store these in AWS Secrets Manager with automatic rotation:

- `waypoint/prod/jwt-secret` - JWT signing key (rotate quarterly)
- `waypoint/prod/saml-idp-cert` - SAML IdP public cert (rotate annually)
- `waypoint/prod/anthropic-api-key` - Claude API key (rotate every 6 months)
- `waypoint/prod/ses-smtp-username` - SES SMTP username
- `waypoint/prod/ses-smtp-password` - SES SMTP password
- `waypoint/prod/slack-webhook-url` - Slack integration webhook (rotate if exposed)
- `waypoint/prod/db-password` - RDS database password (rotate every 90 days)
