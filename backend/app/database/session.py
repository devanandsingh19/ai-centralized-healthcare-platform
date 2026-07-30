"""
SQLAlchemy 2.0 Async Session Management & Dependency Injection.

Configures:
- AsyncEngine with connection pooling (pool_size, max_overflow, pool_pre_ping)
- async_sessionmaker factory producing AsyncSession instances
- Automatic transaction management (commit on success, rollback on exception)
- FastAPI dependency injection (`get_db`)
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings

settings = get_settings()

# ── SQLAlchemy 2.0 Async Engine with Connection Pooling ──────
engine: AsyncEngine = create_async_engine(
    settings.get_database_url,
    echo=settings.db_echo,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_timeout=settings.db_pool_timeout,
    pool_recycle=settings.db_pool_recycle,
    pool_pre_ping=settings.db_pool_pre_ping,
)

# ── Async Session Factory ────────────────────────────────────
async_session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


@asynccontextmanager
async def async_session_scope() -> AsyncGenerator[AsyncSession, None]:
    """
    Context manager for async database sessions with automatic transaction management.

    Usage:
        async with async_session_scope() as session:
            # execute queries
    """
    session: AsyncSession = async_session_factory()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency injection provider for AsyncSession.

    Provides a thread-safe AsyncSession for route handlers with auto-commit/rollback.

    Usage:
        @router.get("/items")
        async def list_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    session: AsyncSession = async_session_factory()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()
