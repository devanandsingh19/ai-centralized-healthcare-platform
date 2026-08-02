"""Pydantic DTO schemas for Laboratory Order Item management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LaboratoryOrderItemBase(BaseModel):
    """Base attributes for LaboratoryOrderItem DTO."""

    test_id: uuid.UUID = Field(..., description="Laboratory Test ID")
    test_name: str = Field(..., max_length=200, description="Snapshot of test name")
    loinc_code: Optional[str] = Field(None, max_length=20, description="LOINC code")
    status: str = Field("pending", max_length=30, description="Status: pending, collected, processing, completed, cancelled")
    specimen_id: Optional[str] = Field(None, max_length=100, description="Specimen barcode/tracking ID")
    specimen_collected_at: Optional[datetime] = Field(None, description="Specimen collection timestamp")
    instructions: Optional[str] = Field(None, description="Special preparation instructions")


class LaboratoryOrderItemCreate(LaboratoryOrderItemBase):
    """Schema for creating a LaboratoryOrderItem."""

    pass


class LaboratoryOrderItemUpdate(BaseModel):
    """Schema for updating a LaboratoryOrderItem."""

    status: Optional[str] = Field(None, max_length=30)
    specimen_id: Optional[str] = Field(None, max_length=100)
    specimen_collected_at: Optional[datetime] = None
    instructions: Optional[str] = None


class LaboratoryOrderItemRead(LaboratoryOrderItemBase):
    """Schema for reading LaboratoryOrderItem details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    order_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
