#!/bin/sh
set -e

echo "🚀 Starting AI Healthcare Platform Backend..."

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"
WORKERS="${WORKERS:-2}"
LOG_LEVEL="${LOG_LEVEL:-info}"
SERVER_TYPE="${SERVER_TYPE:-gunicorn}"

if [ "$APP_ENV" = "development" ]; then
    echo "⚡ Running in DEVELOPMENT mode with Uvicorn (reload enabled)..."
    exec uvicorn main:app --host "$HOST" --port "$PORT" --reload --log-level "$LOG_LEVEL"
elif [ "$SERVER_TYPE" = "uvicorn" ]; then
    echo "⚡ Running in PRODUCTION mode with Uvicorn ($WORKERS workers)..."
    exec uvicorn main:app --host "$HOST" --port "$PORT" --workers "$WORKERS" --log-level "$LOG_LEVEL"
else
    echo "🛡️  Running in PRODUCTION mode with Gunicorn + Uvicorn Workers ($WORKERS workers)..."
    exec gunicorn main:app \
        --workers "$WORKERS" \
        --worker-class uvicorn.workers.UvicornWorker \
        --bind "$HOST:$PORT" \
        --log-level "$LOG_LEVEL" \
        --access-logfile - \
        --error-logfile - \
        --timeout 120 \
        --keep-alive 5
fi

