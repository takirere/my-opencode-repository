$ErrorActionPreference = "Stop"

$infraPath = Join-Path $PSScriptRoot "..\infra"

Write-Host "Stopping docker services..." -ForegroundColor Yellow
docker compose -f (Join-Path $infraPath "docker-compose.yml") down
Write-Host "Stopped." -ForegroundColor Green
