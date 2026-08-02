"""Pydantic DTO schemas for Observation Reference Range benchmark data."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ObservationReferenceRangeBase(BaseModel):
    """Base attributes for ObservationReferenceRange DTO."""

    observation_code: str = Field(..., max_length=50, description="LOINC or custom code")
    observation_name: str = Field(..., max_length=200, description="Observation display name")
    unit: Optional[str] = Field(None, max_length=50, description="Measurement unit")
    low_val: Optional[float] = Field(None, description="Lower normal threshold")
    high_val: Optional[float] = Field(None, description="Upper normal threshold")
    critical_low_val: Optional[float] = Field(None, description="Critical lower threshold")
    critical_high_val: Optional[float] = Field(None, description="Critical upper threshold")
    gender: Optional[str] = Field("all", max_length=20, description="Gender applicability: male, female, other, all")
    age_min: Optional[int] = Field(None, description="Minimum age in years")
    age_max: Optional[int] = Field(None, description="Maximum age in years")
    range_text: Optional[str] = Field(None, max_length=200, description="Human readable range text")


class ObservationReferenceRangeCreate(ObservationReferenceRangeBase):
    """Schema for creating an ObservationReferenceRange."""

    pass


class ObservationReferenceRangeUpdate(BaseModel):
    """Schema for updating an ObservationReferenceRange."""

    observation_code: Optional[str] = Field(None, max_length=50)
    observation_name: Optional[str] = Field(None, max_length=200)
    unit: Optional[str] = Field(None, max_length=50)
    low_val: Optional[float] = None
    high_val: Optional[float] = None
    critical_low_val: Optional[float] = None
    critical_high_val: Optional[float] = None
    gender: Optional[str] = Field(None, max_length=20)
    age_min: Optional[int] = None
    age_max: Optional[int] = None
    range_text: Optional[str] = Field(None, max_length=200)


class ObservationReferenceRangeRead(ObservationReferenceRangeBase):
    """Schema for reading ObservationReferenceRange details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
