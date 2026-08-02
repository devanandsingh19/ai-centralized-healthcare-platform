"""Pydantic DTO schemas for Medical Record container."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class MedicalRecordBase(BaseModel):
    """Base attributes for MedicalRecord DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    encounter_id: Optional[uuid.UUID] = Field(None, description="Associated Encounter ID")
    hospital_id: uuid.UUID = Field(..., description="Hospital Organization ID")
    record_number: Optional[str] = Field(None, max_length=50, description="Medical Record sequence number")
    record_date: datetime = Field(default_factory=datetime.utcnow, description="Record timestamp")
    status: str = Field("active", max_length=20, description="Status: draft, active, finalized, amended, archived")
    summary: Optional[str] = Field(None, description="Record overview summary")


class MedicalRecordCreate(MedicalRecordBase):
    """Schema for creating a MedicalRecord."""

    pass


class MedicalRecordUpdate(BaseModel):
    """Schema for updating a MedicalRecord."""

    encounter_id: Optional[uuid.UUID] = None
    record_number: Optional[str] = Field(None, max_length=50)
    record_date: Optional[datetime] = None
    status: Optional[str] = Field(None, max_length=20)
    summary: Optional[str] = None


class MedicalRecordRead(MedicalRecordBase):
    """Schema for reading MedicalRecord details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class MedicalRecordPaginatedResponse(BaseModel):
    """Paginated list response for Medical Records."""

    items: list[MedicalRecordRead]
    total: int = Field(..., description="Total count of matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Page size limit")
    total_pages: int = Field(..., description="Total number of pages")
