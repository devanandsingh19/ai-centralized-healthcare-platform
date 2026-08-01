"""Pydantic DTO schemas for Patient Guardian."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class PatientGuardianBase(BaseModel):
    """Base attributes for Patient Guardian DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    guardian_type: str = Field("parent", max_length=50, description="Guardian type: parent, legal_guardian, spouse, caregiver")
    first_name: str = Field(..., max_length=100, description="Guardian first name")
    last_name: str = Field(..., max_length=100, description="Guardian last name")
    relationship: str = Field(..., max_length=50, description="Relationship to patient")
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    is_primary: bool = Field(False, description="Whether this is the primary guardian")


class PatientGuardianCreate(PatientGuardianBase):
    """Schema for creating a Patient Guardian."""

    pass


class PatientGuardianRead(PatientGuardianBase):
    """Schema for reading Patient Guardian details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
