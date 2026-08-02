"""
SOAPNote ORM model representing `core.soap_notes`.

Structured Subjective, Objective, Assessment, Plan documentation note.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.clinical_note import ClinicalNote
    from app.models.core.encounter import Encounter
    from app.models.core.medical_record import MedicalRecord
    from app.models.core.patient import Patient
    from app.models.security.user import User


class SOAPNote(BaseModel):
    """SOAPNote entity representing structured SOAP notes in core schema."""

    __tablename__ = "soap_notes"
    __table_args__ = {"schema": "core"}

    medical_record_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_records.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    clinical_note_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.clinical_notes.id", ondelete="CASCADE"),
        nullable=True,
        unique=True,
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
    subjective: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Subjective section: symptoms, history, patient narrative",
    )
    objective: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Objective section: physical exam, vitals, lab findings",
    )
    assessment: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Assessment section: clinical judgment, diagnoses",
    )
    plan: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Plan section: medications, diagnostics, follow-up",
    )

    # Relationships
    medical_record: Mapped[Optional[MedicalRecord]] = relationship(
        "MedicalRecord",
        back_populates="soap_notes",
    )
    clinical_note: Mapped[Optional[ClinicalNote]] = relationship(
        "ClinicalNote",
        back_populates="soap_note",
    )
    encounter: Mapped[Encounter] = relationship(
        "Encounter",
        back_populates="soap_notes",
    )
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="soap_notes",
    )
    author: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[author_id],
    )
