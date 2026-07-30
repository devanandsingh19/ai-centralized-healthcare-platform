"""Pydantic DTO schemas for UserRole junction entity."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class UserRoleBase(BaseModel):
    """Base attributes for UserRole assignment."""

    user_id: uuid.UUID = Field(..., description="Target User ID")
    role_id: uuid.UUID = Field(..., description="Assigned Role ID")
    assigned_by: Optional[uuid.UUID] = Field(None, description="User ID of assigner")
    assigned_at: Optional[datetime] = Field(None, description="Timestamp when assigned")
    expires_at: Optional[datetime] = Field(None, description="Optional role expiration timestamp")


class UserRoleCreate(BaseModel):
    """Schema for assigning a Role to a User."""

    user_id: uuid.UUID
    role_id: uuid.UUID
    expires_at: Optional[datetime] = None


class UserRoleRead(UserRoleBase):
    """Schema for reading UserRole details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    is_deleted: bool = False
