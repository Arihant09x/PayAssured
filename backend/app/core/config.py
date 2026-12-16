"""Application configuration powered by Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# Resolve both backend/.env and workspace-root .env so commands work from either directory.
_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ROOT_DIR = _BACKEND_DIR.parent
_ENV_FILES = (
    str(_ROOT_DIR / ".env"),
    str(_BACKEND_DIR / ".env"),
)


class Settings(BaseSettings):
    """Typed, environment-driven application settings."""

    model_config = SettingsConfigDict(
        env_file=_ENV_FILES,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = Field(default="PayAssured IT Asset Manager")
    app_env: str = Field(default="development")
    debug: bool = Field(default=False)
    api_v1_prefix: str = Field(default="/api/v1")
    timezone: str = Field(default="Asia/Kolkata")

    # Database (Neon PostgreSQL)
    database_url: str = Field(..., description="Pooled PostgreSQL SQLAlchemy URL")
    direct_database_url: str | None = Field(
        default=None,
        description="Optional direct (non-pooled) PostgreSQL URL for Alembic migrations",
    )
    test_database_url: str | None = Field(
        default=None,
        description="Optional isolated PostgreSQL URL for automated Pytest runs",
    )
    db_pool_size: int = Field(default=5, ge=1, le=50)
    db_max_overflow: int = Field(default=10, ge=0, le=50)
    db_pool_recycle_seconds: int = Field(default=300, ge=30)

    # Security & JWT
    secret_key: str = Field(..., min_length=32)
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=30, ge=5, le=1440)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)

    # CORS & Frontend
    frontend_url: str = Field(default="http://localhost:5173")
    public_asset_code_enabled: bool = Field(default=False)
    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=lambda: ["http://localhost:5173"])

    # Bootstrap Admin Account
    admin_name: str = Field(default="System Administrator")
    admin_email: str = Field(default="admin@example.com")
    admin_password: str = Field(default="")

    # Optional SMTP (app runs without SMTP credentials)
    smtp_host: str = Field(default="")
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_username: str = Field(default="")
    smtp_password: str = Field(default="")
    smtp_from_email: str = Field(default="")
    smtp_use_tls: bool = Field(default=True)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """Parse comma-separated CORS origins or JSON list."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def migration_database_url(self) -> str:
        """Return direct database URL for migrations if configured, else pooled URL."""
        if self.direct_database_url and self.direct_database_url.strip():
            return self.direct_database_url.strip()
        return self.database_url

    @property
    def smtp_enabled(self) -> bool:
        """Indicate whether outbound SMTP email notifications are configured."""
        return bool(self.smtp_host.strip() and self.smtp_from_email.strip())


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
