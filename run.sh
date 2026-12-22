#!/usr/bin/env bash
# One-command startup for the whole project: Postgres + backend API +
# frontend with the bundled models.
#
# Usage:
#   ./run.sh
#
# Requires Docker Desktop (or an equivalent local Docker + Compose v2
# install) to be running. That's it — no local Python/Node/Postgres
# setup needed.

set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

echo "=========================================================="
echo " AI Risk Manager — starting the full stack"
echo "=========================================================="

if ! docker info >/dev/null 2>&1; then
  echo "Docker doesn't seem to be running. Start Docker Desktop, then re-run ./run.sh."
  exit 1
fi

echo "Building and starting Postgres, the backend API, and the frontend..."
docker compose up -d --build

echo ""
echo "Waiting for the backend to become healthy..."
attempts=0
until curl -sf http://localhost:8000/model-info >/dev/null 2>&1; do
  attempts=$((attempts + 1))
  if [ "$attempts" -ge 90 ]; then
    echo ""
    echo "The backend didn't come up in time. Check the logs with:"
    echo "  docker compose logs backend"
    exit 1
  fi
  sleep 2
done
echo "Backend is up."

echo ""

cat <<'EOF'

==========================================================
 Everything is running.

   Frontend:          http://localhost:5173
   Backend API docs:  http://localhost:8000/docs


 Useful commands:
   docker compose logs -f          # follow logs
   docker compose down             # stop everything
   docker compose down -v          # stop and also wipe the database
   ./run.sh                        # re-run any time; safe to repeat
==========================================================
EOF
