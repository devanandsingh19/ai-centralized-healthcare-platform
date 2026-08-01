"""Unit tests for Hospital Integration Engine Connector Framework."""

import uuid
from typing import Any, Optional

import pytest

from app.services.integration.connectors import (
    BaseConnector,
    BuiltinConnectorType,
    ConnectionHealth,
    ConnectorCategory,
    ConnectorConfig,
    ConnectorConfigLoader,
    ConnectorFactory,
    ConnectorHealthChecker,
    ConnectorLifecycleManager,
    ConnectorRegistry,
    ConnectorStatus,
    HealthStatus,
    RestApiConnector,
    register_connector,
)


class MockRestConnector(BaseConnector):
    """Mock connector implementation for REST API category testing."""

    def __init__(self, config: ConnectorConfig) -> None:
        super().__init__(config)
        self.initialized = False
        self.connected = False
        self.disconnected = False

    async def initialize(self) -> None:
        self.initialized = True

    async def connect(self) -> None:
        self.connected = True

    async def disconnect(self) -> None:
        self.disconnected = True
        self.connected = False

    async def fetch_data(self, params: Optional[dict[str, Any]] = None) -> list[dict[str, Any]]:
        return [{"id": "PAT-001", "name": "John Doe"}]

    async def test_connection(self) -> ConnectionHealth:
        return ConnectionHealth(
            status=HealthStatus.HEALTHY,
            latency_ms=25.5,
            message="REST API endpoint reachable",
        )


class MockFailingConnector(BaseConnector):
    """Mock connector that fails connectivity test."""

    async def initialize(self) -> None:
        pass

    async def connect(self) -> None:
        pass

    async def disconnect(self) -> None:
        pass

    async def fetch_data(self, params: Optional[dict[str, Any]] = None) -> list[dict[str, Any]]:
        return []

    async def test_connection(self) -> ConnectionHealth:
        return ConnectionHealth(
            status=HealthStatus.UNREACHABLE,
            latency_ms=0.0,
            message="Connection refused",
        )


@pytest.fixture
def clean_registry():
    """Reset global registry state before and after each test."""
    registry = ConnectorRegistry.get_instance()
    registry.clear()
    yield
    registry.clear()
    registry.register_class("rest_api", RestApiConnector)


def test_connector_enums():
    """Verify ConnectorCategory and BuiltinConnectorType enums."""
    assert ConnectorCategory.REST_API == "rest_api"
    assert ConnectorCategory.DATABASE == "database"
    assert ConnectorCategory.FHIR == "fhir"
    assert ConnectorCategory.HL7 == "hl7"

    assert BuiltinConnectorType.REST_API == "rest_api"
    assert BuiltinConnectorType.MYSQL_DB == "mysql_db"
    assert BuiltinConnectorType.FHIR_R4 == "fhir_r4"
    assert BuiltinConnectorType.HL7_V2 == "hl7_v2"


def test_connector_config_parsing():
    """Verify ConnectorConfig dictionary parsing and validation."""
    loader = ConnectorConfigLoader()
    raw_data = {
        "connector_id": str(uuid.uuid4()),
        "hospital_id": str(uuid.uuid4()),
        "connector_type": "rest_api",
        "name": "General Hospital REST Connector",
        "connection_config": {"base_url": "https://api.hospital.org/v1"},
        "sync_interval_minutes": 10,
        "sync_direction": "inbound",
        "error_threshold": 50,
        "is_active": True,
    }
    config = loader.parse_dict(raw_data)
    assert isinstance(config.connector_id, uuid.UUID)
    assert isinstance(config.hospital_id, uuid.UUID)
    assert config.connector_type == "rest_api"
    assert config.sync_interval_minutes == 10


def test_registry_registration_and_decorator():
    """Verify ConnectorRegistry registration and @register_connector decorator."""
    registry = ConnectorRegistry.get_instance()
    assert not registry.is_registered("mock_rest")

    # Use registration decorator
    register_connector("mock_rest")(MockRestConnector)

    assert registry.is_registered("mock_rest")
    assert registry.get_class("mock_rest") is MockRestConnector
    assert "mock_rest" in registry.list_registered_types()


def test_factory_instantiation():
    """Verify ConnectorFactory instantiates registered connector classes."""
    registry = ConnectorRegistry.get_instance()
    registry.register_class("mock_rest", MockRestConnector)

    factory = ConnectorFactory(registry=registry)
    config = ConnectorConfig(
        connector_id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        connector_type="mock_rest",
        name="Test Rest Connector",
        connection_config={"url": "https://example.org"},
    )

    connector = factory.create_connector(config)
    assert isinstance(connector, MockRestConnector)
    assert connector.connector_id == config.connector_id
    assert connector.status == ConnectorStatus.DRAFT

    # Verify active instance was tracked in registry
    tracked = registry.get_active_instance(config.connector_id)
    assert tracked is connector


def test_factory_unregistered_type_error():
    """Verify ConnectorFactory raises ValueError for unregistered connector types."""
    factory = ConnectorFactory()
    config = ConnectorConfig(
        connector_id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        connector_type="unknown_type",
        name="Unknown Connector",
        connection_config={},
    )
    with pytest.raises(ValueError, match="Unsupported connector type 'unknown_type'"):
        factory.create_connector(config)


@pytest.mark.asyncio
async def test_lifecycle_manager_start_stop_pause():
    """Verify ConnectorLifecycleManager state transitions."""
    config = ConnectorConfig(
        connector_id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        connector_type="mock_rest",
        name="Test Rest",
        connection_config={},
    )
    connector = MockRestConnector(config)
    lifecycle = ConnectorLifecycleManager()

    assert connector.status == ConnectorStatus.DRAFT

    # Start
    await lifecycle.start_connector(connector)
    assert connector.initialized is True
    assert connector.connected is True
    assert connector.status == ConnectorStatus.ACTIVE

    # Pause
    await lifecycle.pause_connector(connector)
    assert connector.status == ConnectorStatus.PAUSED

    # Resume
    await lifecycle.resume_connector(connector)
    assert connector.status == ConnectorStatus.ACTIVE

    # Stop
    await lifecycle.stop_connector(connector)
    assert connector.disconnected is True
    assert connector.status == ConnectorStatus.DEACTIVATED


@pytest.mark.asyncio
async def test_lifecycle_manager_test_and_activate():
    """Verify test_and_activate sets ACTIVE on success and ERROR on failure."""
    config = ConnectorConfig(
        connector_id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        connector_type="mock_rest",
        name="Test Rest",
        connection_config={},
    )
    lifecycle = ConnectorLifecycleManager()

    # Success case
    conn_success = MockRestConnector(config)
    health = await lifecycle.test_and_activate(conn_success)
    assert health.status == HealthStatus.HEALTHY
    assert conn_success.status == ConnectorStatus.ACTIVE

    # Failure case
    conn_fail = MockFailingConnector(config)
    health_fail = await lifecycle.test_and_activate(conn_fail)
    assert health_fail.status == HealthStatus.UNREACHABLE
    assert conn_fail.status == ConnectorStatus.ERROR


@pytest.mark.asyncio
async def test_health_checker():
    """Verify ConnectorHealthChecker connectivity testing and metric evaluation."""
    config = ConnectorConfig(
        connector_id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        connector_type="mock_rest",
        name="Test Rest",
        connection_config={},
    )
    connector = MockRestConnector(config)
    checker = ConnectorHealthChecker()

    health = await checker.check_health(connector)
    assert health.status == HealthStatus.HEALTHY
    assert health.latency_ms == 25.5

    # Metric evaluation
    assert checker.evaluate_health_metrics(latency_ms=10.0, error_count=0, error_threshold=100) == HealthStatus.HEALTHY
    assert checker.evaluate_health_metrics(latency_ms=6000.0, error_count=10, error_threshold=100) == HealthStatus.DEGRADED
    assert checker.evaluate_health_metrics(latency_ms=100.0, error_count=100, error_threshold=100) == HealthStatus.UNHEALTHY
