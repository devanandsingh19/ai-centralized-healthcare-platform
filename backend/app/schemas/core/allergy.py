"""Pydantic DTO schemas for Allergy management."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AllergyBase(BaseModel):
    """Base attributes for Allergy DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    encounter_id: Optional[uuid.UUID] = Field(None, description="Associated Encounter ID")
    allergy_type: str = Field(..., max_length=30, description="Type: drug, food, environmental, biologic, other")
    allergen: str = Field(..., max_length=200, description="Allergen name (e.g. Penicillin, Peanuts, Pollen)")
    substance_code: Optional[str] = Field(None, max_length=50, description="RxNorm or SNOMED CT substance code")
    severity: str = Field("moderate", max_length=20, description="Severity: mild, moderate, severe, life_threatening")
    status: str = Field("active", max_length=20, description="Status: active, inactive, resolved, refuted")
    onset_date: Optional[date] = Field(None, description="Date of allergy onset")
    recorded_date: datetime = Field(default_factory=datetime.utcnow, description="Record timestamp")
    recorded_by: Optional[uuid.UUID] = Field(None, description="User ID who recorded allergy")
    notes: Optional[str] = Field(None, description="Additional allergy notes")


class AllergyCreate(AllergyBase):
    """Schema for creating an Allergy."""

    pass


class AllergyUpdate(BaseModel):
    """Schema for updating an Allergy."""

    allergy_type: Optional[str] = Field(None, max_length=30)
    allergen: Optional[str] = Field(None, max_length=200)
    substance_code: Optional[str] = Field(None, max_length=50)
    severity: Optional[str] = Field(None, max_length=20)
    status: Optional[str] = Field(None, max_length=20)
    onset_date: Optional[date] = None
    notes: Optional[str] = None


class AllergyRead(AllergyBase):
    """Schema for reading Allergy details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class AllergyPaginatedResponse(BaseModel):
    """Paginated list response for Allergies."""

    items: list[AllergyRead]
    total: int = Field(..., description="Total count of matching allergies")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Page size limit")
    total_pages: int = Field(..., description="Total number of pages")
