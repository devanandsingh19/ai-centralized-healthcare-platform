"""
MedicationDispense ORM model representing `core.medication_dispenses`.

Fulfillment record when a medication is dispensed from a pharmacy for a patient order.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.dispense_history import DispenseHistory
    from app.models.core.encounter import Encounter
    from app.models.core.inventory_reference import InventoryReference
    from app.models.core.medication import Medication
    from app.models.core.medication_administration import MedicationAdministration
    from app.models.core.patient import Patient
    from app.models.core.pharmacy import Pharmacy
    from app.models.core.prescription import Prescription
    from app.models.core.prescription_item import PrescriptionItem
    from app.models.security.user import User


class MedicationDispense(BaseModel):
    """Medication dispense entity representing pharmacy order fulfillment."""

    __tablename__ = "medication_dispenses"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'in_progress', 'dispensed', 'cancelled', 'on_hold', 'entered_in_error')",
            name="ck_medication_dispenses_status",
        ),
        CheckConstraint(
            "quantity_dispensed >= 0",
            name="ck_medication_dispenses_quantity",
        ),
        CheckConstraint(
            "days_supply IS NULL OR days_supply > 0",
            name="ck_medication_dispenses_days_supply",
        ),
        {"schema": "core"},
    )

    dispense_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique dispense tracking number e.g. DSP-2026-00001",
    )
    pharmacy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.pharmacies.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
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
    prescription_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.prescriptions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    prescription_item_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.prescription_items.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    encounter_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.encounters.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    inventory_reference_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.inventory_references.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    dispenser_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Pharmacist or staff dispensing medication",
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="pending",
        index=True,
        comment="Dispense status: pending, in_progress, dispensed, cancelled, on_hold",
    )
    quantity_dispensed: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=1.0,
        comment="Amount of drug dispensed",
    )
    unit_of_measure: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Unit of measurement e.g. tablets, mL, capsules",
    )
    days_supply: Mapped[Optional[int]] = mapped_column(
        nullable=True,
        comment="Estimated days of supply",
    )
    dispensed_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="Timestamp when dispensing was completed",
    )
    dosage_instruction: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Patient instructions for dosage",
    )
    substitution_made: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether generic or brand substitution was performed",
    )
    substitution_reason: Mapped[Optional[str]] = mapped_column(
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

    # Relationships
    pharmacy: Mapped[Pharmacy] = relationship(
        "Pharmacy",
        back_populates="dispenses",
    )
    patient: Mapped[Patient] = relationship(
        "Patient",
        foreign_keys=[patient_id],
    )
    medication: Mapped[Medication] = relationship(
        "Medication",
        foreign_keys=[medication_id],
    )
    prescription: Mapped[Optional[Prescription]] = relationship(
        "Prescription",
        foreign_keys=[prescription_id],
    )
    prescription_item: Mapped[Optional[PrescriptionItem]] = relationship(
        "PrescriptionItem",
        foreign_keys=[prescription_item_id],
    )
    encounter: Mapped[Optional[Encounter]] = relationship(
        "Encounter",
        foreign_keys=[encounter_id],
    )
    inventory_reference: Mapped[Optional[InventoryReference]] = relationship(
        "InventoryReference",
        back_populates="dispenses",
    )
    dispenser: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[dispenser_id],
    )
    history: Mapped[list[DispenseHistory]] = relationship(
        "DispenseHistory",
        back_populates="dispense",
        cascade="all, delete-orphan",
    )
    administrations: Mapped[list[MedicationAdministration]] = relationship(
        "MedicationAdministration",
        back_populates="dispense",
    )
