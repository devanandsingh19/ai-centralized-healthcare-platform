"""
Database Seeding Utility.

Provides centralized, idempotent functions to populate default database state:
- RBAC roles, permissions, and role-permission mappings
- Default primary Organization (Hospital)
- Organization Settings and platform configuration
- Primary Hospital Departments
- Default Super Admin User and User Profile
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.integration import Department, Organization, OrganizationSettings
from app.models.security import Role, User, UserProfile, UserRole
from app.security.password import hash_password
from app.security.seed import seed_rbac_defaults

logger = logging.getLogger(__name__)

DEFAULT_ORG_CODE = "CHS-001"
DEFAULT_ADMIN_EMAIL = "admin@healthcare.org"

DEFAULT_DEPARTMENTS: list[dict[str, str]] = [
    {
        "name": "Emergency Department",
        "code": "EMERGENCY",
        "description": "24/7 Acute care, trauma, and emergency medical services",
        "floor": "1st Floor",
        "phone_extension": "1000",
    },
    {
        "name": "Cardiology",
        "code": "CARDIOLOGY",
        "description": "Cardiovascular medicine, heart health, and diagnostic testing",
        "floor": "3rd Floor",
        "phone_extension": "3000",
    },
    {
        "name": "Radiology & Imaging",
        "code": "RADIOLOGY",
        "description": "Diagnostic imaging, X-ray, MRI, CT scans, and ultrasound",
        "floor": "2nd Floor",
        "phone_extension": "2000",
    },
    {
        "name": "Pediatrics",
        "code": "PEDIATRICS",
        "description": "Specialized healthcare for infants, children, and adolescents",
        "floor": "4th Floor",
        "phone_extension": "4000",
    },
    {
        "name": "Information Technology",
        "code": "IT_SUPPORT",
        "description": "Hospital IT infrastructure, EHR support, and cyber security",
        "floor": "Basement B1",
        "phone_extension": "9000",
    },
]


async def seed_organization_defaults(session: AsyncSession) -> tuple[Organization, bool]:
    """
    Seed default primary hospital/organization into integration.hospitals.

    Idempotent: skips if organization with DEFAULT_ORG_CODE exists.
    """
    stmt = select(Organization).where(
        Organization.code == DEFAULT_ORG_CODE,
        Organization.is_deleted.is_(False),
    )
    existing_org = (await session.execute(stmt)).scalar_one_or_none()
    if existing_org:
        return existing_org, False

    now = datetime.now(timezone.utc)
    org = Organization(
        name="Central Health System",
        code=DEFAULT_ORG_CODE,
        type="public",
        license_number="LIC-HEALTH-2026-001",
        email="contact@centralhealth.org",
        phone="+1-800-555-0199",
        website="https://centralhealth.org",
        address_line_1="100 Healthcare Blvd",
        address_line_2="Suite 500",
        city="Boston",
        state="MA",
        country="USA",
        postal_code="02115",
        timezone="America/New_York",
        onboarding_status="active",
        onboarded_at=now,
        metadata_json={"tier": "enterprise", "system_seeded": True},
    )
    session.add(org)
    await session.flush()
    logger.info("Seeded default organization: Central Health System (%s)", DEFAULT_ORG_CODE)
    return org, True


async def seed_organization_settings_defaults(
    session: AsyncSession, org: Organization
) -> bool:
    """
    Seed default OrganizationSettings for primary organization into integration.organization_settings.

    Idempotent: skips if settings exist for org.id.
    """
    stmt = select(OrganizationSettings).where(
        OrganizationSettings.hospital_id == org.id,
        OrganizationSettings.is_deleted.is_(False),
    )
    existing_settings = (await session.execute(stmt)).scalar_one_or_none()
    if existing_settings:
        return False

    settings = OrganizationSettings(
        hospital_id=org.id,
        theme="light",
        session_timeout_minutes=30,
        require_mfa=False,
        default_timezone="America/New_York",
        notification_email="alerts@centralhealth.org",
        features_enabled={
            "ai_predictions": True,
            "document_ocr": True,
            "telehealth": True,
            "research_analytics": True,
        },
        settings_json={
            "security_policy": "standard",
            "allowed_file_types": ["pdf", "png", "jpg", "dcm"],
            "max_file_size_mb": 25,
        },
    )
    session.add(settings)
    await session.flush()
    logger.info("Seeded default organization settings for org: %s", org.id)
    return True


async def seed_department_defaults(
    session: AsyncSession, org: Organization
) -> int:
    """
    Seed default hospital departments into integration.departments.

    Idempotent: skips existing department codes for org.id.
    """
    stmt = select(Department).where(
        Department.hospital_id == org.id,
        Department.is_deleted.is_(False),
    )
    existing_depts = (await session.execute(stmt)).scalars().all()
    existing_codes = {d.code for d in existing_depts}

    created_count = 0
    for d_def in DEFAULT_DEPARTMENTS:
        if d_def["code"] in existing_codes:
            continue

        dept = Department(
            hospital_id=org.id,
            name=d_def["name"],
            code=d_def["code"],
            description=d_def["description"],
            floor=d_def["floor"],
            phone_extension=d_def["phone_extension"],
            is_active=True,
        )
        session.add(dept)
        created_count += 1

    if created_count > 0:
        await session.flush()
        logger.info("Seeded %d default departments for org: %s", created_count, org.id)

    return created_count


async def seed_admin_user_defaults(
    session: AsyncSession,
    org: Organization,
    admin_email: str = DEFAULT_ADMIN_EMAIL,
    admin_password: str = "AdminPass123!",
) -> bool:
    """
    Seed default Super Admin User, UserProfile, and assign super_admin role.

    Idempotent: if user exists, ensures super_admin UserRole mapping is present.
    """
    # 1. Fetch super_admin role
    role_stmt = select(Role).where(
        Role.name == "super_admin",
        Role.is_deleted.is_(False),
    )
    super_admin_role = (await session.execute(role_stmt)).scalar_one_or_none()
    if not super_admin_role:
        logger.warning("Cannot seed admin user: 'super_admin' role missing. Ensure RBAC seeding ran first.")
        return False

    # 2. Check existing user
    user_stmt = select(User).where(
        User.email == admin_email,
        User.is_deleted.is_(False),
    )
    user = (await session.execute(user_stmt)).scalar_one_or_none()
    created_user = False

    now = datetime.now(timezone.utc)
    if not user:
        hashed_pwd = hash_password(admin_password)
        user = User(
            email=admin_email,
            password_hash=hashed_pwd,
            first_name="Super",
            last_name="Admin",
            status="active",
            hospital_id=org.id,
            is_mfa_enabled=False,
            email_verified_at=now,
            password_changed_at=now,
        )
        session.add(user)
        await session.flush()
        created_user = True
        logger.info("Seeded default Super Admin user: %s", admin_email)

        # Create Profile
        it_dept_stmt = select(Department).where(
            Department.hospital_id == org.id,
            Department.code == "IT_SUPPORT",
            Department.is_deleted.is_(False),
        )
        it_dept = (await session.execute(it_dept_stmt)).scalar_one_or_none()

        profile = UserProfile(
            user_id=user.id,
            department_id=it_dept.id if it_dept else None,
            title="Chief Information Officer",
            specialization="System Administration & Cybersecurity",
            bio="System Administrator account for platform configuration and maintenance.",
        )
        session.add(profile)

    # 3. Ensure super_admin UserRole assignment exists
    ur_stmt = select(UserRole).where(
        UserRole.user_id == user.id,
        UserRole.role_id == super_admin_role.id,
        UserRole.is_deleted.is_(False),
    )
    existing_ur = (await session.execute(ur_stmt)).scalar_one_or_none()
    if not existing_ur:
        session.add(UserRole(user_id=user.id, role_id=super_admin_role.id))
        await session.flush()
        logger.info("Assigned super_admin role to user: %s", admin_email)

    return created_user


async def seed_database_defaults(
    session: AsyncSession,
    admin_password: str = "AdminPass123!",
) -> dict[str, Any]:
    """
    Execute full idempotent database seeding suite:
    1. RBAC roles and permissions
    2. Primary Organization
    3. Organization Settings
    4. Primary Departments
    5. Super Admin User & User Profile

    Returns:
        dict[str, Any]: Detailed breakdown of seeding counts/status.
    """
    logger.info("Starting complete database seeding process...")

    # Step 1: RBAC Roles and Permissions
    rbac_stats = await seed_rbac_defaults(session)

    # Step 2: Primary Organization
    org, org_created = await seed_organization_defaults(session)

    # Step 3: Organization Settings
    settings_created = await seed_organization_settings_defaults(session, org)

    # Step 4: Departments
    depts_created = await seed_department_defaults(session, org)

    # Step 5: Super Admin User
    admin_created = await seed_admin_user_defaults(
        session, org, admin_password=admin_password
    )

    await session.commit()
    logger.info("Full database seeding process completed successfully.")

    return {
        "rbac": rbac_stats,
        "organization_created": org_created,
        "organization_id": str(org.id),
        "settings_created": settings_created,
        "departments_created": depts_created,
        "admin_user_created": admin_created,
        "admin_email": DEFAULT_ADMIN_EMAIL,
    }
