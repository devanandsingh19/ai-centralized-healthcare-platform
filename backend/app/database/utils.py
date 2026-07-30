"""
Database utility functions for health checks and connection verification.

Provides helper functions for:
- Connection verification (`SELECT 1` ping)
- Readiness check integration for health endpoints
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import text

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
