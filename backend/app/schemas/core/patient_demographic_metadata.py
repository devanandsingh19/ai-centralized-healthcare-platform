"""Pydantic DTO schemas for Patient Demographic Metadata."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class PatientDemographicMetadataBase(BaseModel):
    """Base attributes for Patient Demographic Metadata DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    ethnicity: Optional[str] = Field(None, max_length=100)
    race: Optional[str] = Field(None, max_length=100)
    religion: Optional[str] = Field(None, max_length=100)
    occupation: Optional[str] = Field(None, max_length=150)
    employment_status: Optional[str] = Field(None, max_length=50)
    education_level: Optional[str] = Field(None, max_length=100)
    extra_metadata: Optional[dict[str, Any]] = None


class PatientDemographicMetadataCreate(PatientDemographicMetadataBase):
    """Schema for creating Patient Demographic Metadata."""

    pass


class PatientDemographicMetadataRead(PatientDemographicMetadataBase):
    """Schema for reading Patient Demographic Metadata details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
