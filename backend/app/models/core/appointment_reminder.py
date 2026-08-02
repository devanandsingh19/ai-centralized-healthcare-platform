"""
AppointmentReminder ORM model representing `core.appointment_reminders`.

Metadata entity tracking scheduled appointment reminders.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.appointment import Appointment


class AppointmentReminder(BaseModel):
    """AppointmentReminder entity in core schema."""

    __tablename__ = "appointment_reminders"
    __table_args__ = (
        CheckConstraint(
            "reminder_type IN ('sms', 'email', 'push', 'phone_call')",
            name="ck_appointment_reminders_reminder_type",
        ),
        CheckConstraint(
            "status IN ('pending', 'sent', 'failed', 'cancelled')",
            name="ck_appointment_reminders_status",
        ),
        {"schema": "core"},
    )

    appointment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.appointments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reminder_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="sms",
        index=True,
        comment="Type: sms, email, push, phone_call",
    )
    scheduled_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
        index=True,
        comment="Status: pending, sent, failed, cancelled",
    )
    sent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    appointment: Mapped[Appointment] = relationship(
        "Appointment",
        back_populates="reminders",
    )
