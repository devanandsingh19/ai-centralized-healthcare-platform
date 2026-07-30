"""
OrganizationSettings ORM model representing `integration.organization_settings`.

Stores security configurations, MFA requirements, IP whitelist rules, and feature flags per Organization.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.integration.organization import Organization


class OrganizationSettings(BaseModel):
    """OrganizationSettings entity in integration schema."""

    __tablename__ = "organization_settings"
    __table_args__ = {"schema": "integration"}

    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    theme: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="light",
    )
    allowed_ip_ranges: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    session_timeout_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=30,
    )
    require_mfa: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )
    default_timezone: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="UTC",
    )
    notification_email: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    features_enabled: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
    )
    settings_json: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
    )

    # ── Relationships ─────────────────────────────────────────
    organization: Mapped[Organization] = relationship(
        "Organization",
        back_populates="settings",
        foreign_keys=[hospital_id],
    )
