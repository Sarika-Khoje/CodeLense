# Creates the todos table in PostgreSQL.
# Requires: running PostgreSQL instance + psql in PATH
$env:PGHOST = if ($env:PGHOST) { $env:PGHOST } else { "localhost" }
$env:PGPORT = if ($env:PGPORT) { $env:PGPORT } else { "5432" }
$env:PGDATABASE = if ($env:PGDATABASE) { $env:PGDATABASE } else { "todoapp" }
$env:PGUSER = if ($env:PGUSER) { $env:PGUSER } else { "postgres" }
$env:PGPASSWORD = if ($env:PGPASSWORD) { $env:PGPASSWORD } else { "postgres" }

$Table = "todos"

Write-Host "Creating table '$Table' in PostgreSQL (database: $env:PGDATABASE)..."

psql -f "$PSScriptRoot/../backend/db/init.sql"

Write-Host "Done. Table '$Table' is ready."
