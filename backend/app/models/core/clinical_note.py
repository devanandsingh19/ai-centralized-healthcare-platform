"""
ClinicalNote ORM model representing `core.clinical_notes`.

Narrative clinical documentation notes (progress, admission, discharge, consultation, etc.).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.encounter import Encounter
    from app.models.core.medical_record import MedicalRecord
    from app.models.core.patient import Patient
    from app.models.core.soap_note import SOAPNote
    from app.models.security.user import User


class ClinicalNote(BaseModel):
    """ClinicalNote entity representing clinical notes in core schema."""

    __tablename__ = "clinical_notes"
    __table_args__ = (
        CheckConstraint(
            "note_type IN ('progress', 'admission', 'discharge', 'consultation', 'nursing', 'operative', 'pathology', 'soap')",
            name="ck_clinical_notes_note_type",
        ),
        CheckConstraint(
            "content_format IN ('plain_text', 'markdown', 'html')",
            name="ck_clinical_notes_content_format",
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
    note_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="progress",
        index=True,
        comment="Type: progress, admission, discharge, consultation, nursing, operative, pathology, soap",
    )
    title: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    content_format: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="plain_text",
        comment="Format: plain_text, markdown, html",
    )
    is_addendum: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )
    parent_note_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.clinical_notes.id", ondelete="SET NULL"),
        nullable=True,
    )
    signed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    signed_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    medical_record: Mapped[Optional[MedicalRecord]] = relationship(
        "MedicalRecord",
        back_populates="clinical_notes",
    )
    encounter: Mapped[Encounter] = relationship(
        "Encounter",
        back_populates="clinical_notes",
    )
    patient: Mapped[Patient] = relationship(
        "Patient",
        back_populates="clinical_notes",
    )
    author: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[author_id],
    )
    signed_by_user: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[signed_by],
    )
    parent_note: Mapped[Optional[ClinicalNote]] = relationship(
        "ClinicalNote",
        remote_side="ClinicalNote.id",
        back_populates="addenda",
    )
    addenda: Mapped[list[ClinicalNote]] = relationship(
        "ClinicalNote",
        back_populates="parent_note",
    )
    soap_note: Mapped[Optional[SOAPNote]] = relationship(
        "SOAPNote",
        back_populates="clinical_note",
        uselist=False,
        cascade="all, delete-orphan",
    )
