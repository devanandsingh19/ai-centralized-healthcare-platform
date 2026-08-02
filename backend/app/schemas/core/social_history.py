"""Pydantic DTO schemas for Social History."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class SocialHistoryBase(BaseModel):
    """Base attributes for SocialHistory DTO."""

    medical_record_id: Optional[uuid.UUID] = Field(None, description="Parent Medical Record ID")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    tobacco_use: Optional[str] = Field(None, max_length=50, description="Tobacco status: never, former, current_daily, current_occasional")
    alcohol_use: Optional[str] = Field(None, max_length=50, description="Alcohol status: none, social, moderate, heavy")
    substance_use: Optional[str] = Field(None, max_length=100, description="Substance use description")
    occupation: Optional[str] = Field(None, max_length=100, description="Patient occupation")
    diet_description: Optional[str] = Field(None, description="Diet details")
    exercise_frequency: Optional[str] = Field(None, max_length=50, description="Exercise frequency")
    living_situation: Optional[str] = Field(None, max_length=100, description="Living situation")
    notes: Optional[str] = Field(None, description="Additional notes")


class SocialHistoryCreate(SocialHistoryBase):
    """Schema for creating a SocialHistory."""

    pass


class SocialHistoryUpdate(BaseModel):
    """Schema for updating a SocialHistory."""

    tobacco_use: Optional[str] = Field(None, max_length=50)
    alcohol_use: Optional[str] = Field(None, max_length=50)
    substance_use: Optional[str] = Field(None, max_length=100)
    occupation: Optional[str] = Field(None, max_length=100)
    diet_description: Optional[str] = None
    exercise_frequency: Optional[str] = Field(None, max_length=50)
    living_situation: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = None


class SocialHistoryRead(SocialHistoryBase):
    """Schema for reading SocialHistory details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
