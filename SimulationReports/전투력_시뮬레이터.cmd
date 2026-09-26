@echo off
chcp 65001 >nul
cd /d "%~dp0.."
set "DE_POWER_RUN=%TEMP%\de-power-value-%RANDOM%-%RANDOM%"
set "DE_POWER_WORK=%DE_POWER_RUN%-work"
echo 전투력 시뮬레이터: 단독 70%% + 시너지 고점 30%% / 별도 난수 검증 / 1v1 + 3v3
echo 결과 폴더: %DE_POWER_RUN%
echo 체크포인트: %DE_POWER_WORK%
python -B -X utf8 -m tools.msw.balance.power_value --work "%DE_POWER_WORK%" --out "%DE_POWER_RUN%" --workers 2
if errorlevel 1 goto failed
start "" "%DE_POWER_RUN%\index.html"
pause
exit /b 0
:failed
echo 실행에 실패했습니다. 위 오류를 확인하세요.
echo 완료한 조건을 재사용하려면 위 명령에 --resume을 붙이고 같은 work/out 경로로 실행하세요.
pause
exit /b 1
