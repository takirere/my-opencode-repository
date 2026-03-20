$ErrorActionPreference = "Stop"

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$startBackendScript = Join-Path $scriptRoot "start_backend_only.ps1"
$startAndroidLiveScript = Join-Path $scriptRoot "start_android_live_review.ps1"

if (-not (Test-Path $startBackendScript)) {
  throw "Missing script: $startBackendScript"
}

if (-not (Test-Path $startAndroidLiveScript)) {
  throw "Missing script: $startAndroidLiveScript"
}

Write-Host "===============================================" -ForegroundColor Cyan
Write-Host " Echoes of Time Android one-click startup" -ForegroundColor Cyan
Write-Host "===============================================" -ForegroundColor Cyan

Write-Host "[1/2] Starting backend stack..." -ForegroundColor Cyan
& $startBackendScript

Write-Host "[2/2] Starting Android live workflow..." -ForegroundColor Cyan
& $startAndroidLiveScript

Write-Host "All done. Backend + Android workflow started." -ForegroundColor Green
