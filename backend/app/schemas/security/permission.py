"""Pydantic DTO schemas for Permission management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PermissionBase(BaseModel):
    """Base attributes for Permission DTO."""

    resource: str = Field(
        ..., max_length=100, description="Target resource (e.g. patient, prescription)"
    )
    action: str = Field(
        ...,
        max_length=50,
        description="Allowed action (create, read, update, delete, export, approve, manage)",
    )
    description: Optional[str] = Field(None, description="Detailed permission description")
    module: str = Field(
        ..., max_length=50, description="Platform module name (core, integration, security, etc.)"
    )


class PermissionCreate(PermissionBase):
    """Schema for creating a new Permission."""

    pass


class PermissionUpdate(BaseModel):
    """Schema for updating an existing Permission."""

    resource: Optional[str] = Field(None, max_length=100)
    action: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = None
    module: Optional[str] = Field(None, max_length=50)


class PermissionRead(PermissionBase):
    """Schema for reading Permission details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
