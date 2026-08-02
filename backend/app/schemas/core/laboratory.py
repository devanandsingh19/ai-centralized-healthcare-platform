"""Pydantic DTO schemas for Laboratory management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LaboratoryBase(BaseModel):
    """Base attributes for Laboratory DTO."""

    name: str = Field(..., max_length=200, description="Laboratory name")
    code: str = Field(..., max_length=50, description="Laboratory unique code")
    lab_type: str = Field("hospital", max_length=20, description="Type: hospital, external, reference, clinic, research")
    hospital_id: Optional[uuid.UUID] = Field(None, description="Parent Hospital Organization ID if hospital lab")
    license_number: Optional[str] = Field(None, max_length=100, description="State/Federal lab license number")
    clia_number: Optional[str] = Field(None, max_length=50, description="CLIA identifier number")
    phone: Optional[str] = Field(None, max_length=50, description="Contact phone number")
    email: Optional[str] = Field(None, max_length=255, description="Contact email address")
    address: Optional[str] = Field(None, description="Physical street address")
    is_active: bool = Field(True, description="Whether laboratory is active")
    notes: Optional[str] = Field(None, description="Additional notes")


class LaboratoryCreate(LaboratoryBase):
    """Schema for creating a Laboratory."""

    pass


class LaboratoryUpdate(BaseModel):
    """Schema for updating a Laboratory."""

    name: Optional[str] = Field(None, max_length=200)
    code: Optional[str] = Field(None, max_length=50)
    lab_type: Optional[str] = Field(None, max_length=20)
    hospital_id: Optional[uuid.UUID] = None
    license_number: Optional[str] = Field(None, max_length=100)
    clia_number: Optional[str] = Field(None, max_length=50)
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    address: Optional[str] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class LaboratoryRead(LaboratoryBase):
    """Schema for reading Laboratory details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class LaboratoryPaginatedResponse(BaseModel):
    """Paginated response for Laboratory list."""

    items: list[LaboratoryRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
