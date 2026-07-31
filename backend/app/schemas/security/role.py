"""Pydantic DTO schemas for Role management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.security.permission import PermissionRead


class RoleBase(BaseModel):
    """Base attributes for Role DTO."""

    name: str = Field(
        ..., max_length=50, description="Unique role identifier (e.g. doctor, hospital_admin)"
    )
    display_name: str = Field(..., max_length=100, description="Human-readable role title")
    description: Optional[str] = Field(None, description="Detailed role description")
    is_system_role: bool = Field(False, description="Whether role is a protected system default")
    hospital_id: Optional[uuid.UUID] = Field(
        None, description="Associated hospital ID (NULL = global role)"
    )
    hierarchy_level: int = Field(0, ge=0, description="Role hierarchy level")


class RoleCreate(RoleBase):
    """Schema for creating a new Role."""

    permission_ids: Optional[list[uuid.UUID]] = Field(
        default=[], description="Initial permission IDs to assign"
    )


class RoleUpdate(BaseModel):
    """Schema for updating an existing Role."""

    name: Optional[str] = Field(None, max_length=50)
    display_name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    is_system_role: Optional[bool] = None
    hospital_id: Optional[uuid.UUID] = None
    hierarchy_level: Optional[int] = Field(None, ge=0)
    permission_ids: Optional[list[uuid.UUID]] = None


class RoleRead(RoleBase):
    """Schema for reading Role details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    hierarchy_level: int = 0
    is_system_role: bool = False
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
    permissions: Optional[list[PermissionRead]] = Field(default_factory=list)
