@echo off
chcp 65001 >nul
cd /d "%~dp0.."
set "DE_POWER_RUN=%TEMP%\de-power-%RANDOM%-%RANDOM%"
echo 전투력 시뮬레이터: 현재 데이터 전체 비교 / 시드 8개 / 1v1 + 3v3
echo 결과 폴더: %DE_POWER_RUN%
python -B -X utf8 -m tools.msw.balance.power_simulator --out "%DE_POWER_RUN%" --seeds 8
if errorlevel 1 goto failed
start "" "%DE_POWER_RUN%\index.html"
pause
exit /b 0
:failed
echo 실행에 실패했습니다. 위 오류를 확인하세요.
pause
exit /b 1
