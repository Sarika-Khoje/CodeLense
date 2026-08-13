#!/usr/bin/env bash
# Creates the todos table in PostgreSQL.
# Requires: running PostgreSQL instance + psql in PATH
set -euo pipefail

export PGHOST="${PGHOST:-localhost}"
export PGPORT="${PGPORT:-5432}"
export PGDATABASE="${PGDATABASE:-todoapp}"
export PGUSER="${PGUSER:-postgres}"
export PGPASSWORD="${PGPASSWORD:-postgres}"

TABLE="todos"

echo "Creating table '${TABLE}' in PostgreSQL (database: ${PGDATABASE})..."

psql -f "$(dirname "$0")/../backend/db/init.sql"

echo "Done. Table '${TABLE}' is ready."
