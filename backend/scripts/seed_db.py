"""
CLI Script to Seed Complete Database Defaults into PostgreSQL.

Seeds:
- Default RBAC permissions, roles, and role-permission mappings
- Primary Organization (Central Health System)
- Organization Settings (Security policy, features enabled)
- Default Hospital Departments (Emergency, Cardiology, Radiology, Pediatrics, IT)
- Super Admin User & User Profile

Run from backend directory:
    python -m scripts.seed_db
or:
    python scripts/seed_db.py
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

from app.database.seed import seed_database_defaults
from app.database.session import async_session_scope


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Idempotent database seeder for AI Centralized Healthcare Platform"
    )
    parser.add_argument(
        "--admin-password",
        default=os.getenv("SEED_ADMIN_PASSWORD", "AdminPass123!"),
        help="Default password for Super Admin user (default: AdminPass123! or $SEED_ADMIN_PASSWORD)",
    )
    args = parser.parse_args()

    print("🌱 Starting database seeding process...")
    try:
        async with async_session_scope() as session:
            stats = await seed_database_defaults(
                session, admin_password=args.admin_password
            )
            print("\n✅ Database Seeding Complete!")
            print(f"   • Permissions Created:   {stats['rbac']['permissions_created']}")
            print(f"   • Roles Created:         {stats['rbac']['roles_created']}")
            print(f"   • Mappings Created:      {stats['rbac']['mappings_created']}")
            print(f"   • Organization Created:  {'Yes' if stats['organization_created'] else 'Already exists'}")
            print(f"   • Organization ID:       {stats['organization_id']}")
            print(f"   • Settings Created:      {'Yes' if stats['settings_created'] else 'Already exists'}")
            print(f"   • Departments Created:   {stats['departments_created']}")
            print(f"   • Admin User Created:    {'Yes' if stats['admin_user_created'] else 'Already exists'}")
            print(f"   • Admin Email:           {stats['admin_email']}")
    except Exception as exc:
        print(f"\n❌ Database seeding failed: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
