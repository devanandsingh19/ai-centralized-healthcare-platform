"""Pydantic DTO schemas for Laboratory Test management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LaboratoryTestBase(BaseModel):
    """Base attributes for LaboratoryTest DTO."""

    laboratory_id: Optional[uuid.UUID] = Field(None, description="Laboratory ID")
    category_id: Optional[uuid.UUID] = Field(None, description="Category ID")
    department_id: Optional[uuid.UUID] = Field(None, description="Department ID")
    test_code: str = Field(..., max_length=50, description="Internal test code")
    test_name: str = Field(..., max_length=200, description="Test display name")
    loinc_code: Optional[str] = Field(None, max_length=20, description="LOINC classification code")
    description: Optional[str] = Field(None, description="Detailed test description")
    specimen_type: Optional[str] = Field(None, max_length=100, description="Required specimen e.g. Whole Blood")
    container_type: Optional[str] = Field(None, max_length=100, description="Container tube type e.g. Lavender top")
    method: Optional[str] = Field(None, max_length=100, description="Measurement method")
    is_panel: bool = Field(False, description="Whether this is a test panel comprising sub-tests")
    turnaround_time_hours: Optional[int] = Field(None, description="Expected TAT in hours")
    price: Optional[float] = Field(None, description="Base test price")
    is_active: bool = Field(True, description="Whether test is active")


class LaboratoryTestCreate(LaboratoryTestBase):
    """Schema for creating a LaboratoryTest."""

    pass


class LaboratoryTestUpdate(BaseModel):
    """Schema for updating a LaboratoryTest."""

    laboratory_id: Optional[uuid.UUID] = None
    category_id: Optional[uuid.UUID] = None
    department_id: Optional[uuid.UUID] = None
    test_code: Optional[str] = Field(None, max_length=50)
    test_name: Optional[str] = Field(None, max_length=200)
    loinc_code: Optional[str] = Field(None, max_length=20)
    description: Optional[str] = None
    specimen_type: Optional[str] = Field(None, max_length=100)
    container_type: Optional[str] = Field(None, max_length=100)
    method: Optional[str] = Field(None, max_length=100)
    is_panel: Optional[bool] = None
    turnaround_time_hours: Optional[int] = None
    price: Optional[float] = None
    is_active: Optional[bool] = None


class LaboratoryTestRead(LaboratoryTestBase):
    """Schema for reading LaboratoryTest details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class LaboratoryTestPaginatedResponse(BaseModel):
    """Paginated response for LaboratoryTest list."""

    items: list[LaboratoryTestRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
