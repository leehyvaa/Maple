@echo off
cd /d "%~dp0.."
set PYTHONUTF8=1
python -B -m tools.msw.balance.workbench
if errorlevel 1 (
  pause
  exit /b 1
)
start "" "%~dp0index.html"
