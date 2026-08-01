"""
Database Connector Configuration Schemas and Enums.
"""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

from app.services.integration.connectors.types import BuiltinConnectorType


class DatabaseDialect(str, Enum):
    """Supported database SQL dialect types."""

    POSTGRES = "postgres_db"
    MYSQL = "mysql_db"
    MSSQL = "mssql_db"
    ORACLE = "oracle_db"


class ConnectionPoolConfig(BaseModel):
    """Database connection pool configuration options."""

    min_size: int = Field(1, ge=1, le=50, description="Minimum number of connections in pool")
    max_size: int = Field(10, ge=1, le=200, description="Maximum number of connections in pool")
    pool_timeout_seconds: float = Field(30.0, ge=1.0, description="Seconds to wait for an available connection")
    max_idle_seconds: float = Field(300.0, ge=10.0, description="Seconds before an idle connection is closed")
    connection_health_check_on_acquire: bool = Field(True, description="Ping connection when acquired from pool")


class IncrementalSyncConfig(BaseModel):
    """Configuration for incremental sync using cursor or watermark column."""

    enabled: bool = Field(False, description="Whether incremental sync is enabled")
    watermark_column: str = Field("updated_at", description="Column name used to track sync watermark")
    last_watermark_value: Optional[Any] = Field(None, description="Last sync watermark checkpoint value")
    watermark_type: str = Field("datetime", description="Type of watermark: datetime, integer, or string")
    batch_limit: int = Field(1000, ge=1, le=10000, description="Maximum rows per incremental sync fetch")


class DatabaseConnectorConfig(BaseModel):
    """Configuration payload for database connector instances."""

    dialect: DatabaseDialect = Field(..., description="Target database SQL dialect")
    host: str = Field("localhost", description="Database host server IP or domain")
    port: int = Field(5432, ge=1, le=65535, description="Database server port")
    database_name: str = Field(..., max_length=100, description="Target database or SID name")
    schema_name: Optional[str] = Field(None, description="Target schema name (optional for MySQL/Oracle)")
    username: str = Field(..., min_length=1, description="Database authentication username")
    password: Optional[str] = Field(None, description="Database authentication password")
    secret_ref: Optional[str] = Field(None, description="Secret manager reference key for password")
    ssl_mode: str = Field("prefer", description="SSL mode: disable, allow, prefer, require")
    connection_timeout_seconds: float = Field(10.0, ge=1.0, description="Connection timeout in seconds")
    read_only: bool = Field(True, description="Strict read-only flag. MUST remain True for external hospital DBs")
    pool_config: ConnectionPoolConfig = Field(default_factory=ConnectionPoolConfig, description="Connection pool settings")
    incremental_sync: IncrementalSyncConfig = Field(default_factory=IncrementalSyncConfig, description="Incremental sync settings")
    custom_options: dict[str, Any] = Field(default_factory=dict, description="Additional database-specific options")
