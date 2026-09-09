@echo off
rem Keep this file PURE ASCII.
rem Korean text inside a .bat desynchronizes cmd.exe's byte-offset parser
rem and mangles every command after it (we saw "powershell" run as "rshell"
rem and 'start "" http://...' fail as "'http:' is not recognized").
rem All logic lives in System\start_server.bat, Korean messages in banner.py.
call "%~dp0System\start_server.bat"
