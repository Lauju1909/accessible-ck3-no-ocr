@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\character-probe.ps1" -Action Restore %*
set "result=%errorlevel%"
if not "%result%"=="0" pause
exit /b %result%
