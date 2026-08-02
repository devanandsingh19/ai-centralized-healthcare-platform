"""
Medication ORM model representing `core.medications`.

Master medication catalog entry supporting Generic Name, Brand Name, RxNorm coding, forms, and strengths.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.medication_category import MedicationCategory
    from app.models.core.prescription_item import PrescriptionItem


class Medication(BaseModel):
    """Medication catalog definition entity."""

    __tablename__ = "medications"
    __table_args__ = ({"schema": "core"},)

    category_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medication_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    generic_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
        comment="Active ingredient generic name e.g. Amoxicillin, Paracetamol, Metformin",
    )
    brand_name: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
        index=True,
        comment="Trade/Brand name e.g. Amoxil, Tylenol, Glucophage",
    )
    code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique internal or formulary drug code",
    )
    rxnorm_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        index=True,
        comment="Standardized RxNorm concept unique identifier (CUI)",
    )
    form: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Dosage form e.g. Tablet, Capsule, Oral Suspension, Solution for Injection",
    )
    strength: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Strength concentration e.g. 500 mg, 10 mg/mL, 250 mg/5 mL",
    )
    manufacturer: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True,
    )
    is_controlled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment="Whether drug is a controlled substance",
    )
    controlled_substance_schedule: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
        comment="DEA schedule e.g. Schedule II, Schedule IV",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )

    # Relationships
    category: Mapped[Optional[MedicationCategory]] = relationship(
        "MedicationCategory",
        back_populates="medications",
    )
    prescription_items: Mapped[list[PrescriptionItem]] = relationship(
        "PrescriptionItem",
        back_populates="medication",
    )
