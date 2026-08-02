"""Pydantic DTO schemas for Result Verification management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ResultVerificationBase(BaseModel):
    """Base attributes for ResultVerification DTO."""

    verified_by: uuid.UUID = Field(..., description="User ID of verifier")
    verification_date: datetime = Field(default_factory=datetime.utcnow, description="Timestamp of verification sign-off")
    verification_type: str = Field("technician", max_length=30, description="Verification level: technician, pathologist, supervisor, final")
    notes: Optional[str] = Field(None, description="Verification notes")


class ResultVerificationCreate(ResultVerificationBase):
    """Schema for creating a ResultVerification sign-off."""

    pass


class ResultVerificationUpdate(BaseModel):
    """Schema for updating a ResultVerification sign-off."""

    verification_type: Optional[str] = Field(None, max_length=30)
    notes: Optional[str] = None


class ResultVerificationRead(ResultVerificationBase):
    """Schema for reading ResultVerification sign-off details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    result_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
