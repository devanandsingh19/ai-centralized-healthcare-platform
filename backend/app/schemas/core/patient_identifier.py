"""Pydantic DTO schemas for Patient Identifier mapping."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PatientIdentifierBase(BaseModel):
    """Base attributes for Patient Identifier DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    mpi_id: uuid.UUID = Field(..., description="Master Patient Index ID")
    hospital_id: uuid.UUID = Field(..., description="Issuing Hospital Organization ID")
    identifier_type: str = Field("MRN", max_length=50, description="Identifier type: MRN, SSN, NATIONAL_ID, PASSPORT")
    identifier_value: str = Field(..., max_length=100, description="Identifier string value")
    issuing_authority: Optional[str] = Field(None, max_length=150, description="Issuing authority name")
    is_primary: bool = Field(False, description="Whether this is the primary identifier for the hospital")
    is_active: bool = Field(True, description="Active status of identifier")


class PatientIdentifierCreate(PatientIdentifierBase):
    """Schema for creating a Patient Identifier."""

    pass


class PatientIdentifierRead(PatientIdentifierBase):
    """Schema for reading Patient Identifier details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
