$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$nodeDir = "C:\Program Files\nodejs"
$npmCmd = Join-Path $nodeDir "npm.cmd"

if (-not (Test-Path $npmCmd)) {
    Write-Host "[ERROR] npm not found at $npmCmd" -ForegroundColor Red
    exit 1
}

Write-Host "[1/3] Building frontend for production..." -ForegroundColor Cyan
Push-Location (Join-Path $root "frontend-demo")
$env:PATH = "$nodeDir;$env:PATH"

if (-not (Test-Path "node_modules")) {
    & $npmCmd install
}
& $npmCmd run build
Pop-Location

Write-Host "[2/3] Starting backend API on port 8000..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root'; py -m uvicorn hmm_api:app --host 0.0.0.0 --port 8000"

Write-Host "[3/3] Starting static frontend on port 5173..." -ForegroundColor Cyan
$dist = Join-Path $root "frontend-demo\dist"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$dist'; py -m http.server 5173 --bind 0.0.0.0"

$lanIp = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '169.*' -and $_.IPAddress -ne '127.0.0.1' } | Select-Object -First 1 -ExpandProperty IPAddress)

Write-Host ""
Write-Host "===============================================" -ForegroundColor Green
Write-Host "Local access:"
Write-Host "  Frontend: http://127.0.0.1:5173"
Write-Host "  Backend : http://127.0.0.1:8000"
if ($lanIp) {
    Write-Host "LAN access for judges:"
    Write-Host "  Frontend: http://$lanIp:5173"
    Write-Host "  Backend : http://$lanIp:8000"
}
Write-Host "===============================================" -ForegroundColor Green
Write-Host "Use stop_app.bat to stop both services."
