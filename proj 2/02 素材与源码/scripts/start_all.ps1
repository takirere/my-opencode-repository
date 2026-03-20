$ErrorActionPreference = "Stop"

$infraPath = Join-Path $PSScriptRoot "..\infra"
$backendPath = Join-Path $PSScriptRoot "..\backend"

Write-Host "Applying migrations before startup..." -ForegroundColor Cyan
python (Join-Path $backendPath "scripts\migrate_db.py")

Write-Host "[1/3] Starting docker services..." -ForegroundColor Cyan
docker compose -f (Join-Path $infraPath "docker-compose.yml") up -d --build

Write-Host "[2/3] Waiting for backend health..." -ForegroundColor Cyan
$healthUrl = "http://localhost:8000/api/v1/health"
$ok = $false
for ($i = 0; $i -lt 30; $i++) {
  try {
    $res = Invoke-WebRequest -Uri $healthUrl -UseBasicParsing -TimeoutSec 5
    if ($res.StatusCode -eq 200) {
      $ok = $true
      break
    }
  } catch {
    Start-Sleep -Seconds 2
  }
}

if (-not $ok) {
  throw "Backend health check failed: $healthUrl"
}

Write-Host "[3/3] Seeding demo data..." -ForegroundColor Cyan
python (Join-Path $backendPath "scripts\seed_demo_data_sql.py")

Write-Host "Deployment done." -ForegroundColor Green
Write-Host "- Backend:   http://localhost:8000/api/v1/health"
Write-Host "- Admin Web: http://localhost:5173"
Write-Host "- Neo4j:     http://localhost:7474"
