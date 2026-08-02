"""
Immunization ORM model representing `core.immunizations`.

Patient vaccination event record.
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
    from app.models.core.encounter import Encounter
    from app.models.core.immunization_history import ImmunizationHistory
    from app.models.core.patient import Patient
    from app.models.core.vaccine import Vaccine
    from app.models.security.user import User


class Immunization(BaseModel):
    """Immunization entity representing patient vaccine administration in core schema."""

    __tablename__ = "immunizations"
    __table_args__ = (
        CheckConstraint(
            "status IN ('completed', 'entered_in_error', 'not_done')",
            name="ck_immunizations_status",
        ),
        {"schema": "core"},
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
    vaccine_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.vaccines.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    vaccine_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )
    cvx_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    dose_number: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )
    total_doses: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )
    administration_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )
    expiration_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )
    lot_number: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    site: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Anatomical administration site (e.g. Left Deltoid, Right Thigh)",
    )
    route: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Administration route (e.g. Intramuscular, Subcutaneous, Oral)",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="completed",
        index=True,
        comment="Status: completed, entered_in_error, not_done",
    )
    administered_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="immunizations",
    )
    encounter: Mapped[Optional[Encounter]] = relationship(
        "Encounter",
        back_populates="immunizations",
    )
    vaccine: Mapped[Optional[Vaccine]] = relationship(
        "Vaccine",
        back_populates="immunizations",
    )
    administrator: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[administered_by],
    )
    histories: Mapped[list[ImmunizationHistory]] = relationship(
        "ImmunizationHistory",
        back_populates="immunization",
        cascade="all, delete-orphan",
    )
