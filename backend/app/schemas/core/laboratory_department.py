"""Pydantic DTO schemas for Laboratory Department management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LaboratoryDepartmentBase(BaseModel):
    """Base attributes for LaboratoryDepartment DTO."""

    laboratory_id: uuid.UUID = Field(..., description="Parent Laboratory ID")
    name: str = Field(..., max_length=150, description="Department name e.g. Hematology, Microbiology")
    code: str = Field(..., max_length=50, description="Department code")
    description: Optional[str] = Field(None, description="Department description")
    head_of_dept: Optional[str] = Field(None, max_length=150, description="Head of department name")
    is_active: bool = Field(True, description="Whether department is active")


class LaboratoryDepartmentCreate(LaboratoryDepartmentBase):
    """Schema for creating a LaboratoryDepartment."""

    pass


class LaboratoryDepartmentUpdate(BaseModel):
    """Schema for updating a LaboratoryDepartment."""

    name: Optional[str] = Field(None, max_length=150)
    code: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = None
    head_of_dept: Optional[str] = Field(None, max_length=150)
    is_active: Optional[bool] = None


class LaboratoryDepartmentRead(LaboratoryDepartmentBase):
    """Schema for reading LaboratoryDepartment details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class LaboratoryDepartmentPaginatedResponse(BaseModel):
    """Paginated response for LaboratoryDepartment list."""

    items: list[LaboratoryDepartmentRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
