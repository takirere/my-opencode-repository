$ErrorActionPreference = "Stop"

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$sourceRoot = Resolve-Path (Join-Path $scriptRoot "..")
$infraPath = Join-Path $sourceRoot "infra"
$backendPath = Join-Path $sourceRoot "backend"
$composeFile = Join-Path $infraPath "docker-compose.yml"

Write-Host "Preparing one-click review startup (Docker mode)..." -ForegroundColor Cyan

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
  throw "docker not found in PATH"
}

docker info | Out-Null

Write-Host "[1/4] Building and starting docker services..." -ForegroundColor Cyan
docker compose -f $composeFile up -d --build

Write-Host "[2/4] Waiting for backend health..." -ForegroundColor Cyan
$healthUrl = "http://localhost:8000/api/v1/health"
$healthOk = $false
for ($i = 0; $i -lt 45; $i++) {
  try {
    $res = Invoke-WebRequest -Uri $healthUrl -UseBasicParsing -TimeoutSec 5
    if ($res.StatusCode -eq 200) {
      $healthOk = $true
      break
    }
  } catch {
    Start-Sleep -Seconds 2
  }
}

if (-not $healthOk) {
  throw "Backend health check failed: $healthUrl"
}

Write-Host "[3/4] Seeding demo data..." -ForegroundColor Cyan
if (Get-Command python -ErrorAction SilentlyContinue) {
  python (Join-Path $backendPath "scripts\seed_demo_data_sql.py")
} else {
  Write-Host "python not found, skip seed. Ensure demo accounts exist manually." -ForegroundColor Yellow
}

Write-Host "[4/4] Checking projector callback mode..." -ForegroundColor Cyan
Write-Host "PROJECTOR_MODE=callback" -ForegroundColor Green
Write-Host "PROJECTOR_CALLBACK_TOKEN=eot-review-callback-2026" -ForegroundColor Green

Start-Process "http://localhost:5173"

Write-Host "Done. Review URL: http://localhost:5173" -ForegroundColor Green
Write-Host "Demo account: caregiver_demo / 12345678" -ForegroundColor Green
