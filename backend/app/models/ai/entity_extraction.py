"""
Medical Entity Extraction ORM models.

Defines `MedicalEntityExtractionJob` and `ExtractedEntity` models for staging,
validating, normalizing, and human-reviewing extracted medical entities from document text.
"""

from __future__ import annotations

import enum
import uuid
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel


class ExtractorTypeEnum(str, enum.Enum):
    """Extraction engine backend type."""

    RULE_BASED = "rule_based"
    AI_NLP = "ai_nlp"
    HYBRID = "hybrid"


class ExtractionJobStatusEnum(str, enum.Enum):
    """Overall status of an entity extraction job."""

    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    PARTIALLY_APPROVED = "PARTIALLY_APPROVED"
    PROCESSED = "PROCESSED"


class EntityTypeEnum(str, enum.Enum):
    """Supported Medical Entity Types (11 required types)."""

    PATIENT_NAME = "PATIENT_NAME"
    HOSPITAL_NAME = "HOSPITAL_NAME"
    DOCTOR_NAME = "DOCTOR_NAME"
    AGE = "AGE"
    GENDER = "GENDER"
    DIAGNOSIS = "DIAGNOSIS"
    MEDICATIONS = "MEDICATIONS"
    LABORATORY_VALUES = "LABORATORY_VALUES"
    VITAL_SIGNS = "VITAL_SIGNS"
    DATES = "DATES"
    MEDICAL_RECORD_NUMBER = "MEDICAL_RECORD_NUMBER"


class ValidationStatusEnum(str, enum.Enum):
    """Validation result status for an extracted entity."""

    VALID = "VALID"
    INVALID = "INVALID"
    WARNING = "WARNING"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class EntityReviewStatusEnum(str, enum.Enum):
    """Human review decision status for individual entity."""

    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    MODIFIED = "MODIFIED"


class MedicalEntityExtractionJob(BaseModel):
    """
    ORM entity tracking entity extraction runs.
    
    Acts as a staging record so patient records are NOT automatically modified.
    """

    __tablename__ = "medical_entity_extraction_jobs"
    __table_args__ = (
        CheckConstraint(
            "overall_confidence >= 0.0 AND overall_confidence <= 1.0",
            name="ck_entity_extraction_job_confidence",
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
    raw_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Original raw input text from which entities were extracted",
    )
    extractor_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ExtractorTypeEnum.RULE_BASED.value,
        index=True,
        comment="Extractor engine strategy: rule_based, ai_nlp, hybrid",
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ExtractionJobStatusEnum.PENDING_REVIEW.value,
        index=True,
        comment="Staging review status: PENDING_REVIEW, APPROVED, REJECTED, PARTIALLY_APPROVED, PROCESSED",
    )
    overall_confidence: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
        comment="Aggregate extraction confidence score (0.0 to 1.0)",
    )
    total_entities_found: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total count of detected entities",
    )
    reviewed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="User ID of human reviewer",
    )
    reviewed_at: Mapped[Optional[Any]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when human review was completed",
    )
    review_notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Notes added by human reviewer during review",
    )

    # Relationships
    entities: Mapped[list[ExtractedEntity]] = relationship(
        "ExtractedEntity",
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="ExtractedEntity.created_at",
    )


class ExtractedEntity(BaseModel):
    """
    ORM model representing individual extracted medical entities.
    
    Stores entity type, raw value, normalized value, confidence score, validation status,
    and human review state.
    """

    __tablename__ = "extracted_entities"
    __table_args__ = (
        CheckConstraint(
            "confidence_score >= 0.0 AND confidence_score <= 1.0",
            name="ck_extracted_entity_confidence",
        ),
        {"schema": "ai"},
    )

    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ai.medical_entity_extraction_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Foreign key linking entity to parent extraction job",
    )
    entity_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Entity type enum: PATIENT_NAME, HOSPITAL_NAME, DOCTOR_NAME, AGE, GENDER, DIAGNOSIS, MEDICATIONS, LABORATORY_VALUES, VITAL_SIGNS, DATES, MEDICAL_RECORD_NUMBER",
    )
    raw_value: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Exact raw text snippet extracted from source text",
    )
    normalized_value: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Canonical normalized JSON structure for entity",
    )
    confidence_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
        comment="Confidence score for this entity extraction (0.0 to 1.0)",
    )
    validation_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ValidationStatusEnum.NEEDS_REVIEW.value,
        index=True,
        comment="Validation outcome: VALID, INVALID, WARNING, NEEDS_REVIEW",
    )
    validation_messages: Mapped[Optional[list[str]]] = mapped_column(
        JSONB,
        nullable=True,
        default=list,
        comment="Validation rule check messages, warnings, or errors",
    )
    review_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=EntityReviewStatusEnum.PENDING.value,
        index=True,
        comment="Human review status for entity: PENDING, APPROVED, REJECTED, MODIFIED",
    )
    user_corrected_value: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Human reviewer corrected/edited value if modified during review",
    )
    start_char: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Starting character index offset in source text",
    )
    end_char: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Ending character index offset in source text",
    )

    # Relationship
    job: Mapped[MedicalEntityExtractionJob] = relationship(
        "MedicalEntityExtractionJob",
        back_populates="entities",
    )
