"""Pydantic DTO schemas for Organization / Hospital management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OrganizationBase(BaseModel):
    """Base attributes for Organization DTO."""

    name: str = Field(..., max_length=200, description="Organization / Hospital name")
    code: str = Field(..., max_length=20, description="Unique hospital identifier code")
    type: str = Field(
        "private", max_length=50, description="Organization type (government, private, etc.)"
    )
    license_number: Optional[str] = Field(None, max_length=100)
    email: EmailStr = Field(..., description="Official contact email")
    phone: str = Field(..., max_length=20, description="Primary contact phone")
    website: Optional[str] = Field(None, max_length=500)
    address_line_1: str = Field(..., description="Primary street address")
    address_line_2: Optional[str] = None
    city: str = Field(..., max_length=100)
    state: str = Field(..., max_length=100)
    country: str = Field(..., max_length=100)
    postal_code: str = Field(..., max_length=20)
    timezone: Optional[str] = Field("UTC", max_length=50)
    onboarding_status: Optional[str] = Field("pending", max_length=20)
    logo_url: Optional[str] = Field(None, max_length=500)
    metadata_json: Optional[dict[str, Any]] = None


class OrganizationCreate(OrganizationBase):
    """Schema for creating a new Organization."""

    pass


class OrganizationUpdate(BaseModel):
    """Schema for updating an existing Organization."""

    name: Optional[str] = Field(None, max_length=200)
    code: Optional[str] = Field(None, max_length=20)
    type: Optional[str] = Field(None, max_length=50)
    license_number: Optional[str] = Field(None, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    website: Optional[str] = Field(None, max_length=500)
    address_line_1: Optional[str] = None
    address_line_2: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    timezone: Optional[str] = Field(None, max_length=50)
    onboarding_status: Optional[str] = Field(None, max_length=20)
    onboarded_at: Optional[datetime] = None
    logo_url: Optional[str] = Field(None, max_length=500)
    metadata_json: Optional[dict[str, Any]] = None


class OrganizationRead(OrganizationBase):
    """Schema for reading Organization details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    onboarded_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class OrganizationPaginatedResponse(BaseModel):
    """Paginated list response for Organizations."""

    items: list[OrganizationRead]
    total: int = Field(..., ge=0, description="Total matching organization records")
    page: int = Field(..., ge=1, description="Current page number")
    limit: int = Field(..., ge=1, description="Items per page")
    total_pages: int = Field(..., ge=0, description="Total available pages")
