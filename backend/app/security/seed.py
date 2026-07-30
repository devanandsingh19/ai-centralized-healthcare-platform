"""
RBAC Seeding Utility.

Populates PostgreSQL database with default roles, granular permissions,
and role-permission mappings defined in app.security.defaults.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.security import Permission, Role, RolePermission
from app.security.defaults import DEFAULT_PERMISSIONS, DEFAULT_ROLES, ROLE_PERMISSIONS_MAP

logger = logging.getLogger(__name__)


async def seed_rbac_defaults(session: AsyncSession) -> dict[str, int]:
    """
    Seed default roles, permissions, and role-permission mappings into PostgreSQL.

    Idempotent: skips items that already exist.

    Returns:
        dict: Seeding summary count breakdown ({'permissions_created': N, 'roles_created': N, 'mappings_created': N}).
    """
    permissions_created = 0
    roles_created = 0
    mappings_created = 0

    # ── 1. Seed Permissions ───────────────────────────────────
    permission_cache: dict[tuple[str, str], Permission] = {}

    # Load existing permissions into cache
    existing_perms_result = await session.execute(select(Permission))
    for perm in existing_perms_result.scalars():
        permission_cache[(perm.resource, perm.action)] = perm

    for p_def in DEFAULT_PERMISSIONS:
        key = (p_def["resource"], p_def["action"])
        if key not in permission_cache:
            perm = Permission(
                module=p_def["module"],
                resource=p_def["resource"],
                action=p_def["action"],
                description=p_def["description"],
            )
            session.add(perm)
            permission_cache[key] = perm
            permissions_created += 1

    if permissions_created > 0:
        await session.flush()
        logger.info(f"Seeded {permissions_created} default permissions")

    # ── 2. Seed Roles ──────────────────────────────────────────
    role_cache: dict[str, Role] = {}

    # Load existing roles into cache
    existing_roles_result = await session.execute(select(Role))
    for role in existing_roles_result.scalars():
        role_cache[role.name] = role

    for r_def in DEFAULT_ROLES:
        name = r_def["name"]
        if name not in role_cache:
            role = Role(
                name=name,
                display_name=r_def["display_name"],
                description=r_def["description"],
                is_system_role=r_def["is_system_role"],
                hierarchy_level=r_def["hierarchy_level"],
            )
            session.add(role)
            role_cache[name] = role
            roles_created += 1

    if roles_created > 0:
        await session.flush()
        logger.info(f"Seeded {roles_created} default roles")

    # ── 3. Seed Role-Permission Mappings ───────────────────────
    # Load existing role_permissions into set
    existing_mappings_result = await session.execute(select(RolePermission))
    existing_mappings: set[tuple[Any, Any]] = {
        (rp.role_id, rp.permission_id) for rp in existing_mappings_result.scalars()
    }

    for role_name, perm_keys in ROLE_PERMISSIONS_MAP.items():
        role = role_cache.get(role_name)
        if not role:
            continue

        for res, act in perm_keys:
            perm = permission_cache.get((res, act))
            if not perm:
                continue

            mapping_key = (role.id, perm.id)
            if mapping_key not in existing_mappings:
                rp = RolePermission(role_id=role.id, permission_id=perm.id)
                session.add(rp)
                existing_mappings.add(mapping_key)
                mappings_created += 1

    await session.commit()
    logger.info(
        f"RBAC seeding complete: {permissions_created} perms, {roles_created} roles, {mappings_created} mappings"
    )

    return {
        "permissions_created": permissions_created,
        "roles_created": roles_created,
        "mappings_created": mappings_created,
    }
