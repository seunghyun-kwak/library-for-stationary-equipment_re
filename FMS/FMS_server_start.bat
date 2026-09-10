@echo off
rem ===================================================================
rem  FMS (Fixed-equipment Management System) launcher - port 5100
rem  Keep this file PURE ASCII (cmd.exe parses .bat by byte offset;
rem  Korean text here breaks the parser). Korean UI lives in the browser.
rem  Independent from the existing server (port 5000). Both can run.
rem ===================================================================
cd /d D:\Cowork\library_for_stationary_equipment

set PYTHON=D:\Cowork\System\Python\python.exe
set PORT=5100

if not exist "%PYTHON%" (
    echo [ERROR] Python not found: %PYTHON%
    pause
    exit /b 1
)

netstat -ano | findstr ":%PORT% " | findstr "LISTENING" > nul
if not errorlevel 1 (
    echo FMS already running on port %PORT%. Opening browser.
    start "" http://localhost:%PORT%
    goto end
)

echo Starting FMS server on port %PORT% ...
start "FMS Server" cmd /k FMS\fms_server_loop.bat

set /a TRIES=0
:wait
set /a TRIES+=1
if %TRIES% GTR 40 goto failed
"%PYTHON%" -c "import socket,sys; s=socket.socket(); s.settimeout(1); sys.exit(0 if s.connect_ex(('127.0.0.1',%PORT%))==0 else 1)" > nul 2>&1
if errorlevel 1 (
    timeout /t 1 /nobreak > nul
    goto wait
)
start "" http://localhost:%PORT%
echo FMS started: http://localhost:%PORT%
goto end

:failed
echo [ERROR] FMS did not open port %PORT% within 40s. See the "FMS Server" window.

:end
pause
