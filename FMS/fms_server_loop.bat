@echo off
rem Restart loop for FMS - relaunches app.py if it exits. Close this window to stop.
rem PURE ASCII only (see FMS_server_start.bat).
cd /d D:\Cowork\library_for_stationary_equipment
set PYTHON=D:\Cowork\System\Python\python.exe
set LOGFILE=D:\Cowork\library_for_stationary_equipment\FMS\fms_server.log

:loop
echo [%date% %time%] FMS starting >> "%LOGFILE%"
"%PYTHON%" FMS\app.py 5100
echo [%date% %time%] FMS exited, restarting in 5s (close window to stop) >> "%LOGFILE%"
echo.
echo [FMS stopped] Restarting in 5 seconds. Close this window to stop for good.
timeout /t 5
goto loop
