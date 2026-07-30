"""
Organization / Hospital ORM model representing `integration.hospitals`.

Stores multi-tenant hospital/organization metadata, address, contact details, and onboarding status.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import DateTime, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.integration.department import Department
    from app.models.integration.organization_settings import OrganizationSettings
    from app.models.security.user import User


class Organization(BaseModel):
    """Organization entity representing connected hospitals in integration schema."""

    __tablename__ = "hospitals"
    __table_args__ = {"schema": "integration"}

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        index=True,
        nullable=False,
    )
    type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="private",
    )
    license_number: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    phone: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    website: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )
    address_line_1: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    address_line_2: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    city: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    state: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    country: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    postal_code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    timezone: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="UTC",
    )
    onboarding_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
    )
    onboarded_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    logo_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )
    metadata_json: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
    )

    # ── Relationships ─────────────────────────────────────────
    departments: Mapped[list[Department]] = relationship(
        "Department",
        back_populates="organization",
        cascade="all, delete-orphan",
    )

    settings: Mapped[Optional[OrganizationSettings]] = relationship(
        "OrganizationSettings",
        back_populates="organization",
        uselist=False,
        cascade="all, delete-orphan",
    )

    users: Mapped[list[User]] = relationship(
        "User",
        back_populates="organization",
        foreign_keys="User.hospital_id",
    )


# Alias for backward compatibility & domain naming
Hospital = Organization
