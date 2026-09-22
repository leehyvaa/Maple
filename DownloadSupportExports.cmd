@echo off
setlocal
cd /d "%~dp0"
set "CONFIG=%LOCALAPPDATA%\DungeonExplorers\LiveOps\support-remote.json"
set "OUTPUT=%~dp0SupportExports"
if not "%~1"=="" set "CONFIG=%~1"
if not "%~2"=="" set "OUTPUT=%~2"
set "PY=python"
python -c "import sys" 1>nul 2>nul
if errorlevel 1 set "PY=py -3"
%PY% "%~dp0tools\msw\liveops\support_remote.py" --config "%CONFIG%" --output "%OUTPUT%"
exit /b %errorlevel%
