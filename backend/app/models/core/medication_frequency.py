"""
MedicationFrequency ORM model representing `core.medication_frequencies`.

Administration frequency schedule definition (e.g. Daily, Twice Daily, Every 8 Hours, As Needed).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.prescription_item import PrescriptionItem


class MedicationFrequency(BaseModel):
    """Medication administration frequency entity."""

    __tablename__ = "medication_frequencies"
    __table_args__ = ({"schema": "core"},)

    code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Frequency code e.g. QD, BID, TID, QID, PRN, Q4H, Q8H, STAT",
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    abbreviation: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="Standard medical abbreviation e.g. BID, TID, PRN",
    )
    times_per_day: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Numerical occurrences per 24 hours e.g. 2.0 for BID",
    )
    interval_hours: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Hour interval between doses e.g. 12 for BID, 8 for TID",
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
    prescription_items: Mapped[list[PrescriptionItem]] = relationship(
        "PrescriptionItem",
        back_populates="medication_frequency",
    )
