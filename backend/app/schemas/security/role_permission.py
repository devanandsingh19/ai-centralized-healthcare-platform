"""Pydantic DTO schemas for RolePermission junction entity."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class RolePermissionBase(BaseModel):
    """Base attributes for RolePermission mapping."""

    role_id: uuid.UUID = Field(..., description="Role ID")
    permission_id: uuid.UUID = Field(..., description="Permission ID")


class RolePermissionCreate(RolePermissionBase):
    """Schema for mapping a Permission to a Role."""

    pass


class RolePermissionRead(RolePermissionBase):
    """Schema for reading RolePermission mapping details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    is_deleted: bool = False
