@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\character-probe.ps1" -Action Check %*
set "result=%errorlevel%"
pause
exit /b %result%
