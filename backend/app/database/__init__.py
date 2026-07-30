"""
Database package — engine, session, Base model, mixins, and utilities.
"""

from app.database.base import (
    AuditMixin,
    Base,
    BaseModel,
    SoftDeleteMixin,
    TimestampMixin,
)
from app.database.session import (
    async_session_factory,
    async_session_scope,
    engine,
    get_db,
)
from app.database.utils import (
    check_database_connection,
    check_redis_connection,
    ping_database,
)

__all__ = [
    "AuditMixin",
    "Base",
    "BaseModel",
    "SoftDeleteMixin",
    "TimestampMixin",
    "async_session_factory",
    "async_session_scope",
    "check_database_connection",
    "check_redis_connection",
    "engine",
    "get_db",
    "ping_database",
]
