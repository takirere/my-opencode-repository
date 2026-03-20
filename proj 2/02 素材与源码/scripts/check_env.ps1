$ErrorActionPreference = "Stop"

function Test-Command($cmd) {
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
    throw "Missing command: $cmd"
  }
  Write-Host "OK: $cmd" -ForegroundColor Green
}

Write-Host "Checking local environment..." -ForegroundColor Cyan
Test-Command docker
Test-Command python

Write-Host "Checking Docker daemon..." -ForegroundColor Cyan
docker info | Out-Null
Write-Host "OK: docker daemon running" -ForegroundColor Green
