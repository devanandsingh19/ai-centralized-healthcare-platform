"""
Shared Pytest fixtures and test configuration.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.application import create_application
from tests.fixtures.sample_data import (
    create_sample_permission,
    create_sample_role,
    create_sample_tokens,
    create_sample_user,
)


@pytest.fixture
def app():
    """Create a fresh FastAPI application instance for testing."""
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


@pytest.fixture
def sample_permission():
    """Pytest fixture providing a sample Permission object."""
    return create_sample_permission("patient", "read")


@pytest.fixture
def sample_doctor_role(sample_permission):
    """Pytest fixture providing a sample Doctor Role object."""
    return create_sample_role("doctor", "Physician", 60, [sample_permission])


@pytest.fixture
def sample_admin_role():
    """Pytest fixture providing a sample Super Admin Role object."""
    return create_sample_role("super_admin", "Super Admin", 100)


@pytest.fixture
def sample_user(sample_doctor_role):
    """Pytest fixture providing a sample User object."""
    return create_sample_user("doctor@hospital.org", "Jane", "Doe", "active", [sample_doctor_role])


@pytest.fixture
def auth_headers(sample_user):
    """Pytest fixture providing JWT Authorization headers dict."""
    tokens = create_sample_tokens(sample_user)
    return tokens["headers"]
