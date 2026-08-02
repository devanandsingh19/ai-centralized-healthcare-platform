"""Pydantic DTO schemas for Laboratory Category management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LaboratoryCategoryBase(BaseModel):
    """Base attributes for LaboratoryCategory DTO."""

    department_id: Optional[uuid.UUID] = Field(None, description="Associated Laboratory Department ID")
    name: str = Field(..., max_length=150, description="Category name e.g. Blood Chemistry, Urinalysis")
    code: str = Field(..., max_length=50, description="Unique category code")
    description: Optional[str] = Field(None, description="Category description")
    is_active: bool = Field(True, description="Whether category is active")


class LaboratoryCategoryCreate(LaboratoryCategoryBase):
    """Schema for creating a LaboratoryCategory."""

    pass


class LaboratoryCategoryUpdate(BaseModel):
    """Schema for updating a LaboratoryCategory."""

    department_id: Optional[uuid.UUID] = None
    name: Optional[str] = Field(None, max_length=150)
    code: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class LaboratoryCategoryRead(LaboratoryCategoryBase):
    """Schema for reading LaboratoryCategory details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class LaboratoryCategoryPaginatedResponse(BaseModel):
    """Paginated response for LaboratoryCategory list."""

    items: list[LaboratoryCategoryRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
