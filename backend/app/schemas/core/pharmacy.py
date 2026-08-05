"""Pydantic DTO schemas for Pharmacy entity management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PharmacyBase(BaseModel):
    """Base attributes for Pharmacy DTO."""

    name: str = Field(..., max_length=200, description="Pharmacy name")
    code: str = Field(..., max_length=50, description="Unique pharmacy code")
    pharmacy_type: str = Field(
        "hospital",
        max_length=30,
        description="Pharmacy type: hospital, retail, outpatient, inpatient, clinical, external",
    )
    hospital_id: Optional[uuid.UUID] = Field(None, description="Parent Hospital Organization ID")
    license_number: Optional[str] = Field(None, max_length=100, description="License number")
    npi: Optional[str] = Field(None, max_length=20, description="National Provider Identifier")
    phone: Optional[str] = Field(None, max_length=50, description="Contact phone number")
    email: Optional[str] = Field(None, max_length=255, description="Contact email address")
    address: Optional[str] = Field(None, description="Physical address")
    is_active: bool = Field(True, description="Whether pharmacy is active")
    notes: Optional[str] = Field(None, description="Additional notes")


class PharmacyCreate(PharmacyBase):
    """Schema for creating a new Pharmacy."""

    pass


class PharmacyUpdate(BaseModel):
    """Schema for updating a Pharmacy."""

    name: Optional[str] = Field(None, max_length=200)
    code: Optional[str] = Field(None, max_length=50)
    pharmacy_type: Optional[str] = Field(None, max_length=30)
    hospital_id: Optional[uuid.UUID] = None
    license_number: Optional[str] = Field(None, max_length=100)
    npi: Optional[str] = Field(None, max_length=20)
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    address: Optional[str] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class PharmacyRead(PharmacyBase):
    """Schema for reading Pharmacy details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class PharmacyPaginatedResponse(BaseModel):
    """Paginated response for Pharmacy list."""

    items: list[PharmacyRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
