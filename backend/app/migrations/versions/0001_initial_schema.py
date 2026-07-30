"""0001_initial_schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-07-30

"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional, Union

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: Optional[str] = None
branch_labels: Optional[Union[str, Sequence[str]]] = None
depends_on: Optional[Union[str, Sequence[str]]] = None


def upgrade() -> None:
    """Initial empty schema migration."""
    pass


def downgrade() -> None:
    """Revert initial empty schema migration."""
    pass
