"""Pydantic DTO schemas for User management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.security.role import RoleRead


class UserBase(BaseModel):
    """Base attributes for User DTO."""

    email: EmailStr = Field(..., description="Unique user email address")
    first_name: str = Field(..., max_length=100, description="First name")
    last_name: str = Field(..., max_length=100, description="Last name")
    phone: Optional[str] = Field(None, max_length=20, description="Contact phone number")
    avatar_url: Optional[str] = Field(None, max_length=500, description="Avatar image URL")
    status: str = Field(
        "pending", description="Account status (active, pending, suspended, locked, deactivated)"
    )
    hospital_id: Optional[uuid.UUID] = Field(None, description="Primary hospital affiliation ID")
    is_mfa_enabled: bool = Field(
        False, description="Whether Multi-Factor Authentication is enabled"
    )


class UserCreate(UserBase):
    """Schema for registering or creating a new User."""

    password: str = Field(..., min_length=8, max_length=128, description="Raw plain text password")
    role_ids: Optional[list[uuid.UUID]] = Field(
        default=[], description="Initial role IDs to assign"
    )


class UserUpdate(BaseModel):
    """Schema for updating User profile."""

    email: Optional[EmailStr] = None
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    avatar_url: Optional[str] = Field(None, max_length=500)
    status: Optional[str] = None
    hospital_id: Optional[uuid.UUID] = None
    is_mfa_enabled: Optional[bool] = None
    password: Optional[str] = Field(None, min_length=8, max_length=128)


class UserRead(UserBase):
    """Schema for reading User details (sensitive attributes like password_hash are excluded)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email_verified_at: Optional[datetime] = None
    failed_login_attempts: int = 0
    locked_until: Optional[datetime] = None
    last_login_at: Optional[datetime] = None
    password_changed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
    roles: Optional[list[RoleRead]] = Field(default_factory=list)
