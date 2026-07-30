#!/bin/sh
set -e

echo "🔍 Initializing container environment..."

# Wait for services if needed in future sprints (e.g. database readiness)
# Exec passed arguments (or default to start script)
if [ "$#" -eq 0 ]; then
    exec /app/scripts/start.sh
else
    exec "$@"
fi
