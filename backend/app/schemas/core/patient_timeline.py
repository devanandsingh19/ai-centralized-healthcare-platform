"""
Pydantic DTO schemas for Patient Timeline Foundation.

Defines unified timeline event contracts, event types, filters, and paginated response models.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class TimelineEventType(str, Enum):
    """Supported healthcare event categories for patient timeline."""

    APPOINTMENT = "APPOINTMENT"
    ENCOUNTER = "ENCOUNTER"
    DIAGNOSIS = "DIAGNOSIS"
    MEDICAL_RECORD = "MEDICAL_RECORD"
    OBSERVATION = "OBSERVATION"
    ALLERGY = "ALLERGY"
    IMMUNIZATION = "IMMUNIZATION"
    PRESCRIPTION = "PRESCRIPTION"
    LAB_ORDER = "LAB_ORDER"
    LAB_RESULT = "LAB_RESULT"
    MEDICATION_ADMINISTRATION = "MEDICATION_ADMINISTRATION"
    MEDICAL_DOCUMENT = "MEDICAL_DOCUMENT"
    IMAGING_STUDY = "IMAGING_STUDY"
    HOSPITAL_VISIT = "HOSPITAL_VISIT"
    PATIENT_RECORD = "PATIENT_RECORD"
    MERGE_EVENT = "MERGE_EVENT"
    INSURANCE_UPDATE = "INSURANCE_UPDATE"
    EMERGENCY_CONTACT_UPDATE = "EMERGENCY_CONTACT_UPDATE"
    DOCUMENT_UPLOAD = "DOCUMENT_UPLOAD"
    OCR_COMPLETION = "OCR_COMPLETION"
    EXTRACTED_DIAGNOSIS = "EXTRACTED_DIAGNOSIS"
    EXTRACTED_MEDICATION = "EXTRACTED_MEDICATION"
    EXTRACTED_LAB_RESULT = "EXTRACTED_LAB_RESULT"
    DOCUMENT_REVIEW = "DOCUMENT_REVIEW"


class TimelineSortOrder(str, Enum):
    """Chronological sorting order options."""

    ASC = "asc"
    DESC = "desc"


class TimelineEvent(BaseModel):
    """Generic unified patient timeline event payload."""

    model_config = ConfigDict(from_attributes=True)

    event_id: str = Field(..., description="Unique event identifier")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    event_type: TimelineEventType = Field(..., description="Event category type")
    title: str = Field(..., min_length=1, max_length=200, description="Event title or summary")
    description: Optional[str] = Field(None, description="Detailed event description")
    timestamp: datetime = Field(..., description="Occurrence or scheduled event timestamp")
    status: Optional[str] = Field(None, max_length=50, description="Status e.g. scheduled, completed, active, final")
    source_module: str = Field(..., max_length=50, description="Originating domain module name")
    source_record_id: Optional[str] = Field(None, description="ID of source entity in originating module")
    metadata: Optional[dict[str, Any]] = Field(default_factory=dict, description="Module-specific contextual payload")


class TimelineFilter(BaseModel):
    """Query filter parameters for retrieving patient timeline events."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    event_types: Optional[list[TimelineEventType]] = Field(None, description="Filter by event types")
    start_date: Optional[datetime] = Field(None, description="Filter events starting at or after timestamp")
    end_date: Optional[datetime] = Field(None, description="Filter events ending at or before timestamp")
    source_modules: Optional[list[str]] = Field(None, description="Filter by source module names")
    hospital_id: Optional[uuid.UUID] = Field(None, description="Filter by Hospital / Organization ID")
    doctor_id: Optional[uuid.UUID] = Field(None, description="Filter by Doctor / Practitioner User ID")
    hospital: Optional[str] = Field(None, max_length=100, description="Filter by Hospital name or ID string")
    doctor: Optional[str] = Field(None, max_length=100, description="Filter by Doctor name or ID string")
    category: Optional[str] = Field(None, max_length=100, description="Filter by category name or type")
    search_query: Optional[str] = Field(None, max_length=100, description="Keyword filter matching title/description")
    sort_order: TimelineSortOrder = Field(TimelineSortOrder.DESC, description="Chronological sort order: 'desc' (newest first) or 'asc'")
    page: int = Field(1, ge=1, description="Page index (1-based)")
    page_size: int = Field(20, ge=1, le=100, description="Page size limit")


class PatientTimelineResponse(BaseModel):
    """Paginated response containing chronologically ordered patient timeline events."""

    patient_id: uuid.UUID
    total_events: int = Field(..., ge=0, description="Total matching events across all providers")
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1)
    total_pages: int = Field(..., ge=0)
    events: list[TimelineEvent] = Field(default_factory=list, description="Chronologically sorted timeline events")
