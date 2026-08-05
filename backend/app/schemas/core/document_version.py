"""Pydantic DTO schemas for DocumentVersion history management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class DocumentVersionBase(BaseModel):
    """Base attributes for DocumentVersion DTO."""

    document_id: uuid.UUID = Field(..., description="Target MedicalDocument ID")
    version_number: int = Field(..., ge=1, description="Sequential version number")
    file_path: str = Field(..., max_length=500, description="Storage URI or file reference for version")
    file_size_bytes: int = Field(0, ge=0, description="File size in bytes")
    mime_type: str = Field(..., max_length=100, description="MIME type")
    file_hash: Optional[str] = Field(None, max_length=128, description="File hash")
    change_summary: Optional[str] = Field(None, description="Summary of changes")
    created_by_id: Optional[uuid.UUID] = Field(None, description="User ID creating version")


class DocumentVersionCreate(DocumentVersionBase):
    """Schema for creating a DocumentVersion entry."""

    pass


class DocumentVersionRead(DocumentVersionBase):
    """Schema for reading DocumentVersion details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class DocumentVersionPaginatedResponse(BaseModel):
    """Paginated response for DocumentVersion list."""

    items: list[DocumentVersionRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
