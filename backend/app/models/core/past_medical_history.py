"""
PastMedicalHistory ORM model representing `core.past_medical_history`.

Patient's historical medical conditions, surgeries, and chronic illnesses.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Date, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.medical_record import MedicalRecord
    from app.models.core.patient import Patient


class PastMedicalHistory(BaseModel):
    """PastMedicalHistory entity representing past medical history in core schema."""

    __tablename__ = "past_medical_history"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'resolved', 'inactive', 'recurrent')",
            name="ck_past_medical_history_status",
        ),
        {"schema": "core"},
    )

    medical_record_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_records.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    condition_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )
    icd10_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        index=True,
    )
    snomed_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    diagnosis_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        comment="Status: active, resolved, inactive, recurrent",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    medical_record: Mapped[Optional[MedicalRecord]] = relationship(
        "MedicalRecord",
        back_populates="past_medical_histories",
    )
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="past_medical_histories",
    )
