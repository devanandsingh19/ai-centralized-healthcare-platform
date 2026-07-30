"""Unit tests for Sprint 2 Organization and Identity ORM Models and Pydantic DTO Schemas."""

import uuid
from datetime import datetime, timezone

from app.models.integration import (
    Department,
    Hospital,
    Organization,
    OrganizationSettings,
)
from app.models.security import UserProfile
from app.schemas.integration import (
    DepartmentCreate,
    OrganizationCreate,
    OrganizationRead,
    OrganizationSettingsCreate,
)
from app.schemas.security import (
    UserProfileCreate,
)


def test_organization_orm_instantiation_and_alias():
    """Verify Organization (Hospital) ORM table schema and instantiation."""
    assert Organization.__tablename__ == "hospitals"
    assert Organization.__table_args__["schema"] == "integration"
    assert Hospital is Organization

    org = Organization(
        name="Metro General Hospital",
        code="MGH-001",
        type="private",
        email="info@metrohospital.org",
        phone="+1234567890",
        address_line_1="123 Health Ave",
        city="Metropolis",
        state="NY",
        country="USA",
        postal_code="10001",
        timezone="UTC",
        onboarding_status="active",
    )
    assert org.name == "Metro General Hospital"
    assert org.code == "MGH-001"
    assert org.type == "private"


def test_department_orm_instantiation():
    """Verify Department ORM table schema, relationships structure, and attributes."""
    assert Department.__tablename__ == "departments"
    assert Department.__table_args__[1]["schema"] == "integration"

    dept = Department(
        hospital_id=uuid.uuid4(),
        name="Cardiology",
        code="CARD",
        description="Department of Cardiology and Heart Care",
        floor="3rd Floor",
        phone_extension="4321",
        is_active=True,
    )
    assert dept.name == "Cardiology"
    assert dept.code == "CARD"
    assert dept.is_active is True


def test_organization_settings_orm_instantiation():
    """Verify OrganizationSettings ORM table schema and attributes."""
    assert OrganizationSettings.__tablename__ == "organization_settings"
    assert OrganizationSettings.__table_args__["schema"] == "integration"

    settings = OrganizationSettings(
        hospital_id=uuid.uuid4(),
        theme="dark",
        allowed_ip_ranges="192.168.1.0/24",
        session_timeout_minutes=60,
        require_mfa=True,
        default_timezone="America/New_York",
        features_enabled={"ai_assisted_diagnosis": True, "telehealth": False},
    )
    assert settings.theme == "dark"
    assert settings.require_mfa is True
    assert settings.session_timeout_minutes == 60


def test_user_profile_orm_instantiation():
    """Verify UserProfile ORM table schema and attributes."""
    assert UserProfile.__tablename__ == "user_profiles"
    assert UserProfile.__table_args__["schema"] == "security"

    profile = UserProfile(
        user_id=uuid.uuid4(),
        title="Dr.",
        bio="Senior Cardiologist with 15 years experience",
        specialization="Cardiology",
        license_number="MD-98765",
        qualification="MD, FACC",
        experience_years=15,
        city="Metropolis",
        country="USA",
    )
    assert profile.title == "Dr."
    assert profile.specialization == "Cardiology"
    assert profile.experience_years == 15


def test_pydantic_organization_and_department_schemas():
    """Verify Pydantic OrganizationCreate, OrganizationRead, DepartmentCreate, and DepartmentRead schemas."""
    org_in = OrganizationCreate(
        name="St. Jude Hospital",
        code="STJ-002",
        type="nonprofit",
        email="contact@stjude.org",
        phone="+1987654321",
        address_line_1="456 Care Blvd",
        city="Boston",
        state="MA",
        country="USA",
        postal_code="02108",
    )
    assert org_in.name == "St. Jude Hospital"
    assert org_in.code == "STJ-002"

    org_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    org_orm = Organization(
        id=org_id,
        name="St. Jude Hospital",
        code="STJ-002",
        type="nonprofit",
        email="contact@stjude.org",
        phone="+1987654321",
        address_line_1="456 Care Blvd",
        city="Boston",
        state="MA",
        country="USA",
        postal_code="02108",
        is_deleted=False,
        created_at=now,
        updated_at=now,
    )
    org_out = OrganizationRead.model_validate(org_orm)
    assert org_out.id == org_id
    assert org_out.code == "STJ-002"

    dept_in = DepartmentCreate(
        hospital_id=org_id,
        name="Radiology",
        code="RAD",
        description="Imaging and Radiology",
    )
    assert dept_in.name == "Radiology"
    assert dept_in.hospital_id == org_id


def test_pydantic_organization_settings_and_user_profile_schemas():
    """Verify Pydantic OrganizationSettings and UserProfile schemas."""
    user_id = uuid.uuid4()
    profile_in = UserProfileCreate(
        user_id=user_id,
        title="Dr.",
        specialization="Neurology",
        license_number="LIC-12345",
        experience_years=8,
    )
    assert profile_in.user_id == user_id
    assert profile_in.specialization == "Neurology"

    org_id = uuid.uuid4()
    settings_in = OrganizationSettingsCreate(
        hospital_id=org_id,
        theme="light",
        session_timeout_minutes=45,
        require_mfa=False,
    )
    assert settings_in.hospital_id == org_id
    assert settings_in.session_timeout_minutes == 45
