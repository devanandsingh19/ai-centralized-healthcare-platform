"""
Database and Redis utility functions for health checks and connection verification.

Provides helper functions for:
- Database connection verification (`SELECT 1` ping)
- Redis connection verification (`PING`)
- Readiness check integration for health endpoints
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import text

from app.config import get_settings
from app.database.session import engine

logger = logging.getLogger(__name__)


async def check_database_connection() -> bool:
    """
    Execute a lightweight `SELECT 1` query to verify database connectivity.

    Returns:
        bool: True if connection succeeded, False otherwise.
    """
    try:
        async with engine.connect() as conn:
            result = await conn.execute(text("SELECT 1"))
            return result.scalar() == 1
    except Exception as exc:
        logger.warning(f"Database connection check failed: {exc}")
        return False


async def check_redis_connection() -> bool:
    """
    Ping Redis server to verify in-memory cache connectivity.

    Returns:
        bool: True if Redis is reachable and healthy, False otherwise.
    """
    settings = get_settings()
    try:
        import redis.asyncio as aioredis

        client = aioredis.from_url(
            settings.get_redis_url,
            socket_connect_timeout=2.0,
            socket_timeout=2.0,
        )
        try:
            pong = await client.ping()
            return bool(pong)
        finally:
            if hasattr(client, "aclose"):
                await client.aclose()
            elif hasattr(client, "close"):
                close_res = client.close()
                if hasattr(close_res, "__await__"):
                    await close_res
    except Exception as exc:
        logger.warning(f"Redis connection check failed: {exc}")
        return False


async def ping_database() -> dict[str, Any]:
    """
    Detailed database health report for readiness probes.

    Returns:
        dict: Status details including response latency or error message.
    """
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            return {
                "status": "connected",
                "engine": "postgresql+asyncpg",
                "pool": {
                    "size": engine.pool.size(),
                    "checkedin": engine.pool.checkedin(),
                    "overflow": engine.pool.overflow(),
                },
            }
    except Exception as exc:
        return {
            "status": "disconnected",
            "error": str(exc),
        }
