"""Pydantic DTO schemas for UserProfile management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class UserProfileBase(BaseModel):
    """Base attributes for UserProfile DTO."""

    user_id: uuid.UUID = Field(..., description="Target User ID")
    title: Optional[str] = Field(None, max_length=50, description="Honorific / Professional title")
    bio: Optional[str] = Field(None, description="Professional bio")
    specialization: Optional[str] = Field(
        None, max_length=100, description="Medical or administrative specialty"
    )
    license_number: Optional[str] = Field(
        None, max_length=50, description="Medical board license number"
    )
    qualification: Optional[str] = Field(
        None, max_length=200, description="Academic degrees & certifications"
    )
    experience_years: Optional[int] = Field(
        None, ge=0, description="Years of professional experience"
    )
    department_id: Optional[uuid.UUID] = Field(None, description="Assigned Department ID")
    address: Optional[str] = Field(None, description="Street address")
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    emergency_contact_name: Optional[str] = Field(None, max_length=100)
    emergency_contact_phone: Optional[str] = Field(None, max_length=20)
    date_of_birth: Optional[datetime] = None
    gender: Optional[str] = Field(None, max_length=20)


class UserProfileCreate(UserProfileBase):
    """Schema for creating a UserProfile."""

    pass


class UserProfileUpdate(BaseModel):
    """Schema for updating a UserProfile."""

    title: Optional[str] = Field(None, max_length=50)
    bio: Optional[str] = None
    specialization: Optional[str] = Field(None, max_length=100)
    license_number: Optional[str] = Field(None, max_length=50)
    qualification: Optional[str] = Field(None, max_length=200)
    experience_years: Optional[int] = Field(None, ge=0)
    department_id: Optional[uuid.UUID] = None
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    emergency_contact_name: Optional[str] = Field(None, max_length=100)
    emergency_contact_phone: Optional[str] = Field(None, max_length=20)
    date_of_birth: Optional[datetime] = None
    gender: Optional[str] = Field(None, max_length=20)


class UserProfileRead(UserProfileBase):
    """Schema for reading UserProfile details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
