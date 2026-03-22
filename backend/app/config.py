import logging

from pydantic import field_validator
from pydantic_settings import BaseSettings

_logger = logging.getLogger(__name__)

_INSECURE_JWT_DEFAULT = "super-secret-dev-key-change-in-production"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    PROJECT_NAME: str = "Waypoint Visibility Dashboard"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173"

    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/waypoint_dev"

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # JWT
    JWT_SECRET_KEY: str = _INSECURE_JWT_DEFAULT
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 15

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def _reject_insecure_jwt_secret(cls, v: str) -> str:
        """Block the well-known dev default from reaching production."""
        # Allow the insecure default ONLY when DEBUG is not yet resolved
        # (pydantic validates fields in order; DEBUG may not be set yet).
        # The post-init check below handles the production guard.
        if len(v) < 32 and v != _INSECURE_JWT_DEFAULT:
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters")
        return v

    # SAML / SSO
    SAML_IDP_CERT: str = ""
    SAML_ENTITY_ID: str = ""
    SAML_IDP_ENTITY_ID: str = ""

    # Anthropic
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"

    # AWS
    AWS_REGION: str = "us-east-1"

    # Email (SES)
    FROM_EMAIL: str = "noreply@waypoint.swa.com"
    SES_ENABLED: bool = False

    # Slack
    SLACK_WEBHOOK_URL: str = ""
    SLACK_ENABLED: bool = False
    SLACK_SIGNING_SECRET: str = ""
    SLACK_BOT_TOKEN: str = ""
    SLACK_STATUS_CHANNEL_ID: str = ""

    # Jira integration
    JIRA_ENABLED: bool = False
    JIRA_BASE_URL: str = ""
    JIRA_API_TOKEN: str = ""
    JIRA_USER_EMAIL: str = ""
    JIRA_PROJECT_KEY: str = ""

    # ServiceNow integration
    SERVICENOW_ENABLED: bool = False
    SERVICENOW_INSTANCE_URL: str = ""
    SERVICENOW_USERNAME: str = ""
    SERVICENOW_PASSWORD: str = ""

    # Email inbound (SES → SNS webhook)
    EMAIL_INBOUND_ENABLED: bool = False
    EMAIL_INBOUND_WEBHOOK_TOKEN: str = ""

    # Feature flags
    ENABLE_AI_SUMMARIZATION: bool = True
    ENABLE_RISK_DETECTION: bool = True
    ENABLE_EMAIL_ALERTS: bool = False
    ENABLE_SLACK_ALERTS: bool = False

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = 100

    # Logging
    LOG_LEVEL: str = "INFO"

    # AI rate limiting
    AI_RATE_LIMIT_PER_MINUTE: int = 10

    model_config = {"env_file": ".env", "case_sensitive": True}


settings = Settings()

def validate_production_settings() -> None:
    """Check critical settings at startup. Called by create_app(), not at import time."""
    if not settings.DEBUG and settings.JWT_SECRET_KEY == _INSECURE_JWT_DEFAULT:
        raise RuntimeError(
            "CRITICAL: JWT_SECRET_KEY is set to the insecure default. "
            "Set a strong secret (>=32 chars) via environment variable before deploying."
        )
