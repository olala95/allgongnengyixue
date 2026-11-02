# Windows PowerShell: local-only PostgreSQL16 via Docker Desktop.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
docker compose -f compose.dev03.yml up -d db
Write-Host 'Database service starting. This script never launches production or runs migrations.'
Write-Host 'Set PN_DB_ENABLED=true and PN_DATABASE_URL only in your current PowerShell session; then run db_migrate.py upgrade.'
