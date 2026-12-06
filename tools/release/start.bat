@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0app\tools\dev-start.ps1" -NoDebug %*
set "result=%errorlevel%"
if not "%result%"=="0" pause
exit /b %result%
