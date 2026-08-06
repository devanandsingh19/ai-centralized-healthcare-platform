"""Pydantic DTO schemas for Medical Document Classification."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class DocumentCategoryEnum(str, Enum):
    """Supported medical document classification categories."""

    PRESCRIPTION = "prescription"
    LAB_REPORT = "lab_report"
    DISCHARGE_SUMMARY = "discharge_summary"
    REFERRAL_LETTER = "referral_letter"
    RADIOLOGY_REPORT = "radiology_report"
    CLINICAL_NOTE = "clinical_note"
    INSURANCE_DOCUMENT = "insurance_document"
    UNKNOWN = "unknown"


class ClassifierEngineType(str, Enum):
    """Supported document classifier backend engines."""

    RULE_BASED = "rule_based"
    AI_CLASSIFIER = "ai_classifier"
    HYBRID = "hybrid"


class ExtractedHeaderMetadata(BaseModel):
    """Extracted document header metadata attributes."""

    document_title: Optional[str] = Field(None, description="Extracted or inferred document header title")
    document_date: Optional[str] = Field(None, description="Extracted document date string (YYYY-MM-DD)")
    facility_name: Optional[str] = Field(None, description="Extracted hospital or clinic facility name")
    author_name: Optional[str] = Field(None, description="Extracted author, physician, or practitioner name")
    patient_identifier: Optional[str] = Field(None, description="Extracted patient name or MRN reference")
    language: str = Field("en", description="Detected language code")


class RuleMatchDetail(BaseModel):
    """Breakdown of pattern/keyword matches contributing to classification score."""

    category: DocumentCategoryEnum = Field(..., description="Category for match rule")
    matched_terms: list[str] = Field(default_factory=list, description="Keywords or regex patterns matched")
    score_contribution: float = Field(0.0, ge=0.0, description="Calculated weighted score for rule")


class ClassificationResult(BaseModel):
    """Unified result contract for medical document classification."""

    model_config = ConfigDict(from_attributes=True)

    classified_category: DocumentCategoryEnum = Field(..., description="Target category prediction")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Confidence rating (0.0 to 1.0)")
    classifier_used: str = Field("rule_based", description="Classifier backend engine name")
    extracted_metadata: ExtractedHeaderMetadata = Field(default_factory=ExtractedHeaderMetadata, description="Extracted header metadata")
    rule_matches: list[RuleMatchDetail] = Field(default_factory=list, description="Rule match diagnostics")
    processing_time_seconds: float = Field(0.0, ge=0.0, description="Execution duration in seconds")


class ClassifyDocumentRequest(BaseModel):
    """Request payload for classifying document text or document reference."""

    text: Optional[str] = Field(None, description="Raw document text string or OCR output text")
    document_id: Optional[uuid.UUID] = Field(None, description="Optional linked core medical document ID")
    job_id: Optional[str] = Field(None, description="Optional linked OCR job ID")
    classifier: ClassifierEngineType = Field(ClassifierEngineType.RULE_BASED, description="Classifier engine selection")


class ClassificationHistoryRead(BaseModel):
    """DTO for reading database classification audit history records."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    document_id: Optional[uuid.UUID] = None
    job_id: Optional[str] = None
    classified_category: DocumentCategoryEnum
    confidence_score: float
    classifier_used: str
    extracted_metadata: Optional[dict[str, Any]] = None
    rule_matches: Optional[dict[str, Any]] = None
    created_at: datetime
