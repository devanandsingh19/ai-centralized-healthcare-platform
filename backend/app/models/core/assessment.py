"""
Assessment ORM model representing `core.assessments`.

Clinical judgment, diagnosis summary, and evaluation details.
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
    from app.models.security.user import User


class Assessment(BaseModel):
    """Assessment entity representing clinical assessments in core schema."""

    __tablename__ = "assessments"
    __table_args__ = (
        CheckConstraint(
            "severity IS NULL OR severity IN ('mild', 'moderate', 'severe', 'critical')",
            name="ck_assessments_severity",
        ),
        CheckConstraint(
            "status IN ('active', 'resolved', 'rule_out', 'provisional')",
            name="ck_assessments_status",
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
    author_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    diagnosis_summary: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    icd10_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        index=True,
    )
    clinical_impression: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    severity: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="Severity: mild, moderate, severe, critical",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        comment="Status: active, resolved, rule_out, provisional",
    )

    # Relationships
    medical_record: Mapped[Optional[MedicalRecord]] = relationship(
        "MedicalRecord",
        back_populates="assessments",
    )
    encounter: Mapped[Encounter] = relationship(
        "Encounter",
        back_populates="assessments",
    )
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="assessments",
    )
    author: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[author_id],
    )
