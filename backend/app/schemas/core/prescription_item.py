"""Pydantic DTO schemas for Prescription Item management."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PrescriptionItemBase(BaseModel):
    """Base attributes for PrescriptionItem DTO."""

    medication_id: uuid.UUID = Field(..., description="Target Medication ID")
    route_id: Optional[uuid.UUID] = Field(None, description="Medication Route ID")
    frequency_id: Optional[uuid.UUID] = Field(None, description="Medication Frequency ID")
    instruction_id: Optional[uuid.UUID] = Field(None, description="Medication Instruction ID")
    dosage: str = Field(..., max_length=100, description="Dose amount e.g. 500 mg, 1 tablet")
    frequency: str = Field(..., max_length=100, description="Frequency text e.g. Twice daily, BID")
    route: Optional[str] = Field(None, max_length=50, description="Route text e.g. oral, IV")
    duration_days: Optional[int] = Field(None, description="Treatment duration in days")
    quantity: Optional[int] = Field(None, description="Total quantity dispensed")
    refills_allowed: int = Field(0, description="Number of authorized refills")
    refills_used: int = Field(0, description="Number of refills already dispensed")
    instructions: Optional[str] = Field(None, description="Special administration instructions")
    start_date: Optional[date] = Field(None, description="Prescription start date")
    end_date: Optional[date] = Field(None, description="Prescription end date")
    status: str = Field("active", max_length=30, description="Status: active, completed, discontinued, substituted, cancelled")
    discontinuation_reason: Optional[str] = Field(None, description="Reason if discontinued")


class PrescriptionItemCreate(PrescriptionItemBase):
    """Schema for creating a PrescriptionItem."""

    pass


class PrescriptionItemUpdate(BaseModel):
    """Schema for updating a PrescriptionItem."""

    dosage: Optional[str] = Field(None, max_length=100)
    frequency: Optional[str] = Field(None, max_length=100)
    route: Optional[str] = Field(None, max_length=50)
    duration_days: Optional[int] = None
    quantity: Optional[int] = None
    refills_allowed: Optional[int] = None
    refills_used: Optional[int] = None
    instructions: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    status: Optional[str] = Field(None, max_length=30)
    discontinuation_reason: Optional[str] = None


class PrescriptionItemRead(PrescriptionItemBase):
    """Schema for reading PrescriptionItem details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    prescription_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
