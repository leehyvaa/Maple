@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
python -c "import sys" 1>nul 2>nul
if errorlevel 1 set "PY=py -3"
%PY% "%~dp0tools\msw\liveops\analytics.py" doctor
if errorlevel 1 (
  echo Python 3.13과 내장 sqlite3가 필요합니다. 임의 업그레이드나 패키지 설치는 하지 않습니다.
  exit /b 1
)
%PY% "%~dp0tools\msw\liveops\analytics.py" serve %*
exit /b %errorlevel%
