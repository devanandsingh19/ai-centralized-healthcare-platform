"""Pydantic DTO schemas for InventoryReference catalog items."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class InventoryReferenceBase(BaseModel):
    """Base attributes for InventoryReference DTO."""

    pharmacy_id: uuid.UUID = Field(..., description="Pharmacy ID")
    medication_id: uuid.UUID = Field(..., description="Medication catalog ID")
    sku: str = Field(..., max_length=100, description="Stock Keeping Unit or item reference code")
    lot_number: Optional[str] = Field(None, max_length=100, description="Manufacturer lot number")
    expiration_date: Optional[date] = Field(None, description="Batch expiration date")
    batch_code: Optional[str] = Field(None, max_length=100, description="Production batch code")
    location_code: Optional[str] = Field(None, max_length=100, description="Storage location shelf/bin")
    is_active: bool = Field(True, description="Whether inventory reference is active")
    notes: Optional[str] = Field(None, description="Additional notes")


class InventoryReferenceCreate(InventoryReferenceBase):
    """Schema for creating an InventoryReference catalog item."""

    pass


class InventoryReferenceUpdate(BaseModel):
    """Schema for updating an InventoryReference."""

    sku: Optional[str] = Field(None, max_length=100)
    lot_number: Optional[str] = Field(None, max_length=100)
    expiration_date: Optional[date] = None
    batch_code: Optional[str] = Field(None, max_length=100)
    location_code: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class InventoryReferenceRead(InventoryReferenceBase):
    """Schema for reading InventoryReference details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class InventoryReferencePaginatedResponse(BaseModel):
    """Paginated response for InventoryReference list."""

    items: list[InventoryReferenceRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
