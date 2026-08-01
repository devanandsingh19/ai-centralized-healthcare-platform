"""Pydantic DTO schemas for Patient Contact Information."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PatientContactInfoBase(BaseModel):
    """Base attributes for Patient Contact Info DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    contact_type: str = Field("phone", max_length=50, description="Contact type: phone, email, emergency, work_phone, fax")
    contact_value: str = Field(..., max_length=255, description="Contact string value (phone/email)")
    use_code: Optional[str] = Field("mobile", max_length=50, description="Use code: mobile, home, work")
    is_primary: bool = Field(False, description="Whether this is the primary contact method")
    preferred_time: Optional[str] = Field(None, max_length=50, description="Preferred contact time window")


class PatientContactInfoCreate(PatientContactInfoBase):
    """Schema for creating a Patient Contact Info record."""

    pass


class PatientContactInfoRead(PatientContactInfoBase):
    """Schema for reading Patient Contact Info details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
