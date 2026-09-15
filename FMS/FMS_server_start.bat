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
set SHARE=http://%COMPUTERNAME%:%PORT%
set LINKFILE=D:\Cowork\library_for_stationary_equipment\FMS\FMS_link.url
set DESIGNLINK=D:\Cowork\library_for_stationary_equipment\FMS\FMS_design_link.url

if not exist "%PYTHON%" (
    echo [ERROR] Python not found: %PYTHON%
    pause
    exit /b 1
)

netstat -ano | findstr ":%PORT% " | findstr "LISTENING" > nul
if not errorlevel 1 (
    echo FMS already running on port %PORT%. Opening browser.
    start "" http://localhost:%PORT%
    goto share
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

:share
rem Shareable link for other PCs on the company network. Hostname stays fixed;
rem the IP below is DHCP and may change, so hand out the hostname link.
echo.
echo ===================================================================
echo  SHARE LINK (send this to colleagues):  %SHARE%
echo  Design mockup (stitch code.html):       %SHARE%/design
for /f "tokens=2 delims=: " %%a in ('ipconfig ^| findstr /c:"IPv4"') do echo  (IP right now: http://%%a:%PORT% - may change)
echo  Shortcut file written: %LINKFILE%
echo ===================================================================
> "%LINKFILE%" echo [InternetShortcut]
>> "%LINKFILE%" echo URL=%SHARE%
>> "%LINKFILE%" echo IconIndex=0
> "%DESIGNLINK%" echo [InternetShortcut]
>> "%DESIGNLINK%" echo URL=%SHARE%/design
>> "%DESIGNLINK%" echo IconIndex=0
goto end

:failed
echo [ERROR] FMS did not open port %PORT% within 40s. See the "FMS Server" window.

:end
pause
