"""
Shared test fixtures and configuration.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.application import create_application


@pytest.fixture
def app():
    """Create a fresh application instance for testing."""
    return create_application()


@pytest.fixture
async def client(app):
    """Create an async HTTP client for testing API endpoints."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as ac:
        ac.app = app
        yield ac
