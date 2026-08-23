@echo off
chcp 65001 > nul
rem Headless startup script run by Task Scheduler at boot.
rem No console window / browser popup - everything goes to the log file.
cd /d D:\Cowork\library_for_stationary_equipment

set PYTHON=D:\Cowork\System\Python\python.exe
set LOGFILE=D:\Cowork\library_for_stationary_equipment\System\server.log

if not exist "%PYTHON%" (
    echo [%date% %time%] [ERROR] Python not found: %PYTHON% >> "%LOGFILE%"
    exit /b 1
)

echo [%date% %time%] boot autostart - updating data >> "%LOGFILE%"
"%PYTHON%" webapp\build_data.py >> "%LOGFILE%" 2>&1
if errorlevel 1 (
    echo [%date% %time%] [WARN] data update failed - continuing with existing data >> "%LOGFILE%"
)

:loop
echo [%date% %time%] server starting >> "%LOGFILE%"
cd webapp
"%PYTHON%" serve.py >> "%LOGFILE%" 2>&1
cd ..
echo [%date% %time%] server exited, restarting in 5s >> "%LOGFILE%"
timeout /t 5 /nobreak > nul
goto loop
