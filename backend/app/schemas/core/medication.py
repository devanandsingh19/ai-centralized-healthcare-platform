"""Pydantic DTO schemas for Medication management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class MedicationBase(BaseModel):
    """Base attributes for Medication DTO."""

    category_id: Optional[uuid.UUID] = Field(None, description="Medication Category ID")
    generic_name: str = Field(..., max_length=200, description="Active ingredient generic name")
    brand_name: Optional[str] = Field(None, max_length=200, description="Trade/Brand name")
    code: str = Field(..., max_length=50, description="Unique formulary or drug code")
    rxnorm_code: Optional[str] = Field(None, max_length=20, description="RxNorm concept unique identifier (CUI)")
    form: Optional[str] = Field(None, max_length=100, description="Dosage form e.g. Tablet, Capsule")
    strength: Optional[str] = Field(None, max_length=100, description="Strength e.g. 500 mg, 10 mg/mL")
    manufacturer: Optional[str] = Field(None, max_length=150, description="Pharmaceutical manufacturer")
    is_controlled: bool = Field(False, description="Whether drug is a controlled substance")
    controlled_substance_schedule: Optional[str] = Field(None, max_length=10, description="Schedule e.g. Schedule II")
    is_active: bool = Field(True, description="Whether medication is active")


class MedicationCreate(MedicationBase):
    """Schema for creating a Medication."""

    pass


class MedicationUpdate(BaseModel):
    """Schema for updating a Medication."""

    category_id: Optional[uuid.UUID] = None
    generic_name: Optional[str] = Field(None, max_length=200)
    brand_name: Optional[str] = Field(None, max_length=200)
    code: Optional[str] = Field(None, max_length=50)
    rxnorm_code: Optional[str] = Field(None, max_length=20)
    form: Optional[str] = Field(None, max_length=100)
    strength: Optional[str] = Field(None, max_length=100)
    manufacturer: Optional[str] = Field(None, max_length=150)
    is_controlled: Optional[bool] = None
    controlled_substance_schedule: Optional[str] = Field(None, max_length=10)
    is_active: Optional[bool] = None


class MedicationRead(MedicationBase):
    """Schema for reading Medication details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class MedicationPaginatedResponse(BaseModel):
    """Paginated response for Medication list."""

    items: list[MedicationRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
