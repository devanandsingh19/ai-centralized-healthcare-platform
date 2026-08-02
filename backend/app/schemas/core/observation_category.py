"""Pydantic DTO schemas for Observation Category reference data."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ObservationCategoryBase(BaseModel):
    """Base attributes for ObservationCategory DTO."""

    code: str = Field(..., max_length=50, description="Category code (e.g., vital_signs, exam, procedure, social_history, survey, custom)")
    name: str = Field(..., max_length=100, description="Category display name")
    description: Optional[str] = Field(None, description="Detailed category description")
    is_active: bool = Field(True, description="Whether category is active")


class ObservationCategoryCreate(ObservationCategoryBase):
    """Schema for creating an ObservationCategory."""

    pass


class ObservationCategoryUpdate(BaseModel):
    """Schema for updating an ObservationCategory."""

    code: Optional[str] = Field(None, max_length=50)
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class ObservationCategoryRead(ObservationCategoryBase):
    """Schema for reading ObservationCategory details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
