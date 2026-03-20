$ErrorActionPreference = "Stop"

$backendPath = Join-Path $PSScriptRoot "..\backend"

Write-Host "Running Alembic migration..." -ForegroundColor Cyan
python (Join-Path $backendPath "scripts\migrate_db.py")
Write-Host "Migration done." -ForegroundColor Green
