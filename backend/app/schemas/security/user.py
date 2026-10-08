"""Pydantic DTO schemas for User management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.schemas.security.role import RoleRead


class UserBase(BaseModel):
    """Base attributes for User DTO."""

    email: str = Field(..., max_length=255, description="Unique user email address")
    first_name: str = Field(..., max_length=100, description="First name")
    last_name: str = Field(..., max_length=100, description="Last name")
    phone: Optional[str] = Field(None, max_length=20, description="Contact phone number")
    avatar_url: Optional[str] = Field(None, max_length=500, description="Avatar image URL")
    status: str = Field(
        "pending", description="Account status (active, pending, suspended, locked, deactivated)"
    )
    hospital_id: Optional[uuid.UUID] = Field(None, description="Primary hospital affiliation ID")
    patient_id: Optional[uuid.UUID] = Field(None, description="Linked patient profile ID if patient user")
    is_mfa_enabled: bool = Field(
        False, description="Whether Multi-Factor Authentication is enabled"
    )

    @field_validator("first_name", "last_name")
    @classmethod
    def sanitize_names(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Name cannot be empty or whitespace only")
        if any(bad in cleaned.lower() for bad in ("<script", "</script", "javascript:", "<html")):
            raise ValueError("Invalid characters or potential script tag detected in name field")
        return cleaned

    @field_validator("phone")
    @classmethod
    def sanitize_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            return None
        if any(bad in cleaned.lower() for bad in ("<script", "</script", "javascript:", "<html", ";", "--")):
            raise ValueError("Invalid characters or potential injection string detected in phone field")
        return cleaned

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        valid_statuses = {"active", "pending", "suspended", "locked", "deactivated"}
        if v.lower() not in valid_statuses:
            raise ValueError(f"Status must be one of {valid_statuses}")
        return v.lower()


class UserCreate(UserBase):
    """Schema for registering or creating a new User."""

    password: str = Field(..., min_length=8, max_length=128, description="Raw plain text password")
    role_ids: Optional[list[uuid.UUID]] = Field(
        default_factory=list, description="Initial role IDs to assign"
    )


class UserUpdate(BaseModel):
    """Schema for updating User profile."""

    email: Optional[str] = None
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    avatar_url: Optional[str] = Field(None, max_length=500)
    status: Optional[str] = None
    hospital_id: Optional[uuid.UUID] = None
    patient_id: Optional[uuid.UUID] = None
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


class UserPaginatedResponse(BaseModel):
    """Paginated list response for users."""

    items: list[UserRead]
    total: int = Field(..., ge=0, description="Total matching user records")
    page: int = Field(..., ge=1, description="Current page number")
    limit: int = Field(..., ge=1, description="Items per page")
    total_pages: int = Field(..., ge=0, description="Total available pages")


class UserRoleAssignRequest(BaseModel):
    """Request schema for assigning role(s) to a user."""

    role_ids: list[uuid.UUID] = Field(
        ..., min_length=1, description="List of Role UUIDs to assign to user"
    )


class UserRoleRemoveRequest(BaseModel):
    """Request schema for removing role(s) from a user."""

    role_ids: list[uuid.UUID] = Field(
        ..., min_length=1, description="List of Role UUIDs to revoke from user"
    )


class AdminResetPasswordRequest(BaseModel):
    """Request schema for administrative password resets."""

    new_password: str = Field(
        ..., min_length=8, max_length=128, description="New raw plain text password"
    )
