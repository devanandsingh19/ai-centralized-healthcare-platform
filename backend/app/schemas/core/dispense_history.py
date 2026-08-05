"""Pydantic DTO schemas for DispenseHistory tracking."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class DispenseHistoryBase(BaseModel):
    """Base attributes for DispenseHistory DTO."""

    dispense_id: uuid.UUID = Field(..., description="Target MedicationDispense ID")
    previous_status: Optional[str] = Field(None, max_length=30, description="Previous status")
    new_status: str = Field(..., max_length=30, description="New status after transition")
    changed_by_id: Optional[uuid.UUID] = Field(None, description="User ID who made change")
    changed_at: datetime = Field(..., description="Timestamp of status change")
    change_reason: Optional[str] = Field(None, description="Reason for status update")
    notes: Optional[str] = Field(None, description="Additional notes")


class DispenseHistoryCreate(DispenseHistoryBase):
    """Schema for creating a DispenseHistory audit record."""

    pass


class DispenseHistoryRead(DispenseHistoryBase):
    """Schema for reading DispenseHistory record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
