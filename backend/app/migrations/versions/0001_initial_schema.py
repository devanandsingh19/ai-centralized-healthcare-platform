"""0001_initial_schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-07-30

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Initial empty schema migration."""
    pass


def downgrade() -> None:
    """Revert initial empty schema migration."""
    pass
