@echo off
rem Dungeon Explorers game catalog: rebuilds GameCatalog\index.html from the live CSVs, then opens it.
chcp 65001 >nul
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js를 찾을 수 없습니다. Node.js 18 이상을 설치한 뒤 다시 실행하세요.
  pause
  exit /b 1
)
node "GameCatalog\build.mjs" --open %*
if errorlevel 1 (
  echo.
  echo 일부 탭을 만들지 못했습니다. 위 메시지를 확인하세요. 생성된 부분은 브라우저에서 열렸습니다.
  pause
)
