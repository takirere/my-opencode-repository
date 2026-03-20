@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%start_android_one_click.ps1"

echo.
if errorlevel 1 (
  echo Android one-click startup failed. Press any key to close...
) else (
  echo Android one-click startup finished. Press any key to close...
)
pause >nul

endlocal
