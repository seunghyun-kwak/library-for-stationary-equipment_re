@echo off
chcp 65001 > nul
rem Removes the boot-autostart task. Must be run as Administrator.

schtasks /delete /tn "고정기계이력관리서버" /f
if errorlevel 1 (
    echo No autostart task found, or removal failed.
) else (
    echo Autostart task removed.
)
pause
