"""Pydantic DTO schemas for Result Attachment management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ResultAttachmentBase(BaseModel):
    """Base attributes for ResultAttachment DTO."""

    file_name: str = Field(..., max_length=255, description="File name")
    file_type: str = Field(..., max_length=50, description="MIME type or file extension e.g. pdf, image/png")
    file_path: str = Field(..., max_length=500, description="Storage URI or path")
    file_size_bytes: Optional[int] = Field(None, description="File size in bytes")
    description: Optional[str] = Field(None, description="Attachment description")


class ResultAttachmentCreate(ResultAttachmentBase):
    """Schema for creating a ResultAttachment."""

    pass


class ResultAttachmentUpdate(BaseModel):
    """Schema for updating a ResultAttachment."""

    file_name: Optional[str] = Field(None, max_length=255)
    file_type: Optional[str] = Field(None, max_length=50)
    file_path: Optional[str] = Field(None, max_length=500)
    file_size_bytes: Optional[int] = None
    description: Optional[str] = None


class ResultAttachmentRead(ResultAttachmentBase):
    """Schema for reading ResultAttachment details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    result_id: uuid.UUID
    uploaded_at: datetime
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
