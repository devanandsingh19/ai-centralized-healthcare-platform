#!/bin/sh
set -e

echo "🔍 Initializing container environment..."

if [ "$MIGRATE_ON_STARTUP" = "true" ]; then
    echo "🔄 Running database migrations (alembic upgrade head)..."
    alembic upgrade head || echo "⚠️ Migration completed or skipped"
fi

if [ "$SEED_ON_STARTUP" = "true" ]; then
    echo "🌱 Seeding initial database defaults..."
    python scripts/seed_db.py || echo "⚠️ Seeding completed or skipped"
fi

# Exec passed arguments (or default to start script)
if [ "$#" -eq 0 ]; then
    exec /app/scripts/start.sh
else
    exec "$@"
fi

