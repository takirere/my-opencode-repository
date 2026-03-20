@echo off

echo Adding inbound firewall rule for port 5173 (frontend)...
netsh advfirewall firewall add rule name="HMM Frontend 5173" dir=in action=allow protocol=TCP localport=5173 >nul 2>nul

echo Adding inbound firewall rule for port 8000 (backend)...
netsh advfirewall firewall add rule name="HMM Backend 8000" dir=in action=allow protocol=TCP localport=8000 >nul 2>nul

echo Firewall rules added (or already existed).
echo You may need to run this script as Administrator.
exit /b 0
