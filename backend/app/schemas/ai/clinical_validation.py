"""
Pydantic Schemas for AI-Assisted Clinical Validation.

Defines DTOs for requesting clinical data validation, auditing reports, anomaly issue breakdowns,
confidence score calculation, manual review flagging, and clinician issue resolutions.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.ai.clinical_validation import (
    AnomalyTypeEnum,
    IssueResolutionStatusEnum,
    IssueSeverityEnum,
    ValidationOverallStatusEnum,
)


class ValidateDataPayloadRequest(BaseModel):
    """Payload to request AI-assisted validation on arbitrary medical data."""

    data: dict[str, Any] = Field(..., description="Healthcare record or entity payload dict to validate")
    target_type: str = Field(default="RAW_TEXT", description="Validated target entity category: ENTITY_JOB, STRUCTURED_JOB, DOCUMENT, RAW_TEXT")
    target_id: Optional[uuid.UUID] = Field(default=None, description="Optional target reference ID")


class ValidationIssueItemBase(BaseModel):
    """Base schema for an individual validation issue."""

    anomaly_type: AnomalyTypeEnum = Field(..., description="Anomaly category: IMPOSSIBLE_VALUE, MISSING_VALUE, INVALID_DATE, DUPLICATE_FIELD, CONFLICTING_VALUES")
    severity: IssueSeverityEnum = Field(default=IssueSeverityEnum.MEDIUM, description="Severity: HIGH, MEDIUM, LOW")
    field_name: str = Field(..., description="Affected field name")
    raw_value: Optional[str] = Field(default=None, description="Raw extracted snippet")
    normalized_value: Optional[dict[str, Any]] = Field(default=None, description="Normalized representation")
    message: str = Field(..., description="Explanation of validation finding")
    suggested_action: Optional[str] = Field(default=None, description="Clinician remediation suggestion")
    is_flagged_for_review: bool = Field(default=True, description="Indicates if item requires clinician review")
    resolution_status: IssueResolutionStatusEnum = Field(default=IssueResolutionStatusEnum.UNRESOLVED)


class ValidationIssueItemRead(ValidationIssueItemBase):
    """Read DTO for validation issue."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    report_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ClinicalValidationReportBase(BaseModel):
    """Base schema for clinical validation report."""

    target_type: str = Field(default="RAW_TEXT")
    target_id: Optional[uuid.UUID] = None
    overall_quality_score: float = Field(default=1.0, ge=0.0, le=1.0, description="Overall quality score")
    confidence_score: float = Field(default=1.0, ge=0.0, le=1.0, description="Refined confidence score after anomaly deductions")
    validation_status: ValidationOverallStatusEnum = Field(default=ValidationOverallStatusEnum.PASSED)
    review_required: bool = Field(default=False, description="Flag indicating clinician manual review required")
    total_issues_count: int = Field(default=0, ge=0)
    impossible_values_count: int = Field(default=0, ge=0)
    missing_values_count: int = Field(default=0, ge=0)
    invalid_dates_count: int = Field(default=0, ge=0)
    duplicate_fields_count: int = Field(default=0, ge=0)
    conflicting_values_count: int = Field(default=0, ge=0)
    summary_notes: Optional[str] = None


class ClinicalValidationReportRead(ClinicalValidationReportBase):
    """Response DTO for clinical validation report."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    reviewed_by_id: Optional[uuid.UUID] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    issues: list[ValidationIssueItemRead] = Field(default_factory=list)


class ValidationReportPaginatedResponse(BaseModel):
    """Paginated response for clinical validation reports."""

    items: list[ClinicalValidationReportRead]
    total: int
    page: int
    size: int
    pages: int


class ResolveValidationIssueItem(BaseModel):
    """Clinician resolution decision for a single validation issue."""

    issue_id: uuid.UUID = Field(..., description="ID of validation issue")
    resolution_status: IssueResolutionStatusEnum = Field(..., description="Decision: APPROVED, CORRECTED, DISMISSED")
    user_override_value: Optional[dict[str, Any]] = Field(default=None, description="Corrected value if applicable")


class ResolveValidationReportRequest(BaseModel):
    """Payload for resolving a clinical validation report."""

    review_notes: Optional[str] = Field(default=None, description="Clinician review notes")
    issue_resolutions: list[ResolveValidationIssueItem] = Field(default_factory=list, description="List of issue resolutions")
