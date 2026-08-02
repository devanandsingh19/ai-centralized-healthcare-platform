"""Pydantic DTO schemas for Appointment Type reference data."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AppointmentTypeBase(BaseModel):
    """Base attributes for AppointmentType DTO."""

    code: str = Field(..., max_length=50, description="Type code (consultation, follow_up, procedure, lab, imaging, vaccination, teleconsult)")
    name: str = Field(..., max_length=100, description="Type display name")
    duration_minutes: int = Field(30, description="Default duration in minutes")
    description: Optional[str] = Field(None, description="Detailed type description")
    is_active: bool = Field(True, description="Whether type is active")


class AppointmentTypeCreate(AppointmentTypeBase):
    """Schema for creating an AppointmentType."""

    pass


class AppointmentTypeUpdate(BaseModel):
    """Schema for updating an AppointmentType."""

    code: Optional[str] = Field(None, max_length=50)
    name: Optional[str] = Field(None, max_length=100)
    duration_minutes: Optional[int] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class AppointmentTypeRead(AppointmentTypeBase):
    """Schema for reading AppointmentType details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
