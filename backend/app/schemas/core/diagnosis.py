"""Pydantic DTO schemas for Diagnosis management."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.core.diagnosis_category import DiagnosisCategoryRead


class DiagnosisBase(BaseModel):
    """Base attributes for Diagnosis DTO."""

    encounter_id: uuid.UUID = Field(..., description="Associated Encounter ID")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    doctor_id: Optional[uuid.UUID] = Field(None, description="Treating Doctor User ID")
    category_id: Optional[uuid.UUID] = Field(None, description="Diagnosis Category ID")
    icd10_code: str = Field(..., max_length=20, description="ICD-10 classification code")
    icd10_description: str = Field(..., max_length=500, description="ICD-10 official description")
    snomed_code: Optional[str] = Field(None, max_length=20, description="SNOMED CT code")
    diagnosis_type: str = Field(
        "primary",
        max_length=20,
        description="Diagnosis type: primary, secondary, admitting, discharge, differential",
    )
    severity: Optional[str] = Field(None, max_length=20, description="Severity: mild, moderate, severe, critical")
    clinical_status: str = Field(
        "active",
        max_length=20,
        description="Clinical status: active, recurrence, relapse, inactive, remission, resolved",
    )
    is_chronic: bool = Field(False, description="Whether condition is chronic")
    diagnosis_date: Optional[date] = Field(None, description="Date of diagnosis")
    onset_date: Optional[date] = Field(None, description="Date of symptom onset")
    resolution_date: Optional[date] = Field(None, description="Date condition resolved")
    notes: Optional[str] = Field(None, description="Clinical diagnosis notes")


class DiagnosisCreate(DiagnosisBase):
    """Schema for creating a Diagnosis."""

    pass


class DiagnosisUpdate(BaseModel):
    """Schema for updating a Diagnosis."""

    doctor_id: Optional[uuid.UUID] = None
    category_id: Optional[uuid.UUID] = None
    icd10_code: Optional[str] = Field(None, max_length=20)
    icd10_description: Optional[str] = Field(None, max_length=500)
    snomed_code: Optional[str] = Field(None, max_length=20)
    diagnosis_type: Optional[str] = Field(None, max_length=20)
    severity: Optional[str] = Field(None, max_length=20)
    clinical_status: Optional[str] = Field(None, max_length=20)
    is_chronic: Optional[bool] = None
    diagnosis_date: Optional[date] = None
    onset_date: Optional[date] = None
    resolution_date: Optional[date] = None
    notes: Optional[str] = None


class DiagnosisRead(DiagnosisBase):
    """Schema for reading Diagnosis details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False

    category: Optional[DiagnosisCategoryRead] = None


class DiagnosisPaginatedResponse(BaseModel):
    """Paginated list response for Diagnoses."""

    items: list[DiagnosisRead]
    total: int = Field(..., description="Total count of matching diagnoses")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Page size limit")
    total_pages: int = Field(..., description="Total number of pages")
