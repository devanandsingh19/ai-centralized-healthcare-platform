"""
Diagnosis ORM model representing `core.diagnoses`.

Clinical diagnosis record connecting patients, encounters, doctors, ICD-10 codes, and categories.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.diagnosis_category import DiagnosisCategory
    from app.models.core.diagnosis_history import DiagnosisHistory
    from app.models.core.encounter import Encounter
    from app.models.core.patient import Patient
    from app.models.core.problem_list import ProblemList
    from app.models.security.user import User


class Diagnosis(BaseModel):
    """Diagnosis entity representing clinical diagnoses in core schema."""

    __tablename__ = "diagnoses"
    __table_args__ = (
        CheckConstraint(
            "diagnosis_type IN ('primary', 'secondary', 'admitting', 'discharge', 'differential')",
            name="ck_diagnoses_diagnosis_type",
        ),
        CheckConstraint(
            "severity IS NULL OR severity IN ('mild', 'moderate', 'severe', 'critical')",
            name="ck_diagnoses_severity",
        ),
        CheckConstraint(
            "clinical_status IN ('active', 'recurrence', 'relapse', 'inactive', 'remission', 'resolved')",
            name="ck_diagnoses_clinical_status",
        ),
        {"schema": "core"},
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
    doctor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Treating Doctor User ID",
    )
    category_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.diagnosis_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    icd10_code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
    )
    icd10_description: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )
    snomed_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    diagnosis_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="primary",
        index=True,
        comment="Type: primary, secondary, admitting, discharge, differential",
    )
    severity: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="Severity: mild, moderate, severe, critical",
    )
    clinical_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        index=True,
        comment="Status: active, recurrence, relapse, inactive, remission, resolved",
    )
    is_chronic: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment="Whether condition is chronic",
    )
    diagnosis_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )
    onset_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )
    resolution_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="diagnoses",
    )
    encounter: Mapped[Encounter] = relationship(
        "Encounter",
        back_populates="diagnoses",
    )
    doctor: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[doctor_id],
    )
    category: Mapped[Optional[DiagnosisCategory]] = relationship(
        "DiagnosisCategory",
        back_populates="diagnoses",
    )
    history: Mapped[list[DiagnosisHistory]] = relationship(
        "DiagnosisHistory",
        back_populates="diagnosis",
        cascade="all, delete-orphan",
    )
    problem_list_entry: Mapped[Optional[ProblemList]] = relationship(
        "ProblemList",
        back_populates="diagnosis",
    )
