"""Tests for the health check endpoints."""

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
async def test_health_check_detailed_returns_200(client):
    """GET /health/details should return 200 with dependency checks."""
    response = await client.get("/health/details")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "checks" in data
    assert "database" in data["checks"]
    assert "redis" in data["checks"]
