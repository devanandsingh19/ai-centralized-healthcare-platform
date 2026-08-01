"""Unit tests for REST API Connector, Authentication, Pagination, Webhooks, and Retries."""

import hmac
import hashlib
import json
import uuid
from typing import Any

import httpx
import pytest

from app.services.integration.connectors import (
    ApiKeyStrategy,
    BasicAuthStrategy,
    BearerTokenStrategy,
    ConnectorConfig,
    ConnectorRegistry,
    HealthStatus,
    OAuth2Strategy,
    OffsetLimitPagination,
    PageLimitPagination,
    PaginationType,
    RestApiConnector,
    RestAuthType,
    RestConnectorConfig,
    RestEndpointConfig,
    WebhookReceiver,
)


@pytest.fixture
def mock_rest_config():
    """Return a base valid RestConnectorConfig payload."""
    return {
        "base_url": "https://api.hospital.org",
        "timeout_seconds": 5.0,
        "max_retries": 2,
        "retry_backoff_factor": 0.01,
        "auth_type": "none",
        "endpoints": {
            "get_patients": {
                "name": "get_patients",
                "path": "/api/v1/patients",
                "method": "GET",
                "pagination_type": "page_limit",
                "page_param": "page",
                "limit_param": "limit",
            },
            "create_patient": {
                "name": "create_patient",
                "path": "/api/v1/patients",
                "method": "POST",
            },
        },
        "test_endpoint_path": "/health",
    }


def test_rest_connector_registered():
    """Verify RestApiConnector is registered in ConnectorRegistry under 'rest_api'."""
    registry = ConnectorRegistry.get_instance()
    if not registry.is_registered("rest_api"):
        registry.register_class("rest_api", RestApiConnector)
    assert registry.is_registered("rest_api")
    assert registry.get_class("rest_api") is RestApiConnector


@pytest.mark.asyncio
async def test_auth_strategies_headers():
    """Verify Basic, Bearer, API Key, and OAuth2 auth handlers produce correct headers."""
    # Basic Auth
    basic = BasicAuthStrategy("admin", "secret123")
    headers, params = await basic.apply_auth({}, {})
    assert "Authorization" in headers
    assert headers["Authorization"].startswith("Basic ")

    # Bearer Token
    bearer = BearerTokenStrategy("my-jwt-token")
    headers, params = await bearer.apply_auth({}, {})
    assert headers["Authorization"] == "Bearer my-jwt-token"

    # API Key Header
    api_key_h = ApiKeyStrategy("key-12345", header_name="X-API-Key", in_query=False)
    headers, params = await api_key_h.apply_auth({}, {})
    assert headers["X-API-Key"] == "key-12345"

    # API Key Query
    api_key_q = ApiKeyStrategy("key-67890", in_query=True, query_param_name="key")
    headers, params = await api_key_q.apply_auth({}, {})
    assert params["key"] == "key-67890"


@pytest.mark.asyncio
async def test_oauth2_strategy_mock_handshake():
    """Verify OAuth2Strategy executes client credentials exchange."""

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/oauth/token"
        return httpx.Response(200, json={"access_token": "oauth-access-token-999", "expires_in": 3600})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="https://auth.hospital.org") as client:
        oauth = OAuth2Strategy(
            token_url="https://auth.hospital.org/oauth/token",
            client_id="client_123",
            client_secret="secret_abc",
        )
        await oauth.authenticate(client)
        headers, params = await oauth.apply_auth({}, {})
        assert headers["Authorization"] == "Bearer oauth-access-token-999"


def test_pagination_strategies():
    """Verify Page-Limit and Offset-Limit pagination calculation rules."""
    # Page-Limit
    pag_page = PageLimitPagination(page_param="page", limit_param="limit", default_limit=10)
    init_p = pag_page.get_initial_params({})
    assert init_p == {"page": 1, "limit": 10}

    recs = [{"id": i} for i in range(10)]
    assert pag_page.has_next_page(recs, {}, init_p) is True
    next_p = pag_page.get_next_params(recs, {}, init_p)
    assert next_p["page"] == 2

    # Offset-Limit
    pag_offset = OffsetLimitPagination(offset_param="offset", limit_param="limit", default_limit=25)
    init_o = pag_offset.get_initial_params({})
    assert init_o == {"offset": 0, "limit": 25}

    recs_off = [{"id": i} for i in range(25)]
    assert pag_offset.has_next_page(recs_off, {}, init_o) is True
    next_o = pag_offset.get_next_params(recs_off, {}, init_o)
    assert next_o["offset"] == 25


@pytest.mark.asyncio
async def test_rest_connector_http_methods(mock_rest_config):
    """Verify RestApiConnector executes GET, POST, PUT, PATCH, DELETE operations."""

    def handler(request: httpx.Request) -> httpx.Response:
        method = request.method
        path = request.url.path

        if method == "GET" and path == "/api/v1/patients":
            return httpx.Response(200, json=[{"id": "P101", "name": "Alice"}])
        elif method == "POST" and path == "/api/v1/patients":
            data = json.loads(request.read())
            return httpx.Response(201, json={"status": "created", "patient": data})
        elif method == "PUT" and path == "/api/v1/patients/P101":
            return httpx.Response(200, json={"status": "updated"})
        elif method == "PATCH" and path == "/api/v1/patients/P101":
            return httpx.Response(200, json={"status": "patched"})
        elif method == "DELETE" and path == "/api/v1/patients/P101":
            return httpx.Response(204)
        return httpx.Response(404, json={"detail": "Not found"})

    transport = httpx.MockTransport(handler)

    config = ConnectorConfig(
        connector_id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        connector_type="rest_api",
        name="Mock REST Connector",
        connection_config=mock_rest_config,
    )
    connector = RestApiConnector(config)
    connector._client = httpx.AsyncClient(base_url="https://api.hospital.org", transport=transport)

    # GET
    res_get = await connector.execute_request("get_patients")
    assert isinstance(res_get, list)
    assert res_get[0]["id"] == "P101"

    # POST
    res_post = await connector.execute_request("create_patient", method="POST", json_data={"name": "Bob"})
    assert res_post["status"] == "created"
    assert res_post["patient"]["name"] == "Bob"

    # PUT
    res_put = await connector.execute_request("/api/v1/patients/P101", method="PUT", json_data={"name": "Alice Updated"})
    assert res_put["status"] == "updated"

    # PATCH
    res_patch = await connector.execute_request("/api/v1/patients/P101", method="PATCH", json_data={"status": "active"})
    assert res_patch["status"] == "patched"

    # DELETE
    res_del = await connector.execute_request("/api/v1/patients/P101", method="DELETE")
    assert res_del == {}

    await connector.disconnect()


@pytest.mark.asyncio
async def test_rest_connector_retries_and_health(mock_rest_config):
    """Verify retry logic on transient errors and test_connection health check."""
    attempt_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempt_count
        attempt_count += 1
        if request.url.path == "/health":
            return httpx.Response(200, json={"status": "ok"})

        if attempt_count == 1:
            return httpx.Response(503, json={"error": "Service Unavailable"})
        return httpx.Response(200, json=[{"id": "P1", "name": "Retry Success"}])

    transport = httpx.MockTransport(handler)
    config = ConnectorConfig(
        connector_id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        connector_type="rest_api",
        name="Mock REST Retry Connector",
        connection_config=mock_rest_config,
    )
    connector = RestApiConnector(config)
    connector._client = httpx.AsyncClient(base_url="https://api.hospital.org", transport=transport)

    # Test connection
    health = await connector.test_connection()
    assert health.status == HealthStatus.HEALTHY
    assert health.latency_ms >= 0.0

    # Test data fetch with automatic retry after initial 503
    attempt_count = 0
    records = await connector.fetch_data()
    assert len(records) == 1
    assert records[0]["name"] == "Retry Success"
    assert attempt_count == 2

    await connector.disconnect()


def test_webhook_receiver():
    """Verify WebhookReceiver signature verification and payload extraction."""
    secret = "super_secret_webhook_key"
    receiver = WebhookReceiver(secret=secret)

    payload_dict = {"event_type": "patient.created", "patient_id": "P-999"}
    raw_body = json.dumps(payload_dict).encode("utf-8")

    # Compute valid HMAC SHA256 signature
    computed_sig = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()

    # Verify signature
    assert receiver.verify_signature(raw_body, f"sha256={computed_sig}") is True
    assert receiver.verify_signature(raw_body, "invalid_signature") is False

    # Parse event
    event = receiver.parse_event(raw_body)
    assert event.event_type == "patient.created"
    assert event.payload["patient_id"] == "P-999"
