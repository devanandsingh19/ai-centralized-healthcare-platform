"""Pydantic DTO schemas for Chief Complaint."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ChiefComplaintBase(BaseModel):
    """Base attributes for ChiefComplaint DTO."""

    medical_record_id: Optional[uuid.UUID] = Field(None, description="Parent Medical Record ID")
    encounter_id: uuid.UUID = Field(..., description="Associated Encounter ID")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    complaint_text: str = Field(..., description="Chief complaint text")
    duration: Optional[str] = Field(None, max_length=50, description="Duration of complaint")
    onset: Optional[str] = Field(None, max_length=100, description="Onset description")
    severity: Optional[str] = Field(None, max_length=20, description="Severity: mild, moderate, severe, unbearable")


class ChiefComplaintCreate(ChiefComplaintBase):
    """Schema for creating a ChiefComplaint."""

    pass


class ChiefComplaintUpdate(BaseModel):
    """Schema for updating a ChiefComplaint."""

    complaint_text: Optional[str] = None
    duration: Optional[str] = Field(None, max_length=50)
    onset: Optional[str] = Field(None, max_length=100)
    severity: Optional[str] = Field(None, max_length=20)


class ChiefComplaintRead(ChiefComplaintBase):
    """Schema for reading ChiefComplaint details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
