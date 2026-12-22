#!/usr/bin/env bash
# Stops the full stack started by ./run.sh.
#
# Usage:
#   ./stop.sh          # stop containers, keep the database volume
#   ./stop.sh --wipe   # stop containers AND delete the database volume

set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

if [ "${1:-}" = "--wipe" ]; then
  echo "Stopping and removing containers + database volume..."
  docker compose down -v
else
  echo "Stopping containers (database data is kept)..."
  docker compose down
fi
