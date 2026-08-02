"""Pydantic DTO schemas for Family History."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class FamilyHistoryBase(BaseModel):
    """Base attributes for FamilyHistory DTO."""

    medical_record_id: Optional[uuid.UUID] = Field(None, description="Parent Medical Record ID")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    relationship: str = Field(..., max_length=50, description="Relative relationship (e.g. father, mother, sibling)")
    condition_name: str = Field(..., max_length=200, description="Medical condition name")
    icd10_code: Optional[str] = Field(None, max_length=20, description="ICD-10 code")
    age_at_onset: Optional[int] = Field(None, description="Age at condition onset")
    is_deceased: bool = Field(False, description="Whether relative is deceased")
    cause_of_death: Optional[str] = Field(None, max_length=200, description="Cause of death")
    notes: Optional[str] = Field(None, description="Additional notes")


class FamilyHistoryCreate(FamilyHistoryBase):
    """Schema for creating a FamilyHistory."""

    pass


class FamilyHistoryUpdate(BaseModel):
    """Schema for updating a FamilyHistory."""

    relationship: Optional[str] = Field(None, max_length=50)
    condition_name: Optional[str] = Field(None, max_length=200)
    icd10_code: Optional[str] = Field(None, max_length=20)
    age_at_onset: Optional[int] = None
    is_deceased: Optional[bool] = None
    cause_of_death: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = None


class FamilyHistoryRead(FamilyHistoryBase):
    """Schema for reading FamilyHistory details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
