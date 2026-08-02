"""Pydantic DTO schemas for Plan."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PlanBase(BaseModel):
    """Base attributes for Plan DTO."""

    medical_record_id: Optional[uuid.UUID] = Field(None, description="Parent Medical Record ID")
    encounter_id: uuid.UUID = Field(..., description="Associated Encounter ID")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    author_id: Optional[uuid.UUID] = Field(None, description="Author User ID")
    plan_text: str = Field(..., description="Plan details and orders")
    instructions: Optional[str] = Field(None, description="Patient care instructions")
    follow_up_date: Optional[date] = Field(None, description="Scheduled follow-up date")
    status: str = Field("proposed", max_length=20, description="Status: proposed, active, completed, cancelled")


class PlanCreate(PlanBase):
    """Schema for creating a Plan."""

    pass


class PlanUpdate(BaseModel):
    """Schema for updating a Plan."""

    plan_text: Optional[str] = None
    instructions: Optional[str] = None
    follow_up_date: Optional[date] = None
    status: Optional[str] = Field(None, max_length=20)


class PlanRead(PlanBase):
    """Schema for reading Plan details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
