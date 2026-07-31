"""
UserProfile ORM model representing `security.user_profiles`.

Stores extended personal, professional, license, and clinical profile attributes linked to `security.users`.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.integration.department import Department
    from app.models.security.user import User


class UserProfile(BaseModel):
    """UserProfile entity in security schema."""

    __tablename__ = "user_profiles"
    __table_args__ = {"schema": "security"}

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    title: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    bio: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    specialization: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    license_number: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    qualification: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
    )
    experience_years: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )
    department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    address: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    city: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    state: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    country: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    postal_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    emergency_contact_name: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    emergency_contact_phone: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    date_of_birth: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    gender: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    timezone: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        default="UTC",
    )
    language: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
        default="en",
    )
    notification_settings: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
    )

    # ── Relationships ─────────────────────────────────────────
    user: Mapped[User] = relationship(
        "User",
        back_populates="profile",
        foreign_keys=[user_id],
    )

    department: Mapped[Optional[Department]] = relationship(
        "Department",
        back_populates="user_profiles",
        foreign_keys=[department_id],
    )
