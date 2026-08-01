"""Pydantic DTO schemas for Patient Insurance Policy."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PatientInsuranceBase(BaseModel):
    """Base attributes for Patient Insurance Policy DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    provider_id: uuid.UUID = Field(..., description="Insurance Provider / Carrier ID")
    policy_number: str = Field(..., min_length=1, max_length=100, description="Policy / Member ID number")
    group_number: Optional[str] = Field(None, max_length=100, description="Employer or plan group number")
    subscriber_name: str = Field(..., min_length=1, max_length=200, description="Primary policy subscriber full name")
    subscriber_id: Optional[str] = Field(None, max_length=100, description="Subscriber ID")
    subscriber_relationship: str = Field("self", max_length=50, description="Subscriber relationship: self, spouse, child, parent, other")
    coverage_type: str = Field("primary", max_length=50, description="Coverage priority: primary, secondary, tertiary")
    coverage_start_date: date = Field(..., description="Coverage effective start date")
    coverage_end_date: Optional[date] = Field(None, description="Coverage expiration date")
    copay_amount: Optional[float] = Field(None, ge=0.0, description="Standard copay amount")
    deductible_amount: Optional[float] = Field(None, ge=0.0, description="Annual deductible amount")
    validation_status: str = Field("pending", max_length=50, description="Validation status: pending, verified, rejected, expired")
    validation_date: Optional[datetime] = Field(None, description="Timestamp of eligibility check")
    notes: Optional[str] = None
    is_active: bool = Field(True, description="Policy active status")


class PatientInsuranceCreate(PatientInsuranceBase):
    """Schema for creating a Patient Insurance record."""

    pass


class PatientInsuranceUpdate(BaseModel):
    """Schema for updating a Patient Insurance record."""

    provider_id: Optional[uuid.UUID] = None
    policy_number: Optional[str] = Field(None, min_length=1, max_length=100)
    group_number: Optional[str] = Field(None, max_length=100)
    subscriber_name: Optional[str] = Field(None, min_length=1, max_length=200)
    subscriber_id: Optional[str] = Field(None, max_length=100)
    subscriber_relationship: Optional[str] = Field(None, max_length=50)
    coverage_type: Optional[str] = Field(None, max_length=50)
    coverage_start_date: Optional[date] = None
    coverage_end_date: Optional[date] = None
    copay_amount: Optional[float] = Field(None, ge=0.0)
    deductible_amount: Optional[float] = Field(None, ge=0.0)
    validation_status: Optional[str] = Field(None, max_length=50)
    validation_date: Optional[datetime] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class PatientInsuranceRead(PatientInsuranceBase):
    """Schema for reading Patient Insurance details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
