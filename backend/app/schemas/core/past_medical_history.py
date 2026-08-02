"""Pydantic DTO schemas for Past Medical History."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PastMedicalHistoryBase(BaseModel):
    """Base attributes for PastMedicalHistory DTO."""

    medical_record_id: Optional[uuid.UUID] = Field(None, description="Parent Medical Record ID")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    condition_name: str = Field(..., max_length=200, description="Condition or diagnosis name")
    icd10_code: Optional[str] = Field(None, max_length=20, description="ICD-10 code")
    snomed_code: Optional[str] = Field(None, max_length=20, description="SNOMED CT code")
    diagnosis_date: Optional[date] = Field(None, description="Diagnosis date")
    status: str = Field("active", max_length=20, description="Status: active, resolved, inactive, recurrent")
    notes: Optional[str] = Field(None, description="Additional notes")


class PastMedicalHistoryCreate(PastMedicalHistoryBase):
    """Schema for creating a PastMedicalHistory."""

    pass


class PastMedicalHistoryUpdate(BaseModel):
    """Schema for updating a PastMedicalHistory."""

    condition_name: Optional[str] = Field(None, max_length=200)
    icd10_code: Optional[str] = Field(None, max_length=20)
    snomed_code: Optional[str] = Field(None, max_length=20)
    diagnosis_date: Optional[date] = None
    status: Optional[str] = Field(None, max_length=20)
    notes: Optional[str] = None


class PastMedicalHistoryRead(PastMedicalHistoryBase):
    """Schema for reading PastMedicalHistory details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
