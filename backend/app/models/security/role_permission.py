"""
RolePermission junction ORM model representing `security.role_permissions`.

Associates roles with permissions.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.security.permission import Permission
    from app.models.security.role import Role


class RolePermission(BaseModel):
    """RolePermission junction entity in security schema."""

    __tablename__ = "role_permissions"
    __table_args__ = (
        UniqueConstraint("role_id", "permission_id", name="uq_role_permissions_role_permission"),
        {"schema": "security"},
    )

    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.roles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    permission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.permissions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ── Relationships ─────────────────────────────────────────
    role: Mapped[Role] = relationship(
        "Role",
        back_populates="role_permissions",
        foreign_keys=[role_id],
    )

    permission: Mapped[Permission] = relationship(
        "Permission",
        back_populates="role_permissions",
        foreign_keys=[permission_id],
    )
