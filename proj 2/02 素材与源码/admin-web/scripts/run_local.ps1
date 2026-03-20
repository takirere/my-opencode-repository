$ErrorActionPreference = "Stop"

Write-Host "Starting admin web in local mode..." -ForegroundColor Cyan
npm install
npm run dev
