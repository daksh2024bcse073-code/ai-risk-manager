#!/usr/bin/env bash
# Creates the local Postgres role and databases used by the backend's
# default .env settings. Safe to re-run (idempotent).
#
# Usage: ./scripts/setup_local_db.sh
# Requires: a running local PostgreSQL server and permission to run `psql`
# as the postgres superuser (adjust SUDO/PSQL_USER below if your setup
# differs, e.g. on macOS with Homebrew Postgres you may not need `sudo`).

set -euo pipefail

DB_ROLE="risk_user"
DB_PASSWORD="risk_password"
DB_NAME="ai_risk_manager"
TEST_DB_NAME="ai_risk_manager_test"

run_psql() {
  # Prefer connecting as the postgres superuser via sudo; fall back to a
  # plain `psql` invocation if sudo isn't available (e.g. some containers).
  if command -v sudo >/dev/null 2>&1; then
    sudo -u postgres psql -v ON_ERROR_STOP=1 "$@"
  else
    su postgres -c "psql -v ON_ERROR_STOP=1 $*"
  fi
}

echo "Creating role '$DB_ROLE' (if not exists)..."
run_psql -tc "SELECT 1 FROM pg_roles WHERE rolname = '$DB_ROLE'" | grep -q 1 || \
  run_psql -c "CREATE ROLE $DB_ROLE LOGIN PASSWORD '$DB_PASSWORD';"

for db in "$DB_NAME" "$TEST_DB_NAME"; do
  echo "Creating database '$db' (if not exists)..."
  run_psql -tc "SELECT 1 FROM pg_database WHERE datname = '$db'" | grep -q 1 || \
    run_psql -c "CREATE DATABASE $db OWNER $DB_ROLE;"
  run_psql -c "GRANT ALL PRIVILEGES ON DATABASE $db TO $DB_ROLE;"
done

echo "Done. Connect with:"
echo "  postgresql+psycopg2://$DB_ROLE:$DB_PASSWORD@localhost:5432/$DB_NAME"
