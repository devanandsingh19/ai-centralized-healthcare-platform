"""Tests for the health check endpoints."""

from unittest.mock import AsyncMock, patch

import pytest


@pytest.mark.asyncio
async def test_health_check_returns_200(client):
    """GET /health should return 200 with status healthy."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "timestamp" in data


@pytest.mark.asyncio
async def test_health_check_detailed_healthy(client):
    """GET /health/details should return 200 with status healthy when database and redis are reachable."""
    with (
        patch(
            "app.api.v1.endpoints.health.check_database_connection", new_callable=AsyncMock
        ) as mock_db,
        patch(
            "app.api.v1.endpoints.health.check_redis_connection", new_callable=AsyncMock
        ) as mock_redis,
    ):
        mock_db.return_value = True
        mock_redis.return_value = True
        response = await client.get("/health/details")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["checks"]["database"] == "healthy"
        assert data["checks"]["redis"] == "healthy"


@pytest.mark.asyncio
async def test_health_check_detailed_unreachable_db(client):
    """GET /health/details should return 503 with status unhealthy when database is unreachable."""
    with (
        patch(
            "app.api.v1.endpoints.health.check_database_connection", new_callable=AsyncMock
        ) as mock_db,
        patch(
            "app.api.v1.endpoints.health.check_redis_connection", new_callable=AsyncMock
        ) as mock_redis,
    ):
        mock_db.return_value = False
        mock_redis.return_value = False
        response = await client.get("/health/details")
        assert response.status_code == 503
        data = response.json()
        assert data["status"] == "unhealthy"
        assert data["checks"]["database"] == "unreachable"
        assert data["checks"]["redis"] == "unreachable"
