"""Pydantic DTO schemas for Immunization History audit log."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ImmunizationHistoryBase(BaseModel):
    """Base attributes for ImmunizationHistory DTO."""

    immunization_id: uuid.UUID = Field(..., description="Target Immunization ID")
    changed_by: Optional[uuid.UUID] = Field(None, description="User ID who made revision")
    previous_status: Optional[str] = Field(None, max_length=20)
    new_status: str = Field(..., max_length=20)
    change_reason: Optional[str] = Field(None, description="Reason for immunization revision")
    changed_at: datetime = Field(default_factory=datetime.utcnow)


class ImmunizationHistoryCreate(ImmunizationHistoryBase):
    """Schema for creating an ImmunizationHistory entry."""

    pass


class ImmunizationHistoryRead(ImmunizationHistoryBase):
    """Schema for reading ImmunizationHistory details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
