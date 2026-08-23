@echo off
chcp 65001 > nul
rem Opens port 5000 in Windows Firewall so colleagues on other PCs can connect.
rem Must be run as Administrator (right-click -> Run as administrator).

netsh advfirewall firewall show rule name="Inspector Server 5000" >nul 2>&1
if not errorlevel 1 (
    echo Firewall rule already exists.
    pause
    exit /b 0
)

netsh advfirewall firewall add rule name="Inspector Server 5000" dir=in action=allow protocol=TCP localport=5000
if errorlevel 1 (
    echo [ERROR] Failed to add the firewall rule. Re-run this as Administrator.
    pause
    exit /b 1
)

echo Port 5000 is now open. Colleagues on the same network can connect.
pause
