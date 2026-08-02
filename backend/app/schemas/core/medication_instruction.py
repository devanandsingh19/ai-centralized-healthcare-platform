"""Pydantic DTO schemas for Medication Instruction management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class MedicationInstructionBase(BaseModel):
    """Base attributes for MedicationInstruction DTO."""

    code: str = Field(..., max_length=50, description="Instruction code e.g. WITH_FOOD")
    instruction_text: str = Field(..., description="Patient instruction text")
    language: str = Field("en", max_length=10, description="Language code")
    is_active: bool = Field(True, description="Whether instruction is active")


class MedicationInstructionCreate(MedicationInstructionBase):
    """Schema for creating a MedicationInstruction."""

    pass


class MedicationInstructionUpdate(BaseModel):
    """Schema for updating a MedicationInstruction."""

    code: Optional[str] = Field(None, max_length=50)
    instruction_text: Optional[str] = None
    language: Optional[str] = Field(None, max_length=10)
    is_active: Optional[bool] = None


class MedicationInstructionRead(MedicationInstructionBase):
    """Schema for reading MedicationInstruction details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
