#!/bin/sh
set -e

echo "🚀 Starting AI Healthcare Platform Backend..."

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"
WORKERS="${WORKERS:-1}"
LOG_LEVEL="${LOG_LEVEL:-info}"

if [ "$APP_ENV" = "development" ]; then
    echo "Running in DEVELOPMENT mode with reload..."
    exec uvicorn main:app --host "$HOST" --port "$PORT" --reload --log-level "$LOG_LEVEL"
else
    echo "Running in PRODUCTION mode with $WORKERS workers..."
    exec uvicorn main:app --host "$HOST" --port "$PORT" --workers "$WORKERS" --log-level "$LOG_LEVEL"
fi
