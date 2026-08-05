"""Pydantic DTO schemas for ImagingSeries management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ImagingSeriesBase(BaseModel):
    """Base attributes for ImagingSeries DTO."""

    study_id: uuid.UUID = Field(..., description="Target ImagingStudy ID")
    series_instance_uid: str = Field(..., max_length=100, description="Unique DICOM Series Instance UID")
    series_number: int = Field(1, ge=1, description="Sequential series number")
    modality: str = Field(..., max_length=30, description="Modality e.g. CT, MRI, X-Ray, Ultrasound, PET, ECG")
    series_description: Optional[str] = Field(None, max_length=255, description="Series description")
    body_part_examined: Optional[str] = Field(None, max_length=100, description="Body part examined")
    protocol_name: Optional[str] = Field(None, max_length=150, description="Protocol name")
    number_of_instances: int = Field(0, ge=0, description="Total image instances in series")


class ImagingSeriesCreate(ImagingSeriesBase):
    """Schema for creating an ImagingSeries."""

    pass


class ImagingSeriesUpdate(BaseModel):
    """Schema for updating an ImagingSeries."""

    series_number: Optional[int] = Field(None, ge=1)
    modality: Optional[str] = Field(None, max_length=30)
    series_description: Optional[str] = Field(None, max_length=255)
    body_part_examined: Optional[str] = Field(None, max_length=100)
    protocol_name: Optional[str] = Field(None, max_length=150)
    number_of_instances: Optional[int] = Field(None, ge=0)


class ImagingSeriesRead(ImagingSeriesBase):
    """Schema for reading ImagingSeries details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class ImagingSeriesPaginatedResponse(BaseModel):
    """Paginated response for ImagingSeries list."""

    items: list[ImagingSeriesRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
