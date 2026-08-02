"""Pydantic DTO schemas for Diagnosis Category reference data."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class DiagnosisCategoryBase(BaseModel):
    """Base attributes for DiagnosisCategory DTO."""

    code: str = Field(..., max_length=50, description="Category code (e.g., infectious, cardiovascular, chronic, acute)")
    name: str = Field(..., max_length=100, description="Category display name")
    description: Optional[str] = Field(None, description="Detailed category description")
    is_active: bool = Field(True, description="Whether category is active")


class DiagnosisCategoryCreate(DiagnosisCategoryBase):
    """Schema for creating a DiagnosisCategory."""

    pass


class DiagnosisCategoryUpdate(BaseModel):
    """Schema for updating a DiagnosisCategory."""

    code: Optional[str] = Field(None, max_length=50)
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class DiagnosisCategoryRead(DiagnosisCategoryBase):
    """Schema for reading DiagnosisCategory details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
