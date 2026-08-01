"""
Connector ORM model representing `integration.connectors`.

Stores hospital system connection configurations, authentication methods, status, and health telemetry.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class Connector(BaseModel):
    """Connector entity in integration schema."""

    __tablename__ = "connectors"
    __table_args__ = (
        Index("idx_connectors_hospital_id", "hospital_id"),
        Index("idx_connectors_status", "status"),
        Index("idx_connectors_type", "connector_type"),
        {"schema": "integration"},
    )

    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    connector_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    config: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
    )
    health_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="healthy",
    )
    last_health_check_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
