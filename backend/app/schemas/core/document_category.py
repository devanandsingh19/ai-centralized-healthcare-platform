"""Pydantic DTO schemas for DocumentCategory taxonomy management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class DocumentCategoryBase(BaseModel):
    """Base attributes for DocumentCategory DTO."""

    name: str = Field(..., max_length=100, description="Category display name")
    code: str = Field(..., max_length=50, description="Unique category code e.g. DISCHARGE_SUMMARY")
    description: Optional[str] = Field(None, description="Category description")
    is_active: bool = Field(True, description="Whether category is active")


class DocumentCategoryCreate(DocumentCategoryBase):
    """Schema for creating a DocumentCategory."""

    pass


class DocumentCategoryUpdate(BaseModel):
    """Schema for updating a DocumentCategory."""

    name: Optional[str] = Field(None, max_length=100)
    code: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class DocumentCategoryRead(DocumentCategoryBase):
    """Schema for reading DocumentCategory details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class DocumentCategoryPaginatedResponse(BaseModel):
    """Paginated response for DocumentCategory list."""

    items: list[DocumentCategoryRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
