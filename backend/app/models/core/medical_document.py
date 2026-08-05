"""
MedicalDocument ORM model representing `core.medical_documents`.

Primary metadata header record for medical documents (PDF, Images, Word, Scanned Reports, etc.).
Note: Stores metadata and file storage references only (no OCR or AI extraction payloads).
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.core.document_access import DocumentAccess
    from app.models.core.document_category import DocumentCategory
    from app.models.core.document_share import DocumentShare
    from app.models.core.document_tag import DocumentTag
    from app.models.core.document_version import DocumentVersion
    from app.models.core.encounter import Encounter
    from app.models.core.patient import Patient
    from app.models.integration.organization import Organization
    from app.models.security.user import User


class MedicalDocument(BaseModel):
    """Medical document metadata and file reference entity."""

    __tablename__ = "medical_documents"
    __table_args__ = (
        CheckConstraint(
            "file_type IN ('pdf', 'image', 'word', 'scanned_report', 'dicom', 'other')",
            name="ck_medical_docs_file_type",
        ),
        CheckConstraint(
            "status IN ('draft', 'active', 'archived', 'superseded', 'deleted')",
            name="ck_medical_docs_status",
        ),
        CheckConstraint(
            "confidentiality_level IN ('normal', 'restricted', 'very_restricted')",
            name="ck_medical_docs_confidentiality",
        ),
        CheckConstraint(
            "file_size_bytes >= 0",
            name="ck_medical_docs_file_size",
        ),
        {"schema": "core"},
    )

    document_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique document identifier e.g. DOC-2026-00001",
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        comment="Document title or headline name",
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
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.document_categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    hospital_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("integration.hospitals.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    author_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Author or practitioner user ID",
    )
    file_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
        comment="Format: pdf, image, word, scanned_report, dicom, other",
    )
    mime_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="MIME type e.g. application/pdf, image/png",
    )
    file_size_bytes: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        default=0,
        comment="File size in bytes",
    )
    file_path: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Storage file URI or path reference",
    )
    file_hash: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
        comment="SHA-256 or MD5 integrity hash",
    )
    current_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        comment="Latest active version number",
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="active",
        index=True,
        comment="Status: draft, active, archived, superseded, deleted",
    )
    confidentiality_level: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="normal",
        index=True,
        comment="Access level: normal, restricted, very_restricted",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Relationships
    patient: Mapped[Patient] = relationship(
        "Patient",
        foreign_keys=[patient_id],
    )
    encounter: Mapped[Optional[Encounter]] = relationship(
        "Encounter",
        foreign_keys=[encounter_id],
    )
    category: Mapped[DocumentCategory] = relationship(
        "DocumentCategory",
        back_populates="documents",
    )
    hospital: Mapped[Optional[Organization]] = relationship(
        "Organization",
        foreign_keys=[hospital_id],
    )
    author: Mapped[Optional[User]] = relationship(
        "User",
        foreign_keys=[author_id],
    )
    versions: Mapped[list[DocumentVersion]] = relationship(
        "DocumentVersion",
        back_populates="document",
        cascade="all, delete-orphan",
    )
    tags: Mapped[list[DocumentTag]] = relationship(
        "DocumentTag",
        back_populates="document",
        cascade="all, delete-orphan",
    )
    access_logs: Mapped[list[DocumentAccess]] = relationship(
        "DocumentAccess",
        back_populates="document",
        cascade="all, delete-orphan",
    )
    shares: Mapped[list[DocumentShare]] = relationship(
        "DocumentShare",
        back_populates="document",
        cascade="all, delete-orphan",
    )
