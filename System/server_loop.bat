@echo off
chcp 65001 > nul
rem Restart loop - relaunches serve.py if it exits unexpectedly.
rem Close this window, or press Ctrl+C then Y, to stop for good.
cd /d D:\Cowork\library_for_stationary_equipment

set PYTHON=D:\Cowork\System\Python\python.exe
set LOGFILE=D:\Cowork\library_for_stationary_equipment\System\server.log

:loop
echo [%date% %time%] server starting >> "%LOGFILE%"
cd webapp
"%PYTHON%" serve.py
cd ..
echo [%date% %time%] server exited, restarting in 5s (close window to stop) >> "%LOGFILE%"
echo.
echo [Server stopped] Restarting in 5 seconds. Close this window to stop for good.
timeout /t 5
goto loop
