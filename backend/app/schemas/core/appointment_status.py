"""Pydantic DTO schemas for Appointment Status reference data."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AppointmentStatusBase(BaseModel):
    """Base attributes for AppointmentStatus DTO."""

    code: str = Field(..., max_length=50, description="Status code (scheduled, confirmed, checked_in, in_progress, completed, cancelled, no_show, rescheduled)")
    name: str = Field(..., max_length=100, description="Status display name")
    description: Optional[str] = Field(None, description="Status description")
    is_terminal: bool = Field(False, description="Whether status is terminal")


class AppointmentStatusCreate(AppointmentStatusBase):
    """Schema for creating an AppointmentStatus."""

    pass


class AppointmentStatusUpdate(BaseModel):
    """Schema for updating an AppointmentStatus."""

    code: Optional[str] = Field(None, max_length=50)
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    is_terminal: Optional[bool] = None


class AppointmentStatusRead(AppointmentStatusBase):
    """Schema for reading AppointmentStatus details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
