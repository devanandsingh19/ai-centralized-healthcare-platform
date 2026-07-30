"""
Department ORM model representing `integration.departments`.

Stores hospital departments (Cardiology, Radiology, ER, etc.) belonging to an Organization.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.integration.organization import Organization
    from app.models.security.user import User
    from app.models.security.user_profile import UserProfile


class Department(BaseModel):
    """Department entity in integration schema."""

    __tablename__ = "departments"
    __table_args__ = (
        Index("idx_dept_hospital_code", "hospital_id", "code", unique=True),
        {"schema": "integration"},
    )

    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    head_doctor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
    )
    floor: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    phone_extension: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    # ── Relationships ─────────────────────────────────────────
    organization: Mapped[Organization] = relationship(
        "Organization",
        back_populates="departments",
        foreign_keys=[hospital_id],
    )

    head_doctor: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[head_doctor_id],
    )

    user_profiles: Mapped[list[UserProfile]] = relationship(
        "UserProfile",
        back_populates="department",
    )
