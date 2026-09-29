@echo off
setlocal
call "%~dp0dev_start.bat" -CollectionProbe %*
exit /b %errorlevel%
