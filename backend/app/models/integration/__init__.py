"""
Integration models package — Organization, Department, OrganizationSettings.
"""

from app.models.integration.department import Department
from app.models.integration.organization import Hospital, Organization
from app.models.integration.organization_settings import OrganizationSettings

__all__ = [
    "Department",
    "Hospital",
    "Organization",
    "OrganizationSettings",
]
