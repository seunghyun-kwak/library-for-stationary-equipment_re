@echo off
chcp 65001 > nul
rem Registers a Task Scheduler entry so the inspection-history server
rem starts automatically on boot. Must be run as Administrator
rem (right-click -> Run as administrator).

set TASKNAME=고정기계이력관리서버
set SCRIPT=D:\Cowork\library_for_stationary_equipment\System\server_autostart.bat

schtasks /query /tn "%TASKNAME%" >nul 2>&1
if not errorlevel 1 (
    echo Existing task found - removing and re-registering.
    schtasks /delete /tn "%TASKNAME%" /f >nul
)

schtasks /create /tn "%TASKNAME%" /tr "%SCRIPT%" /sc onstart /ru SYSTEM /rl HIGHEST /f
if errorlevel 1 (
    echo [ERROR] Failed to register the task. Make sure you ran this as Administrator.
    pause
    exit /b 1
)

echo Done. The server will now start automatically on every reboot, even without login.
echo To test it right now: schtasks /run /tn "%TASKNAME%"
echo To remove autostart, run System\자동시작_해제.bat
pause
