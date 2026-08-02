"""Pydantic DTO schemas for Prescription management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.core.prescription_item import PrescriptionItemCreate, PrescriptionItemRead


class PrescriptionBase(BaseModel):
    """Base attributes for Prescription DTO."""

    prescription_number: str = Field(..., max_length=50, description="Unique prescription number")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    encounter_id: Optional[uuid.UUID] = Field(None, description="Associated Encounter ID")
    doctor_id: Optional[uuid.UUID] = Field(None, description="Prescribing Doctor User ID")
    hospital_id: uuid.UUID = Field(..., description="Hospital Organization ID")
    prescribed_date: datetime = Field(default_factory=datetime.utcnow, description="Prescription date")
    status: str = Field("active", max_length=30, description="Status: draft, active, completed, cancelled, on_hold, expired")
    notes: Optional[str] = Field(None, description="Clinical prescription notes")
    cancellation_reason: Optional[str] = Field(None, description="Reason if cancelled")


class PrescriptionCreate(PrescriptionBase):
    """Schema for creating a Prescription with optional line items."""

    items: Optional[list[PrescriptionItemCreate]] = Field(default_factory=list, description="Prescribed medication items")


class PrescriptionUpdate(BaseModel):
    """Schema for updating a Prescription."""

    status: Optional[str] = Field(None, max_length=30)
    notes: Optional[str] = None
    cancellation_reason: Optional[str] = None


class PrescriptionRead(PrescriptionBase):
    """Schema for reading Prescription details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False

    items: list[PrescriptionItemRead] = Field(default_factory=list, description="Prescription line items")


class PrescriptionPaginatedResponse(BaseModel):
    """Paginated response for Prescription list."""

    items: list[PrescriptionRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
