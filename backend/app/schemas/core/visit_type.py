"""Pydantic DTO schemas for Visit Type reference data."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class VisitTypeBase(BaseModel):
    """Base attributes for VisitType DTO."""

    code: str = Field(..., max_length=50, description="Visit type code (e.g. outpatient, inpatient, emergency, telemedicine, home_visit)")
    name: str = Field(..., max_length=100, description="Display name of visit type")
    description: Optional[str] = Field(None, description="Detailed description")
    is_active: bool = Field(True, description="Whether visit type is active")


class VisitTypeCreate(VisitTypeBase):
    """Schema for creating a VisitType."""

    pass


class VisitTypeUpdate(BaseModel):
    """Schema for updating a VisitType."""

    code: Optional[str] = Field(None, max_length=50)
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class VisitTypeRead(VisitTypeBase):
    """Schema for reading VisitType details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
