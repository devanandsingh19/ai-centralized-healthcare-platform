"""
REST API Connector package.

Provides modular REST API connector, authentication strategies, pagination strategies,
and webhook receiver for hospital integrations.
"""

from app.services.integration.connectors.rest.auth import (
    ApiKeyStrategy,
    BasicAuthStrategy,
    BearerTokenStrategy,
    NoAuthStrategy,
    OAuth2Strategy,
    RestAuthStrategy,
    create_auth_strategy,
)
from app.services.integration.connectors.rest.config import (
    PaginationType,
    RestAuthType,
    RestConnectorConfig,
    RestEndpointConfig,
)
from app.services.integration.connectors.rest.connector import RestApiConnector
from app.services.integration.connectors.rest.pagination import (
    CursorPagination,
    NoPagination,
    OffsetLimitPagination,
    PageLimitPagination,
    PaginationStrategy,
    create_pagination_strategy,
)
from app.services.integration.connectors.rest.webhook import (
    WebhookEvent,
    WebhookReceiver,
)

__all__ = [
    "ApiKeyStrategy",
    "BasicAuthStrategy",
    "BearerTokenStrategy",
    "CursorPagination",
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
]
