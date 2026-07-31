"""
Unit tests for database seeding module (app.database.seed).

Tests seeding routines for RBAC, Organization, OrganizationSettings, Departments, and Admin User,
including idempotency checks.
"""

from unittest.mock import AsyncMock, MagicMock
import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.seed import (
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_DEPARTMENTS,
    DEFAULT_ORG_CODE,
    seed_admin_user_defaults,
    seed_database_defaults,
    seed_department_defaults,
    seed_organization_defaults,
    seed_organization_settings_defaults,
)
from app.models.integration import Department, Organization, OrganizationSettings
from app.models.security import Role, User, UserRole


@pytest.mark.asyncio
async def test_seed_organization_defaults_new():
    """Verify seed_organization_defaults creates a new Organization when none exists."""
    mock_session = AsyncMock(spec=AsyncSession)
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_result

    org, created = await seed_organization_defaults(mock_session)

    assert created is True
    assert isinstance(org, Organization)
    assert org.code == DEFAULT_ORG_CODE
    assert org.name == "Central Health System"
    mock_session.add.assert_called_once()
    mock_session.flush.assert_called_once()


@pytest.mark.asyncio
async def test_seed_organization_defaults_existing():
    """Verify seed_organization_defaults returns existing Organization without creating duplicate."""
    mock_session = AsyncMock(spec=AsyncSession)
    existing_org = Organization(id=uuid.uuid4(), code=DEFAULT_ORG_CODE, name="Central Health System")
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = existing_org
    mock_session.execute.return_value = mock_result

    org, created = await seed_organization_defaults(mock_session)

    assert created is False
    assert org == existing_org
    mock_session.add.assert_not_called()


@pytest.mark.asyncio
async def test_seed_organization_settings_defaults():
    """Verify seed_organization_settings_defaults creates settings for organization."""
    mock_session = AsyncMock(spec=AsyncSession)
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_result

    mock_org = Organization(id=uuid.uuid4(), code=DEFAULT_ORG_CODE)
    created = await seed_organization_settings_defaults(mock_session, mock_org)

    assert created is True
    mock_session.add.assert_called_once()


@pytest.mark.asyncio
async def test_seed_department_defaults():
    """Verify seed_department_defaults creates all default departments."""
    mock_session = AsyncMock(spec=AsyncSession)
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []
    mock_session.execute.return_value = mock_result

    mock_org = Organization(id=uuid.uuid4(), code=DEFAULT_ORG_CODE)
    created_count = await seed_department_defaults(mock_session, mock_org)

    assert created_count == len(DEFAULT_DEPARTMENTS)
    assert mock_session.add.call_count == len(DEFAULT_DEPARTMENTS)


@pytest.mark.asyncio
async def test_seed_admin_user_defaults():
    """Verify seed_admin_user_defaults creates Super Admin user and assigns role."""
    mock_session = AsyncMock(spec=AsyncSession)
    mock_role = Role(id=uuid.uuid4(), name="super_admin")

    # First call: fetch role -> mock_role, second call: fetch user -> None, third call: fetch IT dept -> None, fourth call: fetch UserRole -> None
    r1, r2, r3, r4 = MagicMock(), MagicMock(), MagicMock(), MagicMock()
    r1.scalar_one_or_none.return_value = mock_role
    r2.scalar_one_or_none.return_value = None
    r3.scalar_one_or_none.return_value = None
    r4.scalar_one_or_none.return_value = None
    mock_session.execute.side_effect = [r1, r2, r3, r4]

    mock_org = Organization(id=uuid.uuid4(), code=DEFAULT_ORG_CODE)
    created = await seed_admin_user_defaults(mock_session, mock_org)

    assert created is True
    # Should add User, UserProfile, UserRole
    assert mock_session.add.call_count >= 2


@pytest.mark.asyncio
async def test_seed_database_defaults_full_pipeline():
    """Verify complete seed_database_defaults function executes and commits transaction."""
    mock_session = AsyncMock(spec=AsyncSession)
    scalars_mock = MagicMock()
    scalars_mock.all.return_value = []
    scalars_mock.__iter__.return_value = iter([])
    mock_result = MagicMock()
    mock_result.scalars.return_value = scalars_mock
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_result

    # Mock role for admin user
    mock_role = Role(id=uuid.uuid4(), name="super_admin")
    role_res = MagicMock()
    role_res.scalar_one_or_none.return_value = mock_role

    # Intercept execute calls for role lookup
    original_execute = mock_session.execute
    async def mock_execute(stmt, *args, **kwargs):
        stmt_str = str(stmt)
        if "security.roles" in stmt_str and "super_admin" in stmt_str:
            return role_res
        return mock_result
    mock_session.execute.side_effect = mock_execute

    stats = await seed_database_defaults(mock_session)

    assert "rbac" in stats
    assert "organization_created" in stats
    assert "settings_created" in stats
    assert "departments_created" in stats
    assert "admin_user_created" in stats
    assert stats["admin_email"] == DEFAULT_ADMIN_EMAIL
    assert mock_session.commit.call_count == 2
