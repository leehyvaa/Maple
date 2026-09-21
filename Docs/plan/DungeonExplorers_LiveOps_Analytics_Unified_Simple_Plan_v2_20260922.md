# DungeonExplorers 수집·분석 통합 시스템 상세 구현 계획서

**버전: 2.0 — 단순 구조 통합 실행 계약**  
**작성일: 2026-09-22 · 기준 시간대: Asia/Seoul**  
**대상: `C:\DungeonExplorers`**  
**기술 구성: Python 표준 라이브러리 + SQLite + 기존 HTML/CSS/JavaScript**  
**최우선 경계: 고객지원·버그 조사용 사건 분석기는 기존 구조 그대로 유지**

> 사용자는 게임 개발에 집중한다. 에이전트가 기존 LiveOps 자산을 통합·보완하고, 설치·실행·자료 반출·계산·브라우저·게임 회귀를 실제로 검증한다. 사용자에게 여러 프레임워크 설치나 분석 환경 조립을 맡기지 않는다. 단순한 구조는 필요한 분석 기능과 데이터 정확성을 버린다는 뜻이 아니다.

이 문서는 **구현 계획**이다. 이번 작성 작업에서 제품 코드를 변경하거나 프로그램·게임 종단 시험을 완료한 것은 아니다. 아래 신규 파일·명령·API·화면은 별도 표시가 없으면 구현할 목표이다. 이전 v1의 HTML 직접 실행 엔진, DuckDB/Wasm·Parquet·Tauri 및 복수 분석 엔진 구상은 본 문서로 대체한다. 기존 프로젝트의 모든 DB 기능을 새로 만드는 계획은 아니다.

---

## 0. 확정 결정과 완료 모습

### 0.1 바꾸지 않을 결정

| 항목 | 확정 계약 |
|---|---|
| 고객지원 사건 분석기 | 문의 → Discord → PC 수신기 → 사건 HTML 경로, 파일·설정·보관·자동 시작을 그대로 유지한다. |
| 통합 대상 | 일반 LiveOps 수집기, 운영·경제·활동 자료, 기존 계정 스냅샷 분석기, 신규 행동·성장 분석을 하나의 제품 흐름으로 합친다. |
| 수집 프로그램 | 기존 `tools/msw/liveops/collector.py`를 확장한다. 같은 역할의 수집기를 새로 병렬 운영하지 않는다. |
| 분석 프로그램 | Python이 SQLite에 질의하고 브라우저는 결과를 표시한다. 브라우저가 원본 전체를 적재하여 통계를 계산하지 않는다. |
| 운영자 실행 | 압축 해제 후 `StartAnalytics.cmd` 실행. 기본 브라우저 자동 열기, 데이터 자동 발견, 종료 버튼을 제공한다. |
| 실행 의존성 | 검증된 Python과 기본 브라우저. 별도 Python 패키지·DB 서버·npm 빌드·Rust·Docker를 요구하지 않는다. |
| 분석 데이터 | 닫힌 일관된 `analytics.sqlite` 한 개가 기본이다. 원천 분석 자료와 필요한 사실 테이블을 같은 파일에 넣는다. |
| 결과 반출 | CSV, 조건 JSON, 자체 포함 HTML 보고서. HTML 보고서는 결과 공유물이지 두 번째 분석 엔진이 아니다. |
| 게임 업무 | 기존 저장·정산·보상·승급·RNG·×4 속도·MSW 책임 경계를 유지한다. |
| 완료 보고 | 도구 검증, 게임 연결 검증, 실제 게시 수집 검증을 각각 증거로 표시한다. 미실행을 PASS로 만들지 않는다. |

### 0.2 사용자가 접할 최소 작업

**평소 분석:** 자료 ZIP 다운로드 → 압축 해제 → `StartAnalytics.cmd` → 화면에서 기간·집단 선택.

**개발 PC의 기존 자료 분석:** 프로젝트의 `StartAnalytics.cmd` → 기존 자료 선택/가져오기 → 자동 변환 완료 후 분석. SQL 작성이나 테이블 수동 생성은 요구하지 않는다.

**최초 연결:** 이미 승인된 LiveOps 수집 호스트가 있으면 그대로 사용한다. 없으면 지속 수집에 사용할 승인된 호스트·HTTPS 접근 권한만 외부 전제조건으로 남는다. 에이전트는 로컬 구현을 먼저 끝내고, 사용자에게 필요한 값·권한을 한 번에 정리한다. 이 전제까지 “프로그램 설치가 없으니 서버도 필요 없다”고 설명하지 않는다.

### 0.3 금지하는 확대

Tauri, Electron, DuckDB, Wasm 분석 엔진, Parquet, PostgreSQL/MySQL, Redis, Kafka, Docker, Flask/FastAPI, pandas/numpy, ORM, 새 클라우드 분석 서비스, GUI SQL 편집기, 자체 사용자 계정 관리, 별도 Windows 설치형 배포는 이번 구현에 넣지 않는다.

기존 브라우저 자동화 도구는 **개발·검증 전용**으로 사용할 수 있다. 검증 도구가 Node/Playwright를 쓰더라도 분석기 배포물·실행 의존성에 포함하지 않는다. “런타임 의존성을 줄인다”를 “브라우저 테스트를 생략한다”로 해석하지 않는다.

### 0.4 실제 사용자 질문을 해결한다

신규 유저가 어디에서 막히는지, 첫 정산 이후 반복 플레이가 이어지는지, 어느 던전이 어려운지, 에너지·부상·성장 재료 중 무엇이 발목을 잡는지, 재화가 어디서 나오고 사라지는지, 기술 실패인지 조건 부족인지, 패치 뒤 어느 집단이 달라졌는지를 조사할 수 있어야 한다.

로그에 없는 만족도·이탈 사유·결제 승인·과거 행동은 만들어내지 않는다. 수집 범위가 불완전하면 해당 지표에 표시한다.

---

## 1. 고객지원 보존 경계와 변경 허용 범위

### 1.1 경로 기준 변경 금지 목록

다음은 이번 통합에서 수정·이동·삭제·재설치·데이터 이관하지 않는다. 경로 아래의 `.mlua`, `.codeblock`, 설정·생성물까지 포함한다.

```text
RootDesk/MyDesk/Support/**
SupportExports/**
StartSupportExports.cmd
tools/msw/support_case_*.py
tools/msw/liveops/install-support-exports.ps1
tools/msw/liveops/start-support-exports.ps1
tools/msw/liveops/copy-discord-config.ps1
Docs/Operations/Support_Inquiries.md
```

`tools/msw/liveops/` 폴더 안에도 문의 수신기 설치 파일이 있으므로 폴더 전체 교체는 금지한다. 관련 기존 회귀 테스트는 실행할 수 있지만 테스트 기대값을 새 분석기에 맞춰 약화하거나 문의 전용 fixture를 일반 행동 데이터로 편입하지 않는다.

위 경로 외에 문의 전용 UI 자산·요청 bridge·테스트 설정이 발견되면 보호 목록에 추가한다. 기능 이름만 바꾸어 기존 문의 흐름을 수정하는 우회도 금지한다.

`Support`라는 단어가 있는 모든 파일을 금지한다는 뜻은 아니다. `SettlementRewardSupportLogic`, `PlayerResourceSupportLogic` 등 게임 업무 보조 코드는 위 문의 경로가 아니며, 필요한 좁은 관측 hook은 별도 변경 목록에 명시할 수 있다.

### 1.2 설정·프로세스·데이터도 보호한다

기존 `DE_SUPPORT_*` 저장소, 문의·로그 전용 Discord 웹훅, `DE_DISCORD_BOT_TOKEN`, `DE_DISCORD_EXPORT_WEBHOOK_URL`, 지원 수신기의 SQLite 커서, Windows 시작프로그램 등록을 변경하지 않는다. 기존 `DE_DISCORD_WEBHOOK_URL`을 새 분석기 설정으로 덮어쓰지 않는다. 기존 문의/수신기 운영 계약은 그대로 보존한다. [S13][S14] 비밀값을 출력하거나 문서에 복사하지 않는다.

분석기는 사건 HTML을 다시 만들지 않고, 사건 자료를 자동 수집하거나 검색하지 않는다. 사용자 타임라인은 **새 일반 제품 이벤트 기반**이며 고객지원 사건 분석기의 통합·재구현이 아니다.

분석 프로그램 종료 시 자기 프로세스만 종료한다. `python` 이름 전체 종료, 수신기 재시작, 공용 포트 강제 점유 해제는 금지한다.

### 1.3 공용 코드 변경의 허용 조건

공통 저장 coordinator, request bridge, UI 전환 완료 지점에 관측 hook이 필요할 수 있다. 기존 함수의 입력·결과·순서·저장 경계는 보존하고, 읽기 전용 최소값 포착을 추가한다. 문의 전송 함수의 공통 동작을 새 큐에 종속시키지 않는다.

HTTP 사용량은 고객지원 부하까지 합산해 **새 분석 전송을 제한**한다. 이를 위해 문의 수신기나 전송 주기를 바꾸지 않는다. 문의 경로 변경이 필요하다고 판단되면 이번 범위에서 우회하지 말고 별도 제안으로 분리한다.

### 1.4 통합하지 않는 다른 시스템

게임 내부 운영자의 자산 회수·개별 보상·감사 원장, 기존 퀘스트/업적 `GameplayFactOutbox`, 성장 시뮬레이터, MSW 접속·저장 소유권은 재구현하지 않는다. 해당 시스템의 허용된 분석 투영만 사용한다. 새 분석기에 지급·회수·제재 API나 MSW DB 쓰기 자격 증명을 넣지 않는다. MSW 접속·저장 책임은 기존 책임 경계를 따른다. [S12]

---

## 2. 실제 현행 조사와 재사용 결정

### 2.1 조사 기준과 한계

작성 중 확인한 HEAD는 `81da504c7e499596b5e5660f2467eaa3243ead9f`이다. 다른 운영자 관리·시뮬레이터 등의 미커밋 작업이 있었다. 순차 열람이므로 전체를 동일 시점의 동결 스냅샷으로 주장하지 않는다. 구현 시작 때 HEAD, status, 대상 파일 해시를 다시 기록한다.

개발 PC에서 `python` 실행을 통해 **Python 3.13.14 64-bit, SQLite 3.50.4, backup 및 progress handler 지원**을 확인했다. 이는 이번 PC의 실행 환경 관측이지 모든 운영 PC·게시 호스트의 환경 검증이 아니다. 최신 보안 패치 적합성이나 실제 수집 호스트 가동도 별도 확인 사항이다. [S00]

### 2.2 기존 구현 → 새 통합 구조

| 기존 파일·기능 | 확인한 현행 동작 | 새 구조의 처리 |
|---|---|---|
| `collector.py` | `documents`, `alerts`, WAL/FULL, 문서 중복 검사, `/ingest`, `/checkpoint`, NDJSON 반출 | 유지·추가형 확장. 기존 문서와 명령 호환을 보존한다. [S01] |
| `index.html`, `app.js` | 계정·컬렉션·품질·경제·코호트·콘텐츠 통계 표시 | 화면 자산을 재사용하고 결과 API 기반으로 전환한다. [S02] |
| `analysis.js` | 전체 JSON 적재·문자열 길이 예산, 컬렉션 30,000건 수집 제한, 여러 계산 함수 | 계산을 Python/SQL로 옮긴다. 제한은 화면 페이지에만 적용하고 전체 계산을 자르지 않는다. [S03] |
| `browser_test.cjs` | Playwright/Edge로 입력·필터·CSV·문자열 안전성 등을 실제 조작 | 기존 시험 자산을 새 localhost 화면에 맞춰 확장한다. 실행 환경 유무는 다시 확인한다. [S04] |
| `LiveOpsObservationLogic` | 제한된 건강 표본·지연·로그인·순변화, 5분 저장/30일 만료, 외부 반출 | 기존 표본 의미를 유지하고 새 이벤트와 출처를 구분한다. [S05] |
| `LiveOpsJournalStorageLogic` | 잔액 순변화 원자 저장, 정확한 외부 ACK 뒤 삭제 | 업무 원장으로 유지한다. 새 일반 분석은 이를 대체하지 않는다. [S06] |
| `LiveOpsActivityStorageLogic` | 계정별 UTC 활동일. `atUtcMs`는 실제 행동 시각이 아니라 UTC 일 시작값 | UTC 전용 legacy 자료로 유지. KST 리텐션에 억지로 변환하지 않는다. [S07] |
| `LiveOpsTransportStorageLogic` | 기존 HTTPS origin/token, 두 route, ID ACK | 같은 설정·수신기를 사용해 새 배치 문서 지원만 추가한다. [S08] |
| `PersistenceUnitOfWorkLogic.Commit` | 저장 후 기존 `ObserveCommit` 호출 | 좁은 관측 접점으로 사용. 모든 직접 저장 경로를 포괄한다고 가정하지 않는다. [S09] |
| `TutorialProgressSupportLogic` | 직접 원자 저장, 중복 진행은 `STALE_IGNORED` | 새로 저장된 단계만 계측한다. 성공 응답을 매번 새 완료로 세지 않는다. [S10] |

### 2.3 유지할 기존 분석 기능

계정 목록·검색·정렬·수치 범위, 계정 저장 영역 조회, 대원·장비 컬렉션, 이전 스냅샷 비교, 사용자 지정 검토 기준, CSV, 던전·버전별 보존 결과, 활동일·기초 코호트·경제 순변화·저장 비용, 조사 대상 목록 추출을 새 도구에 이관한다.

기존 상한은 보존 기능이 아니다. “30,000건까지만 수집하여 전체처럼 계산”하는 제한은 제거 대상이다. 반면 제한된 옛 RunHistory라는 **자료 자체의 범위**는 그대로 표시한다. 과거 자료가 없는 새 분석 기능은 `도입 후 자료부터 지원`이라고 보여준다.

### 2.4 기존 코드가 있다는 사실과 운영 가동은 별개

수집 호스트, 승인 HTTPS endpoint, 실제 저장 DB, 자동 백업, 게시 연결은 이번 코드 열람만으로 가동을 확정하지 않았다. 에이전트는 설정 내용 대신 `설정 존재/검증 성공/미설정` 같은 비밀 없는 상태만 기록한다.

---

## 3. 단일 제품 구조

```text
[게임 서버: 기존 업무]
  ├─ 기존 재산 원장·활동일·건강 표본 ───────────┐
  └─ 신규 핵심 행동/성장 관측 → 제한 메모리 큐 ┤
                                               ↓
                           기존 LiveOps HTTPS 전송
                                               ↓
                  [collector.py : 기존 수집기 하나]
                    liveops.sqlite : 수용 원본/ACK/상태
                                               ↓
                 일관된 스냅샷 → 허용 필드 정리 → SQL용 변환
                                               ↓
                 분석 자료 ZIP : analytics.sqlite + manifest
                                               ↓
                  [StartAnalytics.cmd : 운영자 PC]
                    Python 로컬 서버 → SQLite 읽기 전용 질의
                                               ↓
                   기존 브라우저 : 필터·표·차트·상세 확인
                                               ↓
                       CSV / 조건 JSON / HTML 보고서

[고객지원 사건 분석기] ── 기존 구조 유지. 위 통합 경로에 편입하지 않음.
```

### 3.1 프로세스 수를 제한한다

상시 수집 호스트에는 기존 collector 프로세스 하나만 둔다. 분석 PC에는 사용할 동안 로컬 분석 프로세스 하나만 실행한다. 수집기에서 파생 변환·반출 작업이 필요하면 동일 코드의 작업 함수 또는 종료 가능한 자식 작업 하나를 사용하며 별도 서비스·큐 서버는 두지 않는다.

수집 호스트와 분석 PC가 같은 컴퓨터여도 포트·수명·DB 경로는 구분한다. 분석기를 닫아도 collector와 지원 수신기는 계속 원래 상태를 유지한다.

### 3.2 데이터 파일 역할

| 파일 | 역할 | 쓰기 주체 |
|---|---|---|
| `liveops.sqlite` | 현재 수집 원본·중복 방지·반출 작업·알림 상태 | collector 및 승인된 유지관리 명령만 |
| `analytics.sqlite` | 선택 범위의 허용 원천 자료, 정규화 facts, 사전 집계·버전 | 패키지 생성기. viewer는 읽기 전용 |
| `manifest.json` | 범위·기준점·개수·지문·지원 지표·수집 상태 | 패키지 생성 완료 때 고정 |
| 로컬 `views/*.json` | 저장한 필터·비교 조건 | 로컬 UI. 원본 DB 밖 |
| 로컬 `reports/*` | CSV·HTML 보고서 | 명시적 사용자 반출 작업 |

새 분석기를 시작할 때 실시간 `liveops.sqlite`를 직접 수정하거나 자동 migration하지 않는다. 사용자가 기존 collector DB를 선택했다면 일관된 복사본에서 분석 파일을 만들고 원본은 보존한다.

### 3.3 한 계산 엔진만 유지한다

모든 공식 지표의 권위는 Python/SQL 구현이다. HTML/JS는 API 결과·단위·경고·선택 상태를 표시한다. JavaScript에서 별도로 D7, 퍼널, 총수입을 다시 계산하지 않는다. 차트의 축 배치나 현재 표의 표시 형식 변환은 허용한다.

---

## 4. 실행·설치·다운로드 사용자 경험

### 4.1 `StartAnalytics.cmd`의 동작 계약

현재 작업 디렉터리에 의존하지 않고 자기 파일 위치를 기준으로 실행한다. 검증된 `python`, 없으면 `py -3`를 찾는다. 발견한 실행기가 필요한 버전·`sqlite3`·TLS 등 필수 기능을 제공하는지 `doctor`로 검사한다. 임의 시스템 Python 업그레이드나 `pip install`은 하지 않는다.

프로그램 배포 폴더의 `data/analytics.sqlite` 또는 바로 옆 `analytics.sqlite`를 먼저 찾고, 둘 다 없으면 데이터 선택 화면을 연다. 복수 후보를 임의로 합치지 않는다. 최초 데모는 별도 `데모 보기` 버튼을 눌러야 하며 실제 사용자 자료로 표시하지 않는다.

`127.0.0.1`에만 bind한다. 선호 포트 8766이 사용 중이면 사용 가능한 포트를 배정받고 실제 주소로 브라우저를 연다. 기존 프로세스를 죽이거나 포트를 점유한 다른 프로그램에 명령을 보내지 않는다.

서버 준비와 내부 health 확인 후 브라우저를 한 번 연다. 불필요한 콘솔을 숨기는 경우 오류를 기록하고 사용자에게 실패 경로를 알려야 한다. 새 창을 반복 생성하거나 브라우저·프로세스를 남기지 않는다.

### 4.2 종료·복구

화면의 `분석기 종료`는 인증된 로컬 POST로 자기 프로세스만 종료한다. 탭을 닫았다고 즉시 종료로 확정하지 말고, 작업이 없고 로컬 화면 heartbeat도 없을 때 정해진 유예 후 종료한다. 진행 중 반출·가져오기가 있으면 완료/취소 상태를 먼저 처리한다. 종료 후 lock/임시 파일은 자기 작업 디렉터리 범위에서만 정리한다.

두 번 실행했을 때는 검증된 자기 인스턴스가 있으면 기존 화면을 재사용하고, 확인이 안 되면 충돌 없는 별도 포트로 시작한 뒤 중복 상태를 안내한다. PID 숫자만 보고 타 프로세스를 종료하는 방법은 쓰지 않는다.

### 4.3 데이터 가져오기

파일 선택 또는 `StartAnalytics.cmd <데이터경로>` 드래그앤드롭을 지원한다. Windows의 한글·공백 경로와 다른 드라이브를 시험한다. 파일 선택창은 지원하는 표준 Tk 파일 대화상자를 편의 기능으로 사용할 수 있지만 `tkinter`를 필수로 만들지 않는다. 미지원이면 HTML 파일 입력과 스트리밍 업로드, 또는 명시한 경로 실행으로 대체한다.

입력은 새 패키지/SQLite, 기존 NDJSON·JSON·구형 export 조각을 지원한다. 큰 파일을 `File.text()`로 전부 읽지 않는다. 업로드와 가져오기는 chunk/stream 방식이고, 진행률·취소·실패 원인을 제공한다. 손상 SQLite·누락 조각을 임의 복구하여 정상 자료로 채우지 않는다.

### 4.4 다운로드는 두 경우만 지원한다

**동일 PC 수집기:** 로컬 화면에서 `수집 자료로 새 패키지 만들기`를 선택한다. 허용·등록된 collector DB 경로만 사용하고 원본 snapshot API로 복사한다.

**원격 수집기:** `DownloadAnalytics.cmd`가 같은 Python 엔트리의 `fetch`를 실행한다. 최초 한 번 host·scope·반출 전용 토큰을 숨김 입력으로 설정하고 이후 재사용한다. 반복적으로 게임에서 긴 명령을 복사하거나 서버 터미널에 접속하게 하지 않는다. 입력 권한을 보유한 에이전트가 설정을 끝낼 수 있으면 사용자에게 넘기지 않는다.

기본 분석 모드에는 원격 접속을 하지 않는다. 내려받기는 별도 명시적 작업이며 수집 토큰·다운로드 토큰을 배포 패키지 안에 넣지 않는다. 이미 내려받은 패키지는 토큰 없이 오프라인 분석할 수 있다.

### 4.5 정상 사용자에게 노출할 파일

사용자가 알아야 할 것은 `StartAnalytics.cmd`, 필요 시 `DownloadAnalytics.cmd`, 데이터 ZIP뿐이다. schema, cache, SQL, server port, WAL 파일은 일반 사용 지침에서 조작 대상으로 제시하지 않는다. 상세 CLI는 에이전트·개발자용이다.

---

## 5. 최소 기술 구성과 파일 분해

### 5.1 런타임 기본

표준 라이브러리의 `sqlite3`, `json`, `csv`, `zipfile`, `hashlib`, `hmac`, `secrets`, `http.server`, `urllib`, `pathlib`, `threading`, `subprocess`, `webbrowser`, `unittest` 범위에서 구현한다. `sqlite3` 제공 여부는 doctor로 확인하며, 별도 DB 서버가 필요 없는 내장 DB 방식이다. [W01]

한국 시간대는 UTC 원본과 고정 +09:00 변환으로 처리해 Windows에서 별도 `tzdata` 설치를 요구하지 않는다. 테스트 기준 Python은 이번에 확인된 3.13 환경이며 다른 버전 지원은 실제 실행표에 기록한다. “3.x이면 전부 지원”이라고 선언하지 않는다.

차트는 기존 표와 CSS/SVG를 우선 활용한다. 도구화된 차트가 필요하면 **버전·라이선스·해시를 고정한 로컬 JS 파일 하나**만 포함할 수 있다. CDN·npm 런타임·외부 폰트는 금지한다. 복잡한 자체 차트 엔진 개발도 하지 않는다.

### 5.2 제안 파일 구성

```text
StartAnalytics.cmd
DownloadAnalytics.cmd

tools/msw/liveops/
  collector.py                 # 기존 수집/알림/구 CLI 유지
  analytics.py                 # 새 통합 CLI: doctor/serve/import/export/fetch/verify
  analytics_store.py           # schema, 정규화, legacy import, facts 생성
  analytics_metrics.py         # SQL, 시간/분모 계약, 결과 메타데이터
  analytics_http.py            # 로컬 viewer API, 제한된 실행 작업
  analytics_export.py          # snapshot, package, 검증, 다운로드 공통
  analytics_contracts.py       # 이벤트/필터/문서 검증, 허용 필드
  event_catalog.json           # 이벤트 등록·source hook·출처
  metric_catalog.json          # 지표 정의·지원 차원·품질 규칙
  index.html                  # 기존 화면을 주 UI로 전환
  app.js                      # API·필터·표·차트 표시
  analysis.js                 # 이행 중 기존 참조 계산; 새 지표 권위로 사용 금지
  style.css
  vendor/                     # 필요 시 로컬 차트 파일+LICENSE만
  tests/                      # Python 및 UI 시험·작은 fixture
  browser_test.cjs             # 기존 브라우저 시험 확장
  verify_analytics.py          # 한 번에 핵심 검증하는 개발용 진입점
  README.md                   # 운영/실행 설명. 문의 절은 보존
```

파일 수 자체를 달성 목표로 만들지 않는다. 매우 커진 파일만 책임별로 분리하고 microservice·범용 plugin framework를 만들지 않는다. 문의 설치 스크립트가 같은 폴더에 있어도 그대로 둔다.

### 5.3 CLI 계약

```text
python tools/msw/liveops/analytics.py doctor
python tools/msw/liveops/analytics.py serve --data <analytics.sqlite> --port 0
python tools/msw/liveops/analytics.py import --input <legacy.ndjson> --output <새파일.sqlite>
python tools/msw/liveops/analytics.py export --source <liveops.sqlite> --world <id> --environment PUBLISHED --output <새파일.zip>
python tools/msw/liveops/analytics.py fetch --config <사용자설정경로> --output <폴더>
python tools/msw/liveops/analytics.py verify --package <자료.zip>
python tools/msw/liveops/verify_analytics.py --suite core
```

새 명령 이름은 구현 목표이며 현재 존재한다고 보고하지 않는다. 기존 `collector.py --export`, `--export-directory`, `--status`, `--retry-blocked`는 기존 의미를 유지한다. 구 NDJSON 반출이 새 이벤트까지 전부 담는 새 패키지라고 오인되지 않게 출력에 형식을 표시한다.

---

## 6. SQLite 저장 모델과 데이터 흐름

### 6.1 원본 수집 DB는 추가형으로 확장한다

기존 `documents`의 일곱 컬럼과 `alerts`는 유지한다. 특히 현재 코드에 컬럼명을 생략한 `INSERT ... VALUES(...)`가 있으므로 무심코 컬럼을 추가해 구 경로를 깨뜨리지 않는다. 새 INSERT는 명시적 컬럼명을 사용한다. [S01]

추가할 최소 수집 메타데이터는 다음과 같다.

| 테이블 | 필수 키·필드 | 용도 |
|---|---|---|
| `archive_meta` | archive_id, schema_version, migration_state | 자료 출처·호환성 |
| `ingest_receipts` | 증가 seq, document_id UNIQUE, canonical_hash, 처음 수용시각, ACK 결과 | 기준점·재시도 확인 |
| `event_receipts` | scope+event_id UNIQUE, payload_hash, first_document_id | 배치가 달라도 이벤트 중복·충돌 검사 |
| `export_jobs` | export_id, scope, profile, state, file_id, bytes, hash, expiry | 같은 collector의 반출 작업 |
| `maintenance_log` | 작업 ID·범위·개수·상태, 비밀 없는 설명 | migration·보관·반출 감사 |

원본 이벤트는 새 배치 문서의 본문으로 `documents`에 저장한다. 처음부터 event JSON을 여러 테이블에 중복 저장하지 않는다. 이벤트별 빠른 분석용 열은 반출·가져오기 때 만드는 `analytics.sqlite`에 둔다.

기존 자료의 receipt를 보강할 때 과거 수신 순번을 정확히 안다고 주장하지 않는다. `(received,id)`의 안정된 순서로 `LEGACY_BACKFILL_ORDER`를 표시한다. 기존 문서·알림·동일 ID 충돌 의미는 그대로 유지한다.

### 6.2 분석 DB의 필수 테이블

| 테이블 | 한 행의 단위 | 주요 열 |
|---|---|---|
| `metadata` | 키 하나 | package_id, source_cutoff, as_of, metric/schema/identity 버전, 완료 상태 |
| `raw_records` | 허용된 원천 기록 하나 | source_ref, source_kind, schema, source_document_ref, occurrence_index, body_json, body_hash, ingest_seq |
| `users` | scope+subject_key | 실제 생성 시각/확인 여부, 첫 관측, 최초 버전, legacy 여부 |
| `events` | 고유 관측 사건 하나 | event_id, subject, 이름·버전, 시각·정밀도, 권위, session/run/op 참조, 당시 레벨·플레이 방식·버전, source_ref |
| `runs` | scope+subject+run_id | 시작·종결·정산 시각, 모드·던전, 당시 편성 요약, 결과, 전투·처치 수, source_ref |
| `economy_transactions` | 거래+자원 | before/after/net, 출처·gross coverage, journal_ref |
| `economy_legs` | 거래+자원+방향+원인+ordinal | amount, source/sink/transfer, 대상 자원, source_ref |
| `growth_changes` | 대상 대원/원정대의 확정된 성장 전이 | XP·레벨·승급 전후, 원인, run/job/op 참조 |
| `activity_days` | subject+day+timezone+정의 | UTC legacy 또는 새 KST gameplay 활동일, 출처 |
| `activity_windows` | 관측 연결의 한 시간 구간 | 시작/끝, 능동조작·자동관람·비활성·미상 ms, 품질 |
| `account_snapshots` | 기존 계정 export의 관측 한 건 | 기준시각·scan_id·도메인 읽기 상태·허용 필드 |
| `collection_items` | 스냅샷+대원/장비 등 한 항목 | 종류·ID·조회에 필요한 수치·원문 참조 |
| `metric_windows` | 생산자·세대·업무·기간 | 성공/거부/실패/불명, latency bins, storage 누계/차분 |
| `quality_intervals` | scope·수집 채널·기간 | 수집 정책, known drops, 미지원·미수집·순서불명·backlog |

단일 사용자용 SQLite 파일 안의 테이블이다. 테이블마다 프로세스나 별도 DB를 만들지 않는다. 드릴다운용 원문은 `raw_records`에서 가져오며 facts마다 큰 JSON을 중복 저장하지 않는다.

### 6.3 핵심 DDL 예시

아래는 구현 시 확정할 핵심 컬럼의 출발점이다. 모든 표를 그대로 생성했다는 의미가 아니다.

```sql
CREATE TABLE events (
    id INTEGER PRIMARY KEY,
    scope TEXT NOT NULL,
    event_id TEXT NOT NULL,
    subject_key TEXT,
    event_name TEXT NOT NULL,
    event_version INTEGER NOT NULL,
    occurred_at_ms INTEGER,
    time_precision TEXT NOT NULL,
    received_at_ms INTEGER NOT NULL,
    authority TEXT NOT NULL,
    producer_boot_id TEXT,
    producer_seq INTEGER,
    connection_id TEXT,
    run_id TEXT,
    operation_id TEXT,
    build_id TEXT,
    balance_version TEXT,
    level_at_event INTEGER,
    play_mode TEXT,
    source_ref TEXT NOT NULL,
    UNIQUE(scope, event_id)
);
CREATE INDEX ev_subject_time
    ON events(scope, subject_key, occurred_at_ms, id);
CREATE INDEX ev_type_time
    ON events(scope, event_name, occurred_at_ms, subject_key);
CREATE INDEX ev_run
    ON events(scope, subject_key, run_id, occurred_at_ms, id);
CREATE INDEX ev_balance_time
    ON events(scope, balance_version, occurred_at_ms);
```

runs에는 `(scope,dungeon_id,balance_version,started_at_ms)`, 활동일에는 `(scope,timezone,activity_definition,day,subject_key)`, 경제에는 `(scope,resource_id,occurred_at_ms)`와 `(scope,subject_key,occurred_at_ms)` 인덱스를 우선 둔다. 실제 `EXPLAIN QUERY PLAN`과 부하 결과로 조정한다. 모든 가능한 차원 조합의 인덱스를 미리 만들지 않는다.

### 6.4 정규화 규칙

원천 문서 → 타입별 어댑터 → 검증된 이벤트/스냅샷 → 사실 테이블 → 지표 순서로 만든다. 한 번의 스트리밍 처리에서 작은 배치로 INSERT하고, 완료 후 필요한 인덱스·통계를 만든다. 처리 진행률은 실제 읽은 바이트·행 수 기준이다.

큰 반출의 기본 입력은 SQLite 또는 NDJSON이다. NDJSON은 한 줄/한 문서씩 읽고 문서별 바이트 한도와 UTF-8·스키마를 검사한다. 기존 pretty JSON/배열/인접 객체 입력은 명시한 크기 한도(초기 제안 64MiB) 안에서 호환 처리한다. 이를 넘는 단일 JSON은 조용히 자르지 않고 SQLite/NDJSON 형식으로 반출하도록 안내한다. 파일 전체 크기와 개별 기록 크기를 구별하여 40MB NDJSON 여러 개를 전수 import할 수 있어야 한다. 범용 스트리밍 JSON 라이브러리를 새 의존성으로 넣거나 거대 parser를 개발하지 않는다.

`BUILDING → VALIDATING → READY` 상태를 사용한다. 실패·취소된 파일은 `.partial`로 남기거나 자기 작업 범위에서 정리하고 정식 데이터로 자동 선택하지 않는다. READY가 되기 전에는 완성된 지표를 표시하지 않는다.

재처리는 원본을 덮어쓰지 않고 새로운 파일로 만든다. 원천 schema, adapter, metric version이 같으면 동일한 논리 레코드·결과를 얻어야 한다. SQLite 파일의 물리적 바이트 배치까지 재생성마다 동일할 필요는 없고, 논리 레코드 지문으로 대조한다.

### 6.5 중복과 자료 우선순위

요청 시도, 서버 확정 사건, 기존 원장, health 표본, RunHistory 스냅샷은 별개의 증거다. 합쳐서 거래 수나 활동 수를 늘리지 않는다.

같은 `scope+subject+업무ID+사건종류+ordinal`이 확인된 경우 한 canonical fact로 연결한다. 서로 다른 ID를 같은 시각·금액이라는 이유만으로 합치지 않는다. 관련 ID가 없으면 `관계 미확인`으로 분리하고, 주 지표는 source 우선순위에 맞는 하나의 계층만 선택한다.

경제 순변화의 권위는 기존 확정 원장이다. 새 gross 세부 관측은 연결된 원장을 설명하는 필드이지 두 번째 수입이 아니다. 기존 health 순변화는 별도 표본 지표다. 새 run 사건과 옛 RunHistory를 함께 읽을 때도 동일 run/settlement ID를 먼저 대조한다.

---

## 7. 신규 이벤트 규격과 필드 사전

### 7.1 이벤트 공통 봉투

| 필드 | 조건 |
|---|---|
| event_name, event_version | `event_catalog.json` 등록값만 허용 |
| event_id | 생성 때 한 번 부여, 모든 재전송에서 유지 |
| world_id, environment | 서버가 확정. MAKER와 PUBLISHED 혼합 금지 |
| subject_ref | 서버가 인증된 계정에서 가져온 식별 참조. 일반 반출에서 가명화 |
| producer_boot_id, producer_seq | 관측 프로세스와 순번. 계정 잠금/인증 토큰이 아님 |
| connection_id | 관측 연결 구분. MSW 접속 소유권을 재구현하지 않음 |
| occurred_at_utc_ms | 실제 관측 시각. 모르면 null 및 정밀도 표시 |
| monotonic_ms, duration_ms | 같은 시계 안의 경과시간만 사용 |
| source_authority | SERVER_COMMITTED / SERVER_OBSERVED / CLIENT_REPORTED / LEGACY_IMPORT |
| build/content/balance/rules version | 실제 적용값. 미상은 UNKNOWN |
| request_id / operation_id / run_id / job_id | 있는 경우 관계 연결. 고객지원에 종속시키지 않음 |
| sampling_policy / inclusion_probability | 핵심은 기본 1, 상세 표본은 정책·확률 표시 |
| payload | 이벤트별 허용 수치·enum·작은 배열. 임의 JSON/문자열 금지 |

서버에 인증된 계정 참조가 없는 health 사건은 subject를 null로 둔다. 사용자 식별을 채우려고 다른 계정의 최근 값을 재사용하지 않는다.

재화·XP·큰 카운터는 정수로 검증한다. JS 안전 정수 범위를 넘는 정확값은 API에서 10진 문자열과 자료형을 함께 반환한다. SQLite SUM의 64-bit 정수 범위도 검사한다. overflow 시 float로 바꾸지 말고 제한된 Python 정수 스트리밍 집계 또는 명시적 `NUMERIC_RANGE_UNSUPPORTED`로 처리한다. 정밀도 손실을 숨기지 않는다.

### 7.2 핵심 이벤트: 첫 여정과 반복 플레이

| ID | 이벤트 | 실제 발생 조건 | 필수 payload |
|---|---|---|---|
| E01 | account_created | 신규 계정 생성이 확정된 경우만 | created_at, 생성 버전 |
| E02 | connection_observed | 게임 코드가 진입을 관측 | connection_id, 관측 시작 |
| E03 | account_load_result | 로드·복구의 실제 결과 | OK/FAILED/UNKNOWN, 단계·오류·서버 경과 |
| E04 | controls_ready | 클라이언트의 핵심 입력/화면 바인딩 준비 | client_elapsed_ms, 화면 ID |
| E05 | tutorial_step_exposed | 안내 표시 상태 진입 | flow, step, generation |
| E06 | tutorial_step_committed | 새로운 단계·건너뛰기가 저장 확정 | flow, step, skipped, generation |
| E07 | command_observed | 핵심 요청 시작/서버 결과/클라이언트 응답 관측 | phase=ATTEMPT/SERVER_RESULT/CLIENT_RESPONSE/TIMEOUT, request/attempt ID, 결과·동일시계경과 |
| E08 | activity_window | 제한된 시간 구간의 관측 요약 | 능동/관람/비활성/미상 ms |
| E09 | connection_end_observed | 관측 가능한 퇴장 | 종료 이유의 확인 등급, 마지막 활동 |

E07의 각 phase는 별개 event_id로 기록하고 같은 request/attempt ID로 연결한다. 클라이언트 phase를 서버 확정으로 승격하지 않는다. TIMEOUT은 관측 기한 초과이지 미지급 증거가 아니며 원래 게임 요청을 자동 재전송하지 않는다.

접속 시도 전체와 `controls_ready`의 비율이 곧 플랫폼 런처 전체 성공률은 아니다. 게임 계측 코드 실행 전 실패는 범위 밖이다. 화면 준비는 실제 픽셀 렌더의 완전한 증거도 아니다.

### 7.3 핵심 이벤트: 탐험·성장·경제

| ID | 이벤트 | 실제 발생 조건 | 주요 payload |
|---|---|---|---|
| E10 | expedition_entry_result | 입장 조건 검사와 실제 시작 결과 | dungeon, mode, run_id, STARTED/REJECTED/FAILED/UNKNOWN, 부족 조건 |
| E11 | combat_summary | 권위 전투 실행의 요약 | battle/run ID, 전투·처치 수, 결과, 피해·생존 요약 |
| E12 | expedition_terminal | 실제 종결 | SUCCESS/DEFEAT/ESCAPE/CANCEL/UNKNOWN, 진도 |
| E13 | settlement_committed | 정산·보상·성장이 실제 저장된 후 | settlement/run/op ID, 결과·보상·성장 참조 |
| E14 | run_resume_result | 실제 이어하기 결과 | run/job ID, 복구 경로·코드 |
| E15 | replay_observation | ×1/×2/×4·수동 개입의 관측 | speed, 관람/개입 구분; 보상 없음 |
| E16 | character_xp_committed | 대원 XP의 실제 반영 확정 | 대원 ID, 원천/반영 XP, 레벨/잔여 XP 전후, 상한 |
| E17 | expedition_progress_committed | 원정대 XP·레벨의 실제 전이 | XP·레벨 전후, levelup_count, 에너지 연결 |
| E18 | energy_change_observed | 원인별 에너지 변화 또는 평가 | before/after, requested/applied, reason, 확정/계산 구분 |
| E19 | growth_action_result | 승급·훈련·은퇴/교관·스킬·시설 등 | 대상·업무·job, 시작/수령/거부/실패, 이유 |
| E20 | healing_result | 부상·치료·자동치료의 실제 결과 | 부상 전후, 치료 방식, 실패 이유 |
| E21 | economy_detail_committed | 거래의 gross 항목이 최종 확정 | transaction_id, journal_ref, 방향별 legs, coverage |
| E22 | balance_snapshot_observed | 로그인/정산 등 승인된 경계 | 허용 재화·레벨·시설·보유 수, 시각·출처 |
| E23 | release_exposure | 실제 적용 버전/모드 변화 | build/content/balance/rules, 허용 플래그 |
| E24 | telemetry_health | 생산자의 제한된 수집 요약 | 큐·ACK·드롭·정책 제외·지원 이벤트·기간 |

E11은 매 타격 로그가 아니다. 정상량이 많으면 원래 전투별 요약 또는 run별 누적 요약을 선택하고 `summary_grain`을 고정한다. 둘 다 들어오면 같은 전투를 두 번 세지 않는다.

E19는 공통 사건 한 종류와 `action_kind`, `stage`로 시작·완료가능·수령·거부를 구분한다. 모든 성장 화면마다 별도 이벤트 이름을 수십 개 만드는 방식은 피한다.

### 7.4 세부 이벤트는 선택적이다

선택 후보 노출, 상세 UI 이동·반복, 장비 변화 세부, 개별 오류 전후 맥락은 이벤트 사전에 별도 등록하되 초기에는 비활성 또는 안정된 사용자/run 단위 표본으로 둔다. 입력 원문·채팅·영상 세션 리플레이·모든 클릭 수집은 하지 않는다.

선택지가 실제로 제안되었는지 모르면서 선택률을 만들지 않는다. 후보 노출 자료가 없는 콘텐츠는 사용 비중만 표시한다. 알려지지 않은 기기 정보는 UNKNOWN이며 fingerprint를 만들지 않는다.

### 7.5 이벤트 등록부 필수 항목

각 이벤트에는 이름/버전, 수집 목적, 실제 source 파일·함수, 발생·확정 경계, 권위, dedupe 키, 필드 타입·최대 길이·개수, 표본 정책, 보관 정책, 연결 지표, 테스트 ID가 필요하다. 이름만 추가하고 실제 게임 hook이 없는 사건은 구현 완료로 인정하지 않는다.

같은 source map을 이용해 mLua allowlist와 Python 검증이 맞는지 테스트한다. 코드 생성 도구가 필요하면 작은 표준 라이브러리 스크립트 하나로 한정하고 범용 schema 플랫폼을 만들지 않는다.

---

## 8. 게임 hook: 기존 계산을 바꾸지 않는 방식

### 8.1 원칙

실제 결과를 관측한다. 게임 레벨·경험치·보상·부상 판정을 분석용으로 재구현하지 않는다. 분석이 실패해도 새로운 게임 저장이나 HTTP 재시도를 업무 안에서 실행하지 않는다.

```text
기존 검증 → 기존 업무 직렬화 → 최소 before 값 포착
→ 원래 도메인 실행 → 최소 after/gross 후보 확보
→ 기존 저장
   성공: 별도 관측 큐에 확정 후보 발행
   실패: 성공 후보 폐기, 실패 관측
   불명: UNKNOWN, 기존 안전 차단·복구 유지
→ 기존 응답·UI 흐름
```

최소값은 해당 시점에 복사한다. queue에 대원/계정 테이블 참조를 통째로 보관해 나중에 바뀐 값이 기록되는 오류를 금지한다.

### 8.2 조사·변경 접점

| 접점 | 작업 |
|---|---|
| 계정 생성·로드 완료 hook | 실제 생성 시각과 로드 결과를 관측. 최초 관측을 가입으로 만들지 않음 |
| `TutorialProgressSupportLogic.Persist/GrantStarter` | 직접 저장 성공과 `STALE_IGNORED`·재수령을 구별 [S10] |
| `ExplorationSettlementApplicationLogic.ClaimManual`, 자동 정산 finalize | 저장 성공 뒤 E13·성장 관계 확정. 앞단 보상 계산 때 발행 금지 [S11] |
| `SettlementRewardSupportLogic.SupportGrantExperience` | 원천 XP·분배·수신 대상 최소값을 후보로 포착. 함수 호출만으로 저장 확정 취급 금지 [S11] |
| `GrowthApplicationLogic`의 실제 Commit 경로 | 스킬·성장 선택의 중복/보류/확정 구분 [S11] |
| 원정대 XP 부여·에너지 변경 경로 | 실제 레벨업 횟수와 충전·소비·자연 회복·환급 분리 |
| `PersistenceUnitOfWorkLogic.Commit` | 확정·실패·불명과 분석 후보 연결 [S09] |
| save coordinator의 직접·dirty·영수증 경로 | UoW 밖의 빠진 업무를 확인하고 원래 원자성/ACK 계약 유지 |
| 기존 화면 전환 완료·요청 UI | 고객지원 진단 호출에 종속시키지 않고 독립 최소 관측 호출 |

정확한 행·심볼은 구현 시작 시 다시 확인한다. 위 검색 접점만으로 전체 경로가 계측되었다고 주장하지 않는다.

### 8.3 경제 상세는 새 영구 원장을 만들지 않는다

이번 단순화안의 기본은 **기존 opsjournal 그대로 + 확정 후 일반 분석용 gross 이벤트**다. 기존 원장 schemaVersion, 키 수, 바이트, 만료·ACK 삭제 정책을 바꿔야만 분석기가 작동하는 구조로 만들지 않는다.

gross 후보는 현재 거래 안에서 실제 성공한 획득/소비를 방향별로 누적한다. 최종 저장 성공 후 E21을 발행한다. 가능한 경우 원래 journal GUID와 업무 ID를 메모리상의 해당 업무 문맥으로 전달해 연결한다. 이를 위해 계정의 영구 필드를 추가하거나 별도 DB 읽기를 하지 않는다.

전역 `lastTransaction` 또는 `lastJournal` 하나를 두지 않는다. 동시에 처리되는 계정·yield·중첩 작업에서 섞이지 않도록 기존 직렬화된 **업무 객체/호출 문맥**에 묶는다. 확보하지 못한 참조는 UNKNOWN으로 남긴다.

gross는 RAM 전송 장애로 사라질 수 있다. 이때 기존 원장의 순변화는 남고 gross coverage는 NET_ONLY로 내려간다. 이를 숨기기 위해 net +70을 획득 +70으로 채우지 않는다. 주요 정상 업무의 gross 연결·보존은 시험하지만 영구 무손실 gross 원장을 약속하지 않는다.

### 8.4 XP·에너지의 관측값

대원 XP는 실제 전투·처치 등 원천 → 누적 → 정산 → 대상별 반영과 상한으로 연결한다. 원천값이 없는 구형 기록은 최종 레벨에서 역산하지 않는다. 보고서 애니메이션과 리플레이를 XP 발생으로 세지 않는다.

원정대 레벨업 충전은 사용자가 강조한 **에너지 +100의 실제 적용**을 확인할 수 있게 만든다. 요청 충전량, 적용량, 전후 에너지, 초과/상한 처리, 자연 회복, 입장 소비, 환급을 각각 관측한다. 이 계획이 보상량을 변경하라는 지시는 아니다.

### 8.5 시간 측정

능동 플레이 시간은 접속시간 또는 엔진 계산시간이 아니다. 클라이언트의 제한된 활동창에서 입력 후 일정 유예 이내인 구간을 `active_interaction_observed_ms`로 계산하고 정책(제안: 마지막 유효 입력 후 60초)을 버전으로 고정한다. “실제 집중 시간”이라고 이름 붙이지 않는다.

활동창 내부 분류는 능동조작 → 자동관람 → 비활성 → 미상 순으로 겹치지 않게 나눈다. foreground 정보를 공식 API로 확인할 수 없으면 해당 조건을 미상으로 두고 추정 등급을 표시한다. 같은 연결·창의 재전송은 중복 제거한다. 겹치는 연결은 단순 합산하지 않는다.

### 8.6 RNG·업무 결과 보존

관측 ID·표본·jitter 때문에 게임 전투/보상 RNG 스트림을 소비하지 않는다. 기존 seed·run 규칙·카탈로그를 변경하지 않는다. 관측 OFF/ON에서 같은 원래 게임 흐름의 보상·성장·정산·대기 작업이 동일해야 한다.

---

## 9. 메모리 큐·전송·비용

### 9.1 초기 설정은 시험용 정책값이다

| 항목 | 초기 제안 | 제한 |
|---|---:|---|
| 서버 큐 | 4,096 사건 또는 UTF-8 추정 4MiB | in-flight 포함. 실제 객체 메모리 별도 측정 |
| 배치 | 128 사건 또는 64KiB | 먼저 도달한 한도 |
| flush | 가장 오래된 사건 15초 | 예산이 허용할 때만 |
| 신규 분석 HTTP | 인스턴스 관측자당 분당 최대 8회 시도 | 성공뿐 아니라 재시도 포함. 공식 적용 범위 확인 필요 |
| 동시 신규 전송 | 1회 | 이전 native 호출 미종료 중 새 전송 금지 |
| 일반 이벤트 최대 나이 | 10분 | 초과 손실을 명시적으로 계수 |
| 클라이언트 큐 | 256건 또는 128KiB | 허용 UI 요약만 |
| 클라이언트 배치 | 약 10초 또는 크기 경계 | 실제 RPC 전체 한도와 대조 |
| 상세 사건 예약량 | 전체 큐의 최대 25% | 핵심을 상세가 밀어내지 않음 |

위 8회×128건은 이론상 분당 1,024건 슬롯이다. 바이트 한도와 다른 HTTP 수요 때문에 실제 처리량은 더 낮을 수 있다. 이 숫자만으로 모든 동접 규모가 충분하다고 보장하지 않는다. 실측 사건 생성률이 서비스율보다 높으면 우선 상세 수집을 줄이고, 허용 한도 안에서 배치 정책을 조정한다. 핵심을 잘라 성능 PASS로 만들지 않는다.

### 9.2 큐 처리

`QUEUED → IN_FLIGHT → ACKED`와 `RETRY_WAIT / PERMANENT_REJECT / DROPPED`만 사용한다. 같은 배치는 같은 ID·본문을 재사용한다. 신규 사건은 다음 배치로 들어간다. 전송 성공 뒤 큐 해제, 실패 뒤 backoff/jitter, 영구 거부 뒤 안전한 실패 메타데이터를 기록한다.

분석 제외·스키마 거부·우선순위 퇴거·크기/나이 초과·전송 실패를 따로 센다. 마지막 드롭 카운터도 서버 종료 시 유실될 수 있으므로 드롭 0을 전체 무손실 증거로 취급하지 않는다.

### 9.3 실제 API 제약

현행 transport는 서버 전용 `HttpService.PostAndWait`의 응답 본문을 검사한다. `pcall`은 예외 격리이지 비동기화가 아니다. 업무 잠금 안에서 PostAndWait를 호출하지 않는다. 존재하지 않는 PostAsync·요청 취소·timeout 매개변수를 만들어 쓰지 않는다. [S08]

온라인 공식 포털에서 최신 페이지는 확인했지만 이번 도구 응답에는 상세 제한 본문이 충분히 제공되지 않았다. 프로젝트의 네이티브 선언·공식 미러와 실제 게시 설정으로 분당 한도 및 월드/인스턴스 적용 범위를 다시 확인한다. `response buffer` 한도를 요청 payload 한도로 바꾸어 해석하지 않는다. [W05][W06]

### 9.4 고객지원에 영향을 주지 않는 예산

기존 문의 알림·문의 export·LiveOps health·원장 archive·checkpoint가 보내는 요청을 source map과 실행 계측에서 함께 계산한다. 지원 파일은 변경하지 않으며 새 분석기만 양보하도록 예산을 둔다. 다른 인스턴스 수요가 미확인인데 월드 전체 여유를 확정하지 않는다.

수집기 쪽의 429는 MSW가 이미 보낸 요청을 취소하거나 한도를 환불하지 않는다. 원천의 제한·backoff가 필요하다. 한도를 맞추려고 MSW DB에 전역 토큰 락이나 계정 lease를 만들지 않는다.

### 9.5 DB 비용 합격 조건

새 일반 이벤트는 이벤트당 MSW DB 쓰기 0회를 기본으로 한다. 기존 원장·활동일·건강 표본과 설정 읽기·archive/list/delete 비용은 남으므로 “전체 DB 비용 0”이라고 말하지 않는다.

×4 정상 플레이 OFF/ON에서 실제 시간 60초 창으로 함수 그룹별 호출·UTF-8 바이트·추정 크레딧·재시도를 대조한다. 스캔·다운로드 요청으로 새 전계정 조회가 자동 발생하면 안 된다. 로컬 분석·패키지 생성 자체는 MSW DB 호출을 하지 않는다.

기존 프로젝트의 승인된 크레딧 목표를 우선 적용한다. 승인 수치가 없다면 총 사용률 70% 이하를 초기 검토 목표로 제시할 수 있지만, 측정 결과나 플랫폼 보장이라고 표시하지 않는다. 기존 baseline이 목표 밖이면 이번 분석 추가분의 안전성과 전체 월드 안전성을 따로 보고한다.

---

## 10. 기존 collector 통합 규격

### 10.1 URL·프로토콜을 불필요하게 늘리지 않는다

기존 `/ingest`, `/checkpoint`를 유지한다. 새 일반 이벤트는 `/ingest`의 **새 문서 kind `DE_ANALYTICS_BATCH`**로 받는다. 별도의 수집 프로세스·주소·게임 토큰은 만들지 않는다.

기존 Send의 ACK 식별 선택에 새 kind의 batchId를 명시적으로 추가하되 구 eventId/sampleId/exportId/bundleId 검사는 그대로 유지한다. 외부 batch의 camelCase 봉투와 내부 event의 snake_case 계약은 검증 어댑터에서 한 번만 매핑한다. mLua의 빈 table/배열 직렬화 차이도 fixture로 확인한다.

새 outer 문서의 `schemaVersion`은 1이고 내부 event_version을 명시한다. 이는 기존 `DE_ACCOUNT_JOURNAL.schemaVersion=1`을 일괄 2로 바꾸라는 뜻이 아니다. 현재 archive의 schemaVersion 검사와 구독자 호환을 유지한다.

```json
{
  "kind": "DE_ANALYTICS_BATCH",
  "schemaVersion": 1,
  "batchId": "example-batch",
  "worldId": "example-world",
  "environment": "MAKER",
  "producerBootId": "example-boot",
  "events": []
}
```

실제 빈 배치는 전송하지 않는다. 위는 봉투 모양 예시다. 기존 `DE_LIVEOPS_BUNDLE`의 25문서 제한과 새 배치의 128사건 제한을 혼용하지 않는다.

### 10.2 신규 배치는 원자 수용한다

바이트·JSON·등록 이벤트·타입·길이·권위·scope를 모두 검사한 후 짧은 SQLite 트랜잭션에서 문서와 event_receipts 및 ACK receipt를 함께 저장한다. 한 사건이 잘못된 배치는 **전체 거부**가 초기 구현 계약이다. 복잡한 부분 ACK 프로토콜은 만들지 않는다.

동일 이벤트 ID·같은 정규화 본문은 중복이다. 다른 본문은 충돌로 전체 배치를 거부하고 원문을 덮어쓰지 않는다. 같은 batch ID를 재전송하면 처음 보관한 ACK 결과를 반환한다. transportAcknowledged처럼 기존에 제외하던 전송용 메타데이터 외의 필드를 임의 제거해 충돌을 숨기지 않는다.

```json
{
  "ok": true,
  "ackId": "example-batch",
  "acceptedEvents": 120,
  "duplicateEvents": 8,
  "durability": "LOCAL_COMMITTED"
}
```

accepted+duplicate가 원래 사건 수와 같아야 한다. ACK는 트랜잭션 commit 뒤에만 반환한다. 응답 유실·프로세스 재시작 후 동일 요청을 재수용해도 중복 분석되지 않아야 한다.

### 10.3 기존 번들은 기존 의미를 유지한다

현재 `DE_LIVEOPS_BUNDLE`은 내부 문서를 순서대로 처리하므로 중간 실패 전 일부가 저장될 수 있다. 이를 새 batch의 전부성 계약과 혼동하지 않는다. 이미 저장된 내부 문서는 재전송 때 중복 처리되고, 정확한 bundle ACK 전에는 게임이 해당 원장들을 삭제하지 않는 기존 계약을 보존한다. [S01][S06]

### 10.4 오류·인증·자원 제한

응답 본문에 안전한 `code`, `retryable`, `retryAfterMs`를 넣는다. 인증 실패, scope 불일치, 영구 schema 거부, 일시 저장 불가를 구분한다. 원문 예외·Authorization·토큰을 log 또는 응답에 넣지 않는다.

동시 요청 수, 읽기 시간, 본문 길이, JSON 깊이, 배치 개수, 작업 큐를 한정한다. 무제한 `ThreadingHTTPServer` 스레드 증가에 의존하지 않는다. 수집기 ACK 경로에서 분석 SQL·ZIP 생성·원격 Discord 응답을 기다리지 않는다.

게임 토큰별 허용 world/environment를 로컬 설정으로 고정하고 요청 body만 믿지 않는다. 기존 world 설정으로 최소 scope를 만들되 게시와 Maker는 분리한다. 신규 필수 설정이 없으면 실패 이유를 명시하며 permissive 기본값으로 열지 않는다.

### 10.5 공개 수집 호스트에 관한 제한

`http.server`는 공식적으로 production용 보안 서버로 권장되지 않는다. 이번 표준 라이브러리 사용은 **로컬 viewer**에 가장 자연스럽다. 기존 외부 collector를 유지하는 경우에도 기존 TLS 역방향 프록시·접근/요청 제한·호스트 방화벽 아래의 loopback 서비스로만 두고, 이것만으로 공개 서비스 안전성이 자동 보장된다고 말하지 않는다. [W02]

승인된 호스트 경계가 없으면 공개 바인딩을 하지 않는다. 내부·로컬 fixture 검증은 계속 진행하고 실제 게시 연결만 미완료로 남긴다. 외부 서버 구축까지 필요해졌다는 이유로 분석 전체를 Docker·클라우드 서비스로 바꾸지 않는다.

---

## 11. 전체 반출·패키지·다운로드

### 11.1 전체의 정의

전체 분석 반출은 **해당 world/environment·권한·보관 정책 범위에서 snapshot에 실제 보관된 모든 적격 자료**다. 브라우저에 보이는 한 페이지나 접속한 계정만 의미하지 않는다.

도입 전 행동, 게임 RAM 유실, 미전송 원장, 정책 삭제 자료, 고객지원 자료, 권한 밖의 개인정보는 포함되지 않는다. manifest에 포함·제외 범위와 이유를 기록한다. 기존 계정 스냅샷은 snapshot 시각의 보관 자료이지 모든 플레이어의 동시 현재 상태가 아니다.

### 11.2 반출 단계

1. 등록된 collector DB에 대해 Python `sqlite3.Connection.backup()` 등 일관된 복사 방법으로 **독립 작업 복사본**을 얻는다. 실행 중 `.sqlite` 파일만 파일 복사하지 않는다. [W01][W03]
2. 기준점은 얻은 실제 복사본이다. `snapshot_started_at`, `snapshot_completed_at`, 포함된 최대 receipt seq, archive_id를 기록한다. 클릭한 시각과 정확히 같은 전역 스냅샷이라고 표현하지 않는다.
3. 이후 원천 읽기·허용 필드 정리·정규화·집계는 복사본에서만 수행한다. 새로 수신되는 자료는 진행 중 패키지의 범위를 바꾸지 않는다.
4. 선택 범위의 원천, facts, source linkage, 지표 정의, 품질 상태를 `analytics.sqlite.partial`에 만든다. 타입별 적격/제외/미지원 수를 센다.
5. 참조/행수/무결성·기준점 대조 후 DB를 commit·close한다. 배포 파일은 WAL 의존성을 남기지 않는 모드로 완결한다.
6. SHA-256, manifest, 허용된 앱 파일을 ZIP에 넣고 전체 패키지를 검증한다. 마지막에 정식 파일명으로 원자 게시한다.

Online Backup은 운영 DB 일관된 복사 방법이지 호스트 디스크 손실까지 막는 별도 복제 서비스가 아니다. SQLite WAL의 수명·동시 읽기 제약을 고려하고 backup·반출이 오래 걸리면 취소·디스크 여유·WAL 증가를 표시한다. [W03][W04]

### 11.3 패키지 레이아웃

```text
DE_Analytics_<scope>_<export_id>/
  StartAnalytics.cmd
  README_ko.txt
  manifest.json
  manifest.sha256
  data/
    analytics.sqlite
  app/
    analytics.py
    analytics_store.py
    analytics_metrics.py
    analytics_http.py
    analytics_export.py
    analytics_contracts.py
    event_catalog.json
    metric_catalog.json
    index.html
    app.js
    style.css
    vendor/                    # 사용했을 때만
```

별도 Parquet, DuckDB, raw JSON 폴더는 기본 배포물에 필요 없다. 허용 원천 JSON은 `raw_records`에 들어간다. 원본 NDJSON이 필요하면 viewer의 명시적 원천 반출 기능으로 스트리밍 생성한다. 동일 데이터를 여러 형식으로 기본 중복 제공하지 않는다.

앱 코드는 신뢰하는 빌드의 allowlist 파일만 넣는다. 데이터 import가 다른 패키지의 `.py/.cmd/.js`를 실행하거나 자신의 앱 코드를 덮어쓰면 안 된다. 다른 분석 패키지를 가져올 때는 **데이터·manifest만** 읽는다.

### 11.4 manifest의 필수 필드

```text
format_version, package_id, export_id, archive_id
world_id, environment, export_profile, selection_mode
snapshot_started_at, snapshot_completed_at, source_cutoff_seq
analysis_as_of_utc_ms, event_time_min/max, timezone
schema_version, adapter_version, metric_version, app_version
source_counts_by_kind, exported_counts_by_kind, excluded_counts_by_reason
canonical_fact_counts, duplicate_counts, unsupported_counts
export_integrity, capture_coverage, upstream_backlog
identity_policy_version, retention_policy_version
files[path, bytes, sha256]
completion_state = FINALIZED
```

`files`에는 데이터·앱·안내 등 실제 payload 파일을 나열하고 manifest 자체와 manifest.sha256은 제외한다. manifest.sha256은 최종 manifest 바이트의 hash이며 ZIP 전체 hash는 서버 상태 응답/외부 receipt에 둔다. 파일이 자기 hash를 포함해야 하는 순환 규격을 만들지 않는다.

파일·레코드 검증 완전성과 원천 수집 완전성은 분리한다. `export_integrity=COMPLETE`는 게임의 모든 과거 행동을 수집했다는 뜻이 아니다. SHA-256은 파일 변조 검출이지 출처 서명이 아니다.

분석의 기본 as_of는 manifest 값으로 고정한다. 옛 파일을 다음 달에 다시 열었다고 D30 성숙 분모가 자동으로 늘어나지 않는다. 관측 완료 기간은 별도 quality 정보로 확인한다.

### 11.5 반출 profile은 두 가지로 한정한다

**ANALYTICS:** 가명 사용자·허용 사건·재화/성장 수치·카탈로그·품질 정보를 포함한다. 닉네임·ProfileCode 원문·전체 계정 세이브·영수증 원문·문의 내용은 제외한다.

**OWNER_INSPECTION:** 단일 운영자에게 필요한 기존 계정 검색·도메인/대원/장비 조회를 위해 명시적으로 선택한다. 기존 승인된 계정 export 필드를 포함하며 파일을 민감 운영자료로 표시한다. 문의 자료·비밀 설정·인증값은 여전히 제외한다.

이는 두 프로그램이 아니라 같은 프로그램의 데이터 profile이다. 기본 전체 버튼은 ANALYTICS이며, 기존 계정 상세 기능을 조용히 제거하지 않도록 OWNER_INSPECTION도 시험한다. 내려받기 scope 설정에서 허용한 profile만 원격 반출 가능하다.

### 11.6 최소 원격 반출 API

| API | 의미 | 보안·한도 |
|---|---|---|
| `POST /exports/request` | 범위 고정·작업 준비 | 별도 export token, 서버에 등록된 world/environment/profile만 |
| `POST /exports/status` | 지정 작업 상태·크기·파일 hash | export ID의 소유 scope 확인, 비밀·절대경로 반환 금지 |
| `GET /exports/file/<opaque-id>` | 완성 ZIP 스트리밍 | export token, 고정 디렉터리의 등록 파일만, 단일 byte Range 지원 |

게임 ingest token으로 반출하지 못한다. 소규모 단일 운영용 export token 하나와 고정 scope를 사용하며 자체 회원가입·비밀번호 재설정·복잡한 RBAC 사이트를 개발하지 않는다. 향후 공유 운영이 필요하면 별도 승인 과제로 둔다.

최대 반출 작업 1개, 대기 1개를 기본으로 하고 상태는 QUEUED/BUILDING/VALIDATING/READY/FAILED/CANCELED/EXPIRED로 둔다. READY 전 다운로드 금지, 파일명/SQL/DB 경로를 요청으로 받지 않는다. 작업 중 생성·삭제 가능한 디렉터리를 고정한다.

fetch는 TLS 검증을 끄지 않고 예상 origin 외 redirect를 거부한다. `.part`로 받으며 범위 재개 전 파일 identity/hash를 대조한다. 완성 후 hash·manifest를 검증한 뒤 완료 이름으로 바꾼다. 토큰은 URL·명령줄·패키지에 넣지 않는다.

### 11.7 의도적으로 미루는 기능

증분 데이터 병합·다중 수집기 연합·공개 분석 관리자 사이트·실시간 웹소켓 대시보드는 이번 필수 범위가 아니다. **전체 패키지와 단일 파일 다운로드 재개**부터 완성한다. 서버 파일 임시 만료는 반출 사본에만 적용하고 기존 업무 원장 삭제 정책과 섞지 않는다.


---

## 12. 지표 정의: 같은 데이터는 같은 답을 내야 한다

### 12.1 모든 지표의 공통 계약

`metric_catalog.json`에는 `metric_id`, 한글 이름, 질문, 집계 단위(grain), 입력 자료, 시간 기준, 적용 가능한 필터, 분자·분모, 누락 처리, 필요한 관측 기간, 소수 표본 주의, 출력 단위, 계산 버전, 참조 테스트 ID를 둔다. 수식 문자열을 임의 실행하지 않는다. 계산은 등록된 Python 함수와 SQL 템플릿에 연결한다.

사용자·탐험·요청 시도·저장 업무·전투는 다른 집계 단위다. 한 탐험의 요청이 세 번 재시도되면 요청 시도는 3, 실제 생성된 run은 1일 수 있다. 하나의 업무가 여러 재화 항목을 변경해도 거래 수는 항목 수가 아니다.

모든 API 결과는 `package_id`, `metric_version`, `as_of`, 적용된 필터, 대상/관측 사용자 수, 필요한 자료 중 미상 수, `quality_flags`를 포함한다. 자료가 없으면 0으로 채우지 않는다. `측정된 0`, `미관측`, `미성숙`, `지원되지 않는 자료`를 구별한다.

### 12.2 날짜와 구버전 UTC 활동일

신규 시각이 있는 이벤트는 UTC epoch ms 원본을 저장하고 KST 일자는 다음으로 계산한다.

```text
kst_day_index = floor((occurred_at_utc_ms + 32,400,000) / 86,400,000)
```

기간은 `[from_inclusive, to_exclusive)`로 통일한다. 화면에서 9월 1일~9월 7일을 선택하면 KST 9월 1일 00:00 이상, 9월 8일 00:00 미만이다. 게임의 일일 보상 리셋 주기가 다르면 별도 `game_day`로 표시한다.

기존 `DE_ACCOUNT_ACTIVITY.dayUtc`는 UTC 하루에 활동이 있었다는 사실만 보장한다. `atUtcMs`가 자정이므로 그것을 실제 로그인 시각이나 KST 활동시각으로 쓰지 않는다. `LEGACY_UTC_ACTIVE_DAY` 화면에서 그대로 계산하며, 새 KST 지표에는 정확한 시각이 있는 자료만 사용한다. [S07]

### 12.3 신규·활성·재방문

신규 유저는 실제 생성 시각이 확인된 계정이다. 도입 전에 생성되어 처음 관측된 사용자는 기존 유저/첫 관측 집단이다. 최초 export 시각을 가입 시각으로 바꾸지 않는다.

`connected_users`와 `gameplay_active_users`를 나눈다. 핵심 활동 목록은 실제 유저가 수행한 탐험 입장·명령·정산 수령·성장 선택 등으로 등록한다. 서버 heartbeat, 로그 재전송, 유저가 접속하지 않은 동안의 작업 만료만으로 능동 활동을 추가하지 않는다.

활성 사용자는 해당 범위의 정확한 고유 사용자 수를 센다. 일별 DAU를 합쳐 WAU/MAU로 표시하지 않는다. 여러 날짜·세션의 같은 사용자와 동일 업무의 중복을 제거한다. 계정 통합·재가입 여부를 관측할 수 없으면 추측해 사람 단위로 합치지 않는다.

### 12.4 신규 유저 퍼널

기본 퍼널은 다음이다.

```text
실제 신규 생성 → 조작 가능 관측 → 첫 탐험 시작 → 첫 정산 확정
→ 정산 이후 관련 소비 → 두 번째 별도 탐험 시작
```

D1 재방문은 별도 리텐션 카드에 연결한다. 시간 제한 24시간인 퍼널에 다음 날 방문까지 무리하게 섞지 않는다. 사용자 편집은 등록된 단계 2~8개, 전환 시간창, 유저/탐험 연결 조건까지로 제한한다. 자유 스크립트·임의 SQL·일반 BI 수식 언어는 만들지 않는다.

폐쇄형 퍼널은 첫 단계에 진입한 적격 사용자가 분모다. 단계별 최초 유효 사건을 순서대로 찾는다. 같은 run에서 출발→정산을 요구하는 단계는 run ID를 대조한다. “두 번째 출발”은 서로 다른 run 두 개이며 동일 입장 요청 재전송이 아니다.

`처음 대비 전환율 = 해당 단계 도달자 / 첫 단계 도달자`, `직전 대비 전환율 = 해당 단계 도달자 / 직전 단계 도달자`를 모두 표시한다. 전환 소요시간은 실제 전환한 사용자 조건부 분포이며, 미도달 사용자 수와 관측창이 아직 끝나지 않은 사용자 수를 별도로 둔다.

이벤트가 없다는 것만으로 안내 실패·자발적 이탈이라고 결론내리지 않는다. 후속 사건은 있으나 선행 사건이 빠진 경우 `순서/수집 불완전`으로 남기고 닫힌 퍼널에 억지로 선행 단계를 채우지 않는다.

### 12.5 리텐션 D1/D3/D7/D14/D30

기준 코호트는 가입일을 기본으로 하고 첫 탐험일·첫 정산일로 바꿀 수 있다. 정확한 day-N은 기준일+k일에 정해진 핵심 활동이 있었는지를 뜻한다. `k일 이내 재방문`이나 `k일 이후 언젠가 재방문`과 다르다.

```text
eligible_k = 해당 날짜 끝까지 시간상 관측 기회가 지난 코호트 사용자
returned_k = eligible_k 중 그 날짜의 핵심 활동이 확인된 사용자
observed_retention_k = returned_k / eligible_k
```

시간 성숙은 **파일의 as_of**로 판단한다. 수집 기간의 완전성은 별도로 판정한다. 시간만 지났다고 관측이 완전해진 것은 아니다. 분모 0은 N/A다. 아직 day-N이 끝나지 않았으면 미성숙이다.

분모 계정 모집단 자체가 불확실하면 `수집된 코호트 기준 관측 비율`이라고 표시한다. 분모가 확실하고 반환 이벤트만 누락될 가능성이 있을 때만 관측 하한으로 설명할 수 있다. 모든 누락을 무조건 “리텐션 하한”이라고 표현하지 않는다. 수집 공백·legacy UTC·선택 표본을 실제 전체 리텐션과 혼합하지 않는다.

### 12.6 던전·전투·재시도

시작된 run 수, 알려진 종결 수, 성공/전멸/탈출/명시적 취소/기술 불명/미종결을 분리한다. `종결 성공률 = 성공 / 결과가 알려진 종결`, `시작 기준 성공 관측률 = 성공 / 실제 시작`을 나란히 제공한다. 저장이 불명인 정산은 성공에 합산하지 않는다.

동일 사용자·동일 던전의 서로 다른 run이 정해진 시간창 안에서 다시 시작되면 재도전이다. 초회 시도와 반복 시도를 분리한다. 보존된 RunHistory만 있는 구자료에는 `보존된 정산 기준`을 붙이고 실제 전체 도전 분모를 만들어내지 않는다.

편성 사용 비중은 실제 시작 편성 기준이다. 선택률을 제공하려면 당시 선택 가능 후보/노출 횟수가 있어야 한다. 선택 기회가 없는 자료에서 단순 사용량을 선택 확률로 표시하지 않는다. 리플레이 재생은 전투 수·처치 수·보상을 추가하지 않는다.

### 12.7 성장·에너지·시간

대원/원정대 레벨과 승급 목표의 최초 도달 시각, 도달자 수, 미도달자 수, 관측 종료로 결과를 아직 모르는 수를 함께 표시한다. 고레벨 상태로 처음 발견된 기존 사용자의 실제 최초 도달일을 첫 관측일로 채우지 않는다.

달력 경과, 능동 조작 관측, 자동 관람, 작업 대기, 미상 구간을 분리한다. 접속시간 전체를 실제 플레이시간이라고 쓰지 않는다. 활동창 중복은 합집합으로 처리하고 한 시점이 활동과 관람에 동시에 더해지지 않게 한다.

에너지 화면은 사냥 소모·자연 회복·레벨업 충전·상품/아이템 충전·환급을 분리한다. 자연 회복은 늦게 계산되어 반영될 수 있으므로 `effective interval`과 `observed/committed time`을 구별한다. +100 충전 뒤 입장했다는 시간 순서만으로 그 충전이 유일한 입장 원인이었다고 확정하지 않는다.

### 12.8 경제·잔액·장비

원장의 net, 상세 사건의 gross, 특정 시점 보유량을 별도 지표로 둔다. gross는 방향·원인을 보존한 완전한 legs가 있는 거래만 계산하고 적용 거래 수/전체 알려진 거래 수를 표시한다. NET_ONLY 자료는 획득·소비 합계 대신 순증가/순감소로 표시한다.

같은 거래의 `opening + inflow - outflow = closing`을 검증한다. 불일치하면 입력 누락·원천 의미·동시 범위를 조사하고 자동 부정행위 판정을 하지 않는다. 시장 거래는 이전, 신규 생성, 수수료 소각, 예치/반환을 분리한다. 양쪽 원장이 모두 보이지 않으면 세계 전체 생성/소각 보존식은 미확인이다.

보유량은 선택한 스냅샷 모집단의 분포다. 활동 중 관측한 잔액만 있으면 활동 유저 분포이며 전체 가입자 재산 분포가 아니다. 현재 잔액으로 과거 행동 당시의 자산 구간을 대신하지 않는다. 장비 생성·장착·해체 내역과 현재 장비 스냅샷의 범위도 구별한다.

### 12.9 기술 품질·저장 비용

요청 attempt/result/timeout과 기존 확정 결과를 연결한다. 정상 조건 거부(에너지 부족, 잠금, 재료 부족)와 기술 실패(저장/코드 오류), 결과 불명, 클라이언트 응답 지연을 나눈다. 업무 재시도율과 실제 업무 성공률은 별도이다.

지연 중앙값/p95는 동일 시계·동일 구간에서 측정된 수치만 합친다. 서버 처리시간과 클라이언트 왕복 시간을 섞지 않는다. 히스토그램만 있으면 경계가 동일한 버킷을 합친 뒤 `p95 구간 상한`을 표시하며 서버별 p95 평균을 전체 p95로 쓰지 않는다.

누적 저장 snapshot은 scope/생산자/generation별 차분이다. 같은 누계를 반복 합산하지 않는다. 세대 변경·역전·기준 snapshot 부재를 표시한다. 5분 자료에서 정확한 60초 피크를 역산하지 않는다. 크레딧은 계측 모델 추정이며 플랫폼 실제 잔액·청구서와 다르다.

### 12.10 패치 비교와 과금 집단

같은 기간 길이·요일, 신규/기존·당시 레벨·콘텐츠·플레이 방식·실제 노출 버전을 비교할 수 있게 한다. `patch before/after`와 무작위 실험을 구별하고 패치로 인한 인과 효과를 자동 확정하지 않는다.

과금 집단은 `그 시점까지 확인된 게임 내 유료 지급 관측`을 기준으로 정의한다. 실결제 금액·환불 상태를 모르면 무과금/소과금/과금의 정확한 금액 구간을 만들어내지 않는다. 도입 전 이력이 없는 계정은 `과금 이력 미상`을 둔다. 나중에 구매한 사실로 이전 행동의 집단을 덮어쓰지 않는다.

최초 버전은 분자/분모·차이·분포·동일 조건 집단을 제공한다. 소수 표본 경고 기본값은 고유 사용자 30명 미만인 **표시 정책 제안**으로 두며 통계적 충분성 보장으로 설명하지 않는다. 고급 인과 추정·자동 실험 할당·유의성 랭킹은 이번 필수 기능이 아니다.

---

## 13. 화면과 질의 API의 구체 계약

### 13.1 화면 틀

상단에 자료명, 월드/환경, 기준시각, 보관 범위, 가명/운영 조사 profile, 데이터 품질을 고정 표시한다. 왼쪽 메뉴는 `개요 / 신규 여정 / 리텐션 / 콘텐츠 / 성장·에너지 / 경제 / 기술 품질 / 버전 비교 / 사용자·계정 / 데이터 관리`로 구성한다. 행동 경로는 신규 여정 안의 보조 탭으로 둔다.

상단 공통 필터는 기간, 신규/기존, 이벤트 당시 레벨, 던전·모드, 빌드/콘텐츠/밸런스 버전, 관측 품질, 허용된 과금 집단이다. 지표에 적용할 수 없는 필터는 비활성 사유를 표시한다. 사용할 수 없는데 조용히 무시하는 필터는 금지한다.

### 13.2 화면별 구현 완료 기준

| 화면 | 반드시 제공할 결과 | 상세로 내려가는 동작 |
|---|---|---|
| 개요 | 활성·신규, 첫 정산, 반복 출발, 성숙 D1/D7, 주요 실패·성장·순재화 | 카드 선택 → 해당 조건의 근거 목록 |
| 신규 여정 | 기본/편집 퍼널, 각 단계 전환율·소요시간·미관측 | 단계 미도달자 → 마지막 관측·실패·후속 행동 |
| 리텐션 | D1/3/7/14/30 코호트 표, 미성숙·공백 표시 | 셀 → 분모·반환자/미관측 사용자 |
| 행동 경로 | 주요 화면·행동 전이, 반복·막힘 후보, 경로별 사용자 수 | 경로 → 그 경로의 세션/타임라인 |
| 콘텐츠 | 시작/종결·실패·탈출·재시도, 초회/반복, 편성·부상·보상 | 던전/구간 → run 목록 → 전투·정산 근거 |
| 성장·에너지 | 레벨/승급 도달, XP 원천/반영, 충전/소모, 부상/대기/재료 차단 | 목표/차단 → 유저/대원/작업 타임라인 |
| 경제 | 자원별 gross/net/보유, source/sink, 이전·운영 보상 분리 | 자원/원인 → 거래 목록 → legs/원장 출처 |
| 기술 품질 | 조건 거부/기술 실패/불명, 지연 분포, 복구, DB 추정 비용 | 원인/버전 → 영향 유저·요청 관계 |
| 버전 비교 | A/B 관측 범위와 집단 구성·지표 차이·소수 표본 | 차이 → 동일 집단 목록/비교 조건 저장 |
| 사용자·계정 | 가명 타임라인; OWNER_INSPECTION에서 기존 계정/도메인/대원/장비/차이 | 전체 컬렉션 페이지·허용 원본 확인 |
| 데이터 관리 | 파일 무결성, 수집 범위·드롭, import/export, 계산 버전·지원 기능 | 오류 원인·재변환·보고서 저장 |

기본 카드 몇 개만 만든 뒤 “상용 분석기 구현 완료”로 종료하지 않는다. 반대로 자유 SQL 편집기·범용 피벗 엔진·화면 녹화 세션 리플레이까지 개발해 범위를 키우지도 않는다.

### 13.3 계정 조사 기능 이관

OWNER_INSPECTION에는 계정코드/원정대명 검색, 등록한 수치 필드 범위, 정렬·열 선택, 계정의 저장 영역, 대원/장비 컬렉션, 이전 스냅샷 비교, 검토 기준 저장, CSV를 유지한다. 모든 표시값에는 관측시각·자료 출처를 붙인다.

기존 자유 경로 조회는 읽기 전용 detail 표시로 유지할 수 있다. 임의 경로를 SQL 식별자로 이어 붙이지 않는다. 전 계정 필터로 쓰는 필드는 허용된 scalar path를 변환 단계에서 색인하거나, 제한된 배치 스캔으로 전체 계산하고 작업 진행을 표시한다. 수집하지 않은 필드는 지원하지 않는다고 알린다.

대원/장비 30,000개가 넘는 fixture에서 페이지 밖까지 정확히 정렬·검색·CSV가 되어야 한다. 표시 기본 100행, 최대 500행은 렌더링 한도일 뿐이다. 조사 대상 파일은 명시적으로 선택한 대상만 고정하고 기존 게임의 미리보기 명령 호환을 유지한다. 이 파일을 만드는 행위는 지급·회수 실행이 아니다.

### 13.4 제한된 필터 문법

최초 문법은 최대 20개 조건, AND 기본, 값 목록의 OR, 그룹화 최대 2개 차원으로 제한한다. 임의로 중첩되는 조건식·코드 실행·SQL 문자열은 받지 않는다.

```json
{
  "metric_id": "content_outcomes",
  "dataset_id": "loaded-package-id",
  "filters": {
    "from_utc_ms": 1790000000000,
    "to_utc_ms": 1790086400000,
    "balance_versions": ["example-balance"],
    "dungeon_ids": ["example-dungeon"],
    "level_at_event": {"min": 1, "max": 10}
  },
  "group_by": ["dungeon_id"],
  "page_size": 100,
  "cursor": null
}
```

위 값은 규격 예시이며 실제 게임 값이 아니다. 필터 key·enum·개수·수치 범위를 서버에서 검증하고 값은 SQL parameter로 바인딩한다. 정렬 열과 direction도 서버 등록부에서 선택한다. 시간 범위에 필요한 선행 사건이 있으면 계산기는 입력 context를 추가 조회하되 화면의 분모 범위는 바꾸지 않는다.

### 13.5 로컬 API 최소 목록

| API | 요청/응답 계약 |
|---|---|
| `GET /api/health` | 서비스 버전·준비 여부만. 파일 경로/사용자/토큰 없음 |
| `POST /api/dataset/open` | 사용자가 승인한 입력/업로드 ID 검증 → dataset ID 또는 import job |
| `POST /api/query` | metric ID+typed filters → 작은 결과 또는 query job ID |
| `POST /api/details` | subject/run/transaction/source 참조+cursor → 해당 범위 페이지 |
| `POST /api/jobs/status` | 자기 작업 상태·진행·오류 코드 |
| `POST /api/jobs/cancel` | 자기 계산/가져오기/반출 취소 |
| `POST /api/reports/create` | 같은 query 조건으로 전체 CSV/조건 JSON/HTML 보고서 생성 |
| `POST /api/views/save` | 유효한 필터 설정을 DB 밖에 저장 |
| `POST /api/shutdown` | 자기 viewer의 안전 종료 |

파일 업로드·완성 로컬 파일 다운로드는 고정 파일 ID 기반 보조 route로 두고 임의 OS 경로를 URL에 넣지 않는다. 일관된 error envelope에는 `code`, 한글 안내, 안전한 `request_id`를 사용한다. Python traceback·쿼리 원문·인증값·사용자 데이터가 브라우저 오류 응답에 섞이지 않게 한다.

### 13.6 페이지·취소·결과 일관성

상세 페이지는 `(occurred_at, stable_id)` keyset cursor를 사용한다. 정렬값이 같아도 행 누락/중복이 없어야 한다. cursor에는 dataset 지문·필터 지문·정렬·마지막 key를 묶고 입력 길이를 제한한다. 다른 데이터셋 cursor는 거부한다.

필터를 바꿀 때 `query_generation`을 증가시키고 오래된 응답은 화면에 적용하지 않는다. 한 번에 무거운 계산 1개, 짧은 상세 조회 2개를 기본으로 제한한다. 계산마다 SQLite connection을 분리하고 진행 handler/취소 신호를 연결한다. 취소는 실제 계산을 종료해야 하며 로딩 표시만 숨기는 것은 실패다.

CSV는 전체 결과를 서버에서 stream으로 파일에 만들고 성공 후 다운로드한다. 브라우저에는 표 페이지와 차트용 집계만 보낸다. 상위 N개 차트는 `기타`와 전체 개수를 함께 표시하고 전체 데이터를 잃지 않는다.

### 13.7 저장 뷰와 보고서

저장 뷰는 package 지문, metric version, 조건, 기준시각, 표시 설정이다. 원본이 다르면 재실행 전에 새 데이터 적용임을 알린다. HTML 보고서는 고정 결과·필터·단위·분모·품질·생성기 버전을 자체 포함한다. 원본 이벤트 전부를 숨겨 넣지 않는다.

보고서는 외부 CDN/폰트/수집 요청 없이 열린다. 사용자 문자열을 HTML로 실행하지 않는다. CSV에서 문자열로 시작하는 수식 입력을 중화하고 숫자 열의 정확한 값은 보존한다. 이미지처럼 보이는 로그 문자열도 문자로만 표시한다.

---

## 14. 로컬 서버와 파일 안전성

### 14.1 localhost도 무방비로 열지 않는다

viewer는 127.0.0.1만 listen하고 Host를 실제 로컬 주소/port와 대조한다. CORS wildcard를 쓰지 않는다. POST는 JSON content type, 동일 origin 검사, 매 실행 생성한 로컬 capability를 요구한다. 토큰 없는 외부 사이트의 폼 제출·단순 GET으로 DB 열기/CSV 생성/종료가 가능하면 안 된다.

로컬 capability는 `secrets`로 만들고 브라우저 최초 진입 URL fragment 또는 동등한 제한 전달 경로로 넣은 뒤 기록에서 제거한다. API header로만 사용하고 외부 URL·패키지·일반 로그에 남기지 않는다. 이는 PC 로컬 접근 제한이며 MSW 계정 세션 토큰을 만드는 것이 아니다. 악성 로컬 프로그램까지 이 토큰만으로 막는다고 주장하지 않는다.

정적 파일은 앱이 가진 whitelist에서만 서빙한다. Python의 기본 디렉터리 공개 기능으로 프로젝트 전체를 열지 않는다. `../`, URL 이중 인코딩, Windows 절대경로·UNC·junction/symlink 탈출을 검사한다. 지원 수신기 폴더와 비밀 설정은 정적 route 밖이다.

### 14.2 읽기 전용 SQLite

정상 분석 파일은 `mode=ro`로 열고 query-only, 확장 로드 금지, 필요한 환경의 `trusted_schema=OFF`·defensive 설정을 적용한다. 가져온 DB의 schema를 허용 테이블/열과 비교하고 임의 view/trigger/virtual table/사용자 함수를 실행하지 않는다. 분석용 SQL은 프로그램 소유이다. SQLite 공식 보안 문서도 불신 DB 입력에 대한 별도 방어를 설명한다. [W07]

`immutable=1`은 다른 프로세스가 바꿀 수 없는 검증된 닫힌 파일에만 고려한다. 현재 사용 중인 collector DB에 적용하지 않는다. `read-only이므로 손상 파일도 무조건 안전하다`고 가정하지 않는다. doctor는 실제 SQLite/Python 버전과 보안 유지 상태를 기록하고 알려진 취약 조합은 별도 승인 없이 사용하지 않는다.

가져오기 검증은 가능하면 시간·용량 제한이 있는 자기 자식 작업에서 수행한다. 자식 종료는 자기 PID와 작업 identity를 확인한 경우만 허용한다. Windows OS 수준의 완전한 메모리 sandbox를 표준 라이브러리만으로 구현했다고 주장하지 않는다.

### 14.3 ZIP·JSON 검증

ZIP 안에서는 허용 파일만 데이터로 읽는다. `..`, 절대경로, 드라이브 지정, 동일 경로 중복, 대소문자 충돌, 링크·특수 파일을 거부한다. 압축 해제 예상 크기와 실제 누적 바이트를 모두 제한하고 디스크 여유를 확인한다. 경로 검증 없이 `extractall`로 작업 폴더에 풀지 않는다.

JSON은 깊이·배열 길이·문자열·문서 크기·정수 범위·NaN/Infinity·중복 key를 검사한다. 새 이벤트에는 등록되지 않은 필드를 거부하고 금지된 개인정보 payload는 보관을 시도하지 않는다. 구형 자료의 미지원 schema는 안전한 메타데이터와 실패 개수로 남기되, 그 원문을 일반 분석으로 자동 노출하지 않는다.

반출 SQLite는 새 빈 DB에 허용 자료를 삽입해 만든다. 원본 DB를 복제한 후 민감 행만 DELETE하는 방식은 사용하지 않는다. 기본 반출에 제외된 데이터가 미사용 페이지·WAL·임시파일·오류 로그를 통해 따라 들어가지 않도록 검사한다.

### 14.4 권한 경계

collector ingest token, export token, 로컬 viewer capability는 용도가 다르며 서로 대체할 수 없다. 공개 multi-user dashboard나 외부 게임 제어 기능은 없다. 원격 노출은 기존 승인 TLS 경계 뒤의 수집/반출 API로 한정한다. `http.server`를 공개 production 서버로 무조건 권장하지 않는다는 공식 경고를 준수한다. [W02]

---

## 15. 기존 데이터·기능 이행과 롤백 설계

### 15.1 호환 우선순위

| 기존 입력 | 새 도구의 처리 | 해석 제한 |
|---|---|---|
| 기존 `liveops.sqlite` | 읽기 전용 snapshot → 새 `analytics.sqlite` 생성 | 원본 in-place migration 금지 |
| `DE_ACCOUNT_EXPORT` | 계정 snapshot/허용 도메인·컬렉션; profile별 노출 제어 | 원자 전체계정 현재 상태 아님 |
| `DE_ACCOUNT_JOURNAL` | 순변화 거래·원장 근거 | NET_ONLY, 플랫폼 승인 아님 |
| `DE_ACCOUNT_ACTIVITY` | UTC 활동일 facts | 정확한 KST 활동/세션 시각 없음 |
| `DE_LIVEOPS_HEALTH` | window/누계별 지연·오류·비용·누락 | bounded 표본, 전수 사용자가 아님 |
| `DE_ACCOUNT_EXPORT_FAILURE` | 스캔 실패/명시 제외 ledger | 성공 계정에 포함 금지 |
| 구 JSON/NDJSON/bundle/계정 조각 | 정해진 legacy adapter로 stream import | 누락 조각은 완성 문서로 승격 금지 |
| 문의·사건 전용 HTML/패킷 | 가져오기 대상 아님 | 기존 고객지원 프로그램 사용 |

정확한 업무 ID로 같은 사건임을 확인할 때만 새 사건과 구자료를 합친다. 참조가 없으면 출처별 지표로 나눠 보여주고 시간·금액 비슷함으로 합치지 않는다. 기존 건강 표본의 경제 변화와 영구 journal을 더해서 이중 합산하지 않는다.

### 15.2 단계적 전환

우선 원본 DB backup과 비교용 fixture를 만든다. 원본 `documents` 개수·내용 hash·scope·종류별 count를 고정한다. 새 receipt 테이블은 추가형 schema migration으로 도입하고 구 collector INSERT/기존 명령 호환을 테스트한다. 새 필드를 기존 7열 INSERT에 무심코 추가하여 깨뜨리지 않는다.

legacy 계산은 기존 결과와 의미를 비교한다. 다만 기존 컬렉션 상한, 현재 날짜를 사용하는 cohort 기본값, source 섞임 등 잘못된 의미를 그대로 정답으로 동결하지 않는다. 변경된 결과는 사유·fixture·지표 버전으로 설명한다.

주 진입점이 새 localhost로 전환되면 예전 JS 전체 계산 엔진을 새 화면의 fallback으로 유지하지 않는다. 테스트용 참조/구 파일 안내만 최소로 남기고, 같은 지표를 두 언어에서 계속 개발하지 않는다. 보존할 파일을 `Archive/`에 임의로 옮겨 과거 증거를 재작성하는 일도 하지 않는다.

### 15.3 게임 측 호환

새 일반 관측은 별도 flag로 끈 상태가 초기값이다. 구 수집기는 새 batch를 받지 못하므로 **수집기 지원 배포 → 로컬/게임 연결 검증 → 새 batch 활성화** 순서를 따른다. 기능을 꺼도 기존 원장·활동일·표본·문의·운영 감사는 원래 정책대로 남는다.

기존 LiveOps가 고객지원 정책의 build ID를 읽는 등의 참조가 있어도 이번에 고객지원 파일을 정리하지 않는다. 새 계측에 필요한 build/catalog 정보는 현재 공용 릴리스 정보에서 읽거나 분석 전용 작은 설정으로 제공한다. 게임 보상/밸런스 CSV를 바꾸지 않는다.

### 15.4 rollback

새 행동 flag와 새 batch 송신만 비활성화한다. 구 원장 전송·collector 구 API·문의 시스템은 계속 사용할 수 있어야 한다. collector schema는 추가형으로 유지하며 구 문서를 삭제하지 않는다. 잘못된 파생 파일은 새로 만들고 원본에서 복구한다.

고객지원 보호 경로와 기존 일반 운영 경로의 회귀가 깨졌다면 새 기능을 끄고 원인 변경만 되돌린다. 타 에이전트의 미커밋 작업이나 전체 디렉터리를 일괄 revert하지 않는다.

---

## 16. 성능·수집량·비용의 검증 범위

### 16.1 목표값과 실측값을 구별한다

아래는 최초 구현의 **시험 목표**이지 현재 성능 보장이나 SQLite의 보편적 수용량이 아니다. 측정 결과에 CPU/RAM/SSD·OS·Python/SQLite·브라우저 버전, 행 수·평균 행 폭·고유 사용자·기간·cache 여부를 기록한다.

| 시험 | 초기 목표 |
|---|---|
| 작은 정확성 | 참조 fixture 전부 정확 일치; 반올림은 출력에서만 |
| 기본 자료 | 10만 이벤트 + legacy 문서 혼합 전체 기능 검증 |
| 기준 부하 | 100만 이벤트, 1만 사용자, 30일의 명시된 분포에서 시험 |
| 일반 집계 | 준비된 facts 기준 주요 화면 p95 3초 이내 목표 |
| 개별 타임라인 | 100행 페이지 p95 1초 이내 목표 |
| 첫 화면 | 이미 변환된 파일에서 초기 요약 3초 이내 목표 |
| 취소 | 사용자 취소 후 해당 계산 중단 확인 2초 이내 목표 |
| 메모리 | 기준 부하에서 브라우저 원본 적재 없음, Python peak RSS 1GB 이내 우선 목표 |
| 더 큰 자료 | 1,000만 이벤트는 선택적 확장 시험. 미실행 시 지원 보장 금지 |

100만 행에서 인덱스·질의 계획·stream 처리가 비효율적이면 우선 그 부분을 고친다. 성능 한 번 미달했다고 DuckDB/Parquet/분산 DB를 도입하지 않는다. 원본을 잘라서 기준 부하를 통과시키지 않는다. 승인 범위를 넘는 파일은 예상 작업·디스크 요구량을 설명하고 시도/취소 경로를 둔다.

### 16.2 계산을 작게 유지하는 방법

`fetchall()`로 모든 이벤트를 가져오지 않는다. 일반 집계는 SQL, 큰 상세/CSV는 cursor 순회, 퍼널은 정렬된 관련 이벤트의 스트리밍 또는 단계별 SQL, 고유 사용자·날짜는 인덱스된 관계로 계산한다. 정확 분위값은 필요한 숫자 열을 SQL 정렬/카운트·position으로 조회한다. 누계 기반 근사 알고리즘을 몰래 도입하지 않는다.

단일 사용자의 이벤트가 매우 많은 경우에도 유저 하나를 통째로 Python list에 보관하지 않도록 online 상태만 유지한다. 무제한 사용자별 dict·거대 정규표현식·동적 SQL 조인 폭증을 피한다. SQL이 반환하는 최소 결과·실행 계획을 벤치마크 근거로 보관한다.

동시에 실행하는 query 수·cache 크기·임시 파일 크기에 상한을 둔다. timeout은 실패가 아니라 작업 미완료로 표시하고 일부 결과를 완성 통계로 내보내지 않는다. 작은 집계 cache는 dataset/metric/filter 지문으로 구분한다.

### 16.3 실제 수집량 산정

게임의 정상 ×1/×4, 하급 던전 연속 사냥, 수동 개입, 부상·자동치료, 성장·우편에서 이벤트/분·바이트/분·batch/분을 실측한다. 큐 예산보다 지속 생성률이 높으면 핵심 사건을 버려 통과시키지 않는다. 전투마다 타격 로그를 남기는 등 불필요한 상세를 제거하고 고정 구간 요약을 사용한다.

예를 들어 가정으로 활성 사용자 1,000명 × 하루 60분 × 분당 2이벤트 × 평균 500바이트라면 봉투만 하루 120,000건·약 60MB다. 실제 측정치·청구 견적이 아니며 인덱스·facts·WAL·백업·계정 snapshot은 추가다. 보관 기간과 디스크 경보를 이 실측에 맞춘다.

### 16.4 MSW 비용 인수

일반 이벤트 hook에서 추가 DataStorage 호출은 0이어야 한다. 그러나 기존 원장·활동일·표본·설정 조회·archive 읽기/삭제·운영 요청의 비용은 남는다. 분석 자료를 이미 외부 DB에서 다운로드하는 작업은 MSW 전체 계정을 다시 스캔하지 않는다.

정상 ×4의 실제 시간 60초 창마다 함수 그룹별 수요를 대조한다. 해당 그룹의 정책 범위와 다른 인스턴스/문의/운영 작업의 수요가 불명이라면 월드 전체 안정성을 PASS로 만들지 않는다. 현재 승인된 DB 크레딧 목표·기존 계측 모델을 우선하고 이번 문서에서 새로운 플랫폼 한도를 추정하지 않는다.

게임 결과·RNG stream·처치·보상·정산·ACK·저장 상태는 OFF/ON 동일해야 한다. UI 지연은 반복 시험의 잡음을 포함해 비교하고, 템포를 늦춰 전송 예산을 맞추는 방식을 금지한다. 실제 게시 계측이 없으면 host 회귀 결과와 게시 미검증을 나눠 보고한다.

---

## 17. 개인정보·보관·운영 전제조건

### 17.1 간단한 가명 식별

단일 운영자의 기존 수집 호스트에서 분석용 비밀키 하나를 생성해 OS 접근 권한으로 보호한다. `hmac`+SHA-256으로 scope와 ProfileCode를 함께 변환하여 안정된 subject_key를 만든다. 키는 설정/비밀 환경에만 두고 게임 클라이언트·반출 파일·로그에 넣지 않는다. 매 반출마다 새 키를 만들어 같은 사용자를 다른 사람으로 쪼개지 않는다.

기존 원장·계정 export에 실제 식별자가 있는 수집 DB는 제한된 운영 자료로 유지한다. ANALYTICS 패키지에는 타입별 허용 필드만 새로 구성한다. `subject_ref`뿐 아니라 `eventId=ProfileCode:day` 같은 legacy ID, map key, 중첩 참조, request/operation ID에 박힌 사용자 식별도 정리한다. 알 수 없는 raw JSON을 통째로 복사하지 않는다.

새 이벤트의 신규 수집 시점 가명화는 보호된 서버 인입에서 가능하지만 기존 문서의 동일 ID/본문 검사 계약을 깨지 않도록 원본 receipt와 변환본 식별을 분리한다. 이번 기본은 **제한된 원본 보관 + 반출 시 가명화**이며 이것이 익명성 보장이나 개인정보 처리 범위 밖이라는 뜻은 아니다.

키 버전은 metadata에 남긴다. 회전이 필요하면 기존 키를 보존한 승인된 전환으로 재생성하고 키를 잃은 자료의 사용자 연결은 복원 불가로 표시한다. 복잡한 별도 identity 서버·자체 암호화 vault·회원 권한 플랫폼은 만들지 않는다.

### 17.2 수집 최소화

채팅·문의 본문·자유 입력·이메일·IP·정밀 위치·기기 고유값·인증 헤더·비밀 토큰·웹훅 URL·결제 영수증 원문·전체 저장 payload를 일반 행동 사건에 넣지 않는다. 필요한 것은 정의된 행동 ID, 결과 코드, 당시 게임 수치와 관계 ID이다.

기존 OWNER_INSPECTION 자료는 별도 명시 반출이며 일반 대시보드 공유 파일로 내보내지 않는다. 데이터 삭제·계정 연결·보관 목적은 실제 운영 주체와 플랫폼 정책에 맞게 공개 수집 전에 확인한다. 기존 문의 동의가 새 지속적 행동 분석까지 포함한다고 가정하지 않는다. 이 계획은 법률 적합성 보증이 아니다.

### 17.3 보관 기본값

| 자료 | 제안 정책 | 실행 조건 |
|---|---|---|
| 신규 일반 행동 원본/파생 사실 | 90일 원천 조사 범위 | 운영 승인 후 적용; 기간을 UI와 manifest에 표시 |
| 선택적 상세 추적 | 7일 | 기본 비활성, 승인 시 적용 |
| 새 반출 임시파일 | 실패/미완료 후 24시간 | 자기 export 작업 폴더에만 적용 |
| 원격 완성 다운로드 사본 | 7일 | 원본 수집 DB 삭제와 별개 |
| 기존 원장·활동일·계정 export·감사 | 기존 정책 유지 | 이번 migration에서 일괄 만료시키지 않음 |
| 고객지원 자료/HTML/수신기 DB | 변경하지 않음 | 이번 cleanup 작업에서 제외 |

기간은 법정 보관기간이 아니라 초기 제안이다. 승인 전 기존 데이터를 자동 삭제하지 않는다. 새 행동 보관 정책을 적용할 때는 관련 batch 문서와 event receipt의 관계를 고려한다. 일부 사건만 만료된 batch를 원문 수정해 같은 batch ID로 저장하지 않는다. batch의 최대 발생시각과 수신/허용 지연 규칙으로 보수적으로 만료시키거나 새 archive 세그먼트로 분리한다.

만료 후 재전송 자료가 영원히 부활하지 않도록 최소 dedupe/정책 처리 receipt의 보관 범위를 정한다. 삭제된 내용은 재생성하지 않고 `POLICY_EXCLUDED`와 개수만 남길 수 있다. 개인정보 삭제 요청은 subject 관련 원본·파생·새 반출 대상 제외를 함께 처리한다. 이미 내려받은 PC 사본은 자동 회수할 수 없음을 명시한다.

일반 새 이벤트의 만료 성공이 기존 업무 원장의 외부 ACK 성공으로 둔갑해서는 안 된다. 업무 원장은 별도 기존 보관·재전송 계약을 따른다.

### 17.4 백업·장애 대응

collector의 일관된 backup을 만들고 다른 파일에서 복원한 뒤 문서 수·hash·정상 ACK 상태·분석 결과를 확인한다. 실행 중 DB 본파일만 복사하고 WAL 상태를 무시하는 백업은 금지한다. SQLite의 Online Backup API를 기본으로 사용한다. [W03][W04]

외부 수집기 ACK 뒤 게임 원장 사본이 삭제될 수 있으므로 `LOCAL_COMMITTED`는 단일 수집 호스트의 저장 commit 확인임을 명시한다. 호스트 디스크 전체 손실까지 막는 것은 별도의 승인된 백업/스토리지 내구성 영역이다. 단순화를 이유로 이 위험을 숨기거나 반대로 자체 분산 복제 시스템을 새로 만들지 않는다.

디스크 부족·쓰기 실패면 새 ACK를 성공으로 보내지 않는다. 게임 일반 행동 큐는 제한 내 재시도/유실 정책을 따르고 기존 영구 원장은 ACK 전 유지한다. 수집기 장기 미가동 때 원장 적체가 늘 수 있으므로 기존 archive 경로·최종 수신시각·오래된 미전송 자료를 표시한다. 분석 서버를 닫았다고 collector가 꺼지면 안 된다.

### 17.5 사람이 필요한 것과 에이전트가 끝낼 것

에이전트가 기존 권한으로 처리할 수 있는 코드 작성, schema migration 검증, fixture, 임시 로컬 collector, API·브라우저·패키지 시험, 실제 지원되는 게임 테스트는 직접 수행한다. 실행 명령을 사용자에게 나열하고 대신 돌리게 하지 않는다.

실제 게시 세계의 승인, 사용할 외부 호스트·HTTPS·접속 권한, 비밀키 등록 권한, 수집 고지·보관 정책 승인은 권한이 없으면 사용자/운영 주체가 제공해야 한다. 에이전트가 임의로 클라우드를 결제하거나 웹훅·토큰을 새로 만들어 기존 설정을 덮어쓰지 않는다.

외부 권한이 없다면 로컬 종단 구현과 가능한 검증을 모두 완료하고 **정확히 어떤 연결 한 가지가 빠졌는지** 보고한다. 그 상태를 실제 게시 운영 완료라고 하지 않고, 로컬 작업을 중단하고 계획만 다시 쓰는 이유로도 삼지 않는다.

---

## 18. 에이전트용 단계별 구현 순서

### P0. 현행 고정·변경 경계

AGENTS와 MSW 책임 경계, 기존 liveops 소스·테스트를 읽는다. 현재 HEAD/status, 변경 허용 파일과 §1 보호 파일 hash를 기록한다. 실제 Python/SQLite/브라우저 및 기존 Playwright 위치를 확인한다. 보호 파일의 비밀·원본 데이터 내용은 증거에 복사하지 않는다.

공식 MSW Skill/Maker 도구가 사용 가능하면 프로젝트 지시대로 먼저 사용한다. 사용할 수 없는 도구를 실행했다고 주장하지 않는다. 현재 네이티브 선언과 좁은 공식 미러/공식 문서 확인으로 계획한 hook의 가능 범위를 구분한다.

**종료 기준:** 보호 목록, 원본 호환 입력, 실제 의존성, game hook map, 시험 명령을 확인했다. 다른 작업을 되돌리거나 재설치하지 않았다.

### P1. 먼저 기존 자료가 새 프로그램에서 열리게 한다

`analytics.py doctor/serve/import`, `StartAnalytics.cmd`, 최소 읽기 전용 SQLite와 화면을 구현한다. 기존 원장·활동일·계정 snapshot의 작은 fixture를 가져와 계정/경제/활동 표를 표시한다. 이 시점부터 실제 browser test를 한 번 연결한다.

**종료 기준:** 사용자 행동은 시작파일 실행과 자료 선택뿐이다. 원본 파일이 변하지 않고 두 번 실행·다른 CWD·한글 경로·포트 충돌이 처리된다. JSON 전체를 브라우저에 적재하지 않는다.

### P2. 저장·변환·지표 계약

추가형 collector schema와 분석 facts, 이벤트/지표 등록부, legacy adapter, dedupe/충돌/정밀도/UTC-KST/as_of 규칙을 구현한다. 새 collector migration은 복사 DB에서 검증한 뒤 적용할 수 있게 만든다.

**종료 기준:** 기존 `documents`와 기존 CLI가 호환되고, 같은 입력 재변환은 같은 논리 데이터·지표를 만든다. NET_ONLY와 bounded 자료가 정확하게 표시된다.

### P3. 전체 반출과 오프라인 패키지

일관된 source snapshot, 필드 profile, `analytics.sqlite`, manifest·hash·완료 상태, whitelist 앱 ZIP을 구현한다. 로컬 export/import/verify부터 통과시킨 뒤 원격 request/status/file과 fetch를 추가한다. 게임 토큰과 반출 토큰을 분리한다.

**종료 기준:** 원본 수집 중에도 일관된 패키지가 만들어지고, 누락/변조/중단 다운로드가 검출된다. 네트워크 차단 후 압축 해제·StartAnalytics·핵심 분석이 실제 동작한다. 지원 자료/비밀이 패키지에 없다.

### P4. 한 개의 실제 게임 흐름 연결

이벤트 공통 규격·제한 큐·기존 transport의 batch 지원을 구현한다. `탐험 시작 → 정산 확정 → 계측 → collector → 패키지 → 로컬 화면` 한 흐름부터 실제 source와 연결한다. 테스트 계정/승인된 하네스만 사용하고 synthetic 집계를 실제 게임 증거라고 쓰지 않는다.

**종료 기준:** 실제 저장 확정 뒤에만 정산 사건이 생긴다. 재전송·중복 ACK·리플레이로 보상이 늘지 않고 분석도 중복되지 않는다. 일반 계측 실패가 게임 결과에 영향이 없다.

### P5. 필수 계측 확장

E01~E24의 실제 source map을 채우고 튜토리얼, 요청 시도/응답, 대원 XP, 원정대 레벨업 에너지, 부상·자동치료, 성장 작업, 실제 경제 legs를 연결한다. 업적 outbox나 고객지원 진단을 모든 일반 로그의 저장소로 쓰지 않는다.

**종료 기준:** 각 사건의 원문 함수·확정 시점·필드·중복 키·실행 증거가 있다. 직접 저장 경로도 확인한다. 구현할 수 없는 기기/원천 정보는 정확히 미지원으로 남기고 필수 게임 흐름을 우회하지 않는다.

### P6. 필수 분석 화면 완성

§12 지표와 §13 화면을 순서대로 구현한다. 공통 필터·분모/품질·목록/타임라인·CSV·저장 조건을 같은 엔진으로 연결한다. SQL 결과만 표시하는 UI를 유지한다. 기존 계정 상세·컬렉션·비교 기능을 누락하지 않는다.

**종료 기준:** 모든 필수 지표에 독립 expected fixture와 실제 브라우저 조작이 연결된다. 화면의 계산 정의와 실제 질의가 일치한다. 자료가 없는 카드가 가짜 숫자로 채워지지 않는다.

### P7. 성능·보안·고객지원 비영향

10만/100만 행 시험, 취소, 동시에 자료 반출/수집, 비정상 DB/ZIP/JSON, scope·token·Origin·Host·경로 공격 시험을 실행한다. 지원 원본 hash와 기존 관련 회귀를 대조하고 보호 경로를 건드리지 않은 것을 확인한다.

**종료 기준:** 벤치마크 범위가 명확하고 보호 기능 회귀가 없다. 실제 GUI 테스트 없이 API PASS만으로 UI 완료를 선언하지 않는다. 성능을 위해 입력 일부를 생략하지 않는다.

### P8. 게임·게시 적용 검증

기존 저장·정산·우편·성장·운영 감사·고객지원 경로의 관련 회귀와 ×4 OFF/ON 비교를 수행한다. 승인이 있는 실제 게시 endpoint에서 scope 인증·수집·ACK·반출·PC 분석을 확인한다. 플랫폼 자체 서버 생명주기를 재구현하지 않는다.

**종료 기준:** 로컬/게임/게시 검증을 구분한 증거가 남고, 외부 권한 미제공 항목은 미검증으로 표시한다. 게시 배포나 실제 사용자 대상 수집 활성화는 필요한 승인 경계를 지킨다.

### P9. 전달·문서·마무리

실제 실행 패키지, 샘플 fixture 패키지, 한 페이지 사용설명, 테스트 명령/결과, 미검증 외부 조건, rollback 절차를 정리한다. 변경된 일반 LiveOps README·아키텍처·관련 게임 기획 설명만 갱신한다. 고객지원 문서의 사건 분석 절은 변경하지 않는다.

**종료 기준:** 다른 에이전트가 새 환경에서 문서를 읽고 재실행할 수 있고 사용자는 분석기 내부 구현을 조립하지 않아도 된다. 깃 커밋은 별도 명시 허가가 없는 한 하지 않는다.

### 최소 게임 측 파일 분해

신규 game 모듈은 원칙적으로 `LiveOps/Application/LiveOpsAnalyticsLogic.mlua`(등록 검사·관측 문맥·제한 큐), 필요 시 `LiveOps/UI/LiveOpsAnalyticsClientLogic.mlua`(UI/활동창), 기존 `LiveOpsTransportStorageLogic`의 배치 확장으로 시작한다. 배포 규칙상 필요한 RPC bridge/요청률 catalog와 실제 업무 hook만 추가한다. 큐가 커져 책임 분리가 필요할 때만 별도 파일을 만든다.

새 `.mlua`의 Maker 등록·메타데이터 처리는 프로젝트의 현재 authoring 계약을 따른다. `.codeblock`을 임의로 손작성하거나 native 정의를 고치지 않는다. 도구상 등록/빌드 검증이 불가능하면 파일 존재를 Maker 빌드 성공으로 보고하지 않는다.

---

## 19. 자동 검증의 실행 방식

### 19.1 한 실행 진입점

`verify_analytics.py`는 표준 라이브러리 unittest, 임시 SQLite·HTTP, 패키지 재열기, 계산 expected 결과를 묶는 개발용 진입점이다. UI 시험은 기존 Node/Playwright를 호출하는 선택 suite로 분리하되 최종 UI 검증 상태는 반드시 보고한다.

```text
python tools/msw/liveops/verify_analytics.py --suite core
python tools/msw/liveops/verify_analytics.py --suite migration
python tools/msw/liveops/verify_analytics.py --suite package
python tools/msw/liveops/verify_analytics.py --suite performance --events 1000000
python tools/msw/liveops/verify_analytics.py --suite browser
python tools/msw/liveops/verify_analytics.py --suite all
```

모두 **새로 구현할 실행 계약**이다. 기존 시험 `test_collector.py`, `analysis.test.cjs`, `browser_test.cjs`, `tools/msw/tests/storage/liveops_durable_regression.py`를 필요한 호환/이행 회귀로 사용한다. 존재하는 시험과 실행 명령을 다시 확인하고 과거 실행 결과를 재사용하지 않는다.

### 19.2 독립 예상값

작은 fixture는 검증된 목록과 수식으로 `expected.json`을 작성한다. 프로덕션 metric 함수를 호출해 expected를 생성하고 같은 함수를 비교하는 방식은 금지한다. fixture generator는 테스트 입력만 만들며 게임 state·게임 CSV·기존 증거를 바꾸지 않는다.

메트릭 engine 시험은 합성 데이터라는 표시를 한다. 실제 game hook 시험은 현재 원문 메서드와 정상 저장 경로를 실행해야 한다. 거짓 OK를 반환하는 stub으로 저장 확정·XP·에너지 검증을 대체하지 않는다.

### 19.3 실제 브라우저 시험

기존 Playwright/Edge 시험을 재사용해 launcher 또는 실제 로컬 서버를 시작하고 데이터 선택, 필터 변경, 그래프/표, 상세, CSV 다운로드, 오류 표시, 취소, 종료를 조작한다. pageerror·외부 network request·잘못된 DOM 삽입을 기록한다. API만 호출하거나 HTML에 버튼 ID가 있다는 확인은 브라우저 시험이 아니다.

프로젝트에 있는 개발용 browser automation을 먼저 사용한다. 없으면 에이전트가 승인 범위 안에서 시험 환경만 준비하고 런타임 패키지에는 넣지 않는다. 사용할 수 없으면 `BROWSER_UNVERIFIED`로 보고하고 가능한 나머지 검증을 끝낸다. “브라우저 테스트가 필요 없다”고 완료 기준을 낮추지 않는다.

### 19.4 장애 주입

로컬 수집기 응답 유실, 디스크 쓰기 실패, 잘못된 ACK ID, 인증 실패, batch 충돌, 늦은 도착, queue overflow, 프로세스 종료, 파일 다운로드 중단을 재현한다. 성공 여부뿐 아니라 원본 보존·재시도 ID·완료 상태·오류 분류를 검사한다.

외부 Discord/게시 API에 실제 대량 요청을 보내는 부하 시험은 하지 않는다. 로컬 fake endpoint는 HTTP 계약 시험이며 실제 게시 연결 성공으로 보고하지 않는다. 지원 수신기 원본 DB를 테스트 DB로 사용하지 않는다.

### 19.5 증거와 결과 형식

각 실행은 명령, cwd, 코드/입력/schema/metric hash, 시작/종료, exit code, 시험 수, 출력 파일, 실패/skip 사유를 기록한다. `PASS / FAIL / UNVERIFIED / NOT_APPLICABLE`을 사용하고 skip을 PASS로 더하지 않는다.

증거 디렉터리 제안은 `Docs/Operations/ReviewEvidence/2026-09-22/analytics-unified-v2/<run-id>/`다. 실제 생성 시 중복 없는 새 run ID를 사용한다. 실제 계정 정보·토큰·원본 문의를 넣지 않는다. 동시 작업으로 원문이 바뀌면 영향을 받는 시험만 다시 평가하며 타 작업을 되돌리지 않는다.

---

## 20. 인수 시험표

다음 T01~T64는 필수 범위와 조건부 외부 검증을 함께 추적한다. 단순 파일 존재 검사가 아니라 입력·실행·예상 결과를 실제 대조한다. 환경/권한이 없는 게시 시험은 미검증으로 남기되 로컬 필수 시험을 생략하는 이유로 사용하지 않는다.

| ID | 시험 | 기대 결과 |
|---|---|---|
| T01 | 실행 환경/패키지 의존성 | 지원 Python+브라우저만으로 실행, pip/npm/Rust/외부 설치 요구 없음 |
| T02 | CWD·한글·공백·다른 드라이브 | 자기 경로 기반 실행 및 데이터 읽기 정상 |
| T03 | 포트 점유·두 번 실행 | 다른 프로그램 종료 없이 준비된 자기 주소 열기 |
| T04 | 종료/탭 이탈/작업 중 종료 | 자기 작업만 정리, collector·지원 receiver 유지 |
| T05 | 신규/구 SQLite 읽기 | 원본 hash 불변, 자동 원본 migration 없음 |
| T06 | legacy JSON/NDJSON/조각 | 끝까지 읽음; 누락 조각은 미완료, 숨은 50MB 제한 없음 |
| T07 | 원본 schema 호환 | 기존 7열 문서와 legacy ingest/CLI 모두 정상 |
| T08 | 반복 변환·취소 재실행 | canonical facts 동일, partial을 READY로 열지 않음 |
| T09 | 신규 batch 정상 수용 | 문서·receipt 원자 commit 후 정확한 ACK |
| T10 | ACK 유실·동일 batch 재시도 | 저장/분석 중복 0, 최초 ACK 결과 재사용 |
| T11 | 다른 batch 속 동일 event | event 중복 제거, raw 수용과 canonical count 분리 |
| T12 | 동일 ID 다른 본문 | 충돌 거부, 원본 덮어쓰기 없음 |
| T13 | batch 한 사건 invalid | 신규 batch 전체 거부, 일부 성공 ACK 없음 |
| T14 | legacy bundle 부분 저장 | 재전송 시 이미 저장된 것 중복 없이 회복 |
| T15 | 디스크/DB 쓰기 실패 | ACK 성공 금지, retryable 오류, 원본 보존 |
| T16 | 인증·world/environment | 잘못된 token/scope 거부, Maker/게시 혼합 없음 |
| T17 | 실제 hook 등록부 | 필수 이벤트마다 함수·경계·출처·재현 있음 |
| T18 | 관측 예외·flag OFF/ON | 게임 결과·RNG·저장·rollback 동일 |
| T19 | 튜토리얼 직접 저장/중복 | STALE_IGNORED·같은 grant를 새 완료로 세지 않음 |
| T20 | 정산 성공/불명/재시도 | 저장 확정 뒤 한 번, UNKNOWN 성공 합산 금지 |
| T21 | ×1/×2/×4 재생 | 동일 전투/처치/보상 중복 관측 0 |
| T22 | 대원 XP 원천·적용 | 실제 원천·분배·상한·성장 결과와 관측 대조 |
| T23 | 원정대 다중 레벨·에너지 | 실제 충전량/상한/소모/다음 입장 연결 |
| T24 | 부상·자동치료·작업 대기 | 요청/거부/실패/수령/완료가능 시각 구별 |
| T25 | gross와 net | +100/-30/net+70 구별; 누락 gross 미상 |
| T26 | 원장과 gross 연결 | 업무 문맥 혼합 없음, 원장/GUID 추측 연결 없음 |
| T27 | 이전·수수료·운영 보상 | 생성/소각/유저 간 이동·운영 조치 분리 |
| T28 | core/detail 큐 포화 | 제한 유지, 원인별 드롭, 핵심 누락 숨김 없음 |
| T29 | HTTP 느림/잘못된 ACK | 한 inflight, 정확 ID, 같은 batch 재시도·backoff |
| T30 | 클라이언트 위조·스팸 | 인증 유저 덮어쓰기, 허위 서버 사건/금액 거부 |
| T31 | 활동창 겹침·재접속 | 합집합과 상태 우선순위 적용, 시간 중복 0 |
| T32 | 서버 종료 미전송 | RAM 손실 가능/최종 counter 한계 표시, 세션 잠금 신설 없음 |
| T33 | 퍼널 순서·시간창·run | 단계 수·분모·다른 run·중복 결과 정확 |
| T34 | D1/3/7/14/30 성숙 | as_of 고정, 미래 칸 N/A, 실제 생성일만 |
| T35 | KST 자정/legacy UTC | 신구 날짜 분리, 자정값을 행동시각으로 쓰지 않음 |
| T36 | 오래된 패키지 재실행 | PC 현재 날짜와 무관하게 같은 지표 |
| T37 | 콘텐츠 시작/종결 분모 | 성공률 두 종류와 미종결/취소/불명 구별 |
| T38 | 성장 미도달/기존 고레벨 | 미도달 제외 왜곡 없음, 최초 도달 시각 추측 없음 |
| T39 | 지연 histogram·저장 누계 | p95 평균 금지, 세대별 차분, 부재 기준 미상 |
| T40 | 당시 상태/패치/과금 | 나중 상태로 과거 집단 덮어쓰기 없음 |
| T41 | 일관된 전체 패키지 | snapshot 기준 count·hash·완료 marker 일치 |
| T42 | 반출 중 새/늦은 이벤트 | 고정 스냅샷 밖 자료는 다음 패키지, 기존 파일 불변 |
| T43 | 누락·변조·잘린 ZIP/DB | 정상 패키지 표시 금지, 명확한 오류 |
| T44 | ANALYTICS/OWNER_INSPECTION | profile별 필드/권한 정확, 보호 자료 유출 0 |
| T45 | 원격 token·작업 권한 | ingest token으로 export/파일 읽기 금지 |
| T46 | 다운로드 중단/Range 재개 | 같은 파일 identity에만 재개, 최종 hash 검증 |
| T47 | 인터넷 차단 실행 | 이미 받은 패키지의 화면·필터·상세·보고서 정상 |
| T48 | 수집 DB backup/복원 | 독립 파일에서 검증·같은 논리 자료 재생성 |
| T49 | 실제 UI 입력/필터/상세 | 페이지 조작 후 예상 DOM·숫자·품질 표시 확인 |
| T50 | 페이지 밖 필터·전체 CSV | 30,000 초과 컬렉션 포함 전체 정렬/검색/출력 |
| T51 | 오래된 응답·취소 | 최신 query만 화면 적용, SQL 실제 중단 |
| T52 | 저장 뷰/HTML 보고서 | 조건·지문·기준점·품질 보존, 외부 요청 없음 |
| T53 | SQL/Host/Origin/CSRF | 임의 SQL·외부 사이트 요청·Host 변조 거부 |
| T54 | 경로/ZIP/파일 공격 | 경로 탈출·압축 폭탄·외부 파일 서빙·임의 앱 실행 차단 |
| T55 | JSON/HTML/CSV 공격·정수 | 안전한 텍스트 출력·수식 중화·정밀도 오류 검출 |
| T56 | 파생/원천 계층 중복 | 같은 사건 여러 출처를 중복 지표로 합산하지 않음 |
| T57 | 10만/100만 부하 | 전체 계산, 고정 한도·진행·취소, 실측 성능 기록 |
| T58 | 지원 보호 파일/설정 | 코드 hash 대조·기존 지원 회귀, 이번 작업 변경 0 |
| T59 | 기존 저장·원장·우편·운영 회귀 | 원자성·영수증·감사·archive 계약 보존 |
| T60 | ×4 실제 비용 대조 | 같은 템포·함수 그룹·다른 부하 포함, 미확인 범위 별도 |
| T61 | 보관/삭제·재전송 | 승인된 새 자료만, legacy/지원 무단 삭제 없음 |
| T62 | flag rollback·구버전 호환 | 신규 수집 OFF 뒤 기존 게임·수집·지원 정상 |
| T63 | 승인된 게시 종단 | 실제 게임→HTTPS→DB→ZIP→PC, 없으면 미검증 |
| T64 | 독립 인수 대조 | 변경/입력/실행 버전 일치, skip·예시·과거 PASS 오인 없음 |

---

## 21. 계산 검증용 참조 fixture

이 절의 값은 **합성 분석 테스트**다. 현재 유저 수·게임 밸런스·게시 성능을 뜻하지 않는다. 실제 게임 통합 검증은 현재 source와 승인된 테스트 계정으로 별도 실행한다. 모든 날짜와 as_of는 fixture에 고정한다.

| ID | 입력 | 기대값·주의 |
|---|---|---|
| F01 첫 여정 | 같은 시각 신규 100명, 조작 가능 100, 첫 출발 90, 그중 첫 정산 80, 그중 두 번째 별도 출발 60. 정산 10건 재전송 | 처음 대비 출발90%, 정산80%, 두 번째60%; 직전 대비 정산80/90, 두 번째60/80. 중복 추가0 |
| F02 퍼널 순서 | A는 생성→출발→정산, B는 출발보다 먼저 나타난 무관 정산, C는 시간창 뒤 정산, D는 출발 사건 누락 | 연결 조건 맞는 A만 전환. B/C/D의 선행 단계를 조작하여 만들지 않음 |
| F03 리텐션 | A~D는 2026-09-20 KST 생성; 9/21 A/C 활동. E는9/22생성, F는생성일미상. as_of=2026-09-22 12:00 KST | 9/20코호트 D1=2/4, D3미성숙, E D1미성숙, F 가입코호트제외. 10월에 열어도 동일 |
| F04 UTC/KST | 2026-09-20 14:59 UTC와15:01 UTC의 두 사건, legacy dayUtc의 자정값 | 신규는 KST9/20과9/21로 분리. legacy 자정값은 실제 KST 활동시각으로 사용 금지 |
| F05 콘텐츠 | 네 run 중 성공2, 실패1, 진행중1 | 종결 성공률2/3, 시작기준2/4, 진행중은 실패 아님. 같은 run replay10회도 도전4 |
| F06 경제 gross | opening100, inflow100, outflow30, closing170. 별도 net-only 원장+70 | 연결된 경우 gross100/30, net70 한 번. net-only만 있으면 gross미상 |
| F07 시장 이전 | 구매자-100, 판매자+95, 수수료5, 검증된 같은 transfer | 세계 생성0, 소각5. 양쪽중 하나누락이면 전체보존식미확인 |
| F08 에너지 | TEST_NO_CAP 정책에서 시작5, 레벨업+100, 입장-20 | 종료85. 게임의 실제 상한 정책 증거로 사용하지 않음 |
| F09 XP/성장 | fixture의 명시적 분배규칙에서 원천120, 반영100, cap미반영20; 목표레벨 도달자2/전체4 | XP전후대조 일치, 도달자시간과 미도달2를 함께 표시 |
| F10 저장 불명 | 서버UNKNOWN, client성공, 나중 기존 확정근거 도착 | 근거전 서버확정0; 확인후1. client반응은 별도 표시 |
| F11 누계/활동창 | 같은세대 누계10→15→18, 새세대0→4. 활동창[0,60], 중복[0,60], 연속[60,120] | 기준10이 있는 후속증가8+새세대4=12. 초기10은범위밖. 활동길이120이지180아님 |
| F12 scope/지연 | 같은 event_id가 다른 world/env에 등장; 옛날발생 사건이 snapshot 뒤 도착 | scope별별개, 늦은사건은 다음패키지에서만 반영 |
| F13 계정 컬렉션 | 31,005개 아이템, 최댓값이 마지막 입력행, 필터대상7개가 최초30,000밖 | 상위정렬 최댓값표시, 필터7, 전체CSV31,005; 페이지기준 계산금지 |
| F14 실패/보안 | 잘린ZIP, 같은ID다른본문, script문자열, CSV수식, 금지필드, 큰정수 | 오류검출/안전문자표시/정확정수. 실패입력을 정상자료로 강제 변환금지 |

F01의 첫 정산 이후 관련 소비 단계까지 표시할 때는 그 입력과 기대 인원도 별도로 명시한다. 소비 데이터가 없는 F01에서 임의 전환율을 만들어내지 않는다. F03은 해당 기간의 모집단·관측이 완전하다고 **fixture에 선언한 경우**의 기대값이며 실제 로그가 완전하다는 주장이 아니다.

벤치마크 generator는 지정 seed로 입력 분포만 만든다. 단순 수식으로 독립 expected count를 계산하고 실제 SQL 결과와 대조한다. raw/legacy/facts를 함께 넣은 혼합 fixture로 이중 합산이 없는지 검사한다.

---

## 22. 최종 완료 판정과 전달물

### 22.1 완료 상태를 세 부분으로 보고한다

| 상태 | 뜻 | 요구되는 증거 |
|---|---|---|
| `LOCAL_TOOL_VERIFIED` | 자료 import·분석·반출·실제 브라우저·보안·기준 부하 검증 완료 | 로컬 core/package/browser/performance 결과와 실제 실행 패키지 |
| `GAME_INTEGRATION_VERIFIED` | 실제 source hook·저장/RNG 비영향·×4 관련 회귀 완료 | 원본 메서드/정상 게임 경로 시험, 관련 전체 회귀·비용 대조 |
| `PUBLISHED_PIPELINE_VERIFIED` | 승인된 게시 게임의 실제 수집·다운로드까지 확인 | 실제 HTTPS·인증·저장 ACK·반출·PC 재열기 증거 |

세 상태는 관련 필수 조건이 충족되어야만 부여한다. 예를 들어 실제 브라우저 시험이 없으면 LOCAL_TOOL_VERIFIED가 아니며, 합성 fixture만 통과했다면 GAME_INTEGRATION_VERIFIED가 아니다. 외부 호스트가 없어 세 번째 상태가 미확인인 것은 숨기지 않되, 첫 두 단계의 가능한 구현·검증을 끝내는 것과 구별한다.

전체 기능 완료 보고에는 필수 화면과 E01~E24의 구현/검증 상태를 별도 표로 넣는다. 특정 기기정보처럼 플랫폼이 제공하지 않는 선택 필드는 N/A일 수 있다. 필수 정산·성장·경제·활동 경로를 “미지원이라서 합격”으로 바꾸지 않는다.

### 22.2 사용자가 받는 최종 전달물

실제 프로그램 코드와 실행파일 스크립트, 승인된 형식의 실제 분석 패키지 하나, **SYNTHETIC_TEST_ONLY**가 표시된 데모 패키지 하나, 한 페이지 한국어 사용설명, 이벤트/지표/source map, 인수 결과와 미확인 조건 목록을 제공한다.

보고서에는 변경 파일과 보호 파일 비영향, 기존 코드 재사용 지점, 의존성 목록, 명령·시험 수·exit code, 실제 데이터 범위·해시, 실패/미검증 항목, 되돌리는 방법을 적는다. “에이전트가 알아서 했으니 대략 완료”가 아니라 실행 가능한 결과를 확인할 수 있어야 한다.

### 22.3 절대로 완료로 인정하지 않는 것

계획서 재작성만 완료, source 수집기만 완료, fixture 숫자만 넣은 가짜 UI, API 테스트만으로 UI 정상 주장, 고객지원 폴더 교체, 원본 DB의 파괴적 migration, 핵심 사건 조용한 sampling, 30,000행 또는 첫 페이지만 전체로 표시, 원장/건강표본/새 사건 합산, 현재 날짜에 따라 바뀌는 과거 리텐션, 출처 없는 과금/플레이시간/이탈 사유, 실제 게시 검증 없이 상시 수집 완료 주장을 금지한다.

### 22.4 복잡도가 늘어나려 할 때의 판단

새 의존성 없이 동일 결과를 얻을 수 있으면 기존 스택을 사용한다. 불편한 성능 문제는 먼저 schema·인덱스·질의·stream·UI 페이지 경계에서 해결한다. 새 플랫폼 도입이 필요하다는 주장은 현재 workload와 실패 근거를 별도 보고해야 하며 이번 기본 구현을 중단하는 구실로 쓰지 않는다.

사용자에게 필요한 일은 필요한 권한·정책 결정과 최종 사용 검수로 최소화한다. 에이전트가 할 수 있는 설치 확인·fixture 생성·시험 실행·오류 수정·재시험·문서 갱신을 사용자에게 넘기지 않는다.

---

## 부록 A. 새 AI 구현 세션에 전달할 실행 프롬프트

다음 지시와 이 문서를 함께 전달한다. 프롬프트는 **미래 구현 세션용**이며 현재 계획 작성 작업에서 이미 구현했다는 의미가 아니다.

```text
C:\DungeonExplorers의 일반 LiveOps 수집·분석 도구를 실제로 통합 구현하고 검증해라.
첨부 DungeonExplorers_LiveOps_Analytics_Unified_Simple_Plan_v2_20260922.md를
처음부터 끝까지 실행 계약으로 적용해라. 계획서만 다시 작성하거나 source 수집기로 끝내지 마라.

최신 사용자 결정:
1. 고객지원/버그 사건 분석기는 기존 구조대로 그대로 둔다.
   문의→Discord→PC receiver→사건 HTML, SupportExports, StartSupportExports.cmd,
   tools/msw/support_case_*.py, RootDesk/MyDesk/Support/** 및 liveops 안의 문의 설치
   스크립트·토큰·웹훅·자동 시작·보관 DB를 수정/이동/삭제/재설치하지 마라.
2. 그 외 일반 collector·HTML 운영 분석기·신규 행동/성장/경제 분석을 기존
   tools/msw/liveops 안에서 통합한다. 같은 역할의 수집기를 하나 더 만들지 마라.
3. Python 표준 라이브러리 + SQLite + HTML/CSS/JS만 런타임으로 사용한다.
   Tauri/Electron/DuckDB/Parquet/Wasm/Docker/Flask/FastAPI/pandas/numpy/새 DB서버/
   npm 런타임/새 SaaS를 도입하지 마라. 기존 Node/Playwright는 개발 검증에만 사용 가능하다.
4. StartAnalytics.cmd 한 번 실행→로컬 Python 서버→기본 브라우저 자동 열기가 기본이다.
   SQL/Python이 전체 자료를 계산하고 브라우저에는 집계·페이지 결과만 보낸다.
   분석 때 인터넷·토큰·추가 설치는 필요 없어야 한다. 검증된 Python 전제는 명확히 한다.
5. 기존 collector.py의 documents/alerts/구 API/구 CLI와 일반 원장·활동일·표본을
   보존하고 추가형으로 확장한다. 기존 DB를 먼저 복사하여 변환·검증한다.
6. 일관된 분석 ZIP에는 analytics.sqlite+manifest+실행 앱을 넣는다.
   전체=보관된 적격 scope의 전체이며 미수집 과거/유실 RAM/문의 원문까지 있다는 뜻이 아니다.
   원격 다운로드도 최소 fetch 도구로 지원하되 ingest와 export 권한을 분리한다.
7. 기존 opsjournal/지급 영수증/운영 감사/게임 저장 원자성은 유지한다.
   gross는 별도 확정 후 관측이며 새 영구 원장을 만들지 않는다. 누락은 NET_ONLY로 표시한다.
8. 튜토리얼·탐험/정산·대원 XP·원정대 레벨업 에너지+100 실제 적용·부상/치료·
   성장 작업·경제·기술 품질·버전 비교·사용자 타임라인·기존 계정 상세를 구현한다.
   원래 게임의 보상/성장 규칙·RNG·×4 속도를 분석에 맞춰 바꾸지 마라.
9. 합성 fixture는 계산 검증에만 쓴다. 실제 게임 hook은 원본 메서드·정상 저장 경로로 검증한다.
   원본 증거·게임 CSV·정책·테스트 기대값을 억지로 바꿔 PASS를 만들지 마라.
10. API+HTML 정적 검사를 실제 UI 검증으로 취급하지 마라. 기존 browser_test를 확장하여
    실제 브라우저 입력·필터·상세·CSV·취소·오프라인 실행을 확인해라.

진행 순서:
- 현재 AGENTS.md, MSW_Responsibility_Boundary.md와 계획서의 P0~P9를 따른다.
- HEAD/status/대상 hash와 보호 경로를 기록하고 동시 작업을 보존한다.
- 기존 자료를 새 StartAnalytics로 여는 작은 종단부터 만든다.
- 같은 계약으로 전체 반출→실제 게임 계측→필수 화면→부하/보안/회귀까지 이어간다.
- verify_analytics.py와 T01~T64 및 F01~F14의 명시적 검증 증거를 남긴다.
- 코드를 고치면 관련 일반 LiveOps 문서를 같이 갱신하되 고객지원 문서는 건드리지 않는다.
- 깃 커밋은 하지 마라. 장기 테스트/자식 프로세스는 자기 작업 것만 관리한다.

권한이나 외부 호스트가 없을 때:
가능한 로컬 구현·시험을 전부 끝내고 필요한 외부 권한/값만 한 번에 정리한다.
임의 유료 호스팅 구매·배포·게시·비밀 설정 덮어쓰기·실사용자 수집 활성화는 하지 마라.
LOCAL_TOOL_VERIFIED, GAME_INTEGRATION_VERIFIED, PUBLISHED_PIPELINE_VERIFIED를
각각 증거로 판정하고 FAIL/UNVERIFIED/skip을 PASS로 섞지 마라.
완료 보고에는 실행 가능한 패키지, 변경 파일, 보호 범위, 실제 시험 결과, 미확인 조건을 포함해라.
```

---

## 부록 B. 실제 소스 근거와 확인 범위

소스 행 번호는 작성 시 관측 위치이며 이후 다른 작업으로 달라질 수 있다. 아래 목록은 코드 존재/의미의 근거이다. **게시 가동·모든 경로 회귀·성능 합격을 증명하는 실행 기록은 아니다.**

| ID | 실제 근거 | 이번 계획에 반영한 사실 |
|---|---|---|
| S00 | `git rev-parse HEAD`, `git status --short`; `python -c`로 sys.version/sqlite3.sqlite_version/backup/progress_handler 확인 | HEAD `81da504c7e499596b5e5660f2467eaa3243ead9f`; 다른 dirty 작업 존재; Python3.13.14/SQLite3.50.4 실제 확인 |
| S01 | `tools/msw/liveops/collector.py:32–100,120–175,234–322` | 기존 DB7열/알림, scoped 중복, 순차 bundle, ACK, NDJSON/CLI, loopback 서비스 |
| S02 | `tools/msw/liveops/index.html:1–25`; `app.js:1–58` | 기존 계정·컬렉션·운영·콘텐츠·경제 화면; 현재 파일 import/브라우저 계산 |
| S03 | `tools/msw/liveops/analysis.js:7–80,119–177,179–227` | 전체문자열/수용예산·컬렉션상한, 기본지표, UTC 코호트, Date.now 기본값, targets 준비만 |
| S04 | `tools/msw/liveops/browser_test.cjs:1–52` | Playwright/Edge 기반 실제 기존 UI 조작 시험 코드 존재 |
| S05 | `RootDesk/MyDesk/LiveOps/Application/LiveOpsObservationLogic.mlua:25–113,117–188,223–325` | bounded 표본/순변화/누적저장지표,5분저장/30일만료/외부수신재시도 |
| S06 | `RootDesk/MyDesk/LiveOps/Storage/LiveOpsJournalStorageLogic.mlua:5–77,81–172` | 실제 순변화 원장,원자쓰기,외부ACK뒤삭제,온라인순회 |
| S07 | `RootDesk/MyDesk/LiveOps/Storage/LiveOpsActivityStorageLogic.mlua:5–39` | UTC day marker, atUtcMs=일시작값,실제행동시각아님 |
| S08 | `RootDesk/MyDesk/LiveOps/Storage/LiveOpsTransportStorageLogic.mlua:5–44` | 서버설정캐시,HTTPS/Bearer,두route,응답본문/exactID ACK |
| S09 | `RootDesk/MyDesk/Shared/Persistence/PersistenceUnitOfWorkLogic.mlua:11–43,70–110` | source snapshot,저장후관측,receipt분기,실패rollback |
| S10 | `RootDesk/MyDesk/Tutorial/Application/TutorialProgressSupportLogic.mlua:4–64` | UoW외직접저장,최초grant,STALE_IGNORED |
| S11 | 심볼 검색: `Exploration/Application/ExplorationSettlementApplicationLogic.mlua:177,248,267,400,420,441,482,507`; `Settlement/SettlementRewardSupportLogic.mlua:278–306`; `Facility/Application/GrowthApplicationLogic.mlua:127–176,259–400`; `Player/PlayerResourceSupportLogic.mlua:419–560` | 정산/성장/XP/에너지의 후속 원문 확인 접점. 이번에 모든 호출사슬을 끝까지 감사한 것으로 취급하지 않음 |
| S12 | `Docs/Operations/MSW_Responsibility_Boundary.md:1–36` | MSW 접속/수명 책임 유지,UserLeave동기저장,불명저장차단·업무원자성 유지 |
| S13 | `tools/msw/liveops/README.md:1–69` | 기존 호스트/반출/원장/활동/표본/회귀 계약,문의설치파일동거 |
| S14 | 기존 대화에서 확인한 `SupportExports/README.md:1–19`, `Docs/Operations/Support_Inquiries.md:150–167` | 별도 Discord/receiver/사건HTML 흐름. 이번 사용자 지시에 따라 통합 제외 |

프로젝트의 네이티브 `.d.mlua`와 공식 미러의 상세 정책은 실제 게임 구현 단계에서 필요한 심볼만 재확인한다. 새 기능을 만들기 위해 전체 Docs·과거 증거를 무제한 수집하는 작업으로 확대하지 않는다.

---

## 부록 C. 공식 기술 근거

아래는 2026-09-22 온라인 확인에 사용한 1차 문서이다. 문서의 최신 설명과 실제 설치된 Python3.13/SQLite 환경에 제공되는 기능은 구분한다. 본문에 적힌 큐 크기·성능·보관 기간·화면 제한은 문서의 플랫폼 보장이 아니라 **이 계획의 시험/운용 제안**이다.

| ID | 공식 문서 | 적용 범위 |
|---|---|---|
| W01 | Python `sqlite3`: https://docs.python.org/3/library/sqlite3.html | 내장 DB 접근,parameter binding,backup/progress 기능. 설치 환경에서 실제 지원 재확인 |
| W02 | Python `http.server`: https://docs.python.org/3/library/http.server.html | production 비권장/기본 보안 한계. 공개 직접 노출 금지와 좁은 로컬 UI 설계 근거 |
| W03 | SQLite Online Backup: https://www.sqlite.org/backup.html | 일관된 실행 중 백업 API |
| W04 | SQLite WAL: https://www.sqlite.org/wal.html | WAL 파일과 읽기/쓰기 상태 고려. 단순 DB본파일 복사로 백업 확정 금지 |
| W05 | MSW HttpService: https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/HttpService | 공식 포털 접근 확인. 이번 온라인 응답만으로 최신 상세 한도/할당 범위 확정 불가 |
| W06 | MSW DataStorage 사용량 제한: https://maplestoryworlds-creators.nexon.com/ko/docs/?postId=1045 | 공식 페이지 접근 확인. 실제 상세 정책·게시 적용은 별도 검증 |
| W07 | SQLite Security: https://www.sqlite.org/security.html | 불신 DB/SQL 입력 방어,실행 환경 보안·제한·신뢰 schema 분리 |

---

## 부록 D. v1에서 바뀐 결정만 요약

| 이전 방향 | 이번 v2 결정 |
|---|---|
| HTML 파일을 직접 열어 전체 분석,별도 대용량 엔진 | StartAnalytics→로컬 Python/SQLite **한 계산 엔진** |
| DuckDB/Parquet/Wasm/Tauri 후보 | 이번 구현에서 제외 |
| 원천조각+facts+indexes 파일 묶음 | `analytics.sqlite` 한 개에 허용 원문+facts; manifest와 앱만 추가 |
| 범용 관리 사이트/복잡한 역할체계 | 기존 수집 호스트+좁은 export token/고정scope+간단fetch |
| gross를 원장확장에 영구기록하는 후보 | 기존원장 변경 없이 확정후관측,NET_ONLY 손실표시 |
| 문의HTML의 UX·패키징 재사용 가능 | 문의 사건 시스템은 **코드·데이터·설정까지 변경 금지** |
| 큰 규모 엔진/증분 병합도 필수 범위 | 실제100만행기준검증,전체패키지우선,큰규모/증분은별도 |
| 여러 구현/계산경로 유지 | 기존자산이관,Python/SQL 지표 권위 하나 |
| API·정적검사로 UI 확인 가능하다는 앞선 설명 | 실제브라우저조작을 UI완료 조건으로 고정 |

**최종 목표는 ‘새 분석 플랫폼 도입’이 아니라, 기존 일반 LiveOps를 한 번 실행해 실제 운영 질문을 조사할 수 있는 단순한 도구로 완성하는 것이다. 고객지원 사건 분석기는 그 옆에서 기존 방식 그대로 유지한다.**
