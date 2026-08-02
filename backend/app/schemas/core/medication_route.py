"""Pydantic DTO schemas for Medication Route management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class MedicationRouteBase(BaseModel):
    """Base attributes for MedicationRoute DTO."""

    code: str = Field(..., max_length=50, description="Route code e.g. oral, intravenous")
    name: str = Field(..., max_length=100, description="Route display name")
    abbreviation: Optional[str] = Field(None, max_length=20, description="Abbreviation e.g. PO, IV")
    description: Optional[str] = Field(None, description="Route description")
    is_active: bool = Field(True, description="Whether route is active")


class MedicationRouteCreate(MedicationRouteBase):
    """Schema for creating a MedicationRoute."""

    pass


class MedicationRouteUpdate(BaseModel):
    """Schema for updating a MedicationRoute."""

    code: Optional[str] = Field(None, max_length=50)
    name: Optional[str] = Field(None, max_length=100)
    abbreviation: Optional[str] = Field(None, max_length=20)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class MedicationRouteRead(MedicationRouteBase):
    """Schema for reading MedicationRoute details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
