"""Pydantic DTO schemas for Diagnosis History audit trail."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class DiagnosisHistoryBase(BaseModel):
    """Base attributes for DiagnosisHistory DTO."""

    diagnosis_id: uuid.UUID = Field(..., description="Target Diagnosis ID")
    changed_by: Optional[uuid.UUID] = Field(None, description="User ID who made revision")
    previous_status: Optional[str] = Field(None, max_length=20)
    new_status: str = Field(..., max_length=20)
    previous_diagnosis_type: Optional[str] = Field(None, max_length=20)
    new_diagnosis_type: Optional[str] = Field(None, max_length=20)
    change_reason: Optional[str] = Field(None, description="Reason for diagnosis revision")
    changed_at: datetime = Field(default_factory=datetime.utcnow)


class DiagnosisHistoryCreate(DiagnosisHistoryBase):
    """Schema for creating a DiagnosisHistory audit entry."""

    pass


class DiagnosisHistoryRead(DiagnosisHistoryBase):
    """Schema for reading DiagnosisHistory details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
