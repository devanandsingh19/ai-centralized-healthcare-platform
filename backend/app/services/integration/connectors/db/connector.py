"""
Database Connector implementation for PostgreSQL, MySQL, SQL Server, and Oracle.
"""

import logging
from typing import Any, Optional

from app.services.integration.connectors.base import (
    BaseConnector,
    ConnectionHealth,
    ConnectorConfig,
    ConnectorStatus,
    HealthStatus,
)
from app.services.integration.connectors.db.config import DatabaseConnectorConfig, DatabaseDialect
from app.services.integration.connectors.db.dialects import get_dialect_strategy
from app.services.integration.connectors.db.pool import MockDatabaseConnectionPool
from app.services.integration.connectors.db.security import ReadOnlyQueryValidator, ReadOnlyViolationError
from app.services.integration.connectors.db.sync import IncrementalSyncManager
from app.services.integration.connectors.registry import register_connector

logger = logging.getLogger(__name__)


@register_connector("postgres_db")
@register_connector("mysql_db")
@register_connector("mssql_db")
@register_connector("oracle_db")
class DatabaseConnector(BaseConnector):
    """
    Hospital Integration Engine Database Connector.

    Supports PostgreSQL, MySQL, SQL Server, and Oracle databases.
    Enforces strict read-only connections, connection pooling, parameterized queries,
    and incremental synchronization watermark tracking.
    """

    def __init__(self, config: ConnectorConfig) -> None:
        super().__init__(config)
        self.db_config = self._parse_db_config(config.connection_config, config.connector_type)
        self.dialect_strategy = get_dialect_strategy(self.db_config.dialect)
        self.pool = MockDatabaseConnectionPool(self.db_config, self.dialect_strategy)
        self.sync_manager = IncrementalSyncManager(self.db_config.incremental_sync, self.dialect_strategy)
        self._is_connected = False

    def _parse_db_config(self, raw_connection_config: dict[str, Any], connector_type: str) -> DatabaseConnectorConfig:
        """Parse raw connection dictionary into validated DatabaseConnectorConfig."""
        payload = dict(raw_connection_config)
        if "dialect" not in payload:
            payload["dialect"] = connector_type

        # Always force read_only=True to guarantee no writes to external hospital DBs
        payload["read_only"] = True
        return DatabaseConnectorConfig(**payload)

    async def initialize(self) -> None:
        """Initialize connection pool and prepare database connector."""
        logger.info("Initializing database connector '%s' (dialect: %s)", self.connector_id, self.db_config.dialect.value)
        await self.pool.initialize()
        self._status = ConnectorStatus.DRAFT

    async def connect(self) -> None:
        """Establish active database connection handle from pool."""
        logger.info("Connecting database connector %s", self.connector_id)
        if not self.pool.is_initialized:
            await self.initialize()

        handle = await self.pool.acquire()
        try:
            await handle.ping(self.dialect_strategy.ping_query)
            self._is_connected = True
            self._status = ConnectorStatus.ACTIVE
        finally:
            await self.pool.release(handle)

    async def disconnect(self) -> None:
        """Close connection pool and release resources."""
        logger.info("Disconnecting database connector %s", self.connector_id)
        await self.pool.close()
        self._is_connected = False
        self._status = ConnectorStatus.DEACTIVATED

    async def fetch_data(self, params: Optional[dict[str, Any]] = None) -> list[dict[str, Any]]:
        """
        Extract data records from hospital database strictly via read-only parameterized queries.

        :param params: Optional parameters dictionary:
                       - 'sql': Custom SELECT SQL statement
                       - 'table_name': Table name for incremental sync or standard SELECT
                       - 'select_columns': List of column names to extract
                       - 'query_params': Parameter bindings dict or tuple
        :return: List of extracted record dictionaries.
        """
        params = params or {}
        custom_sql = params.get("sql")
        table_name = params.get("table_name", "patients")
        select_columns = params.get("select_columns")
        query_params = params.get("query_params")

        # Determine SQL statement to execute
        if custom_sql:
            # Enforce read-only security validation
            sql_to_execute = ReadOnlyQueryValidator.validate_query(custom_sql)
            bind_params = query_params
        elif self.db_config.incremental_sync.enabled:
            sql_to_execute, bind_params = self.sync_manager.prepare_sync_query(
                table_name=table_name,
                select_columns=select_columns,
            )
            # Re-validate generated incremental SQL string
            sql_to_execute = ReadOnlyQueryValidator.validate_query(sql_to_execute)
        else:
            cols = ", ".join(self.dialect_strategy.quote_identifier(c) for c in select_columns) if select_columns else "*"
            tbl = self.dialect_strategy.quote_identifier(table_name)
            sql_raw = f"SELECT {cols} FROM {tbl};"
            sql_to_execute = ReadOnlyQueryValidator.validate_query(sql_raw)
            bind_params = query_params

        handle = await self.pool.acquire()
        try:
            records = await handle.execute_read(sql_to_execute, bind_params)
            if self.db_config.incremental_sync.enabled:
                self.sync_manager.update_watermark_from_records(records)
            return records
        finally:
            await self.pool.release(handle)

    async def test_connection(self) -> ConnectionHealth:
        """Execute connectivity ping test against target database."""
        try:
            if not self.pool.is_initialized:
                await self.pool.initialize()

            handle = await self.pool.acquire()
            try:
                latency_ms = await handle.ping(self.dialect_strategy.ping_query)
                pool_stats = self.pool.get_stats()
                return ConnectionHealth(
                    status=HealthStatus.HEALTHY,
                    latency_ms=latency_ms,
                    message=f"Database '{self.db_config.database_name}' reachable via dialect {self.db_config.dialect.value}",
                    details={
                        "dialect": self.db_config.dialect.value,
                        "host": self.db_config.host,
                        "port": self.db_config.port,
                        "database_name": self.db_config.database_name,
                        "read_only": self.db_config.read_only,
                        "pool_stats": pool_stats,
                    },
                )
            finally:
                await self.pool.release(handle)
        except Exception as exc:
            logger.warning("Database connection health test failed for %s: %s", self.connector_id, exc)
            return ConnectionHealth(
                status=HealthStatus.UNREACHABLE,
                latency_ms=0.0,
                message=f"Database connection error: {str(exc)}",
                details={"error": str(exc)},
            )


@register_connector("postgres_db")
class PostgresDatabaseConnector(DatabaseConnector):
    """PostgreSQL Database Connector subclass."""

    pass


@register_connector("mysql_db")
class MysqlDatabaseConnector(DatabaseConnector):
    """MySQL Database Connector subclass."""

    pass


@register_connector("mssql_db")
class MssqlDatabaseConnector(DatabaseConnector):
    """SQL Server Database Connector subclass."""

    pass


@register_connector("oracle_db")
class OracleDatabaseConnector(DatabaseConnector):
    """Oracle Database Connector subclass."""

    pass
