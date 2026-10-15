@echo off
setlocal
cd /d "%~dp0"
node tools\msw\art\preset-service.cjs
if errorlevel 1 pause
