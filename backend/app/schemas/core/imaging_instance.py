"""Pydantic DTO schemas for ImagingInstance file reference management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ImagingInstanceBase(BaseModel):
    """Base attributes for ImagingInstance DTO."""

    series_id: uuid.UUID = Field(..., description="Target ImagingSeries ID")
    sop_instance_uid: str = Field(..., max_length=100, description="Unique DICOM SOP Instance UID")
    instance_number: int = Field(1, ge=1, description="Slice/frame number")
    file_reference: str = Field(..., max_length=500, description="Storage file URI or path reference (File Reference)")
    mime_type: str = Field("application/dicom", max_length=100, description="MIME type")
    file_size_bytes: int = Field(0, ge=0, description="File size in bytes")
    image_position: Optional[str] = Field(None, max_length=100, description="DICOM Image Position Patient")
    slice_thickness: Optional[float] = Field(None, description="Slice thickness in mm")


class ImagingInstanceCreate(ImagingInstanceBase):
    """Schema for creating an ImagingInstance."""

    pass


class ImagingInstanceUpdate(BaseModel):
    """Schema for updating an ImagingInstance."""

    instance_number: Optional[int] = Field(None, ge=1)
    file_reference: Optional[str] = Field(None, max_length=500)
    mime_type: Optional[str] = Field(None, max_length=100)
    file_size_bytes: Optional[int] = Field(None, ge=0)
    image_position: Optional[str] = Field(None, max_length=100)
    slice_thickness: Optional[float] = None


class ImagingInstanceRead(ImagingInstanceBase):
    """Schema for reading ImagingInstance details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class ImagingInstancePaginatedResponse(BaseModel):
    """Paginated response for ImagingInstance list."""

    items: list[ImagingInstanceRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
