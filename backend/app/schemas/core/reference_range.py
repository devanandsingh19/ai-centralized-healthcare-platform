"""Pydantic DTO schemas for Reference Range management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ReferenceRangeBase(BaseModel):
    """Base attributes for ReferenceRange DTO."""

    result_item_id: Optional[uuid.UUID] = Field(None, description="Lab Result Item ID")
    test_id: Optional[uuid.UUID] = Field(None, description="Laboratory Test ID")
    range_type: str = Field("normal", max_length=50, description="Range type e.g. normal, therapeutic, critical")
    low_value: Optional[float] = Field(None, description="Lower numeric bound")
    high_value: Optional[float] = Field(None, description="Upper numeric bound")
    text_range: Optional[str] = Field(None, max_length=255, description="Human-readable text range e.g. 70-99 mg/dL")
    unit: Optional[str] = Field(None, max_length=50, description="Measurement unit")
    gender: Optional[str] = Field(None, max_length=20, description="Target gender e.g. male, female, all")
    age_min_years: Optional[int] = Field(None, description="Minimum age in years")
    age_max_years: Optional[int] = Field(None, description="Maximum age in years")
    is_active: bool = Field(True, description="Whether reference range is active")


class ReferenceRangeCreate(ReferenceRangeBase):
    """Schema for creating a ReferenceRange."""

    pass


class ReferenceRangeUpdate(BaseModel):
    """Schema for updating a ReferenceRange."""

    range_type: Optional[str] = Field(None, max_length=50)
    low_value: Optional[float] = None
    high_value: Optional[float] = None
    text_range: Optional[str] = Field(None, max_length=255)
    unit: Optional[str] = Field(None, max_length=50)
    gender: Optional[str] = Field(None, max_length=20)
    age_min_years: Optional[int] = None
    age_max_years: Optional[int] = None
    is_active: Optional[bool] = None


class ReferenceRangeRead(ReferenceRangeBase):
    """Schema for reading ReferenceRange details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
