"""Pydantic DTO schemas for Medication Category management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class MedicationCategoryBase(BaseModel):
    """Base attributes for MedicationCategory DTO."""

    name: str = Field(..., max_length=150, description="Category name e.g. Analgesic, Antibiotic")
    code: str = Field(..., max_length=50, description="Unique category code")
    description: Optional[str] = Field(None, description="Category description")
    is_active: bool = Field(True, description="Whether category is active")


class MedicationCategoryCreate(MedicationCategoryBase):
    """Schema for creating a MedicationCategory."""

    pass


class MedicationCategoryUpdate(BaseModel):
    """Schema for updating a MedicationCategory."""

    name: Optional[str] = Field(None, max_length=150)
    code: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class MedicationCategoryRead(MedicationCategoryBase):
    """Schema for reading MedicationCategory details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class MedicationCategoryPaginatedResponse(BaseModel):
    """Paginated response for MedicationCategory list."""

    items: list[MedicationCategoryRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
