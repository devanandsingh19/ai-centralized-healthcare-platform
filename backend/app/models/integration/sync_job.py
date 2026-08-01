"""
SyncJob ORM model representing `integration.sync_jobs`.

Stores synchronization job runs, execution metrics, record counts, and status logs.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class SyncJob(BaseModel):
    """SyncJob entity in integration schema."""

    __tablename__ = "sync_jobs"
    __table_args__ = (
        Index("idx_sync_jobs_connector_id", "connector_id"),
        Index("idx_sync_jobs_hospital_id", "hospital_id"),
        Index("idx_sync_jobs_status", "status"),
        {"schema": "integration"},
    )

    connector_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.connectors.id", ondelete="CASCADE"),
        nullable=False,
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    sync_mode: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="incremental",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
    )
    total_records: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    created_records: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    updated_records: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    skipped_records: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    failed_records: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    dlq_records: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    duration_ms: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
    )
    throughput: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
    )
    error_log: Mapped[list[Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )
    watermark_start: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    watermark_end: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
