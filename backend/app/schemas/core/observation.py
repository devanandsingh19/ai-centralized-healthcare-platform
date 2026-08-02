"""Pydantic DTO schemas for Observation management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.core.observation_category import ObservationCategoryRead


class ObservationBase(BaseModel):
    """Base attributes for Observation DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    encounter_id: Optional[uuid.UUID] = Field(None, description="Associated Encounter ID")
    doctor_id: Optional[uuid.UUID] = Field(None, description="Doctor User ID")
    category_id: Optional[uuid.UUID] = Field(None, description="Observation Category ID")
    vital_signs_id: Optional[uuid.UUID] = Field(None, description="Associated VitalSigns ID")
    category: str = Field("vital_signs", max_length=50, description="Category code")
    observation_code: Optional[str] = Field(None, max_length=50, description="LOINC or custom code")
    observation_name: str = Field(..., max_length=200, description="Observation display name")
    value_string: Optional[str] = Field(None, max_length=500, description="String value")
    value_numeric: Optional[float] = Field(None, description="Numeric value")
    value_boolean: Optional[bool] = Field(None, description="Boolean value")
    unit: Optional[str] = Field(None, max_length=50, description="Measurement unit")
    reference_range: Optional[str] = Field(None, max_length=200, description="Reference range text")
    interpretation: Optional[str] = Field(None, max_length=50, description="Interpretation: normal, low, high, critical_low, critical_high, abnormal")
    observed_at: datetime = Field(default_factory=datetime.utcnow, description="Observation timestamp")
    body_site: Optional[str] = Field(None, max_length=100, description="Anatomical body site")
    method: Optional[str] = Field(None, max_length=100, description="Measurement method")
    status: str = Field("final", max_length=20, description="Status: registered, preliminary, final, amended, cancelled")
    notes: Optional[str] = Field(None, description="Observation notes")


class ObservationCreate(ObservationBase):
    """Schema for creating an Observation."""

    pass


class ObservationUpdate(BaseModel):
    """Schema for updating an Observation."""

    observation_code: Optional[str] = Field(None, max_length=50)
    observation_name: Optional[str] = Field(None, max_length=200)
    value_string: Optional[str] = Field(None, max_length=500)
    value_numeric: Optional[float] = None
    value_boolean: Optional[bool] = None
    unit: Optional[str] = Field(None, max_length=50)
    reference_range: Optional[str] = Field(None, max_length=200)
    interpretation: Optional[str] = Field(None, max_length=50)
    body_site: Optional[str] = Field(None, max_length=100)
    method: Optional[str] = Field(None, max_length=100)
    status: Optional[str] = Field(None, max_length=20)
    notes: Optional[str] = None


class ObservationRead(ObservationBase):
    """Schema for reading Observation details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False

    category_obj: Optional[ObservationCategoryRead] = None


class ObservationPaginatedResponse(BaseModel):
    """Paginated list response for Observations."""

    items: list[ObservationRead]
    total: int = Field(..., description="Total count of matching observations")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Page size limit")
    total_pages: int = Field(..., description="Total number of pages")
