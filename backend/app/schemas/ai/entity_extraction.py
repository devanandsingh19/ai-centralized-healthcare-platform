"""
Pydantic Schemas for Medical Entity Extraction.

Defines DTOs for entity extraction requests, extraction jobs, extracted entities,
human review updates, entity normalization utilities, and patient chart sync actions.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models.ai.entity_extraction import (
    EntityReviewStatusEnum,
    EntityTypeEnum,
    ExtractionJobStatusEnum,
    ExtractorTypeEnum,
    ValidationStatusEnum,
)


class ExtractedEntityBase(BaseModel):
    """Base Pydantic model for extracted medical entity."""

    entity_type: EntityTypeEnum = Field(..., description="Target medical entity category")
    raw_value: str = Field(..., description="Raw extracted text snippet")
    normalized_value: Optional[dict[str, Any]] = Field(
        default=None, description="Canonical normalized representation in JSON"
    )
    confidence_score: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Extraction confidence score (0.0 to 1.0)"
    )
    validation_status: ValidationStatusEnum = Field(
        default=ValidationStatusEnum.NEEDS_REVIEW,
        description="Validation status: VALID, INVALID, WARNING, NEEDS_REVIEW",
    )
    validation_messages: list[str] = Field(
        default_factory=list, description="Validation errors, warnings, or audit messages"
    )
    review_status: EntityReviewStatusEnum = Field(
        default=EntityReviewStatusEnum.PENDING,
        description="Human review status: PENDING, APPROVED, REJECTED, MODIFIED",
    )
    user_corrected_value: Optional[dict[str, Any]] = Field(
        default=None, description="Corrected or edited value provided by human reviewer"
    )
    start_char: Optional[int] = Field(default=None, ge=0, description="Start character offset")
    end_char: Optional[int] = Field(default=None, ge=0, description="End character offset")


class ExtractedEntityCreate(ExtractedEntityBase):
    """DTO for creating an extracted entity."""

    pass


class ExtractedEntityRead(ExtractedEntityBase):
    """DTO for returning an extracted entity."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ExtractionJobBase(BaseModel):
    """Base model for medical entity extraction job."""

    document_id: Optional[uuid.UUID] = Field(
        default=None, description="Optional associated medical document ID"
    )
    patient_id: Optional[uuid.UUID] = Field(
        default=None, description="Optional associated patient record ID"
    )
    extractor_type: ExtractorTypeEnum = Field(
        default=ExtractorTypeEnum.RULE_BASED, description="Extractor engine used"
    )
    status: ExtractionJobStatusEnum = Field(
        default=ExtractionJobStatusEnum.PENDING_REVIEW,
        description="Job staging review status",
    )
    overall_confidence: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Overall extraction confidence score"
    )
    total_entities_found: int = Field(default=0, ge=0, description="Total entities detected")


class ExtractEntitiesRequest(BaseModel):
    """Payload for initiating entity extraction."""

    text: Optional[str] = Field(
        default=None,
        description="Unstructured medical text to extract entities from. Required if document_id is omitted.",
    )
    document_id: Optional[uuid.UUID] = Field(
        default=None,
        description="ID of existing stored document to pull text from for extraction.",
    )
    patient_id: Optional[uuid.UUID] = Field(
        default=None,
        description="Optional patient ID to associate with the extraction job.",
    )
    extractor_type: ExtractorTypeEnum = Field(
        default=ExtractorTypeEnum.HYBRID,
        description="Extraction engine strategy: rule_based, ai_nlp, hybrid",
    )


class ExtractionJobRead(ExtractionJobBase):
    """Response DTO for an extraction job."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    raw_text: str
    reviewed_by_id: Optional[uuid.UUID] = None
    reviewed_at: Optional[datetime] = None
    review_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    entities: list[ExtractedEntityRead] = Field(default_factory=list)


class ExtractionJobPaginatedResponse(BaseModel):
    """Paginated response wrapper for extraction jobs."""

    items: list[ExtractionJobRead]
    total: int
    page: int
    size: int
    pages: int


class EntityReviewItem(BaseModel):
    """Human review input item for a single entity."""

    entity_id: uuid.UUID = Field(..., description="ID of entity being reviewed")
    review_status: EntityReviewStatusEnum = Field(
        ..., description="Decision: APPROVED, REJECTED, MODIFIED"
    )
    user_corrected_value: Optional[dict[str, Any]] = Field(
        default=None,
        description="User corrected normalized JSON dict (required if status is MODIFIED)",
    )


class ExtractionJobReviewRequest(BaseModel):
    """Payload for human reviewing an extraction job."""

    review_notes: Optional[str] = Field(
        default=None, description="Optional clinician review notes"
    )
    entity_reviews: list[EntityReviewItem] = Field(
        default_factory=list, description="List of individual entity review decisions"
    )


class ApplyApprovedEntitiesRequest(BaseModel):
    """Payload for applying human-approved entities to patient records."""

    target_patient_id: Optional[uuid.UUID] = Field(
        default=None,
        description="Target patient ID to write approved records to. Uses job patient_id if omitted.",
    )
    override_existing: bool = Field(
        default=False,
        description="If True, updates existing matching record fields instead of skipping",
    )


class ApplyApprovedEntitiesResult(BaseModel):
    """Result response after applying approved entities."""

    job_id: uuid.UUID
    patient_id: uuid.UUID
    applied_count: int
    details: dict[str, Any] = Field(
        default_factory=dict, description="Summary of applied records by category"
    )


class NormalizeEntityRequest(BaseModel):
    """Utility request to normalize & validate a raw entity string without creating a job."""

    entity_type: EntityTypeEnum
    raw_value: str


class NormalizeEntityResponse(BaseModel):
    """Utility response containing validation & normalization results."""

    entity_type: EntityTypeEnum
    raw_value: str
    normalized_value: Optional[dict[str, Any]]
    confidence_score: float
    validation_status: ValidationStatusEnum
    validation_messages: list[str]
