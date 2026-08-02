"""Pydantic DTO schemas for Assessment."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AssessmentBase(BaseModel):
    """Base attributes for Assessment DTO."""

    medical_record_id: Optional[uuid.UUID] = Field(None, description="Parent Medical Record ID")
    encounter_id: uuid.UUID = Field(..., description="Associated Encounter ID")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    author_id: Optional[uuid.UUID] = Field(None, description="Author User ID")
    diagnosis_summary: str = Field(..., description="Diagnosis / assessment summary")
    icd10_code: Optional[str] = Field(None, max_length=20, description="ICD-10 code")
    clinical_impression: Optional[str] = Field(None, description="Clinical evaluation impression")
    severity: Optional[str] = Field(None, max_length=20, description="Severity: mild, moderate, severe, critical")
    status: str = Field("active", max_length=20, description="Status: active, resolved, rule_out, provisional")


class AssessmentCreate(AssessmentBase):
    """Schema for creating an Assessment."""

    pass


class AssessmentUpdate(BaseModel):
    """Schema for updating an Assessment."""

    diagnosis_summary: Optional[str] = None
    icd10_code: Optional[str] = Field(None, max_length=20)
    clinical_impression: Optional[str] = None
    severity: Optional[str] = Field(None, max_length=20)
    status: Optional[str] = Field(None, max_length=20)


class AssessmentRead(AssessmentBase):
    """Schema for reading Assessment details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
