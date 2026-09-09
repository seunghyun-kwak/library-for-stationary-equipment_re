@echo off
rem ===================================================================
rem  Fixed Equipment Inspection History System - launcher
rem
rem  IMPORTANT: keep this file PURE ASCII.
rem  cmd.exe parses .bat by byte offset; multi-byte (Korean) text inside
rem  IF/FOR blocks desynchronizes the parser and every following command
rem  gets mangled (we saw "powershell" become "rshell" and
rem  'start "" http://...' become "'http:' is not recognized").
rem  Korean messages are printed by System\banner.py instead.
rem ===================================================================

cd /d D:\Cowork\library_for_stationary_equipment

set PYTHON=D:\Cowork\System\Python\python.exe
set LOGFILE=System\server.log
set BANNER=System\banner.py

if not exist "%PYTHON%" goto nopython

rem --- already running? -------------------------------------------------
netstat -ano | findstr ":5000 " | findstr "LISTENING" > nul
if not errorlevel 1 goto already

rem --- refresh source data (best effort) --------------------------------
echo Updating data...
"%PYTHON%" webapp\build_data.py > nul 2>> "%LOGFILE%"

rem --- start server in its own window -----------------------------------
echo Starting server...
start "Inspector Server" cmd /k System\server_loop.bat

rem --- wait until the port is actually open (max ~30s) -------------------
set /a TRIES=0
:wait
set /a TRIES+=1
if %TRIES% GTR 30 goto failed
"%PYTHON%" -c "import socket,sys; s=socket.socket(); s.settimeout(1); sys.exit(0 if s.connect_ex(('127.0.0.1',5000))==0 else 1)" > nul 2>&1
if errorlevel 1 (
    timeout /t 1 /nobreak > nul
    goto wait
)

start "" http://localhost:5000
"%PYTHON%" "%BANNER%" started
goto end

:already
start "" http://localhost:5000
"%PYTHON%" "%BANNER%" running
goto end

:failed
"%PYTHON%" "%BANNER%" error
goto end

:nopython
echo [ERROR] Python not found: %PYTHON%
goto end

:end
pause
