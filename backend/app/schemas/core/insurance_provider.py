"""Pydantic DTO schemas for Insurance Provider."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


class InsuranceProviderBase(BaseModel):
    """Base attributes for Insurance Provider DTO."""

    payer_code: str = Field(..., min_length=2, max_length=50, description="Unique Payer Identification Code")
    name: str = Field(..., min_length=2, max_length=200, description="Insurance company name")
    plan_type: Optional[str] = Field(None, max_length=50, description="Plan type: HMO, PPO, EPO, POS, Medicare, Medicaid, Commercial")
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[EmailStr] = None
    website: Optional[str] = Field(None, max_length=255)
    portal_url: Optional[str] = Field(None, max_length=255, description="Portal URL for eligibility checks")
    claims_address: Optional[str] = None
    is_active: bool = Field(True, description="Payer active status")


class InsuranceProviderCreate(InsuranceProviderBase):
    """Schema for creating an Insurance Provider."""

    pass


class InsuranceProviderUpdate(BaseModel):
    """Schema for updating an Insurance Provider."""

    payer_code: Optional[str] = Field(None, min_length=2, max_length=50)
    name: Optional[str] = Field(None, min_length=2, max_length=200)
    plan_type: Optional[str] = Field(None, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[EmailStr] = None
    website: Optional[str] = Field(None, max_length=255)
    portal_url: Optional[str] = Field(None, max_length=255)
    claims_address: Optional[str] = None
    is_active: Optional[bool] = None


class InsuranceProviderRead(InsuranceProviderBase):
    """Schema for reading Insurance Provider details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
