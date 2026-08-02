"""
MedicationInstruction ORM model representing `core.medication_instructions`.

Patient administration instructions and warnings (e.g. With food, Before bedtime, Do not crush).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.prescription_item import PrescriptionItem


class MedicationInstruction(BaseModel):
    """Medication special instruction entity."""

    __tablename__ = "medication_instructions"
    __table_args__ = ({"schema": "core"},)

    code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Instruction code e.g. WITH_FOOD, BEFORE_MEALS, BEDTIME, DO_NOT_CRUSH",
    )
    instruction_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Human-readable patient instruction e.g. 'Take with meals or milk'",
    )
    language: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="en",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )

    # Relationships
    prescription_items: Mapped[list[PrescriptionItem]] = relationship(
        "PrescriptionItem",
        back_populates="medication_instruction",
    )
