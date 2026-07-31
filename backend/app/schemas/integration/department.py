"""Pydantic DTO schemas for Department management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class DepartmentBase(BaseModel):
    """Base attributes for Department DTO."""

    hospital_id: uuid.UUID = Field(..., description="Parent Organization / Hospital ID")
    name: str = Field(..., max_length=100, description="Department title")
    code: str = Field(..., max_length=20, description="Department code (e.g. CARD, RAD)")
    description: Optional[str] = Field(None, description="Department description")
    head_doctor_id: Optional[uuid.UUID] = Field(None, description="Head doctor / physician user ID")
    floor: Optional[str] = Field(None, max_length=20, description="Building floor")
    phone_extension: Optional[str] = Field(
        None, max_length=20, description="Internal phone extension"
    )
    is_active: bool = Field(True, description="Whether department is active")


class DepartmentCreate(DepartmentBase):
    """Schema for creating a new Department."""

    pass


class DepartmentUpdate(BaseModel):
    """Schema for updating an existing Department."""

    hospital_id: Optional[uuid.UUID] = None
    name: Optional[str] = Field(None, max_length=100)
    code: Optional[str] = Field(None, max_length=20)
    description: Optional[str] = None
    head_doctor_id: Optional[uuid.UUID] = None
    floor: Optional[str] = Field(None, max_length=20)
    phone_extension: Optional[str] = Field(None, max_length=20)
    is_active: Optional[bool] = None


class DepartmentRead(DepartmentBase):
    """Schema for reading Department details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class DepartmentPaginatedResponse(BaseModel):
    """Paginated list response for Departments."""

    items: list[DepartmentRead]
    total: int = Field(..., ge=0, description="Total matching department records")
    page: int = Field(..., ge=1, description="Current page number")
    limit: int = Field(..., ge=1, description="Items per page")
    total_pages: int = Field(..., ge=0, description="Total available pages")
