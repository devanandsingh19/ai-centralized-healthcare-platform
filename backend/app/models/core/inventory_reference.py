"""
InventoryReference ORM model representing `core.inventory_references`.

Catalog reference entry linking pharmacies to medications for batch/lot reference.
Note: Lightweight catalog tracking reference only (excludes full inventory stock ledger management and billing).
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, Date, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.medication import Medication
    from app.models.core.medication_dispense import MedicationDispense
    from app.models.core.pharmacy import Pharmacy


class InventoryReference(BaseModel):
    """Inventory reference catalog entry linking pharmacy to medication item."""

    __tablename__ = "inventory_references"
    __table_args__ = ({"schema": "core"},)

    pharmacy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.pharmacies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    medication_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medications.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    sku: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Stock Keeping Unit or item reference code",
    )
    lot_number: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        comment="Manufacturer lot number",
    )
    expiration_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
        index=True,
        comment="Expiration date for batch/lot",
    )
    batch_code: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Production batch code",
    )
    location_code: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Storage location, shelf, or bin number",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    pharmacy: Mapped[Pharmacy] = relationship(
        "Pharmacy",
        back_populates="inventory_references",
    )
    medication: Mapped[Medication] = relationship(
        "Medication",
        foreign_keys=[medication_id],
    )
    dispenses: Mapped[list[MedicationDispense]] = relationship(
        "MedicationDispense",
        back_populates="inventory_reference",
    )
