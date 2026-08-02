"""
ChiefComplaint ORM model representing `core.chief_complaints`.

Primary reason(s) patient seeks medical attention during an encounter.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.encounter import Encounter
    from app.models.core.medical_record import MedicalRecord
    from app.models.core.patient import Patient


class ChiefComplaint(BaseModel):
    """ChiefComplaint entity representing chief complaint details in core schema."""

    __tablename__ = "chief_complaints"
    __table_args__ = (
        CheckConstraint(
            "severity IS NULL OR severity IN ('mild', 'moderate', 'severe', 'unbearable')",
            name="ck_chief_complaints_severity",
        ),
        {"schema": "core"},
    )

    medical_record_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_records.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    encounter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.encounters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    complaint_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    duration: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    onset: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    severity: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="Severity: mild, moderate, severe, unbearable",
    )

    # Relationships
    medical_record: Mapped[Optional[MedicalRecord]] = relationship(
        "MedicalRecord",
        back_populates="chief_complaints",
    )
    encounter: Mapped[Encounter] = relationship(
        "Encounter",
        back_populates="chief_complaints",
    )
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="chief_complaints",
    )
