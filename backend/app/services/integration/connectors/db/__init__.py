"""
Hospital Integration Engine Database Connectors Subpackage.
"""

from app.services.integration.connectors.db.config import (
    ConnectionPoolConfig,
    DatabaseConnectorConfig,
    DatabaseDialect,
    IncrementalSyncConfig,
)
from app.services.integration.connectors.db.connector import (
    DatabaseConnector,
    MssqlDatabaseConnector,
    MysqlDatabaseConnector,
    OracleDatabaseConnector,
    PostgresDatabaseConnector,
)
from app.services.integration.connectors.db.dialects import (
    DatabaseDialectStrategy,
    MssqlDialect,
    MysqlDialect,
    OracleDialect,
    PostgresDialect,
    get_dialect_strategy,
)
from app.services.integration.connectors.db.pool import (
    DatabaseConnectionHandle,
    DatabaseConnectionPool,
    MockDatabaseConnectionHandle,
    MockDatabaseConnectionPool,
)
from app.services.integration.connectors.db.security import (
    ReadOnlyQueryValidator,
    ReadOnlyViolationError,
)
from app.services.integration.connectors.db.sync import IncrementalSyncManager

__all__ = [
    "ConnectionPoolConfig",
    "DatabaseConnectionHandle",
    "DatabaseConnectionPool",
    "DatabaseConnector",
    "DatabaseConnectorConfig",
    "DatabaseDialect",
    "DatabaseDialectStrategy",
    "IncrementalSyncConfig",
    "IncrementalSyncManager",
    "MockDatabaseConnectionHandle",
    "MockDatabaseConnectionPool",
    "MssqlDatabaseConnector",
    "MssqlDialect",
    "MysqlDatabaseConnector",
    "MysqlDialect",
    "OracleDatabaseConnector",
    "OracleDialect",
    "PostgresDatabaseConnector",
    "PostgresDialect",
    "ReadOnlyQueryValidator",
    "ReadOnlyViolationError",
    "get_dialect_strategy",
]
