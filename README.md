<div align="center">

<a href="https://maplestoryworlds.nexon.com/ko/play/ce68c2b7c6484eaa9b7651ffbf40fccb/">
  <img src=".github/readme/cover.jpg" alt="메이플 던전탐험대 대표 이미지" width="100%">
</a>

# 메이플 던전탐험대

**대원을 키우고 3인 소대를 던전에 보내 전투·정찰·보급·탈출을 판단하는<br>원정대 운영형 던전 탐험 시뮬레이션**

<a href="https://maplestoryworlds.nexon.com/ko/play/ce68c2b7c6484eaa9b7651ffbf40fccb/">
  <img src="https://img.shields.io/badge/PLAY_NOW-MapleStory_Worlds-F7941D?style=for-the-badge" alt="메이플스토리 월드에서 플레이하기">
</a>

<br><br>

![Live Service](https://img.shields.io/badge/Live_Service-2026.10~-2ea44f?style=flat-square)
![Platform](https://img.shields.io/badge/Platform-MapleStory_Worlds-F7941D?style=flat-square)
![mLua](https://img.shields.io/badge/mLua-Server_Authoritative-2C2D72?style=flat-square&logo=lua&logoColor=white)
![Python](https://img.shields.io/badge/Python-Test_&_Simulation-3776AB?style=flat-square&logo=python&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-Builders_&_Tools-339933?style=flat-square&logo=nodedotjs&logoColor=white)
![i18n](https://img.shields.io/badge/i18n-6_Languages-8A2BE2?style=flat-square)

</div>

---

## 게임 소개

플레이어는 자신의 **원정대**를 운영하며 대원을 영입·육성하고, 3인 **소대**를 차원문 던전에 보냅니다.
단순히 전투력이 높은 소대보다 **던전 상황에 맞는 조합과 판단**(돌파·우회·휴식·탈출)이 좋은 결과를 내도록 설계했고,
실패했을 때도 결과 리포트로 "어디서 판단이 갈렸는지" 납득할 수 있게 하는 것을 목표로 했습니다.

| 항목 | 내용 |
|---|---|
| 장르 | 원정대 운영형 키우기 · 던전 탐험 시뮬레이션 |
| 플랫폼 | MapleStory Worlds (PC · 모바일) |
| 서비스 | 2026년 10월 정식 출시, 라이브 운영 중 |
| 플레이 형태 | 싱글플레이 기반 + 다른 유저 소대 스냅샷을 활용한 비동기 경쟁 |
| 개발 기간 | 2026.06 ~ 현재 |
| 플레이 | [메이플스토리 월드에서 바로 플레이](https://maplestoryworlds.nexon.com/ko/play/ce68c2b7c6484eaa9b7651ffbf40fccb/) |

### 핵심 플레이 루프

```mermaid
flowchart LR
    A["대원 영입"] --> B["육성<br/>성장방침 · 교관 · 장비"]
    B --> C["3인 소대 편성"]
    C --> D["던전 탐험<br/>수동 / 자동"]
    D --> E["자원 · 장비 · 스킬석 획득"]
    E --> F["레벨업 · 승급 · 마법각인"]
    F --> G["상위 던전 · 리그 도전"]
    G --> C
```

## 스크린샷

<table>
  <tr>
    <td width="50%"><img src=".github/readme/home.jpg" alt="원정대 운영실"></td>
    <td width="50%"><img src=".github/readme/maintenance.jpg" alt="대원 정비"></td>
  </tr>
  <tr>
    <td align="center"><b>원정대 운영실</b><br><sub>리그 순위표 · 시설 바로가기 · 하단 메뉴</sub></td>
    <td align="center"><b>대원 정비</b><br><sub>6종 능력치 · 장비 3슬롯 · 고유/기본 스킬</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src=".github/readme/map.jpg" alt="던전 탐험 지도"></td>
    <td width="50%"><img src=".github/readme/event.jpg" alt="탐험 이벤트"></td>
  </tr>
  <tr>
    <td align="center"><b>던전 탐험</b><br><sub>안개 속 노드 그래프 이동 · 식량과 탈출 포트 시간 관리</sub></td>
    <td align="center"><b>탐험 이벤트</b><br><sub>능력치 판정 기반 선택지와 성공 확률</sub></td>
  </tr>
</table>

## 주요 콘텐츠

<sub>main 브랜치 코드 기준입니다.</sub>

- **던전 탐험** — 5개 테마 × 3등급, 15개 던전을 순서대로 개방합니다. 73개 노드의 원형 지도에서 안쪽으로 갈수록 강한 몬스터와 자원이 나오고, 중심에는 보스, 중간 고리의 반대편 두 자리에는 중간보스가 있습니다.
  - **선발대 / 후발대** — 강한 라이벌들과 함께 바로 들어갈지, 약한 라이벌들과 함께 늦게 들어갈지 고릅니다.
  - **정보 싸움** — 감각 능력치에 따라 정확도가 달라지는 위험 감지, 매복·정찰 전술행동, 다른 소대의 발자국 추적과 흔적 지우며 이동.
  - **생존 관리** — 식량·탐험가방·탈출 포트, 휴식 노드 회복, 지진(구역 붕괴) 같은 탐험 이벤트.
  - 직접 조작하는 **수동 탐험**과, 서버가 시뮬레이션한 결과를 재생하는 **자동 탐험**을 제공합니다.
- **전투** — 육각형 배치판 위의 자동 전투. 고유 스킬과 몬스터 스킬, 버프·디버프, 히트스톱·넉백·카메라 흔들림 같은 타격 연출을 데이터로 조정합니다.
- **대원 성장** — 6종 능력치와 잠재력, 승급(1~5차 고유 스킬), 스킬석 장착, 장비 82종과 마법각인, 은퇴 대원을 교관으로 전환하는 순환 구조, 생성 시 정해지는 성격 특성.
- **본부 시설** — 제작소(전술장비·소모품 제작), 치료소, 스카우트, 던전에서 얻은 마나 공명기로 시간마다 마나석을 만드는 마나 정제소.
- **경쟁 콘텐츠** — 5등급 승강제 원정대 리그(12팀, 시즌 22라운드의 1:1 배치 전투, 다이아는 3판 2선승), 한 층씩 오르는 무한의 탑.
- **소셜** — 연맹, 유저 간 이적시장, 우편.
- **라이브 운영** — 일일·주간 임무와 업적, 이벤트 게시판, 상점·월정액, 운영자 화면(보상 발송·회수·예약 공지), 인게임 문의 접수.
- **다국어** — 한국어 · English · 简体中文 · 繁體中文 · 日本語 · Español

## 기술적 특징

### 1. 서버 권위 구조

던전 이동·조우·전투·보상·자동 탐험 정산·미니게임 판정은 모두 서버에서 계산하고, 클라이언트는 입력과 연출만 담당합니다.
모든 상태 변경 요청은 서버에서 `senderUserId`·소유권·`clientActionId`·`expectedVersion`을 검증해 **중복 요청, 재시도, 변조된 입력**을 막습니다.

### 2. 단방향 계층 아키텍처

상위 흐름이 하위 역할만 호출하도록 계층을 나누고, 화살표 반대 방향의 참조를 금지합니다.
클래스 이름 접미사(`*UILogic`, `*ApplicationLogic`, `*DomainLogic`, `*PolicyLogic`, `*CatalogLogic`, `*StorageLogic` …)로 역할을 표시하며,
**956개 클래스의 역할을 등록표로 관리하고 의존 방향과 순환 참조를 자동 검사**합니다.

```mermaid
flowchart TD
    UI["Client UI<br/>UILogic · Presenter"] -->|요청| Bridge["GameRequestBridge<br/>Client → Server RPC"]
    Bridge --> App["Application Service<br/>권한 · load gate · 유스케이스 순서"]
    App --> Domain["Domain / Policy / Rules<br/>순수 판정 · 계산식"]
    Domain --> Catalog["Catalog<br/>정적 데이터 검증 · 조회"]
    Catalog --> DataSet[("UserDataSet<br/>CSV 카탈로그")]
    App --> UoW["PersistenceUnitOfWork<br/>일괄 커밋 · 실패 시 복원"]
    UoW --> Agg["Aggregate Components<br/>플레이어 데이터 · 마이그레이션"]
    Agg --> Storage[("MSW DataStorage")]
    App --> Projector["Snapshot Projector<br/>최소 공개 DTO"]
    Projector -->|응답| UI
```

### 3. 라이브 서비스 데이터 안정성

출시 후 업데이트에서 **기존 유저 데이터를 잃지 않는 것**을 최우선 규칙으로 삼았습니다.

- **Unit of Work** — 한 유스케이스에서 바뀌는 모든 데이터를 한 번에 커밋하고, 실패하면 스냅샷으로 되돌린 뒤 안정적인 오류 코드를 반환합니다.
- **저장 형식 호환** — 저장 스키마를 바꿀 때 구버전 읽기 호환과 버전별 마이그레이션을 함께 구현하고, 로드에 실패한 데이터를 빈 계정으로 덮어쓰지 않도록 저장을 차단합니다.
- **멱등 처리** — 결제·재화 차감·운영 보상에 영수증과 작업 ID를 남겨 재접속·재시도에도 중복 지급이나 이중 차감이 생기지 않습니다.
- **공유 데이터 경합** — 이적시장처럼 여러 유저가 함께 쓰는 데이터는 버전 비교(CAS) 기반으로 갱신합니다.

### 4. 데이터 주도 설계

몬스터·스킬·장비·던전·이벤트·밸런스 상수·현지화 문구를 **240개 CSV 카탈로그**로 분리했습니다.
카탈로그는 로드 시 스키마·참조 무결성·값 범위를 검증하므로, 기획 수치 변경이 코드 수정 없이 반영됩니다.

### 5. 검증 · 개발 도구

| 도구 | 설명 |
|---|---|
| 회귀 테스트 | Python · Node 회귀 테스트 스크립트 820여 개 — 전투, 탐험, 정산, 저장 호환, UI 흐름, 출시 게이트 |
| 밸런스 시뮬레이션 | 반복 전투 기반 전투력 계산과 장기 성장·재화 소모 분석, HTML 리포트 ([tools/msw/balance](tools/msw/balance/README.md)) |
| UI·데이터 빌더 | UI 화면과 데이터 파일을 스크립트로 생성·검증하는 빌더 360여 개 |
| 게임 카탈로그 | 현재 게임 데이터로 이벤트·장비·스킬·상점 카탈로그 HTML 생성 ([GameCatalog](GameCatalog/README.md)) |
| 운영 도구 | 라이브 분석 자료 수집, 문의 내보내기와 알림 ([tools/msw/liveops](tools/msw/liveops/README.md)) |
| AI 협업 워크플로 | 코딩 에이전트용 프로젝트 규칙(`AGENTS.md`)과 Maker MCP를 이용한 실행 검증 |

## 프로젝트 규모

| 항목 | 수치 |
|---|---|
| mLua 스크립트 | 956개 파일 · 약 30만 줄 |
| UI 화면 | 56개 |
| 데이터 카탈로그 (CSV) | 240개 |
| 회귀 테스트 스크립트 | 826개 |
| 지원 언어 | 6개 |

## 저장소 구조

```text
RootDesk/MyDesk/        게임 로직(mLua) — Exploration, Combat, Character, League, Market … 도메인별 폴더
  Data/Catalogs/        CSV 데이터 카탈로그
ui/                     UI 화면 정의
map/                    맵
Docs/                   기획서(GDD) · 부록 · 아키텍처 · 운영 문서
tools/msw/              빌더 · 회귀 테스트 · 밸런스 시뮬레이션 · 운영 도구
GameCatalog/            게임 데이터 카탈로그 생성기
SimulationReports/      밸런스 분석 리포트
```

## 문서

| 문서 | 내용 |
|---|---|
| [상위 기획서](Docs/GameDesignDocument.md) | 게임 개요, 핵심 루프, 성장·탐험·전투·경제 요약 |
| [기획 부록](Docs/GDD_Appendices) | 공식, 밸런스 상수, 콘텐츠 마스터 데이터, UI 명세 |
| [아키텍처 가이드](Docs/Architecture_Guide.md) | 계층 구조, 역할별 책임, 의존성 규칙, 기능 추가 위치 |
| [기술 설계서](Docs/GDD_Appendices/18_Technical_Design_Document.md) | 저장 구조, 요청·응답 계약, 서버 권위 경계 |
| [상태 머신 매트릭스](Docs/StateMachine_Matrix.md) | 탐험·전투·정산 상태 전이 |
| [mLua 코딩 컨벤션](Docs/GDD_Appendices/19_mLua_Coding_Convention.md) | 코드 작성 규칙 |
| [출시 런북](Docs/Operations/Release_Runbook.md) | 배포 전 점검과 출시 절차 |

---

<details>
<summary><b>개발 환경 설정 (클론 후 설정 · 경로 규칙 · 검사)</b></summary>

### 클론 후 설정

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

### 게임 카탈로그

루트의 `GameCatalog.cmd`를 실행하면 현재 게임 데이터로 이벤트·장비·아이템·던전·스킬·상점·임무·경쟁 보상·사운드 카탈로그 HTML을 다시 만든 뒤 엽니다. 설명: [GameCatalog/README.md](GameCatalog/README.md)

### 경로 규칙

- 프로젝트 내부 파일은 저장소 루트 또는 현재 문서 기준 상대 경로로 참조합니다.
- 특정 드라이브에 고정된 절대 경로를 프로젝트 파일에 기록하지 않습니다.
- 원문 보존용 Docs/MapleStoryWorldsOfficialDocs/_source와 Docs/ApiReference/_source는 외부 사이트의 원본 문자열을 그대로 보관하므로 수정하지 않습니다.

루트 실행기는 GameCatalog.cmd(게임 카탈로그)와 StartAnalytics.cmd(최신 분석 자료 다운로드 후 화면 열기)입니다. 문의 한 건은 인게임 운영자 메뉴에서 발급한 링크로 내려받습니다. 개발자용 일괄 문의 보관 실행기는 tools/msw/liveops/StartSupportExports.cmd에 있습니다. 자세한 사용법은 [운영 도구 안내](tools/msw/liveops/README.md)를 참고하세요.

반복 전투 기반 전투력 계산과 장기 성장·콘텐츠 소모 분석 코드는 [tools/msw/balance](tools/msw/balance/README.md)에 모여 있습니다. 시나리오는 scenarios/, 검사는 tests/, 실행별 자료는 프로젝트 밖 작업 폴더에 둡니다. 성장 계산기의 기본 스냅샷 위치는 C:/DE/simulation-runs/입니다. 최종 HTML 진입점은 [SimulationReports](SimulationReports/README.md)에 분리되어 있으며 상세 결과의 상대 링크를 사용하므로 폴더만 단독으로 옮기지 않습니다.

### 검사와 참조 자료

검사 실행기는 인자가 없으면 안내만 출력합니다. 필요할 때만 live 또는 변경한 기능을 선택합니다. [검사 안내](tools/msw/tests/README.md)를 따릅니다.

공식 문서 이미지·GIF·첨부는 PC 공용 캐시에 둡니다. 다른 PC에서 연결하려면 PowerShell로 tools/msw/setup_reference_cache.ps1을 실행하며, 파일이 없는 최초 환경에서만 -DownloadMissing을 추가합니다. 본문·색인·원본 URL/해시 목록은 Git에 유지합니다.

</details>
