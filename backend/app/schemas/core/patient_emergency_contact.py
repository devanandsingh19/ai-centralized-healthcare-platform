"""Pydantic DTO schemas for Patient Emergency Contact."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class PatientEmergencyContactBase(BaseModel):
    """Base attributes for Patient Emergency Contact DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    contact_name: str = Field(..., min_length=1, max_length=200, description="Full name of emergency contact")
    relationship: str = Field(..., max_length=50, description="Relationship: spouse, parent, child, sibling, guardian, friend, other")
    phone: str = Field(..., min_length=3, max_length=20, description="Primary contact phone number")
    alternate_phone: Optional[str] = Field(None, max_length=20, description="Alternate phone number")
    email: Optional[EmailStr] = None
    address_line_1: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    is_primary: bool = Field(False, description="Primary emergency contact flag")


class PatientEmergencyContactCreate(PatientEmergencyContactBase):
    """Schema for creating a Patient Emergency Contact."""

    pass


class PatientEmergencyContactUpdate(BaseModel):
    """Schema for updating a Patient Emergency Contact."""

    contact_name: Optional[str] = Field(None, min_length=1, max_length=200)
    relationship: Optional[str] = Field(None, max_length=50)
    phone: Optional[str] = Field(None, min_length=3, max_length=20)
    alternate_phone: Optional[str] = Field(None, max_length=20)
    email: Optional[EmailStr] = None
    address_line_1: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    is_primary: Optional[bool] = None


class PatientEmergencyContactRead(PatientEmergencyContactBase):
    """Schema for reading Patient Emergency Contact details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
