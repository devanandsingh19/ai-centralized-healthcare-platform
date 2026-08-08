"""
Pydantic Schemas for Structured Medical Data Extraction.

Defines DTOs for converting OCR outputs into structured domain records across 7 healthcare schemas:
Patient, Encounter, Diagnosis, Medication, Lab Result, Observation, Medical Document.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.ai.structured_extraction import (
    MissingFieldSeverityEnum,
    StructuredJobStatusEnum,
    StructuredRecordReviewStatusEnum,
    TargetEntityTypeEnum,
)


class StructuredPatientData(BaseModel):
    """Mapped Patient domain record."""

    first_name: Optional[str] = Field(default=None, description="Patient first name")
    middle_name: Optional[str] = Field(default=None, description="Patient middle name")
    last_name: Optional[str] = Field(default=None, description="Patient last name")
    date_of_birth: Optional[str] = Field(default=None, description="Date of birth (YYYY-MM-DD)")
    gender: Optional[str] = Field(default=None, description="Gender (male, female, other, unknown)")
    mrn: Optional[str] = Field(default=None, description="Medical Record Number")
    hospital_name: Optional[str] = Field(default=None, description="Associated hospital/facility name")
    blood_group: Optional[str] = Field(default=None, description="Blood group")


class StructuredEncounterData(BaseModel):
    """Mapped Encounter domain record."""

    encounter_type: Optional[str] = Field(default=None, description="Encounter class/type e.g. outpatient, inpatient, emergency")
    status: Optional[str] = Field(default="completed", description="Status of encounter")
    start_time: Optional[str] = Field(default=None, description="Encounter start timestamp (ISO-8601)")
    end_time: Optional[str] = Field(default=None, description="Encounter end timestamp (ISO-8601)")
    reason: Optional[str] = Field(default=None, description="Reason for visit or chief complaint")
    location: Optional[str] = Field(default=None, description="Facility department or clinic location")
    provider_name: Optional[str] = Field(default=None, description="Attending provider/doctor name")


class StructuredDiagnosisData(BaseModel):
    """Mapped Diagnosis domain record."""

    diagnosis_text: str = Field(..., description="Clinical diagnosis description")
    icd10_code: Optional[str] = Field(default=None, description="Standard ICD-10 diagnostic code")
    category: Optional[str] = Field(default="encounter_diagnosis", description="Diagnosis category e.g. primary, secondary")
    clinical_status: Optional[str] = Field(default="active", description="Clinical status: active, resolved, recurrence")
    onset_date: Optional[str] = Field(default=None, description="Onset or recorded date (YYYY-MM-DD)")


class StructuredMedicationData(BaseModel):
    """Mapped Medication / Prescription domain record."""

    drug_name: str = Field(..., description="Medication or drug name")
    dosage: Optional[str] = Field(default=None, description="Medication strength/dose e.g. 500mg")
    frequency: Optional[str] = Field(default=None, description="Frequency e.g. twice daily, BID")
    route: Optional[str] = Field(default=None, description="Administration route e.g. oral, IV")
    prescribed_date: Optional[str] = Field(default=None, description="Date prescribed (YYYY-MM-DD)")
    status: Optional[str] = Field(default="active", description="Prescription status e.g. active, stopped")


class StructuredLabResultData(BaseModel):
    """Mapped Laboratory Result domain record."""

    test_name: str = Field(..., description="Name of laboratory test e.g. HbA1c, WBC, Glucose")
    result_value: Optional[float] = Field(default=None, description="Numeric result value")
    unit: Optional[str] = Field(default=None, description="Result unit of measure e.g. mg/dL, %")
    reference_range: Optional[str] = Field(default=None, description="Standard reference range e.g. 70-99 mg/dL")
    abnormal_flag: Optional[str] = Field(default=None, description="Interpretation flag: normal, high, low, critical")
    test_date: Optional[str] = Field(default=None, description="Date lab test was performed")


class StructuredObservationData(BaseModel):
    """Mapped Clinical Observation / Vital Signs domain record."""

    observation_type: str = Field(..., description="Observation vital sign category e.g. blood_pressure, heart_rate, temperature, spo2")
    value: Optional[float] = Field(default=None, description="Numeric observation value")
    unit: Optional[str] = Field(default=None, description="Unit e.g. bpm, mmHg, F, %")
    systolic: Optional[int] = Field(default=None, description="Systolic blood pressure if BP observation")
    diastolic: Optional[int] = Field(default=None, description="Diastolic blood pressure if BP observation")
    measured_at: Optional[str] = Field(default=None, description="Measurement timestamp (ISO-8601)")


class StructuredDocumentData(BaseModel):
    """Mapped Medical Document metadata domain record."""

    title: str = Field(..., description="Document title")
    document_type: Optional[str] = Field(default="clinical_note", description="Category e.g. discharge_summary, lab_report, prescription")
    facility_name: Optional[str] = Field(default=None, description="Healthcare organization or hospital name")
    author_name: Optional[str] = Field(default=None, description="Author or physician name")
    document_date: Optional[str] = Field(default=None, description="Document date (YYYY-MM-DD)")
    summary: Optional[str] = Field(default=None, description="Clinical summary text")


class MissingFieldReport(BaseModel):
    """Report of missing mandatory or recommended clinical attributes."""

    field_name: str = Field(..., description="Missing field name")
    target_entity: TargetEntityTypeEnum = Field(..., description="Target healthcare entity category")
    severity: MissingFieldSeverityEnum = Field(..., description="Severity level: CRITICAL, WARNING, INFO")
    message: str = Field(..., description="Explanation of missing attribute impact")
    suggested_action: Optional[str] = Field(default=None, description="Action for clinician reviewer")


class ExtractStructuredDataRequest(BaseModel):
    """Request payload to perform structured medical data extraction."""

    ocr_text: Optional[str] = Field(
        default=None,
        description="Raw text string or OCR output text. Required if document_id is omitted.",
    )
    document_id: Optional[uuid.UUID] = Field(
        default=None,
        description="ID of existing stored document to pull text from for extraction.",
    )
    patient_id: Optional[uuid.UUID] = Field(
        default=None,
        description="Optional patient ID to associate with extraction job.",
    )
    ocr_job_id: Optional[str] = Field(
        default=None,
        description="Optional OCR background job reference ID.",
    )


class StructuredExtractionRecordBase(BaseModel):
    """Base schema for mapped domain record."""

    target_entity_type: TargetEntityTypeEnum
    mapped_data: dict[str, Any]
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    validation_status: str = Field(default="NEEDS_REVIEW")
    validation_messages: list[str] = Field(default_factory=list)
    missing_fields: list[dict[str, Any]] = Field(default_factory=list)
    review_status: StructuredRecordReviewStatusEnum = Field(default=StructuredRecordReviewStatusEnum.PENDING)
    user_override_data: Optional[dict[str, Any]] = None


class StructuredExtractionRecordRead(StructuredExtractionRecordBase):
    """Read schema for mapped domain record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class StructuredExtractionJobBase(BaseModel):
    """Base schema for structured extraction job."""

    document_id: Optional[uuid.UUID] = None
    patient_id: Optional[uuid.UUID] = None
    ocr_job_id: Optional[str] = None
    overall_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    status: StructuredJobStatusEnum = Field(default=StructuredJobStatusEnum.PENDING_REVIEW)
    total_records_mapped: int = Field(default=0, ge=0)


class StructuredExtractionJobRead(StructuredExtractionJobBase):
    """Response DTO for structured extraction job."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    raw_text: str
    missing_fields_summary: list[dict[str, Any]] = Field(default_factory=list)
    reviewed_by_id: Optional[uuid.UUID] = None
    reviewed_at: Optional[datetime] = None
    review_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    records: list[StructuredExtractionRecordRead] = Field(default_factory=list)


class StructuredExtractionPaginatedResponse(BaseModel):
    """Paginated response for structured extraction jobs."""

    items: list[StructuredExtractionJobRead]
    total: int
    page: int
    size: int
    pages: int


class StructuredExtractionReviewItem(BaseModel):
    """Clinician review input for a single mapped record."""

    record_id: uuid.UUID = Field(..., description="ID of mapped record being reviewed")
    review_status: StructuredRecordReviewStatusEnum = Field(..., description="Decision: APPROVED, REJECTED, MODIFIED")
    user_override_data: Optional[dict[str, Any]] = Field(
        default=None, description="Clinician corrected/overridden mapped data"
    )


class StructuredExtractionReviewRequest(BaseModel):
    """Payload for clinician reviewing a structured extraction job."""

    review_notes: Optional[str] = Field(default=None, description="Clinician review notes")
    record_reviews: list[StructuredExtractionReviewItem] = Field(
        default_factory=list, description="List of individual record review decisions"
    )


class ApplyStructuredDataRequest(BaseModel):
    """Payload for applying approved structured records to operational patient database."""

    target_patient_id: Optional[uuid.UUID] = Field(
        default=None, description="Target patient ID to write approved records to"
    )
    override_existing: bool = Field(
        default=False, description="If True, updates existing records"
    )


class ApplyStructuredDataResult(BaseModel):
    """Result response after applying approved structured records."""

    job_id: uuid.UUID
    patient_id: uuid.UUID
    applied_count: int
    details: dict[str, Any] = Field(default_factory=dict)
