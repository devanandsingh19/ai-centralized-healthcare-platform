"""
Prescription ORM model representing `core.prescriptions`.

Clinical prescription order header connecting patients, encounters, doctors, and hospitals.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.encounter import Encounter
    from app.models.core.patient import Patient
    from app.models.core.prescription_item import PrescriptionItem
    from app.models.integration.organization import Organization
    from app.models.security.user import User


class Prescription(BaseModel):
    """Prescription order header entity."""

    __tablename__ = "prescriptions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'active', 'completed', 'cancelled', 'on_hold', 'expired')",
            name="ck_prescriptions_status",
        ),
        Index("ix_prescriptions_patient_prescribed", "patient_id", "prescribed_date"),
        {"schema": "core"},
    )

    prescription_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique prescription order identifier",
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    encounter_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.encounters.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    doctor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Prescribing Doctor/Practitioner User ID",
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    prescribed_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="active",
        index=True,
        comment="Status: draft, active, completed, cancelled, on_hold, expired",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    cancellation_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="prescriptions",
    )
    encounter: Mapped[Optional[Encounter]] = relationship(
        "Encounter",
        back_populates="prescriptions",
    )
    doctor: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[doctor_id],
    )
    hospital: Mapped[Organization] = relationship(
        "Organization",
        foreign_keys=[hospital_id],
    )
    items: Mapped[list[PrescriptionItem]] = relationship(
        "PrescriptionItem",
        back_populates="prescription",
        cascade="all, delete-orphan",
    )
