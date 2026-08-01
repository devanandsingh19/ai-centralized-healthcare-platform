"""
Abstract base class and core data contracts for Hospital Integration Engine Connectors.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

from app.services.integration.connectors.types import ConnectorCategory, BuiltinConnectorType


class ConnectorStatus(str, Enum):
    """Lifecycle status of a hospital connector."""

    DRAFT = "draft"
    TESTING = "testing"
    ACTIVE = "active"
    PAUSED = "paused"
    ERROR = "error"
    DEACTIVATED = "deactivated"


class HealthStatus(str, Enum):
    """Health check evaluation states for a connector."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNREACHABLE = "unreachable"
    UNKNOWN = "unknown"


class ConnectionHealth(BaseModel):
    """Value object capturing a single connection health check result."""

    status: HealthStatus
    latency_ms: float = Field(0.0, ge=0.0, description="Round-trip ping or connection latency in ms")
    message: str = Field("Health check executed", description="Diagnostic summary message")
    details: dict[str, Any] = Field(default_factory=dict, description="Additional health diagnostic metrics")
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ConnectorConfig(BaseModel):
    """Validated runtime configuration object passed to a connector instance."""

    connector_id: uuid.UUID
    hospital_id: uuid.UUID
    connector_type: str = Field(..., description="Canonical connector type name (e.g. rest_api, fhir_r4)")
    name: str = Field(..., max_length=100, description="Human readable connector instance name")
    connection_config: dict[str, Any] = Field(..., description="Connector specific connection settings")
    sync_interval_minutes: Optional[int] = Field(15, ge=1, description="Interval between scheduled sync runs")
    sync_direction: str = Field("inbound", description="Direction: inbound, outbound, or bidirectional")
    error_threshold: int = Field(100, ge=1, description="Error limit before auto-pausing connector")
    is_active: bool = Field(True, description="Whether connector instance is active")


class BaseConnector(ABC):
    """
    Abstract Base Class for all Hospital Integration Engine Connectors.

    Enforces SOLID design principles:
    - Single Responsibility: Manages protocol level connection and raw data extraction.
    - Open/Closed: New connector types (REST, DB, FHIR, HL7, File) extend BaseConnector without modifying core engine.
    - Liskov Substitution: Any BaseConnector subclass can be interchanged by the engine.
    - Interface Segregation: Concise contract limited to connection, lifecycle, and data fetch.
    - Dependency Inversion: Engine depends on BaseConnector abstraction rather than concrete integrations.
    """

    def __init__(self, config: ConnectorConfig) -> None:
        self._config = config
        self._status = ConnectorStatus.DRAFT

    @property
    def config(self) -> ConnectorConfig:
        """Return connector configuration."""
        return self._config

    @property
    def status(self) -> ConnectorStatus:
        """Return current lifecycle status."""
        return self._status

    @property
    def connector_id(self) -> uuid.UUID:
        """Return connector UUID."""
        return self._config.connector_id

    @property
    def hospital_id(self) -> uuid.UUID:
        """Return hospital UUID."""
        return self._config.hospital_id

    @property
    def connector_type(self) -> str:
        """Return connector type identifier."""
        return self._config.connector_type

    @abstractmethod
    async def initialize(self) -> None:
        """Validate configuration, initialize internal pools, and prepare connector for connection."""
        pass

    @abstractmethod
    async def connect(self) -> None:
        """Establish active remote or database connection to target hospital system."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Gracefully release connection resources, handles, or sockets."""
        pass

    @abstractmethod
    async def fetch_data(self, params: Optional[dict[str, Any]] = None) -> list[dict[str, Any]]:
        """
        Extract raw data payload records from the hospital source system.

        :param params: Optional extraction criteria (e.g. date range, record limit, endpoint path).
        :return: List of raw dictionary records extracted from hospital system.
        """
        pass

    @abstractmethod
    async def test_connection(self) -> ConnectionHealth:
        """
        Execute connectivity diagnostic test against hospital target system.

        :return: ConnectionHealth metric payload.
        """
        pass
