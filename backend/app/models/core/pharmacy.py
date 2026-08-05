"""
Pharmacy ORM model representing `core.pharmacies`.

Facility or unit dispensing clinical medications (Hospital, Retail, Outpatient, Inpatient, External).
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.inventory_reference import InventoryReference
    from app.models.core.medication_dispense import MedicationDispense
    from app.models.integration.organization import Organization


class Pharmacy(BaseModel):
    """Pharmacy entity representing hospital or external dispensing facilities."""

    __tablename__ = "pharmacies"
    __table_args__ = (
        CheckConstraint(
            "pharmacy_type IN ('hospital', 'retail', 'outpatient', 'inpatient', 'clinical', 'external')",
            name="ck_pharmacies_pharmacy_type",
        ),
        {"schema": "core"},
    )

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )
    code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique pharmacy code",
    )
    pharmacy_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="hospital",
        index=True,
        comment="Type: hospital, retail, outpatient, inpatient, clinical, external",
    )
    hospital_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Parent Hospital ID if hospital-based pharmacy",
    )
    license_number: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    npi: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="National Provider Identifier",
    )
    phone: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    email: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    address: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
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
    hospital: Mapped[Optional[Organization]] = relationship(
        "Organization",
        foreign_keys=[hospital_id],
    )
    dispenses: Mapped[list[MedicationDispense]] = relationship(
        "MedicationDispense",
        back_populates="pharmacy",
    )
    inventory_references: Mapped[list[InventoryReference]] = relationship(
        "InventoryReference",
        back_populates="pharmacy",
        cascade="all, delete-orphan",
    )
