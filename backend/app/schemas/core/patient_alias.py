"""Pydantic DTO schemas for Patient Alias."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PatientAliasBase(BaseModel):
    """Base attributes for Patient Alias DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    mpi_id: Optional[uuid.UUID] = Field(None, description="Master Patient Index ID")
    alias_first_name: Optional[str] = Field(None, max_length=100)
    alias_last_name: Optional[str] = Field(None, max_length=100)
    alias_type: str = Field("maiden_name", max_length=50, description="Alias type: maiden_name, nickname, legal_alias")


class PatientAliasCreate(PatientAliasBase):
    """Schema for creating a Patient Alias."""

    pass


class PatientAliasRead(PatientAliasBase):
    """Schema for reading Patient Alias details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
