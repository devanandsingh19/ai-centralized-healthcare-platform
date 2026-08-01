"""
Hospital Integration Engine Connector Framework package.

Provides modular abstractions, registry, factory, config loader, lifecycle manager,
health checker, and REST API connector implementations.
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
from app.services.integration.connectors.rest import (
    ApiKeyStrategy,
    BasicAuthStrategy,
    BearerTokenStrategy,
    CursorPagination,
    NoAuthStrategy,
    NoPagination,
    OAuth2Strategy,
    OffsetLimitPagination,
    PageLimitPagination,
    PaginationStrategy,
    PaginationType,
    RestApiConnector,
    RestAuthStrategy,
    RestAuthType,
    RestConnectorConfig,
    RestEndpointConfig,
    WebhookEvent,
    WebhookReceiver,
    create_auth_strategy,
    create_pagination_strategy,
)
from app.services.integration.connectors.types import (
    BuiltinConnectorType,
    ConnectorCategory,
)

__all__ = [
    "AbstractConfigLoader",
    "ApiKeyStrategy",
    "BaseConnector",
    "BasicAuthStrategy",
    "BearerTokenStrategy",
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
    "CursorPagination",
    "HealthStatus",
    "NoAuthStrategy",
    "NoPagination",
    "OAuth2Strategy",
    "OffsetLimitPagination",
    "PageLimitPagination",
    "PaginationStrategy",
    "PaginationType",
    "RestApiConnector",
    "RestAuthStrategy",
    "RestAuthType",
    "RestConnectorConfig",
    "RestEndpointConfig",
    "WebhookEvent",
    "WebhookReceiver",
    "create_auth_strategy",
    "create_pagination_strategy",
    "register_connector",
]
