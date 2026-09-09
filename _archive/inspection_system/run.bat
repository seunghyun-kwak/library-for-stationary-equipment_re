@echo off
cd /d "%~dp0"
title Inspection System

REM ---------------------------------------------------------------
REM  This PC (2026-08):
REM    - python.exe on PATH = Microsoft Store stub (exits with 49)
REM    - py launcher default = Python 3.14, which has NO fastapi
REM    - fastapi / uvicorn are installed on Python 3.12 only
REM  So we locate a working interpreter instead of guessing.
REM  NOTE: keep this file ASCII + CRLF. cmd.exe reads .bat in the OEM
REM        codepage and mis-seeks on LF-only files after GOTO.
REM ---------------------------------------------------------------

set "RUN="

py -3.12 -c "import fastapi, uvicorn" >nul 2>&1
if not errorlevel 1 set "RUN=py -3.12 -m uvicorn"
if defined RUN goto :found

uvicorn --version >nul 2>&1
if not errorlevel 1 set "RUN=uvicorn"
if defined RUN goto :found

echo.
echo  [ERROR] No Python with fastapi + uvicorn was found.
echo.
echo    Install with:  py -3.12 -m pip install fastapi uvicorn
echo.
pause
exit /b 1

:found
echo.
echo  Starting server:  %RUN%
echo  The browser opens automatically. Press Ctrl+C here to stop.
echo.

REM Open the browser only after the port is actually listening.
start "" /min powershell -NoProfile -WindowStyle Hidden -Command "for($i=0;$i -lt 120;$i++){ try{ $c=New-Object Net.Sockets.TcpClient; $c.Connect('127.0.0.1',8000); $c.Close(); Start-Process 'http://localhost:8000'; break } catch { Start-Sleep -Milliseconds 500 } }"

%RUN% main:app --port 8000

echo.
echo  Server stopped.
pause