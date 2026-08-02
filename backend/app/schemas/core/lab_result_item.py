"""Pydantic DTO schemas for Lab Result Item management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.core.reference_range import ReferenceRangeCreate, ReferenceRangeRead


class LabResultItemBase(BaseModel):
    """Base attributes for LabResultItem DTO."""

    order_item_id: Optional[uuid.UUID] = Field(None, description="Associated Laboratory Order Item ID")
    test_id: uuid.UUID = Field(..., description="Laboratory Test ID")
    test_name: str = Field(..., max_length=200, description="Test display name")
    loinc_code: Optional[str] = Field(None, max_length=20, description="LOINC code")
    result_type: str = Field("numeric", max_length=20, description="Type: numeric, text, boolean, qualitative, ratio")
    result_value: Optional[str] = Field(None, max_length=255, description="Raw text/representation e.g. '105', 'Positive'")
    result_numeric: Optional[float] = Field(None, description="Numeric value for trending")
    result_boolean: Optional[bool] = Field(None, description="Positive/Negative boolean outcome")
    unit: Optional[str] = Field(None, max_length=50, description="Measurement unit e.g. mg/dL, mmol/L")
    abnormal_flag: Optional[str] = Field(None, max_length=20, description="Flag: normal, low, high, critical_low, critical_high, abnormal, positive, negative")
    is_critical: bool = Field(False, description="Whether result triggers critical alert threshold")
    notes: Optional[str] = Field(None, description="Test item notes")


class LabResultItemCreate(LabResultItemBase):
    """Schema for creating a LabResultItem with reference ranges."""

    reference_ranges: Optional[list[ReferenceRangeCreate]] = Field(default_factory=list, description="Associated reference ranges")


class LabResultItemUpdate(BaseModel):
    """Schema for updating a LabResultItem."""

    result_type: Optional[str] = Field(None, max_length=20)
    result_value: Optional[str] = Field(None, max_length=255)
    result_numeric: Optional[float] = None
    result_boolean: Optional[bool] = None
    unit: Optional[str] = Field(None, max_length=50)
    abnormal_flag: Optional[str] = Field(None, max_length=20)
    is_critical: Optional[bool] = None
    notes: Optional[str] = None


class LabResultItemRead(LabResultItemBase):
    """Schema for reading LabResultItem details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    result_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False

    reference_ranges: list[ReferenceRangeRead] = Field(default_factory=list, description="Associated reference ranges")
