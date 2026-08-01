"""Pydantic DTO schemas for ConnectorType management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class ConnectorTypeBase(BaseModel):
    """Base attributes for ConnectorType DTO."""

    name: str = Field(..., max_length=50, description="Connector type system identifier name")
    display_name: str = Field(..., max_length=100, description="Human-readable title")
    description: Optional[str] = Field(None, description="Detailed connector type description")
    category: str = Field(..., max_length=30, description="Connector category (rest_api, database, file_import, fhir, hl7)")
    config_schema: dict[str, Any] = Field(..., description="JSON schema defining configuration fields")
    icon: Optional[str] = Field(None, max_length=50, description="Icon identifier or SVG key")


class ConnectorTypeCreate(ConnectorTypeBase):
    """Schema for creating a new ConnectorType."""

    pass


class ConnectorTypeUpdate(BaseModel):
    """Schema for updating an existing ConnectorType."""

    name: Optional[str] = Field(None, max_length=50)
    display_name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    category: Optional[str] = Field(None, max_length=30)
    config_schema: Optional[dict[str, Any]] = None
    icon: Optional[str] = Field(None, max_length=50)


class ConnectorTypeRead(ConnectorTypeBase):
    """Schema for reading ConnectorType details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class ConnectorTypePaginatedResponse(BaseModel):
    """Paginated list response for ConnectorTypes."""

    items: list[ConnectorTypeRead]
    total: int = Field(..., ge=0, description="Total matching connector type records")
    page: int = Field(..., ge=1, description="Current page number")
    limit: int = Field(..., ge=1, description="Items per page")
    total_pages: int = Field(..., ge=0, description="Total available pages")
