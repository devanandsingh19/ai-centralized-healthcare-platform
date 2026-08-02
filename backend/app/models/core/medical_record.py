"""
MedicalRecord ORM model representing `core.medical_records`.

Header / container for patient clinical record documentation.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.assessment import Assessment
    from app.models.core.chief_complaint import ChiefComplaint
    from app.models.core.clinical_note import ClinicalNote
    from app.models.core.encounter import Encounter
    from app.models.core.family_history import FamilyHistory
    from app.models.core.history_of_present_illness import HistoryOfPresentIllness
    from app.models.core.past_medical_history import PastMedicalHistory
    from app.models.core.patient import Patient
    from app.models.core.plan import Plan
    from app.models.core.soap_note import SOAPNote
    from app.models.core.social_history import SocialHistory
    from app.models.integration.organization import Organization


class MedicalRecord(BaseModel):
    """MedicalRecord entity representing central record container in core schema."""

    __tablename__ = "medical_records"
    __table_args__ = {"schema": "core"}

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
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    record_number: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        unique=True,
        index=True,
    )
    record_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        index=True,
        comment="Status: draft, active, finalized, amended, archived",
    )
    summary: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="medical_records",
    )
    encounter: Mapped[Optional[Encounter]] = relationship(
        "Encounter",
        back_populates="medical_records",
    )
    hospital: Mapped[Organization] = relationship(
        "Organization",
        foreign_keys=[hospital_id],
    )
    clinical_notes: Mapped[list[ClinicalNote]] = relationship(
        "ClinicalNote",
        back_populates="medical_record",
        cascade="all, delete-orphan",
    )
    soap_notes: Mapped[list[SOAPNote]] = relationship(
        "SOAPNote",
        back_populates="medical_record",
        cascade="all, delete-orphan",
    )
    chief_complaints: Mapped[list[ChiefComplaint]] = relationship(
        "ChiefComplaint",
        back_populates="medical_record",
        cascade="all, delete-orphan",
    )
    history_present_illnesses: Mapped[list[HistoryOfPresentIllness]] = relationship(
        "HistoryOfPresentIllness",
        back_populates="medical_record",
        cascade="all, delete-orphan",
    )
    past_medical_histories: Mapped[list[PastMedicalHistory]] = relationship(
        "PastMedicalHistory",
        back_populates="medical_record",
        cascade="all, delete-orphan",
    )
    family_histories: Mapped[list[FamilyHistory]] = relationship(
        "FamilyHistory",
        back_populates="medical_record",
        cascade="all, delete-orphan",
    )
    social_histories: Mapped[list[SocialHistory]] = relationship(
        "SocialHistory",
        back_populates="medical_record",
        cascade="all, delete-orphan",
    )
    assessments: Mapped[list[Assessment]] = relationship(
        "Assessment",
        back_populates="medical_record",
        cascade="all, delete-orphan",
    )
    plans: Mapped[list[Plan]] = relationship(
        "Plan",
        back_populates="medical_record",
        cascade="all, delete-orphan",
    )
