"""Pydantic DTO schemas for Medication Frequency management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class MedicationFrequencyBase(BaseModel):
    """Base attributes for MedicationFrequency DTO."""

    code: str = Field(..., max_length=50, description="Frequency code e.g. BID, TID")
    name: str = Field(..., max_length=100, description="Frequency display name e.g. Twice daily")
    abbreviation: Optional[str] = Field(None, max_length=20, description="Abbreviation e.g. BID")
    times_per_day: Optional[float] = Field(None, description="Occurrences per day e.g. 2.0")
    interval_hours: Optional[int] = Field(None, description="Interval hours e.g. 12")
    description: Optional[str] = Field(None, description="Frequency description")
    is_active: bool = Field(True, description="Whether frequency is active")


class MedicationFrequencyCreate(MedicationFrequencyBase):
    """Schema for creating a MedicationFrequency."""

    pass


class MedicationFrequencyUpdate(BaseModel):
    """Schema for updating a MedicationFrequency."""

    code: Optional[str] = Field(None, max_length=50)
    name: Optional[str] = Field(None, max_length=100)
    abbreviation: Optional[str] = Field(None, max_length=20)
    times_per_day: Optional[float] = None
    interval_hours: Optional[int] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class MedicationFrequencyRead(MedicationFrequencyBase):
    """Schema for reading MedicationFrequency details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
