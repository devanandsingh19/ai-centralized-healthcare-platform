"""
MedicationAdministration ORM model representing `core.medication_administrations`.

Medication Administration Record (MAR) capturing actual drug administration to a patient.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.encounter import Encounter
    from app.models.core.medication import Medication
    from app.models.core.medication_dispense import MedicationDispense
    from app.models.core.patient import Patient
    from app.models.core.prescription import Prescription
    from app.models.security.user import User


class MedicationAdministration(BaseModel):
    """Medication Administration Record (MAR) entity."""

    __tablename__ = "medication_administrations"
    __table_args__ = (
        CheckConstraint(
            "status IN ('given', 'not_given', 'refused', 'self_administered', 'partially_administered')",
            name="ck_med_admin_status",
        ),
        CheckConstraint(
            "dose_quantity > 0",
            name="ck_med_admin_dose_quantity",
        ),
        {"schema": "core"},
    )

    administration_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique MAR record identifier e.g. MAR-2026-00001",
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    medication_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medications.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    dispense_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medication_dispenses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    prescription_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.prescriptions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    encounter_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.encounters.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    administered_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Practitioner/Nurse who administered medication (Administered By)",
    )
    administered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
        comment="Time of administration (Administration Time)",
    )
    dose_quantity: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        comment="Numerical dose administered (Dose)",
    )
    dose_unit: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Dose unit e.g. mg, mL, tablets",
    )
    route: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Administration route e.g. Oral, IV, Subcutaneous",
    )
    site: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Anatomical administration site e.g. Left Arm, Deltoid",
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="given",
        index=True,
        comment="Status: given, not_given, refused, self_administered, partially_administered",
    )
    reason_not_given: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Reason if medication was not given or refused",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        foreign_keys=[patient_id],
    )
    medication: Mapped[Medication] = relationship(
        "Medication",
        foreign_keys=[medication_id],
    )
    dispense: Mapped[Optional[MedicationDispense]] = relationship(
        "MedicationDispense",
        back_populates="administrations",
    )
    prescription: Mapped[Optional[Prescription]] = relationship(
        "Prescription",
        foreign_keys=[prescription_id],
    )
    encounter: Mapped[Optional[Encounter]] = relationship(
        "Encounter",
        foreign_keys=[encounter_id],
    )
    administered_by: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[administered_by_id],
    )
