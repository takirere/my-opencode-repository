@echo off
setlocal enabledelayedexpansion

set "ROOT=%~dp0"
set "NODE_DIR=C:\Program Files\nodejs"
set "NPM_CMD=%NODE_DIR%\npm.cmd"
set "CHECK_ONLY=0"

if /I "%~1"=="--check" set "CHECK_ONLY=1"

if not exist "%NPM_CMD%" (
  echo [ERROR] npm not found at: %NPM_CMD%
  echo Please install Node.js LTS first.
  exit /b 1
)

echo [1/3] Building frontend for production...
pushd "%ROOT%frontend-demo"
set "PATH=%NODE_DIR%;%PATH%"

if not exist "node_modules" (
  echo Installing frontend dependencies...
  call "%NPM_CMD%" install || goto :build_fail
)

call "%NPM_CMD%" run build || goto :build_fail
popd

if "%CHECK_ONLY%"=="1" (
  echo [OK] Build check finished. No services started.
  exit /b 0
)

echo [2/3] Starting backend API on port 8000...
start "HMM Backend :8000" cmd /k "cd /d "%ROOT%" && py -m uvicorn hmm_api:app --host 0.0.0.0 --port 8000"

echo [3/3] Starting static frontend on port 5173...
start "HMM Frontend :5173" cmd /k "cd /d "%ROOT%frontend-demo\dist" && py -m http.server 5173 --bind 0.0.0.0"

for /f "delims=" %%i in ('powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 ^| Where-Object { $_.IPAddress -notlike '169.*' -and $_.IPAddress -ne '127.0.0.1' } ^| Select-Object -First 1 -ExpandProperty IPAddress)"') do set "LAN_IP=%%i"

echo.
echo ================================================
echo Local access:
echo   Frontend: http://127.0.0.1:5173
echo   Backend : http://127.0.0.1:8000
if defined LAN_IP (
  echo LAN access for judges:
  echo   Frontend: http://!LAN_IP!:5173
  echo   Backend : http://!LAN_IP!:8000
)
echo ================================================
echo Use stop_app.bat to stop both services.
exit /b 0

:build_fail
popd
echo [ERROR] Frontend build failed.
exit /b 1
