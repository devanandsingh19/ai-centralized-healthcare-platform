"""Pydantic DTO schemas for Immunization management."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.core.vaccine import VaccineRead


class ImmunizationBase(BaseModel):
    """Base attributes for Immunization DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    encounter_id: Optional[uuid.UUID] = Field(None, description="Associated Encounter ID")
    vaccine_id: Optional[uuid.UUID] = Field(None, description="Vaccine Catalog ID")
    vaccine_name: str = Field(..., max_length=200, description="Vaccine name")
    cvx_code: Optional[str] = Field(None, max_length=20, description="CVX code")
    dose_number: Optional[int] = Field(None, description="Dose sequence number")
    total_doses: Optional[int] = Field(None, description="Total doses in series")
    administration_date: date = Field(..., description="Administration date")
    expiration_date: Optional[date] = Field(None, description="Vaccine lot expiration date")
    lot_number: Optional[str] = Field(None, max_length=100, description="Vaccine lot number")
    site: Optional[str] = Field(None, max_length=50, description="Administration site (e.g. Left Deltoid)")
    route: Optional[str] = Field(None, max_length=50, description="Administration route (e.g. Intramuscular)")
    status: str = Field("completed", max_length=20, description="Status: completed, entered_in_error, not_done")
    administered_by: Optional[uuid.UUID] = Field(None, description="User ID who administered vaccine")
    notes: Optional[str] = Field(None, description="Administration notes")


class ImmunizationCreate(ImmunizationBase):
    """Schema for creating an Immunization record."""

    pass


class ImmunizationUpdate(BaseModel):
    """Schema for updating an Immunization record."""

    vaccine_id: Optional[uuid.UUID] = None
    vaccine_name: Optional[str] = Field(None, max_length=200)
    cvx_code: Optional[str] = Field(None, max_length=20)
    dose_number: Optional[int] = None
    total_doses: Optional[int] = None
    administration_date: Optional[date] = None
    expiration_date: Optional[date] = None
    lot_number: Optional[str] = Field(None, max_length=100)
    site: Optional[str] = Field(None, max_length=50)
    route: Optional[str] = Field(None, max_length=50)
    status: Optional[str] = Field(None, max_length=20)
    administered_by: Optional[uuid.UUID] = None
    notes: Optional[str] = None


class ImmunizationRead(ImmunizationBase):
    """Schema for reading Immunization details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False

    vaccine: Optional[VaccineRead] = None


class ImmunizationPaginatedResponse(BaseModel):
    """Paginated list response for Immunizations."""

    items: list[ImmunizationRead]
    total: int = Field(..., description="Total count of matching immunizations")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Page size limit")
    total_pages: int = Field(..., description="Total number of pages")
