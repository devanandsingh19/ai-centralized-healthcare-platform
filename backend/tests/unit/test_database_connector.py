"""
Unit tests for Database Connectors, Read-Only Guardrails, SQL Dialects, Connection Pooling, and Incremental Sync.
"""

import uuid
import pytest

from app.services.integration.connectors import (
    BuiltinConnectorType,
    ConnectorConfig,
    ConnectorFactory,
    ConnectorRegistry,
    ConnectorStatus,
    DatabaseConnector,
    DatabaseConnectorConfig,
    DatabaseDialect,
    HealthStatus,
    IncrementalSyncManager,
    MockDatabaseConnectionPool,
    MssqlDatabaseConnector,
    MysqlDatabaseConnector,
    OracleDatabaseConnector,
    PostgresDatabaseConnector,
    ReadOnlyQueryValidator,
    ReadOnlyViolationError,
    get_dialect_strategy,
)


@pytest.fixture
def base_db_connection_config():
    """Return base connection config payload for database connector."""
    return {
        "dialect": "postgres_db",
        "host": "db.hospital.org",
        "port": 5432,
        "database_name": "ehr_records",
        "schema_name": "public",
        "username": "read_only_user",
        "password": "secret_password",
        "ssl_mode": "require",
        "read_only": True,
        "pool_config": {
            "min_size": 2,
            "max_size": 5,
        },
        "incremental_sync": {
            "enabled": True,
            "watermark_column": "updated_at",
            "last_watermark_value": "2026-08-01T00:00:00Z",
            "batch_limit": 500,
        },
    }


def test_database_connector_config_parsing(base_db_connection_config):
    """Verify DatabaseConnectorConfig Pydantic model parsing and validation."""
    config = DatabaseConnectorConfig(**base_db_connection_config)
    assert config.dialect == DatabaseDialect.POSTGRES
    assert config.host == "db.hospital.org"
    assert config.port == 5432
    assert config.database_name == "ehr_records"
    assert config.read_only is True
    assert config.pool_config.min_size == 2
    assert config.pool_config.max_size == 5
    assert config.incremental_sync.enabled is True
    assert config.incremental_sync.watermark_column == "updated_at"


def test_read_only_query_validator_valid_queries():
    """Verify ReadOnlyQueryValidator allows valid SELECT and CTE statements."""
    valid_queries = [
        "SELECT * FROM patients WHERE status = 'active';",
        "WITH recent_patients AS (SELECT id, name FROM patients) SELECT * FROM recent_patients;",
        "SELECT id, name, updated_at FROM medical_records WHERE updated_at > $1 ORDER BY updated_at ASC LIMIT $2",
        "-- Inline comment\nSELECT id FROM lab_results",
        "/* Multi-line \n comment */ SELECT count(*) FROM encounters",
    ]
    for q in valid_queries:
        clean = ReadOnlyQueryValidator.validate_query(q)
        assert clean.upper().startswith("SELECT") or clean.upper().startswith("WITH")


def test_read_only_query_validator_rejects_mutations():
    """Verify ReadOnlyQueryValidator strictly rejects non-read-only SQL statements."""
    mutations = [
        "INSERT INTO patients (name) VALUES ('John')",
        "UPDATE patients SET name = 'Hacked' WHERE id = 1",
        "DELETE FROM medical_records WHERE 1=1",
        "DROP TABLE audit_logs",
        "ALTER TABLE users ADD COLUMN is_admin BOOLEAN",
        "TRUNCATE TABLE lab_results",
        "EXEC sp_executesql N'SELECT 1'",
        "MERGE INTO target USING source ON target.id = source.id",
        "CREATE TABLE test (id INT)",
        "GRANT ALL PRIVILEGES ON DATABASE ehr TO malicious_user",
        "SELECT * FROM patients; DROP TABLE patients;",
    ]
    for m in mutations:
        with pytest.raises(ReadOnlyViolationError):
            ReadOnlyQueryValidator.validate_query(m)


def test_sql_dialect_strategies():
    """Verify SQL dialect strategies for PostgreSQL, MySQL, SQL Server, and Oracle."""
    pg = get_dialect_strategy("postgres_db")
    mysql = get_dialect_strategy("mysql_db")
    mssql = get_dialect_strategy("mssql_db")
    oracle = get_dialect_strategy("oracle_db")

    # Quoting identifiers
    assert pg.quote_identifier("patients") == '"patients"'
    assert mysql.quote_identifier("patients") == "`patients`"
    assert mssql.quote_identifier("patients") == "[patients]"
    assert oracle.quote_identifier("patients") == '"PATIENTS"'

    # Parameter placeholders
    assert pg.format_parameter_placeholder(1) == "$1"
    assert mysql.format_parameter_placeholder(1) == "%s"
    assert mssql.format_parameter_placeholder(1) == ":1"
    assert oracle.format_parameter_placeholder(1) == ":1"

    # Ping queries
    assert pg.ping_query == "SELECT 1;"
    assert oracle.ping_query == "SELECT 1 FROM DUAL;"

    # Incremental sync query building
    pg_sql, pg_params = pg.build_incremental_query("patients", "updated_at", ["id", "name"])
    assert "LIMIT $2" in pg_sql
    assert pg_params == ["watermark", "limit"]

    oracle_sql, oracle_params = oracle.build_incremental_query("patients", "updated_at", ["id", "name"])
    assert "FETCH FIRST :2 ROWS ONLY" in oracle_sql


@pytest.mark.asyncio
async def test_connection_pool_lifecycle(base_db_connection_config):
    """Verify MockDatabaseConnectionPool initialization, acquire, release, and stats."""
    db_config = DatabaseConnectorConfig(**base_db_connection_config)
    dialect = get_dialect_strategy(db_config.dialect)
    pool = MockDatabaseConnectionPool(db_config, dialect)

    await pool.initialize()
    assert pool.is_initialized is True

    stats = pool.get_stats()
    assert stats["total_connections"] == 2
    assert stats["active_connections"] == 0
    assert stats["idle_connections"] == 2

    # Acquire handle
    handle = await pool.acquire()
    assert handle.in_use is True
    stats_after_acquire = pool.get_stats()
    assert stats_after_acquire["active_connections"] == 1

    # Release handle
    await pool.release(handle)
    assert handle.in_use is False
    stats_after_release = pool.get_stats()
    assert stats_after_release["active_connections"] == 0

    await pool.close()
    assert pool.is_closed is True


def test_incremental_sync_manager():
    """Verify IncrementalSyncManager watermark handling and query generation."""
    dialect = get_dialect_strategy("postgres_db")
    sync_config = DatabaseConnectorConfig(
        dialect=DatabaseDialect.POSTGRES,
        database_name="ehr",
        username="user",
        incremental_sync={
            "enabled": True,
            "watermark_column": "updated_at",
            "last_watermark_value": "2026-08-01T10:00:00Z",
            "batch_limit": 100,
        },
    ).incremental_sync

    manager = IncrementalSyncManager(sync_config, dialect)
    sql, params = manager.prepare_sync_query("patients", ["id", "updated_at"])
    assert "WHERE \"updated_at\" > $1" in sql
    assert params == ["2026-08-01T10:00:00Z", 100]

    # Watermark update test
    records = [
        {"id": "PAT-1", "updated_at": "2026-08-01T10:30:00Z"},
        {"id": "PAT-2", "updated_at": "2026-08-01T11:45:00Z"},
    ]
    new_watermark = manager.update_watermark_from_records(records)
    assert new_watermark == "2026-08-01T11:45:00Z"
    assert manager.last_watermark == "2026-08-01T11:45:00Z"


@pytest.mark.asyncio
async def test_database_connector_execution_and_health(base_db_connection_config):
    """Verify DatabaseConnector lifecycle, connection testing, and read-only data extraction."""
    config = ConnectorConfig(
        connector_id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        connector_type="postgres_db",
        name="General Hospital Postgres Connector",
        connection_config=base_db_connection_config,
    )

    connector = DatabaseConnector(config)
    await connector.initialize()
    await connector.connect()

    assert connector.status == ConnectorStatus.ACTIVE

    # Test connection
    health = await connector.test_connection()
    assert health.status == HealthStatus.HEALTHY
    assert health.latency_ms > 0.0
    assert health.details["dialect"] == "postgres_db"
    assert health.details["read_only"] is True

    # Fetch data safely
    records = await connector.fetch_data({"table_name": "patients"})
    assert isinstance(records, list)
    assert len(records) > 0
    assert records[0]["id"] == "PAT-1001"

    await connector.disconnect()
    assert connector.status == ConnectorStatus.DEACTIVATED


@pytest.mark.asyncio
async def test_database_connector_factory_registration(base_db_connection_config):
    """Verify DatabaseConnector subclasses are registered in ConnectorRegistry and instantiated by Factory."""
    registry = ConnectorRegistry.get_instance()
    factory = ConnectorFactory(registry=registry)

    for dialect in ["postgres_db", "mysql_db", "mssql_db", "oracle_db"]:
        assert registry.is_registered(dialect)

        config_payload = dict(base_db_connection_config)
        config_payload["dialect"] = dialect

        config = ConnectorConfig(
            connector_id=uuid.uuid4(),
            hospital_id=uuid.uuid4(),
            connector_type=dialect,
            name=f"Test {dialect} Connector",
            connection_config=config_payload,
        )

        connector = factory.create_connector(config)
        assert isinstance(connector, DatabaseConnector)
        assert connector.connector_type == dialect
        assert connector.db_config.read_only is True
