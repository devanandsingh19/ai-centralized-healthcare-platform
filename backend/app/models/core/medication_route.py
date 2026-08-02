"""
MedicationRoute ORM model representing `core.medication_routes`.

Administration route definition for drug delivery (e.g. Oral, Intravenous, Topical, Inhaled).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.prescription_item import PrescriptionItem


class MedicationRoute(BaseModel):
    """Medication administration route entity."""

    __tablename__ = "medication_routes"
    __table_args__ = ({"schema": "core"},)

    code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Route code e.g. oral, intravenous, intramuscular, topical, sublingual, inhaled, rectal, ophthalmic",
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    abbreviation: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="Standard medical abbreviation e.g. PO, IV, IM, SL, PR, INH",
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
        back_populates="medication_route",
    )
