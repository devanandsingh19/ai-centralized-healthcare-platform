"""
ConnectorType ORM model representing `integration.connector_types`.

Stores canonical integration connector types (REST API, Postgres, MySQL, CSV, FHIR R4, HL7 v2, etc.).
"""

from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class ConnectorType(BaseModel):
    """ConnectorType entity in integration schema."""

    __tablename__ = "connector_types"
    __table_args__ = (
        Index("idx_connector_types_name", "name", unique=True),
        {"schema": "integration"},
    )

    name: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
    )
    display_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    category: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    config_schema: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )
    icon: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
