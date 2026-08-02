"""
Appointment ORM model representing `core.appointments`.

Central appointment booking record connecting patients, doctors, hospitals, departments, and encounters.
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
    from app.models.core.appointment_reminder import AppointmentReminder
    from app.models.core.appointment_type import AppointmentType
    from app.models.core.encounter import Encounter
    from app.models.core.patient import Patient
    from app.models.integration.department import Department
    from app.models.integration.organization import Organization
    from app.models.security.user import User


class Appointment(BaseModel):
    """Appointment entity representing scheduled clinical visits in core schema."""

    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint(
            "appointment_type IN ('consultation', 'follow_up', 'procedure', 'lab', 'imaging', 'vaccination', 'teleconsult')",
            name="ck_appointments_appointment_type",
        ),
        CheckConstraint(
            "status IN ('scheduled', 'confirmed', 'checked_in', 'in_progress', 'completed', 'cancelled', 'no_show', 'rescheduled')",
            name="ck_appointments_status",
        ),
        {"schema": "core"},
    )

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    doctor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Doctor User ID",
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    encounter_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.encounters.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Encounter ID created upon check-in",
    )
    appointment_type_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.appointment_types.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    appointment_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="consultation",
        index=True,
        comment="Type: consultation, follow_up, procedure, lab, imaging, vaccination, teleconsult",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="scheduled",
        index=True,
        comment="Status: scheduled, confirmed, checked_in, in_progress, completed, cancelled, no_show, rescheduled",
    )
    scheduled_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    scheduled_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    actual_start: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    actual_end: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    cancellation_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    cancelled_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
    )
    rescheduled_from_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.appointments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="ID of original appointment if rescheduled",
    )
    reschedule_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="appointments",
    )
    doctor: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[doctor_id],
    )
    hospital: Mapped[Organization] = relationship(
        "Organization",
    )
    department: Mapped[Optional[Department]] = relationship(
        "Department",
    )
    encounter: Mapped[Optional[Encounter]] = relationship(
        "Encounter",
        back_populates="appointments",
    )
    appointment_type_obj: Mapped[Optional[AppointmentType]] = relationship(
        "AppointmentType",
        back_populates="appointments",
    )
    reminders: Mapped[list[AppointmentReminder]] = relationship(
        "AppointmentReminder",
        back_populates="appointment",
        cascade="all, delete-orphan",
    )
    previous_appointment: Mapped[Optional[Appointment]] = relationship(
        "Appointment",
        remote_side="Appointment.id",
        foreign_keys=[rescheduled_from_id],
    )
