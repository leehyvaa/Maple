# Dungeon Explorers

메이플스토리 월드 기반 던전 탐험 시뮬레이션 프로젝트입니다. 전체 기획은 [상위 기획서](Docs/GameDesignDocument.md)에서 시작합니다.

## 클론 후 설정

프로젝트 내부 파일과 문서 링크는 저장소 상대 경로를 사용하므로 프로젝트 폴더명이나 드라이브가 달라도 동작합니다. 각 PC에 설치되는 외부 도구와 인증값만 별도로 준비해야 합니다.

1. Git LFS를 설치하고 저장소를 클론한 뒤 자산을 내려받습니다.
2. MapleStory Worlds와 Maker MCP를 설치합니다.
3. Node.js와 Codex를 PATH에서 실행할 수 있게 설치합니다.
4. Maker MCP를 기본 위치가 아닌 곳에 설치했다면 **MSW_MAKER_MCP_PATH**에 실행 파일 또는 배치 파일의 절대 경로를 설정합니다.
5. 새 터미널에서 아래 검증 명령을 실행합니다.

~~~powershell
git lfs install
git lfs pull
node .codex/scripts/start-msw-maker-mcp.cjs --print-path
codex mcp list
~~~

Windows 사용자 환경변수 예시:

~~~powershell
[Environment]::SetEnvironmentVariable("MSW_MAKER_MCP_PATH", "<선택: Maker MCP 경로>", "User")
~~~

MSW_MAKER_MCP_PATH 환경변수를 설정했다면 터미널과 Codex를 다시 시작해야 합니다. 원격 MSW MCP 인증 설정은 프로젝트의 .codex/config.toml을 사용합니다.

## 게임 카탈로그

루트의 `GameCatalog.cmd`를 실행하면 현재 게임 데이터로 이벤트·장비·아이템·던전·스킬·상점·임무·경쟁 보상·사운드 카탈로그 HTML을 다시 만든 뒤 엽니다. 설명: [GameCatalog/README.md](GameCatalog/README.md)

## 경로 규칙

- 프로젝트 내부 파일은 저장소 루트 또는 현재 문서 기준 상대 경로로 참조합니다.
- 특정 드라이브에 고정된 절대 경로를 프로젝트 파일에 기록하지 않습니다.
- 원문 보존용 Docs/MapleStoryWorldsOfficialDocs/_source와 Docs/ApiReference/_source는 외부 사이트의 원본 문자열을 그대로 보관하므로 수정하지 않습니다.