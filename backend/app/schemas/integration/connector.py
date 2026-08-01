"""
Pydantic DTO Schemas for Connector management, configuration, testing, and health checks.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class ConnectorBase(BaseModel):
    """Base fields for Connector DTOs."""

    name: str = Field(..., min_length=2, max_length=100, description="Connector display name")
    description: Optional[str] = Field(None, max_length=500, description="Optional description")
    connector_type: str = Field(..., min_length=2, max_length=50, description="Connector category type (rest_api, postgres_db, csv_import, etc.)")
    status: str = Field("active", description="Connector status: active, inactive, error, maintenance")


class ConnectorCreate(ConnectorBase):
    """Request payload for creating a new Connector."""

    hospital_id: uuid.UUID = Field(..., description="Target hospital organization UUID")
    config: dict[str, Any] = Field(default_factory=dict, description="Protocol configuration dictionary")


class ConnectorUpdate(BaseModel):
    """Request payload for updating an existing Connector."""

    name: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    status: Optional[str] = Field(None)
    config: Optional[dict[str, Any]] = Field(None)


class ConnectorRead(ConnectorBase):
    """Response DTO for Connector entities."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    hospital_id: uuid.UUID
    health_status: str = Field("healthy")
    last_health_check_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class ConnectorConfigRead(BaseModel):
    """Response DTO for Connector configuration endpoint."""

    connector_id: uuid.UUID
    connector_type: str
    config: dict[str, Any]


class ConnectorConfigUpdate(BaseModel):
    """Request payload for updating Connector configuration."""

    config: dict[str, Any] = Field(..., description="Updated protocol configuration dictionary")


class TestConnectionResult(BaseModel):
    """Response DTO for run test connection operation."""

    success: bool = Field(..., description="Whether diagnostic connection test succeeded")
    latency_ms: float = Field(0.0, ge=0.0, description="Connection latency in milliseconds")
    message: str = Field(..., description="Diagnostic result message")
    details: dict[str, Any] = Field(default_factory=dict, description="Additional diagnostic metadata")


class ConnectorHealthRead(BaseModel):
    """Response DTO for connector health endpoint."""

    connector_id: uuid.UUID
    health_status: str = Field(..., description="healthy, unhealthy, degraded, unknown")
    latency_ms: float = Field(0.0, ge=0.0)
    message: str = Field(...)
    checked_at: datetime = Field(default_factory=datetime.utcnow)


class ConnectorPaginatedResponse(BaseModel):
    """Paginated response payload for connectors list."""

    items: list[ConnectorRead]
    total: int = Field(..., ge=0)
    page: int = Field(..., ge=1)
    size: int = Field(..., ge=1)
    pages: int = Field(..., ge=0)
