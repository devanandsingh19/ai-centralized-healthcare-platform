"""Unit tests for Database configuration, Base models, session management, and utilities."""

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import (
    AuditMixin,
    Base,
    BaseModel,
    SoftDeleteMixin,
    TimestampMixin,
    async_session_scope,
    check_database_connection,
    get_db,
    ping_database,
)


def test_base_model_declarative_structure():
    """Verify DeclarativeBase metadata and naming conventions."""
    assert Base.metadata is not None
    assert "ix" in Base.metadata.naming_convention
    assert "fk" in Base.metadata.naming_convention
    assert "pk" in Base.metadata.naming_convention


def test_mixins_exist():
    """Verify mixins have expected attribute annotations."""
    assert hasattr(TimestampMixin, "__annotations__")
    assert hasattr(AuditMixin, "__annotations__")
    assert hasattr(SoftDeleteMixin, "__annotations__")
    assert "created_at" in TimestampMixin.__annotations__
    assert "updated_at" in TimestampMixin.__annotations__
    assert "created_by" in AuditMixin.__annotations__
    assert "is_deleted" in SoftDeleteMixin.__annotations__


@pytest.mark.asyncio
async def test_get_db_generator():
    """Verify get_db returns an AsyncSession instance and handles session close."""
    with patch("app.database.session.async_session_factory") as mock_factory:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_factory.return_value = mock_session

        db_gen = get_db()
        session = await db_gen.__anext__()
        assert session == mock_session

        with pytest.raises(StopAsyncIteration):
            await db_gen.__anext__()

        mock_session.commit.assert_called_once()
        mock_session.close.assert_called_once()


@pytest.mark.asyncio
async def test_async_session_scope_rollback_on_exception():
    """Verify async_session_scope rolls back transaction when an exception occurs."""
    with patch("app.database.session.async_session_factory") as mock_factory:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_factory.return_value = mock_session

        with pytest.raises(ValueError, match="Test error"):
            async with async_session_scope():
                raise ValueError("Test error")

        mock_session.rollback.assert_called_once()
        mock_session.close.assert_called_once()


@pytest.mark.asyncio
async def test_check_database_connection_mocked():
    """Verify check_database_connection executes SELECT 1."""
    with patch("app.database.utils.engine") as mock_engine:
        mock_conn = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 1
        mock_conn.execute.return_value = mock_result
        mock_engine.connect.return_value.__aenter__.return_value = mock_conn

        connected = await check_database_connection()
        assert connected is True


@pytest.mark.asyncio
async def test_ping_database_mocked():
    """Verify ping_database returns expected health structure."""
    with patch("app.database.utils.engine") as mock_engine:
        mock_conn = AsyncMock()
        mock_conn.execute.return_value = MagicMock()
        mock_engine.connect.return_value.__aenter__.return_value = mock_conn
        mock_engine.pool.size.return_value = 20
        mock_engine.pool.checkedin.return_value = 20
        mock_engine.pool.overflow.return_value = 0

        ping_res = await ping_database()
        assert ping_res["status"] == "connected"
        assert ping_res["engine"] == "postgresql+asyncpg"
        assert ping_res["pool"]["size"] == 20
