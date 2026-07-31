"""0003_user_profile_preferences

Revision ID: 0003_user_profile_preferences
Revises: 0002_organization_identity
Create Date: 2026-07-31

"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0003_user_profile_preferences"
down_revision: Optional[str] = "0002_organization_identity"
branch_labels: Optional[Union[str, Sequence[str]]] = None
depends_on: Optional[Union[str, Sequence[str]]] = None


def upgrade() -> None:
    """Add timezone, language, and notification_settings columns to security.user_profiles."""
    op.add_column(
        "user_profiles",
        sa.Column("timezone", sa.String(length=50), nullable=True, server_default="UTC"),
        schema="security",
    )
    op.add_column(
        "user_profiles",
        sa.Column("language", sa.String(length=10), nullable=True, server_default="en"),
        schema="security",
    )
    op.add_column(
        "user_profiles",
        sa.Column("notification_settings", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        schema="security",
    )


def downgrade() -> None:
    """Remove timezone, language, and notification_settings columns from security.user_profiles."""
    op.drop_column("user_profiles", "notification_settings", schema="security")
    op.drop_column("user_profiles", "language", schema="security")
    op.drop_column("user_profiles", "timezone", schema="security")
