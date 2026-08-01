"""Pydantic DTO schemas for Patient Address."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PatientAddressBase(BaseModel):
    """Base attributes for Patient Address DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    address_type: str = Field("home", max_length=50, description="Address type: home, work, billing, mailing, temporary")
    address_line_1: str = Field(..., description="Primary street address")
    address_line_2: Optional[str] = None
    city: str = Field(..., max_length=100)
    state: str = Field(..., max_length=100)
    country: str = Field("USA", max_length=100)
    postal_code: str = Field(..., max_length=20)
    is_primary: bool = Field(False, description="Whether this is the primary address")


class PatientAddressCreate(PatientAddressBase):
    """Schema for creating a Patient Address."""

    pass


class PatientAddressRead(PatientAddressBase):
    """Schema for reading Patient Address details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
