"""
Permission ORM model representing `security.permissions`.

Granular resource-action permissions assigned to roles.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.security.role import Role
    from app.models.security.role_permission import RolePermission


class Permission(BaseModel):
    """Permission entity in security schema."""

    __tablename__ = "permissions"
    __table_args__ = (
        UniqueConstraint("resource", "action", name="uq_permissions_resource_action"),
        {"schema": "security"},
    )

    resource: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    action: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    module: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    # ── Relationships ─────────────────────────────────────────
    role_permissions: Mapped[list[RolePermission]] = relationship(
        "RolePermission",
        back_populates="permission",
        cascade="all, delete-orphan",
        foreign_keys="RolePermission.permission_id",
    )

    roles: Mapped[list[Role]] = relationship(
        "Role",
        secondary="security.role_permissions",
        primaryjoin="Permission.id == RolePermission.permission_id",
        secondaryjoin="Role.id == RolePermission.role_id",
        back_populates="permissions",
        viewonly=True,
    )
