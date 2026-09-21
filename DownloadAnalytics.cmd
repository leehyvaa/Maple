@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
python -c "import sys" 1>nul 2>nul
if errorlevel 1 set "PY=py -3"
if "%~1"=="" (
  echo 사용법: DownloadAnalytics.cmd 설정파일 저장폴더
  exit /b 2
)
%PY% "%~dp0tools\msw\liveops\analytics.py" fetch --config "%~1" --output "%~2"
exit /b %errorlevel%
