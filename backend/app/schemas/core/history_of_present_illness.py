"""Pydantic DTO schemas for History of Present Illness (HPI)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class HistoryOfPresentIllnessBase(BaseModel):
    """Base attributes for HistoryOfPresentIllness DTO."""

    medical_record_id: Optional[uuid.UUID] = Field(None, description="Parent Medical Record ID")
    encounter_id: uuid.UUID = Field(..., description="Associated Encounter ID")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    description: str = Field(..., description="HPI narrative description")
    location: Optional[str] = Field(None, max_length=100, description="Anatomical location")
    quality: Optional[str] = Field(None, max_length=100, description="Pain/symptom quality")
    timing: Optional[str] = Field(None, max_length=100, description="Timing / pattern")
    modifying_factors: Optional[str] = Field(None, description="Aggravating / relieving factors")
    associated_symptoms: Optional[str] = Field(None, description="Associated symptoms")


class HistoryOfPresentIllnessCreate(HistoryOfPresentIllnessBase):
    """Schema for creating a HistoryOfPresentIllness."""

    pass


class HistoryOfPresentIllnessUpdate(BaseModel):
    """Schema for updating a HistoryOfPresentIllness."""

    description: Optional[str] = None
    location: Optional[str] = Field(None, max_length=100)
    quality: Optional[str] = Field(None, max_length=100)
    timing: Optional[str] = Field(None, max_length=100)
    modifying_factors: Optional[str] = None
    associated_symptoms: Optional[str] = None


class HistoryOfPresentIllnessRead(HistoryOfPresentIllnessBase):
    """Schema for reading HistoryOfPresentIllness details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
