"""
Pydantic configuration models for REST API Connectors.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class RestAuthType(str, Enum):
    """Supported HTTP authentication methods."""

    NONE = "none"
    BASIC = "basic"
    BEARER = "bearer"
    API_KEY = "api_key"
    OAUTH2 = "oauth2"


class PaginationType(str, Enum):
    """Supported pagination mechanisms for REST APIs."""

    NONE = "none"
    PAGE_LIMIT = "page_limit"
    OFFSET_LIMIT = "offset_limit"
    CURSOR = "cursor"


class RestEndpointConfig(BaseModel):
    """Configuration definition for a single REST API endpoint."""

    name: str = Field(..., max_length=100, description="Endpoint identifier name (e.g. get_patients)")
    path: str = Field(..., description="Relative endpoint path (e.g. /api/v1/patients)")
    method: str = Field("GET", description="HTTP method: GET, POST, PUT, PATCH, DELETE")
    headers: dict[str, str] = Field(default_factory=dict, description="Custom headers for this endpoint")
    query_params: dict[str, Any] = Field(default_factory=dict, description="Default query parameters")
    pagination_type: PaginationType = Field(PaginationType.NONE, description="Pagination strategy")
    page_param: str = Field("page", description="Query param key for page number")
    limit_param: str = Field("limit", description="Query param key for page limit")
    offset_param: str = Field("offset", description="Query param key for offset")
    cursor_param: str = Field("cursor", description="Query param key for cursor")
    response_data_key: Optional[str] = Field(None, description="JSON path key containing payload list (e.g. 'data' or 'items')")
    next_cursor_key: Optional[str] = Field(None, description="JSON path key containing next page cursor/url")


class RestConnectorConfig(BaseModel):
    """Full configuration payload for a RestApiConnector instance."""

    base_url: str = Field(..., description="Base URL of hospital REST API (e.g. https://his.hospital.org)")
    default_headers: dict[str, str] = Field(default_factory=dict, description="Default headers applied to all requests")
    timeout_seconds: float = Field(30.0, ge=1.0, description="Request timeout limit in seconds")
    max_retries: int = Field(3, ge=0, description="Max retry attempts for transient errors")
    retry_backoff_factor: float = Field(0.5, ge=0.0, description="Backoff multiplier for retries")
    auth_type: RestAuthType = Field(RestAuthType.NONE, description="Authentication mechanism")
    auth_config: dict[str, Any] = Field(default_factory=dict, description="Auth credentials (username/password, token, api_key, etc.)")
    endpoints: dict[str, RestEndpointConfig] = Field(default_factory=dict, description="Mapped endpoint configurations")
    test_endpoint_path: Optional[str] = Field("/health", description="Relative path for connection health ping")
    webhook_secret: Optional[str] = Field(None, description="Shared secret key for validating incoming webhooks")
