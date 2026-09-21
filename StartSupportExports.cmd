@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "tools/msw/liveops/start-support-exports.ps1"
pause
