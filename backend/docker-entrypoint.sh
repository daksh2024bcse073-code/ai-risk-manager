#!/bin/sh
# Runs once each time the backend container starts:
#   1. wait for Postgres to accept connections
#   2. apply Alembic migrations (idempotent — safe to run every start)
#   3. seed sample data (app/db/seed.py already skips if data exists)
#   4. start the API server
# This is what lets `docker compose up` replace the manual
# "alembic upgrade / seed / uvicorn" steps from local development.
set -e
if [ "$#" -gt 0 ]; then cd /app; exec "$@"; fi

echo "Waiting for the database..."
python <<'PY'
import sys
import time

import psycopg2

from app.core.config import get_settings

# psycopg2 accepts a plain "postgresql://..." DSN; SQLAlchemy's
# "postgresql+psycopg2://..." driver suffix isn't valid for it directly.
dsn = get_settings().database_url.replace("+psycopg2", "")

for attempt in range(1, 31):
    try:
        conn = psycopg2.connect(dsn)
        conn.close()
        print("Database is up.")
        break
    except Exception as exc:  # noqa: BLE001
        print(f"  ({attempt}/30) database not ready yet: {exc}")
        time.sleep(1)
else:
    print("Database never became available.", file=sys.stderr)
    sys.exit(1)
PY

echo "Applying database migrations..."
alembic upgrade head

echo "Seeding sample data (skipped automatically if data already exists)..."
python -m app.db.seed

echo "Starting API server..."
exec uvicorn combined:app --host 0.0.0.0 --port 8000
