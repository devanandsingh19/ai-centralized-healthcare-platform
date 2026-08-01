"""Pydantic DTO schemas for Patient Merge History."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class PatientMergeHistoryBase(BaseModel):
    """Base attributes for Patient Merge History DTO."""

    target_mpi_id: uuid.UUID = Field(..., description="Target MPI ID retaining canonical record")
    source_mpi_id: Optional[uuid.UUID] = Field(None, description="Source MPI ID being merged")
    target_patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    source_patient_id: uuid.UUID = Field(..., description="Source Patient ID being merged")
    merged_by_user_id: Optional[uuid.UUID] = Field(None, description="User ID performing merge")
    merge_reason: str = Field(..., description="Reason for merge execution")
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    snapshot_data: Optional[dict[str, Any]] = None
    status: str = Field("merged", max_length=20, description="Status: merged, unmerged")


class PatientMergeHistoryCreate(PatientMergeHistoryBase):
    """Schema for creating a Patient Merge History record."""

    pass


class PatientMergeHistoryRead(PatientMergeHistoryBase):
    """Schema for reading Patient Merge History details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
