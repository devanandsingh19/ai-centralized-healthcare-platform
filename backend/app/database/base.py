"""
SQLAlchemy 2.0 Base Model and Common Mixins.

Follows the approved Database Architecture blueprint:
- DeclarativeBase for SQLAlchemy 2.0
- UUID primary keys (gen_random_uuid)
- TimestampMixin (created_at, updated_at)
- AuditMixin (created_by, updated_by)
- SoftDeleteMixin (is_deleted, deleted_at)

Note: No concrete table models are defined here.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, MetaData
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# ── Recommended Naming Convention for Constraints ────────────────
POSTGRES_NAMING_CONVENTION = {
    "ix": "idx_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """
    Root Declarative Base for all SQLAlchemy models.

    Uses standard constraint naming conventions for seamless migrations.
    """

    metadata = MetaData(naming_convention=POSTGRES_NAMING_CONVENTION)


class TimestampMixin:
    """Mixin for automatic record creation and last update timestamps."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class AuditMixin:
    """Mixin for tracking which user created or updated the record."""

    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        default=None,
    )
    updated_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        default=None,
    )


class SoftDeleteMixin:
    """Mixin for soft-delete support (is_deleted, deleted_at)."""

    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )


class BaseModel(Base, TimestampMixin, AuditMixin, SoftDeleteMixin):
    """
    Abstract base class for all operational domain entities.

    Provides:
    - UUID v4 primary key
    - Timestamps (created_at, updated_at)
    - Audit references (created_by, updated_by)
    - Soft delete attributes (is_deleted, deleted_at)
    """

    __abstract__ = True

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
