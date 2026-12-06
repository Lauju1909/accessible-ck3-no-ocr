@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0app\tools\dev-start.ps1" -NoDebug %*
set "result=%errorlevel%"
if not "%result%"=="0" (
    echo Press any key to close this window.
    pause >nul
)
exit /b %result%
