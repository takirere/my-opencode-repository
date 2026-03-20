@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%start_backend_only.ps1"

echo.
if errorlevel 1 (
  echo Backend startup failed. Press any key to close...
) else (
  echo Backend startup finished. Press any key to close...
)
pause >nul

endlocal
