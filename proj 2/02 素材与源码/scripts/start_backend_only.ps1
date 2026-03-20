$ErrorActionPreference = "Stop"

try {
  $scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
  $sourceRoot = Resolve-Path (Join-Path $scriptRoot "..")
  $infraPath = Join-Path $sourceRoot "infra"
  $composeFile = Join-Path $infraPath "docker-compose.yml"

  Write-Host "Starting backend stack (mysql/neo4j/backend)..." -ForegroundColor Cyan

  if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "docker not found in PATH"
  }

  docker info | Out-Null

  Write-Host "Cleaning stale backend containers..." -ForegroundColor Cyan
  $staleIds = @()
  $containerLines = docker ps -a --filter "name=eot-backend" --format "{{.ID}}|{{.Names}}|{{.Status}}"
  foreach ($line in $containerLines) {
    if (-not $line) {
      continue
    }
    $parts = $line -split "\|"
    if ($parts.Count -lt 3) {
      continue
    }
    $id = $parts[0]
    $status = $parts[2]
    if ($status -match "^(Created|Exited|Dead)") {
      $staleIds += $id
    }
  }

  if ($staleIds.Count -gt 0) {
    docker rm $staleIds | Out-Null
    Write-Host "Removed stale containers: $($staleIds -join ', ')" -ForegroundColor Yellow
  }

  docker compose -f $composeFile up -d --build mysql neo4j backend

  Write-Host "Waiting for backend health..." -ForegroundColor Cyan
  $healthUrl = "http://localhost:8000/api/v1/health"
  $ok = $false
  for ($i = 0; $i -lt 120; $i++) {
    try {
      $res = Invoke-WebRequest -Uri $healthUrl -UseBasicParsing -TimeoutSec 5
      if ($res.StatusCode -eq 200) {
        $ok = $true
        break
      }
    } catch {
      if (($i + 1) % 10 -eq 0) {
        Write-Host "Still waiting... ($($i + 1)/120)" -ForegroundColor Yellow
      }
      Start-Sleep -Seconds 2
    }
  }

  if (-not $ok) {
    throw "Backend health check failed: $healthUrl"
  }

  Write-Host "Backend ready: $healthUrl" -ForegroundColor Green
} catch {
  Write-Host "Backend startup failed: $($_.Exception.Message)" -ForegroundColor Red
  Write-Host "Tip: run docker compose logs backend for details." -ForegroundColor Yellow
  try {
    docker compose -f $composeFile ps
  } catch {}
  exit 1
}
