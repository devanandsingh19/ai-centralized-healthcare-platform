"""Pydantic DTO schemas for ImagingStudy management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


ALLOWED_MODALITIES = {
    "x-ray",
    "ct",
    "mri",
    "ultrasound",
    "pet",
    "ecg",
    "cr",
    "dx",
    "mr",
    "us",
    "pt",
    "other",
}

ALLOWED_STUDY_STATUSES = {
    "scheduled",
    "in_progress",
    "completed",
    "cancelled",
    "archived",
}


class ImagingStudyBase(BaseModel):
    """Base attributes for ImagingStudy DTO."""

    study_instance_uid: str = Field(..., max_length=100, description="Unique DICOM/HL7 Study Instance UID")
    study_number: str = Field(..., max_length=50, description="Unique study tracking number")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    encounter_id: Optional[uuid.UUID] = Field(None, description="Associated Encounter ID")
    hospital_id: Optional[uuid.UUID] = Field(None, description="Hospital Organization ID")
    study_date: datetime = Field(..., description="Timestamp of study execution (Study Date)")
    modality: str = Field(..., max_length=30, description="Modality e.g. X-Ray, CT, MRI, Ultrasound, PET, ECG")
    body_part: str = Field(..., max_length=100, description="Body part examined e.g. Chest, Brain, Abdomen")
    ordering_doctor_id: Optional[uuid.UUID] = Field(None, description="Ordering Doctor User ID")
    radiologist_id: Optional[uuid.UUID] = Field(None, description="Radiologist User ID")
    accession_number: Optional[str] = Field(None, max_length=50, description="Accession ID")
    procedure_code: Optional[str] = Field(None, max_length=50, description="CPT/LOINC procedure code")
    procedure_name: Optional[str] = Field(None, max_length=255, description="Procedure name")
    number_of_series: int = Field(0, ge=0, description="Count of series in study")
    number_of_instances: int = Field(0, ge=0, description="Count of instances/slices in study")
    status: str = Field("completed", max_length=30, description="Status: scheduled, in_progress, completed, cancelled, archived")
    clinical_information: Optional[str] = Field(None, description="Clinical indication / history")

    @field_validator("modality")
    @classmethod
    def validate_modality(cls, v: str) -> str:
        s = v.lower().strip()
        if s not in ALLOWED_MODALITIES:
            raise ValueError(
                f"Invalid modality '{v}'. Allowed values: X-Ray, CT, MRI, Ultrasound, PET, ECG, CR, DX, MR, US, PT, OTHER"
            )
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        s = v.lower().strip()
        if s not in ALLOWED_STUDY_STATUSES:
            raise ValueError(
                f"Invalid status '{v}'. Allowed values: {', '.join(sorted(ALLOWED_STUDY_STATUSES))}"
            )
        return s


class ImagingStudyCreate(ImagingStudyBase):
    """Schema for creating an ImagingStudy."""

    pass


class ImagingStudyUpdate(BaseModel):
    """Schema for updating an ImagingStudy."""

    study_date: Optional[datetime] = None
    modality: Optional[str] = Field(None, max_length=30)
    body_part: Optional[str] = Field(None, max_length=100)
    ordering_doctor_id: Optional[uuid.UUID] = None
    radiologist_id: Optional[uuid.UUID] = None
    accession_number: Optional[str] = Field(None, max_length=50)
    procedure_code: Optional[str] = Field(None, max_length=50)
    procedure_name: Optional[str] = Field(None, max_length=255)
    number_of_series: Optional[int] = Field(None, ge=0)
    number_of_instances: Optional[int] = Field(None, ge=0)
    status: Optional[str] = Field(None, max_length=30)
    clinical_information: Optional[str] = None

    @field_validator("modality")
    @classmethod
    def validate_modality(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.lower().strip()
        if s not in ALLOWED_MODALITIES:
            raise ValueError(
                f"Invalid modality '{v}'. Allowed values: X-Ray, CT, MRI, Ultrasound, PET, ECG, CR, DX, MR, US, PT, OTHER"
            )
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.lower().strip()
        if s not in ALLOWED_STUDY_STATUSES:
            raise ValueError(
                f"Invalid status '{v}'. Allowed values: {', '.join(sorted(ALLOWED_STUDY_STATUSES))}"
            )
        return s


class ImagingStudyRead(ImagingStudyBase):
    """Schema for reading ImagingStudy details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class ImagingStudyPaginatedResponse(BaseModel):
    """Paginated response for ImagingStudy list."""

    items: list[ImagingStudyRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
