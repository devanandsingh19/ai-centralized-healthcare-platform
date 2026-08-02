"""
PrescriptionItem ORM model representing `core.prescription_items`.

Line item medication within a prescription order supporting Dosage, Frequency, Duration, Route, and Refills.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.medication import Medication
    from app.models.core.medication_frequency import MedicationFrequency
    from app.models.core.medication_instruction import MedicationInstruction
    from app.models.core.medication_route import MedicationRoute
    from app.models.core.prescription import Prescription


class PrescriptionItem(BaseModel):
    """Prescription line item entity."""

    __tablename__ = "prescription_items"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'completed', 'discontinued', 'substituted', 'cancelled')",
            name="ck_prescription_items_status",
        ),
        {"schema": "core"},
    )

    prescription_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.prescriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    medication_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medications.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    route_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medication_routes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    frequency_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medication_frequencies.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    instruction_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medication_instructions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    dosage: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Dose amount e.g. 500 mg, 1 tablet, 10 mL",
    )
    frequency: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Frequency description e.g. Twice daily, BID, Every 8 hours",
    )
    route: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Route text e.g. oral, intravenous, topical",
    )
    duration_days: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Treatment duration in days e.g. 7, 14, 30",
    )
    quantity: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Total quantity dispensed e.g. 14, 60",
    )
    refills_allowed: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of authorized refills",
    )
    refills_used: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of refills already dispensed",
    )
    instructions: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Special patient administration instructions",
    )
    start_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )
    end_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="active",
        index=True,
        comment="Status: active, completed, discontinued, substituted, cancelled",
    )
    discontinuation_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    prescription: Mapped[Prescription] = relationship(
        "Prescription",
        back_populates="items",
    )
    medication: Mapped[Medication] = relationship(
        "Medication",
        back_populates="prescription_items",
    )
    medication_route: Mapped[Optional[MedicationRoute]] = relationship(
        "MedicationRoute",
        back_populates="prescription_items",
    )
    medication_frequency: Mapped[Optional[MedicationFrequency]] = relationship(
        "MedicationFrequency",
        back_populates="prescription_items",
    )
    medication_instruction: Mapped[Optional[MedicationInstruction]] = relationship(
        "MedicationInstruction",
        back_populates="prescription_items",
    )
