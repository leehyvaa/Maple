@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\..\.."
set "PY=python"
python -c "import sys" 1>nul 2>nul
if errorlevel 1 set "PY=py -3"
%PY% -X utf8 "%~dp0launch.py" support %*
set "RESULT=%errorlevel%"
pause
exit /b %RESULT%
