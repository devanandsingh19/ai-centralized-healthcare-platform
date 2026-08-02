"""Pydantic DTO schemas for Visit management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.core.visit_type import VisitTypeRead


class VisitBase(BaseModel):
    """Base attributes for Visit DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    hospital_id: uuid.UUID = Field(..., description="Hospital Organization ID")
    visit_type_id: Optional[uuid.UUID] = Field(None, description="Optional Visit Type ID")
    visit_number: Optional[str] = Field(None, max_length=50, description="Visit identifier number")
    start_date: datetime = Field(..., description="Visit start timestamp")
    end_date: Optional[datetime] = Field(None, description="Visit end timestamp")
    reason_for_visit: Optional[str] = Field(None, description="Reason for visit")
    status: str = Field("planned", max_length=50, description="Status of visit")


class VisitCreate(VisitBase):
    """Schema for creating a Visit."""

    pass


class VisitUpdate(BaseModel):
    """Schema for updating a Visit."""

    visit_type_id: Optional[uuid.UUID] = None
    visit_number: Optional[str] = Field(None, max_length=50)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    reason_for_visit: Optional[str] = None
    status: Optional[str] = Field(None, max_length=50)


class VisitRead(VisitBase):
    """Schema for reading Visit details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False

    visit_type: Optional[VisitTypeRead] = None
