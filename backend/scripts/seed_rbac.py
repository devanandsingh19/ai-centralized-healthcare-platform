"""
CLI Script to Seed Default RBAC Roles and Permissions into PostgreSQL.

Run from backend directory:
    python -m scripts.seed_rbac
or:
    python scripts/seed_rbac.py
"""

import asyncio
import sys

from app.database import async_session_scope
from app.security import seed_rbac_defaults


async def main() -> None:
    print("🌱 Seeding default RBAC roles, permissions, and mappings into database...")
    try:
        async with async_session_scope() as session:
            stats = await seed_rbac_defaults(session)
            print("✅ RBAC Seeding Successful!")
            print(f"   • Permissions Created: {stats['permissions_created']}")
            print(f"   • Roles Created:       {stats['roles_created']}")
            print(f"   • Mappings Created:    {stats['mappings_created']}")
    except Exception as exc:
        print(f"❌ Seeding failed: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
