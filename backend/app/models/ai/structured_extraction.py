"""
Structured Medical Extraction ORM models.

Defines `StructuredMedicalExtractionJob` and `StructuredExtractionRecord` models for staging,
mapping OCR text into structured healthcare records (Patient, Encounter, Diagnosis, Medication, Lab Result, Observation, Document),
missing field detection, and clinician review workflows.
"""

from __future__ import annotations

import enum
import uuid
from typing import Any, Optional

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel


class TargetEntityTypeEnum(str, enum.Enum):
    """Target healthcare entity schemas."""

    PATIENT = "PATIENT"
    ENCOUNTER = "ENCOUNTER"
    DIAGNOSIS = "DIAGNOSIS"
    MEDICATION = "MEDICATION"
    LAB_RESULT = "LAB_RESULT"
    OBSERVATION = "OBSERVATION"
    MEDICAL_DOCUMENT = "MEDICAL_DOCUMENT"


class MissingFieldSeverityEnum(str, enum.Enum):
    """Severity classification for missing required or recommended attributes."""

    CRITICAL = "CRITICAL"
    WARNING = "WARNING"
    INFO = "INFO"


class StructuredJobStatusEnum(str, enum.Enum):
    """Overall status of a structured extraction job."""

    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    PARTIALLY_APPROVED = "PARTIALLY_APPROVED"
    PROCESSED = "PROCESSED"


class StructuredRecordReviewStatusEnum(str, enum.Enum):
    """Clinician review decision status for individual mapped domain record."""

    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    MODIFIED = "MODIFIED"


class StructuredMedicalExtractionJob(BaseModel):
    """
    ORM entity tracking structured extraction runs.
    
    Acts as a staging record so operational database tables are NOT automatically modified.
    """

    __tablename__ = "structured_medical_extractions"
    __table_args__ = (
        CheckConstraint(
            "overall_confidence >= 0.0 AND overall_confidence <= 1.0",
            name="ck_structured_extraction_job_confidence",
        ),
        {"schema": "ai"},
    )

    document_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_documents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Optional reference to core medical document",
    )
    patient_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Optional reference to associated patient record",
    )
    ocr_job_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        comment="Optional source OCR background job ID",
    )
    raw_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Original raw input text or OCR text",
    )
    overall_confidence: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
        comment="Aggregate extraction confidence score (0.0 to 1.0)",
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=StructuredJobStatusEnum.PENDING_REVIEW.value,
        index=True,
        comment="Staging review status: PENDING_REVIEW, APPROVED, REJECTED, PARTIALLY_APPROVED, PROCESSED",
    )
    total_records_mapped: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total count of mapped domain records",
    )
    missing_fields_summary: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(
        JSONB,
        nullable=True,
        default=list,
        comment="List of missing field reports across all mapped entities",
    )
    reviewed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="User ID of clinician reviewer",
    )
    reviewed_at: Mapped[Optional[Any]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when review was completed",
    )
    review_notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Notes added by clinician during review",
    )

    # Relationships
    records: Mapped[list[StructuredExtractionRecord]] = relationship(
        "StructuredExtractionRecord",
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="StructuredExtractionRecord.created_at",
    )


class StructuredExtractionRecord(BaseModel):
    """
    ORM model representing individual mapped healthcare domain record.
    
    Stores mapped entity data (Patient, Encounter, Diagnosis, Medication, LabResult, Observation, MedicalDocument),
    validation status, missing field flags, and human review decisions.
    """

    __tablename__ = "structured_extraction_records"
    __table_args__ = (
        CheckConstraint(
            "confidence_score >= 0.0 AND confidence_score <= 1.0",
            name="ck_structured_record_confidence",
        ),
        {"schema": "ai"},
    )

    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ai.structured_medical_extractions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Foreign key linking record to parent extraction job",
    )
    target_entity_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Target entity schema: PATIENT, ENCOUNTER, DIAGNOSIS, MEDICATION, LAB_RESULT, OBSERVATION, MEDICAL_DOCUMENT",
    )
    mapped_data: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        comment="Canonical mapped healthcare record payload",
    )
    confidence_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
        comment="Field mapping confidence score (0.0 to 1.0)",
    )
    validation_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="NEEDS_REVIEW",
        index=True,
        comment="Validation result: VALID, INVALID, WARNING, NEEDS_REVIEW",
    )
    validation_messages: Mapped[Optional[list[str]]] = mapped_column(
        JSONB,
        nullable=True,
        default=list,
        comment="Validation errors, warnings, or physiological range checks",
    )
    missing_fields: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(
        JSONB,
        nullable=True,
        default=list,
        comment="Detected missing mandatory or recommended fields for this record",
    )
    review_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=StructuredRecordReviewStatusEnum.PENDING.value,
        index=True,
        comment="Human review status: PENDING, APPROVED, REJECTED, MODIFIED",
    )
    user_override_data: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Clinician overridden/edited mapped data",
    )

    # Relationship
    job: Mapped[StructuredMedicalExtractionJob] = relationship(
        "StructuredMedicalExtractionJob",
        back_populates="records",
    )
