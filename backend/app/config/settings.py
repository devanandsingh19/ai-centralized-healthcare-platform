"""Application configuration loaded from environment variables."""

from __future__ import annotations

import json
from functools import lru_cache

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

    # ── Application ──────────────────────────────────────────
    app_name: str = "AI Healthcare Platform"
    app_version: str = "0.1.0"
    app_description: str = (
        "AI-Powered Centralized Healthcare Platform with Hospital Integration Engine"
    )
    app_env: str = "development"
    debug: bool = True

    # ── Server ───────────────────────────────────────────────
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = True
    workers: int = 1

    # ── CORS ─────────────────────────────────────────────────
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:3001"]
    cors_allow_credentials: bool = True
    cors_allow_methods: list[str] = ["*"]
    cors_allow_headers: list[str] = ["*"]

    # ── Future Sprint placeholders (loaded when env vars exist) ─
    # database_url: str | None = None
    # redis_url: str | None = None
    # jwt_secret_key: str | None = None
    # jwt_algorithm: str = "HS256"
    # jwt_access_token_expire_minutes: int = 15
    # jwt_refresh_token_expire_days: int = 7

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
