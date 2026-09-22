@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="" goto usage
if "%~2"=="" goto usage
set "PY=python"
python -c "import sys" 1>nul 2>nul
if errorlevel 1 set "PY=py -3"
%PY% "%~dp0tools\msw\liveops\analytics.py" fetch --config "%~1" --output "%~2"
exit /b %errorlevel%

:usage
echo Usage: DownloadAnalytics.cmd CONFIG_FILE OUTPUT_DIRECTORY
exit /b 2
