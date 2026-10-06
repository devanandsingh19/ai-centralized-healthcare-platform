"""Application configuration loaded from environment variables using Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Central application settings.

    Values are loaded from environment variables and/or `.env` file.
    Pydantic validates types automatically.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application Settings ──────────────────────────────────
    app_name: str = "AI Healthcare Platform"
    app_version: str = "0.1.0"
    app_description: str = (
        "AI-Powered Centralized Healthcare Platform with Hospital Integration Engine"
    )
    app_env: str = "development"
    debug: bool = True

    # ── Server Settings ───────────────────────────────────────
    host: str = "0.0.0.0"  # noqa: S104
    port: int = 8000
    reload: bool = True
    workers: int = 1
    server_type: str = "gunicorn"

    # ── CORS Settings ─────────────────────────────────────────
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:3001"]
    cors_allow_credentials: bool = True
    cors_allow_methods: list[str] = ["*"]
    cors_allow_headers: list[str] = ["*"]

    # ── Database Settings (PostgreSQL & Connection Pooling) ───
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"  # noqa: S105
    postgres_db: str = "healthcare_db"
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    database_url: Optional[str] = None

    db_pool_size: int = 20
    db_max_overflow: int = 10
    db_pool_timeout: int = 30
    db_pool_recycle: int = 1800
    db_pool_pre_ping: bool = True
    db_echo: bool = False

    # ── Redis Settings ────────────────────────────────────────
    redis_host: str = "redis"
    redis_port: int = 6379
    redis_password: Optional[str] = None
    redis_url: Optional[str] = None

    # ── JWT Settings ──────────────────────────────────────────
    jwt_secret_key: str = "change-this-in-production-super-secret-key-32bytes-min"  # noqa: S105
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7

    # ── Field-Level Data Encryption Settings (HIPAA / AES-256) ─
    data_encryption_key: Optional[str] = None

    # ── Logging Settings ──────────────────────────────────────
    log_level: str = "INFO"
    log_format: str = "json"

    @model_validator(mode="after")
    def validate_production_security(self) -> Settings:
        """Ensure critical production security settings are configured properly."""
        if self.app_env.lower() == "production" and "change-this" in self.jwt_secret_key.lower():
            raise ValueError(
                "SECURITY WARNING: JWT_SECRET_KEY must be changed from default in production!"
            )
        return self

    # ── Computed Properties ───────────────────────────────────
    @property
    def get_database_url(self) -> str:
        """Return explicit database_url if provided, otherwise compute from postgres components."""
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def get_redis_url(self) -> str:
        """Return explicit redis_url if provided, otherwise compute from redis components."""
        if self.redis_url:
            return self.redis_url
        if self.redis_password:
            return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/0"
        return f"redis://{self.redis_host}:{self.redis_port}/0"

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_testing(self) -> bool:
        return self.app_env == "testing"


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance. Call once per process lifetime."""
    return Settings()
