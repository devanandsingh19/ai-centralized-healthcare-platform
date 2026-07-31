"""Pydantic DTO schemas for OrganizationSettings management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OrganizationSettingsBase(BaseModel):
    """Base attributes for OrganizationSettings DTO."""

    hospital_id: uuid.UUID = Field(..., description="Target Organization / Hospital ID")
    theme: str = Field("light", max_length=50, description="UI theme preference")
    allowed_ip_ranges: Optional[str] = Field(None, description="Comma-separated CIDR IP ranges")
    session_timeout_minutes: int = Field(30, ge=1, le=1440, description="Session idle timeout")
    require_mfa: bool = Field(False, description="Enforce mandatory MFA for all hospital users")
    default_timezone: Optional[str] = Field("UTC", max_length=50)
    notification_email: Optional[EmailStr] = None
    features_enabled: Optional[dict[str, Any]] = None
    settings_json: Optional[dict[str, Any]] = None


class OrganizationSettingsCreate(OrganizationSettingsBase):
    """Schema for initializing OrganizationSettings."""

    pass


class OrganizationSettingsUpdate(BaseModel):
    """Schema for updating OrganizationSettings."""

    theme: Optional[str] = Field(None, max_length=50)
    allowed_ip_ranges: Optional[str] = None
    session_timeout_minutes: Optional[int] = Field(None, ge=1, le=1440)
    require_mfa: Optional[bool] = None
    default_timezone: Optional[str] = Field(None, max_length=50)
    notification_email: Optional[EmailStr] = None
    features_enabled: Optional[dict[str, Any]] = None
    settings_json: Optional[dict[str, Any]] = None


class OrganizationSettingsRead(OrganizationSettingsBase):
    """Schema for reading OrganizationSettings details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
