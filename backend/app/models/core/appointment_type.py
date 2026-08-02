"""
AppointmentType ORM model representing `core.appointment_types`.

Master lookup for classification categories of appointments.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.appointment import Appointment


class AppointmentType(BaseModel):
    """AppointmentType entity representing appointment type reference data in core schema."""

    __tablename__ = "appointment_types"
    __table_args__ = {"schema": "core"}

    code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
        comment="Type code (e.g. consultation, follow_up, procedure, lab, imaging, vaccination, teleconsult)",
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    duration_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=30,
        comment="Default appointment duration in minutes",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )

    # Relationships
    appointments: Mapped[list[Appointment]] = relationship(
        "Appointment",
        back_populates="appointment_type_obj",
    )
