from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./cato_registry.db"
    session_secret: str = "dev-only-secret-change-me"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    github_client_id: str = ""
    github_client_secret: str = ""
    github_oauth_redirect: str = "http://localhost:8000/api/auth/github/callback"

    anthropic_api_key: str = ""
    log_level: str = "info"
    version: str = "0.1.0"
    cookie_secure: bool = False  # set to true in production over HTTPS


@lru_cache
def get_settings() -> Settings:
    return Settings()
