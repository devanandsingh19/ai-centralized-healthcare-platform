"""Configuration package — settings, database config, and external service config."""

from app.config.settings import Settings, get_settings

__all__ = ["Settings", "get_settings"]
