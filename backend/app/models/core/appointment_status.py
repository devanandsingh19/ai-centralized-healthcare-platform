"""
AppointmentStatus ORM model representing `core.appointment_statuses`.

Reference lookup table for appointment status lifecycle states.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import BaseModel


class AppointmentStatus(BaseModel):
    """AppointmentStatus entity representing status reference data in core schema."""

    __tablename__ = "appointment_statuses"
    __table_args__ = {"schema": "core"}

    code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
        comment="Status code: scheduled, confirmed, checked_in, in_progress, completed, cancelled, no_show, rescheduled",
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    is_terminal: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether status represents a terminal state (completed, cancelled, no_show)",
    )
