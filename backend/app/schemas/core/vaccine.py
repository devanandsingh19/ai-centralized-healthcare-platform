"""Pydantic DTO schemas for Vaccine catalog."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class VaccineBase(BaseModel):
    """Base attributes for Vaccine DTO."""

    code: str = Field(..., max_length=50, description="Vaccine code (CVX, CPT, or unique code)")
    name: str = Field(..., max_length=200, description="Vaccine name")
    trade_name: Optional[str] = Field(None, max_length=200, description="Vaccine trade/brand name")
    target_disease: str = Field(..., max_length=200, description="Target disease(s)")
    manufacturer: Optional[str] = Field(None, max_length=200, description="Vaccine manufacturer")
    dose_quantity: Optional[str] = Field(None, max_length=50, description="Dose quantity (e.g. '0.5 mL')")
    is_active: bool = Field(True, description="Whether vaccine is active in catalog")
    description: Optional[str] = Field(None, description="Vaccine description")


class VaccineCreate(VaccineBase):
    """Schema for creating a Vaccine entry."""

    pass


class VaccineUpdate(BaseModel):
    """Schema for updating a Vaccine entry."""

    code: Optional[str] = Field(None, max_length=50)
    name: Optional[str] = Field(None, max_length=200)
    trade_name: Optional[str] = Field(None, max_length=200)
    target_disease: Optional[str] = Field(None, max_length=200)
    manufacturer: Optional[str] = Field(None, max_length=200)
    dose_quantity: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None
    description: Optional[str] = None


class VaccineRead(VaccineBase):
    """Schema for reading Vaccine details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
