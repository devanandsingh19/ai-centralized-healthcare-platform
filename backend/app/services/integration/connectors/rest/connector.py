"""
Generic Configuration-Driven REST API Connector Implementation.
Supports GET, POST, PUT, PATCH, DELETE methods, Basic/Bearer/API Key/OAuth2 Auth,
Pagination, Retries with exponential backoff, Timeouts, Health Testing, and Webhooks.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Optional

import httpx

from app.services.integration.connectors.base import (
    BaseConnector,
    ConnectionHealth,
    ConnectorConfig,
    ConnectorStatus,
    HealthStatus,
)
from app.services.integration.connectors.registry import register_connector
from app.services.integration.connectors.rest.auth import create_auth_strategy
from app.services.integration.connectors.rest.config import RestConnectorConfig, RestEndpointConfig
from app.services.integration.connectors.rest.pagination import create_pagination_strategy

logger = logging.getLogger(__name__)


@register_connector("rest_api")
class RestApiConnector(BaseConnector):
    """
    Modular, configuration-driven REST API Connector.

    Supports:
    - HTTP Methods: GET, POST, PUT, PATCH, DELETE
    - Auth Mechanisms: Basic Auth, Bearer Token, API Key, OAuth2 Client Credentials
    - Pagination: Page-Limit, Offset-Limit, Cursor
    - Resilience: Timeouts, Exponential backoff retries on 5xx/429
    - Diagnostics: Connection testing against configured ping endpoint
    """

    def __init__(self, config: ConnectorConfig) -> None:
        super().__init__(config)
        self.rest_config = RestConnectorConfig.model_validate(config.connection_config)
        self.auth_strategy = create_auth_strategy(
            self.rest_config.auth_type,
            self.rest_config.auth_config,
        )
        self._client: Optional[httpx.AsyncClient] = None

    async def initialize(self) -> None:
        """Initialize httpx.AsyncClient with configured timeouts and base headers."""
        logger.info(
            "Initializing RestApiConnector for hospital %s (base_url: %s)",
            self.hospital_id,
            self.rest_config.base_url,
        )
        timeout = httpx.Timeout(self.rest_config.timeout_seconds)
        self._client = httpx.AsyncClient(
            base_url=self.rest_config.base_url.rstrip("/"),
            headers=self.rest_config.default_headers,
            timeout=timeout,
            follow_redirects=True,
        )
        self._status = ConnectorStatus.DRAFT

    async def connect(self) -> None:
        """Execute authentication handshake if required and activate client."""
        if self._client is None:
            await self.initialize()

        logger.info("Connecting RestApiConnector %s", self.connector_id)
        if self._client:
            await self.auth_strategy.authenticate(self._client)
        self._status = ConnectorStatus.ACTIVE

    async def disconnect(self) -> None:
        """Close HTTP client connection pool."""
        logger.info("Disconnecting RestApiConnector %s", self.connector_id)
        if self._client:
            await self._client.aclose()
            self._client = None
        self._status = ConnectorStatus.DEACTIVATED

    async def _send_with_retry(
        self,
        method: str,
        path: str,
        headers: Optional[dict[str, str]] = None,
        params: Optional[dict[str, Any]] = None,
        json_data: Optional[Any] = None,
    ) -> httpx.Response:
        """Execute HTTP request with exponential backoff retries on transient errors."""
        if self._client is None:
            await self.connect()

        req_headers = dict(headers or {})
        req_params = dict(params or {})

        # Apply authentication strategy to request
        req_headers, req_params = await self.auth_strategy.apply_auth(req_headers, req_params)

        method_upper = method.upper()
        max_retries = self.rest_config.max_retries
        backoff_factor = self.rest_config.retry_backoff_factor

        last_exception: Optional[Exception] = None

        for attempt in range(max_retries + 1):
            try:
                assert self._client is not None
                response = await self._client.request(
                    method=method_upper,
                    url=path,
                    headers=req_headers,
                    params=req_params,
                    json=json_data,
                )

                # Retry on server error or rate limiting
                if response.status_code in (429, 500, 502, 503, 504) and attempt < max_retries:
                    sleep_time = backoff_factor * (2**attempt)
                    logger.warning(
                        "Transient HTTP %s received for %s %s. Retrying attempt %d/%d after %.2fs",
                        response.status_code,
                        method_upper,
                        path,
                        attempt + 1,
                        max_retries,
                        sleep_time,
                    )
                    await asyncio.sleep(sleep_time)
                    continue

                response.raise_for_status()
                return response

            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                last_exception = exc
                if attempt < max_retries:
                    sleep_time = backoff_factor * (2**attempt)
                    logger.warning(
                        "Network error (%s) on %s %s. Retrying attempt %d/%d after %.2fs",
                        exc,
                        method_upper,
                        path,
                        attempt + 1,
                        max_retries,
                        sleep_time,
                    )
                    await asyncio.sleep(sleep_time)
                else:
                    raise exc

        if last_exception:
            raise last_exception
        raise httpx.HTTPError(f"Request failed after {max_retries} attempts")

    async def execute_request(
        self,
        endpoint_name: str,
        method: Optional[str] = None,
        json_data: Optional[Any] = None,
        params: Optional[dict[str, Any]] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        """
        Execute a single HTTP request (GET, POST, PUT, PATCH, DELETE) for a configured endpoint name.

        :param endpoint_name: Name of endpoint defined in rest_config.endpoints.
        :param method: Override HTTP method (GET, POST, PUT, PATCH, DELETE).
        :param json_data: JSON payload body for POST/PUT/PATCH.
        :param params: Additional query parameters.
        :param headers: Additional request headers.
        :return: JSON response dictionary.
        """
        endpoint_cfg = self.rest_config.endpoints.get(endpoint_name)
        if not endpoint_cfg:
            # Fallback for dynamic unmapped endpoint paths
            path = endpoint_name if endpoint_name.startswith("/") else f"/{endpoint_name}"
            req_method = method or "GET"
            req_headers = headers or {}
        else:
            path = endpoint_cfg.path
            req_method = method or endpoint_cfg.method
            req_headers = {**endpoint_cfg.headers, **(headers or {})}
            params = {**endpoint_cfg.query_params, **(params or {})}

        response = await self._send_with_retry(
            method=req_method,
            path=path,
            headers=req_headers,
            params=params,
            json_data=json_data,
        )

        if response.status_code == 204 or not response.content:
            return {}

        return response.json()

    async def fetch_data(self, params: Optional[dict[str, Any]] = None) -> list[dict[str, Any]]:
        """
        Extract data records from the primary configured endpoint with automatic pagination.

        :param params: Additional extraction query parameters.
        :return: Accumulated list of dictionary records.
        """
        if not self.rest_config.endpoints:
            logger.warning("No endpoints configured for RestApiConnector %s", self.connector_id)
            return []

        # Use first endpoint or endpoint named 'fetch' or 'patients'
        endpoint_key = "fetch" if "fetch" in self.rest_config.endpoints else next(iter(self.rest_config.endpoints.keys()))
        endpoint_cfg = self.rest_config.endpoints[endpoint_key]
        pagination = create_pagination_strategy(endpoint_cfg)

        base_params = {**endpoint_cfg.query_params, **(params or {})}
        curr_params = pagination.get_initial_params(base_params)

        all_records: list[dict[str, Any]] = []
        max_page_loops = 1000

        for _ in range(max_page_loops):
            response = await self._send_with_retry(
                method=endpoint_cfg.method,
                path=endpoint_cfg.path,
                headers=endpoint_cfg.headers,
                params=curr_params,
            )
            response_json = response.json() if response.content else {}
            records = pagination.extract_records(response_json, key=endpoint_cfg.response_data_key)
            all_records.extend(records)

            if not pagination.has_next_page(records, response_json, curr_params):
                break

            curr_params = pagination.get_next_params(records, response_json, curr_params)

        logger.info("Extracted %d total records via RestApiConnector", len(all_records))
        return all_records

    async def test_connection(self) -> ConnectionHealth:
        """
        Execute connectivity test ping against configured test endpoint.

        :return: ConnectionHealth diagnostics.
        """
        test_path = self.rest_config.test_endpoint_path or "/health"
        start_time = time.perf_counter()

        try:
            response = await self._send_with_retry(
                method="GET",
                path=test_path,
            )
            latency_ms = (time.perf_counter() - start_time) * 1000.0

            if response.status_code < 400:
                return ConnectionHealth(
                    status=HealthStatus.HEALTHY,
                    latency_ms=round(latency_ms, 2),
                    message=f"Ping successful to {test_path} (HTTP {response.status_code})",
                    details={"status_code": response.status_code},
                )
            else:
                return ConnectionHealth(
                    status=HealthStatus.UNHEALTHY,
                    latency_ms=round(latency_ms, 2),
                    message=f"Ping failed with HTTP {response.status_code}",
                    details={"status_code": response.status_code},
                )

        except Exception as exc:
            latency_ms = (time.perf_counter() - start_time) * 1000.0
            return ConnectionHealth(
                status=HealthStatus.UNREACHABLE,
                latency_ms=round(latency_ms, 2),
                message=f"Connection test exception: {exc}",
                details={"error": str(exc)},
            )
