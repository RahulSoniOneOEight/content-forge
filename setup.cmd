@echo off
title Content Forge setup
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup\windows\setup.ps1"
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%
