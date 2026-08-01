"""Pydantic DTO schemas for Master Patient Index (MPI)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class MasterPatientIndexBase(BaseModel):
    """Base attributes for Master Patient Index DTO."""

    eupid: str = Field(..., max_length=50, description="Enterprise Unique Patient ID")
    status: str = Field("active", max_length=20, description="MPI Status: active, merged, inactive")
    primary_patient_id: Optional[uuid.UUID] = Field(None, description="Primary canonical Patient ID")
    confidence_score: float = Field(1.0, ge=0.0, le=1.0, description="Confidence score of match")
    merged_into_mpi_id: Optional[uuid.UUID] = Field(None, description="Target MPI ID if merged")


class MasterPatientIndexCreate(MasterPatientIndexBase):
    """Schema for creating a new MPI record."""

    pass


class MasterPatientIndexRead(MasterPatientIndexBase):
    """Schema for reading MPI record details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
