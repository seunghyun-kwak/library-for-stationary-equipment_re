@echo off
cd /d "%~dp0"
title Refresh eCMS cache

REM ---------------------------------------------------------------
REM  eCMS cache incremental refresh (one click).
REM
REM  Why this needs Claude Code: the internal MCP gateway
REM  (chemi-apps.hanwha-total.net/mcp) uses interactive OAuth, so a
REM  headless script cannot authenticate. Claude Code holds the
REM  session, runs the query, and hands the rows to refresh_ecms.py.
REM
REM  Once IT issues a non-interactive credential, replace this with a
REM  plain scheduled task. See tools\IT_REQUEST_ecms.md
REM
REM  NOTE: keep this file ASCII + CRLF. cmd.exe reads .bat in the OEM
REM        codepage and mis-seeks on LF-only files after GOTO.
REM        The Korean instructions live in tools\refresh_prompt.md
REM ---------------------------------------------------------------

where claude >nul 2>&1
if errorlevel 1 (
  echo.
  echo  [ERROR] claude CLI not found on PATH.
  echo.
  pause
  exit /b 1
)

set "SINCE="
for /f "delims=" %%D in ('py -3.12 tools\refresh_ecms.py since') do set "SINCE=%%D"

if "%SINCE%"=="NO_DB" goto :nodb
if "%SINCE%"=="" goto :nodb

echo.
echo  Cache holds inspections up to : %SINCE%
echo  Claude Code will fetch everything after that date.
echo  Approve any permission prompt, then type /exit when it reports done.
echo.

claude "Follow tools\refresh_prompt.md exactly. SINCE=%SINCE%"

echo.
echo  Done. Press Ctrl+F5 in the browser to see the new numbers.
pause
exit /b 0

:nodb
echo.
echo  [ERROR] data\ecms_daily.sqlite not found or unreadable.
echo          Run a full build first - see tools\README_ecms.md
echo.
pause
exit /b 1
