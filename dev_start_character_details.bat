@echo off
setlocal
call "%~dp0dev_start.bat" %*
set "result=%errorlevel%"
exit /b %result%
