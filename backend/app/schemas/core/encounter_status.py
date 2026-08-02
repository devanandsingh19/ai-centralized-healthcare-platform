"""Pydantic DTO schemas for Encounter Status reference data."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class EncounterStatusBase(BaseModel):
    """Base attributes for EncounterStatus DTO."""

    code: str = Field(..., max_length=50, description="Encounter status code (e.g. planned, arrived, in_progress, on_hold, completed, cancelled, discharged)")
    name: str = Field(..., max_length=100, description="Display name of encounter status")
    description: Optional[str] = Field(None, description="Detailed description")
    is_active: bool = Field(True, description="Whether encounter status is active")


class EncounterStatusCreate(EncounterStatusBase):
    """Schema for creating an EncounterStatus."""

    pass


class EncounterStatusUpdate(BaseModel):
    """Schema for updating an EncounterStatus."""

    code: Optional[str] = Field(None, max_length=50)
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class EncounterStatusRead(EncounterStatusBase):
    """Schema for reading EncounterStatus details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
