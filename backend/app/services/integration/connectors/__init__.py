"""
Hospital Integration Engine Connector Framework package.

Provides modular abstractions, registry, factory, config loader, lifecycle manager,
and health checker for hospital integrations.
"""

from app.services.integration.connectors.base import (
    BaseConnector,
    ConnectionHealth,
    ConnectorConfig,
    ConnectorStatus,
    HealthStatus,
)
from app.services.integration.connectors.config_loader import (
    AbstractConfigLoader,
    ConnectorConfigLoader,
)
from app.services.integration.connectors.factory import ConnectorFactory
from app.services.integration.connectors.health import ConnectorHealthChecker
from app.services.integration.connectors.lifecycle import ConnectorLifecycleManager
from app.services.integration.connectors.registry import (
    ConnectorRegistry,
    register_connector,
)
from app.services.integration.connectors.types import (
    BuiltinConnectorType,
    ConnectorCategory,
)

__all__ = [
    "AbstractConfigLoader",
    "BaseConnector",
    "BuiltinConnectorType",
    "ConnectionHealth",
    "ConnectorCategory",
    "ConnectorConfig",
    "ConnectorConfigLoader",
    "ConnectorFactory",
    "ConnectorHealthChecker",
    "ConnectorLifecycleManager",
    "ConnectorRegistry",
    "ConnectorStatus",
    "HealthStatus",
    "register_connector",
]
