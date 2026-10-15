# DungeonExplorers 배포·복구 런북

출시 저장 보호의 현재 구현·세션 잠금 복구·백업 대조·지원 롤백 기준은 [Live_Release_Hardening.md](Live_Release_Hardening.md)를 함께 따른다. `account-session:v1`과 초기화 선출 카운터를 정상 접속 중 삭제하거나 초기화하지 않는다.

## Operations 문서 안내

이 폴더에는 반복해서 사용하는 지침과 아직 검증해야 할 항목만 둔다. 날짜별 작업 보고·완료 기록·원본 수집 내역은 [Archive 색인](../../Archive/README.md#2026-09-11-operations-정리)에서 찾는다. 기록의 보관은 미결 과제의 완료 판정이 아니다.

| 문서 | 용도 |
|---|---|
| [Release_Runbook.md](Release_Runbook.md) | 배포·복구 순서, 완료 판정과 문서 보관 규칙 |
| [Private_Release_Verification.md](Private_Release_Verification.md) | 게시 환경·다중 사용자·실결제 검증과 미결 항목 |
| [Runtime_UI_Verification.md](Runtime_UI_Verification.md) | Navigate 진입, 화면 소유권·비동기 완료 확인 |
| [Maker_Runtime_Performance.md](Maker_Runtime_Performance.md) | 성능 계측 절차와 과거 측정 해석 시 주의점 |
| [Any_Parameter_Migration.md](Any_Parameter_Migration.md) | 파라미터 타입 변경의 필수 사전 확인 |

기획·데이터 계약은 GDD와 부록, 구조 규칙은 Architecture_Guide, 최신 감사 수치·구조 미결은 Architecture_Audit_Report가 소유한다. 운영 지침 대신 새 날짜별 보고서를 이 폴더에 계속 추가하지 않는다.

## 작업 완료와 검사 범위

2026-10-07 사용자 결정: 라이브 출시 후에는 변경 범위에 필요한 검사만 선택한다. 전체 테스트·감사를 모든 작업의 일률적인 필수 단계로 두지 않는다. 문서·캐시·연구 산출물 정리에는 테스트를 요구하지 않으며, 사용자가 실행을 금지한 세션에서는 실행하지 않는다.

- 저장·재화·인증 같은 공통 경로 변경은 live 보호 묶음과 직접 영향을 받는 기능을 선택한다. live는 15개 파일의 주요 보호이며 모든 기능의 출시 검증을 뜻하지 않는다.
- 일반 기능 변경은 해당 suite 또는 파일/사례만 선택한다. 같은 검사를 개별 실행·suite·종합 감사로 중복 실행하지 않는다.
- 구조 예산·역할 목록·도구 감사는 관련 구조/생성기 변경 또는 명시적인 전체 점검에서만 실행한다. 기존 미해결 부채는 기록을 재사용하고 모든 수정마다 재측정하지 않는다.
- 실제 새 데이터 유실·중복 지급/차감·권한 우회·진행 불능 회귀는 병합·배포 전에 해결한다. 기존 구조 부채의 존재만으로 매 작업에 전체 감사와 과거 실패 재현을 강제하지 않는다.
- 저장 형식 변경은 구버전 읽기·저장 후 재로드·진행 중 작업/영수증 보존을 확인한다. 확인하지 못한 DB 호환성을 업데이트 준비 완료로 보고하지 않는다.
- 호스트 검사와 Maker/게시 환경 검증은 구분한다. 엔진 파일을 바꾼 기능의 실제 작동을 주장하려면 허용된 Maker 경로의 실행 증거가 필요하다. 실행하지 않은 범위는 미검증으로 남긴다.

실행 정책과 명령의 정본은 [검사 안내](../../tools/msw/tests/README.md)다. 인자 없는 실행기는 안내만 표시한다. 전체 호스트 감사는 audit_release.cjs --code-only, 원래 전체 프로필은 --full로 명시한다. gate_report.cjs는 저장한 JSON만 읽으며 감사나 테스트를 시작하지 않는다.

정적 감사는 mLua 컴파일이 아니다. 시그니처·반환형·애노테이션 및 네이티브 실행 성공을 정적 결과만으로 주장하지 않는다.
### 게이트 초록불을 완료로 읽지 마라

이 프로젝트에서 실제로 세 번 사고가 났다. 원문 기록은
[`Archive/Architecture_Remaining_Work_Plan_20260728.md`](../../Archive/Architecture_Remaining_Work_Plan_20260728.md) §0.2에 있다.

| 사고 유형 | 무엇이 통과했는가 | 무엇이 깨졌는가 |
|---|---|---|
| 애노테이션 유실 | 빌드 에러 0 + `ok=true` + 게이트 지표 **개선** | `@Logic`이 사라져 싱글턴이 런타임 nil. Play 로그의 READY 마커 부재로만 검출됨 |
| 선언 데이터 덮어쓰기 | `ok=true failures=0`, Play 정상 | `class_roles.csv` 역할 85건이 이름 추론으로 되돌아가 5커밋 성과 소실. `ROLE_DEPENDENCY`가 **경고**였기 때문에 게이트가 안 잡음 |
| 지시서 숫자 그대로 옮김 | — | 지시서의 "216"은 오집계였고 실측은 151이었다 |
| 생애 종료 teardown 재사용 | 빌드 에러 0 + `ok=true` + 런타임 Error 0 | `ResetSession`이 `OnEndPlay`를 호출해 14개 UI의 버튼 구독이 전량 해제. 입력 프로브로만 검출됨 |

여기서 나오는 **불변 규칙 3개**:

1. `audit_release.cjs`는 **mLua를 컴파일하지 않는다.** 텍스트 스캔이다. 시그니처·반환형 불일치와
   애노테이션 유실은 Maker 빌드/Play 로그에서만 보인다.
2. **경고 지표는 회귀 방어가 아니다.** 변경과 관련된 경고의 영향과 미해결 여부를 기록한다.
   관련 없는 과거 지표를 매 커밋 다시 측정하지 않는다.
3. **과거 숫자를 현재 실측으로 쓰지 않는다.** 새 측정이 필요한 판단에서만 해당 범위를 측정한다.

### 실제 MSW 경로 검증을 수행할 때

엔진 파일을 변경했고 Maker 실행이 허용된 작업에서 적용한다. 호스트 검사는 위의 변경 범위 기준으로 선택하며, 이 절이 전체 감사의 상시 실행을 요구하지 않는다.

```text
1) 선택한 호스트 검사의 결과와 범위 기록 (이번 작업에 필요한 경우)
2) Maker Stop → Refresh Workspace
3) maker_logs(kind="build")                → Error 0
4) Maker Play
5) maker_logs(kind="normal")               → Error 0 + PROJECT_READY + 변경 경로 실행·상태 증거
```

- 5번을 `clear_logs`로 비우고 프로브만 읽는 것은 충족이 아니다.
- 전체 감사를 선택했고 기존 실패가 있다면 기존 부채와 새 회귀를 구분한다.
- 실행하지 않고 "통과했다"고 쓰면 그 보고는 무효다.
- 문서·캐시·연구 산출물 정리에는 이 Maker 절차를 적용하지 않는다. 실행하지 않은 경로는 미실행으로 기록한다.

#### 파라미터 타입을 바꾼 커밋은 빌드 Error 델타를 측정한다

`any` → 구체 타입 전환은 **게이트로 판정할 수 없다**(게이트는 Maker 빌드를 돌리지 않는다).
위 1단위에 다음을 **추가**한다:

```text
0-a) git stash → Refresh → maker_logs(kind="build")  → HEAD 기준 Error 수를 기록
0-b) git stash pop → Refresh → maker_logs(kind="build") → 재측정 후 두 수를 비교
```

"Error 0"만 확인하면 부족하다 — **HEAD에 이미 있던 에러**를 내 변경 탓으로 오판하는 사고가
실제로 있었다(`Archive/…_20260728.md` §24의 `LEA 1103` ×4). 판정은 **절대값이 아니라 델타**다.
타입별 가능·불가 판정은 `Docs/Architecture_Guide.md` §9.4를 본다.

### 작업 환경과 증거 수집

- 호스트 Codex는 로컬 파일·PowerShell·Git·Node 도구를 사용한다. 도구 경계는 루트 `AGENTS.md`가 정본이다.
- 과거 특정 터미널의 출력 재사용 문제에 썼던 `.builder-work/run.cjs`·고정 `out.txt`는 현재 환경의 필수 실행 경로가 아니다. 명령·종료 코드·현재 출력 파일을 함께 확인한다. 결과 파일을 쓰는 명령과 그 파일 읽기는 순서대로 실행한다.
- `.builder-work/`는 Git에서 제외된 검증 작업 폴더다. 로그는 실행별 이름과 대상 커밋을 기록하고 한국어 출력의 UTF-8 인코딩을 확인한다.
- `maker_logs`는 실제 연결 도구의 스키마로 호출하고 build/normal을 구분한다. 과거의 로그 수나 지원되지 않는 필터를 고정 가정하지 않으며, 기존 로그를 지워 실패 증거를 감추지 않는다.
- 비동기 전환은 짧은 대기와 로그 재조회로 완료를 확인한다. `maker_mouse_input`의 가상 wait 액션이나 UI 버튼 좌표 추정을 사용하지 않는다. UI는 [Navigate 검증 규칙](Runtime_UI_Verification.md)을 따른다.
- 문서만 변경했다면 Maker 실행은 면제한다. 엔진 파일을 바꾼 경우 Stop → Refresh → build → Play → normal → Stop의 실제 호출을 기록한다.

## 배포 전 고정 순서

1. Maker Edit mode에서 workspace refresh
2. Build Error/Warning 0 확인 (작업 전/후 개수를 숫자로 기록)
3. 신규 계정, 이전 버전 계정, 손상 payload, 중복 action, 재접속 계정 순서로 load
4. 수동 배치 준비/START_COMBAT/확정 전투 재접속·ACK, 신규 자동 RUNNING/행동별 저장/수동 인계/완료 정산·복구와 취소 거절, 기존 비-live 자동 작업의 계산·수령·취소 호환, settlement, character deadline job, snapshot match를 각각 실행
5. 변경 영향에 맞춰 선택한 호스트 검사 결과 기록. 전체 정적 점검을 명시적으로 수행할 때의 명령: `node tools/msw/audit_release.cjs --code-only`, `node tools/msw/inventory/architecture_inventory.cjs --summary`, `node tools/msw/inventory/hardcode_inventory.cjs`
   `audit_release.cjs`가 내부에서 실행하는 회귀·감사 스크립트는 선택한 전체 프로필에서 실행한다. 목록의 정본은 `tools/msw/lib/audit_release_rules.cjs`의 `regressionScripts`이며, 실측 목록은 실행 결과의 `gateScripts.wired`에서 확인한다. 여기에는 UI 전반 QA뿐 아니라 모든 버튼의 조상 CanvasGroup과 모션 알파 대상을 검사하는 `audit_ui_motion_input.cjs`도 포함된다.
   `tools/msw` 루트의 게이트 진입점이 이 목록에도 유예 목록에도 없으면 `GATE_SCRIPT_UNWIRED`로 실패한다 — 새 감사 스크립트를 추가하고 배선을 잊는 것을 게이트가 막는다. `deferredGateScripts`는 현재 비어 있다.
6. 서버 변경 경로의 실행·상태 증거와 payload/Credit 측정 기록
7. Play stop 후 Timer/Event MemoryLeak 0 확인

### 공용 프레젠테이션 실행 증거

기본 부팅의 `PROJECT_READY`와 오류·실패 로그를 확인한 뒤, 변경한 화면의 `TRANSITION_DONE`·OWNER 및 데이터 로드 결과를 확인한다. 단순 클래스 등록·바인딩·렌더 성공은 `DiagnosticLogLogic` 채널로 기본 출력이 제한되므로 모든 모듈의 READY를 상시 요구하지 않는다.

전환·배지·플랫폼 에셋·BGM·온보딩에는 다음 준비 마커도 존재한다. 숫자는 해당 카탈로그의 현재 결과를 확인하고 과거 행 수를 합격 조건으로 고정하지 않는다.

| 대상 | 확인 로그 |
|---|---|
| 전환 | `DE-UI TRANSITION_READY routes=...` |
| 기본 모션 | `DE-UI MOTION_READY presets=SCREEN_ENTER,POP_IN,PRESS,PORTRAIT` |
| 배지 | `DE-UI BADGE_READY definitions=...` |
| 플랫폼 자산 | `DE-ASSET VARIANT_READY entries=...` |
| BGM | `DE-AUDIO BGM_READY states=...` |
| 온보딩 | `DE-TUTORIAL READY flows=...` |

진단이 필요하면 해당 실행 공간에서 `DiagnosticLogLogic.ConfigureServer/ConfigureClient`로 대상 채널만 켜고, 검증 뒤 기본 설정으로 복구한다. 화면 소유권 실패·저장 실패를 상세 채널에 숨기지 않는다.

온보딩을 처음부터 재검증할 때는 Maker·라이브 모두 운영자 메뉴의 계정 초기화에서 자기 계정에 TUTORIAL 범위를 적용한 뒤 재접속한다. 캐릭터와 다른 진행은 보존한 채 `Resources.tutorialState`(진행·지급 세대·확인한 첫 진입 카드)를 초기화한다. 첫 탐험 업적 보상까지 다시 받으려면 PROGRESS·CURRENCY·INVENTORY·ROSTER 범위를 함께 초기화해야 하며, 그때만 수령 기록·자격이 다시 열린다. 성공 증거는 재접속 뒤 `GRANT_OK`(아이템 없는 시작 확인), `STEP ... step=ENTER_EXPEDITION` 순서다. Maker 전용 `tutorialreset` 명령은 2026-10-10에 폐기되어 이제 `COMMAND_NOT_ALLOWED`로 거부된다. TUTORIAL만 초기화해 보유 스킬석이 없으면(이전에 장착해 대원 스킬이 됨) 스킬석 선택·장착 단계는 `STONE_LESSON_SKIPPED`로 건너뛰고, 1번 스카우트 슬롯에 진행 중이거나 수령 대기 중인 작업이 있으면 스카우트 보내기 단계도 건너뛴다. 시간가속기(유료·무료 합계)가 하나도 없으면 즉시완료 단계도 `SCOUT_LESSON_SKIPPED`로 건너뛴다. 첫 탐험 업적 보상의 무료 시간가속기는 업적을 다시 열어야(위 범위 함께 초기화) 다시 받으므로, TUTORIAL만 초기화한 계정은 시간가속기를 따로 보유해야 즉시완료 단계를 볼 수 있다(2026-10-11 Maker 확인: 보유 2개면 단계 표시). 롤백 주의: 2026-10-10 이전 빌드로 되돌리면 `SEND_FIRST_SCOUT`·`FINISH_FIRST_SCOUT` 단계에 저장된 유저는 구 카탈로그에 그 단계가 없어 온보딩이 표시되지 않은 채 멈춘다. 2026-10-11 이전 빌드로 되돌리면 `SKILL_SYNERGY`·`EXPLAIN_RECRUIT`에 저장된 유저가 같은 상태가 된다(구 서버는 이 단계 저장을 `TUTORIAL_STEP_INVALID`로 거부한다). 저장 데이터는 보존되며 신버전 재배포 시 그 단계부터 이어진다.

리그 진행권을 즉시 충전하여 원정대 리그 루프를 반복 검증할 때는 운영자 콘솔에서 `leagueticket` (또는 수량을 지정하여 `leagueticket 10`)을 입력하고 실행한다. 이 명령은 출시 환경에서 차단되며, 차원 결정 소모 없이 지정한 수량(기본 10장)만큼 진행권을 원자적으로 충전하고 당일 충전 횟수를 0으로 리셋하여 즉시 새 경기를 진행할 수 있게 한다. 성공 증거는 `DE-LEAGUE TICKET_RECHARGE_COMMAND before=... after=...` 로그다.

스카우트 1회 결과를 닫고 본부로 복귀하는 회귀 검증에서는 다른 화면을 한 번 더 열지 않아도 `CurrentScreen=PRODUCT_HOME` 상태에서 `DE-TUTORIAL STEP ... step=ENTER_EXPEDITION target=HQ.MANUAL_BUTTON`이 이어져야 한다. navigation 완료 뒤 화면 root나 target 준비가 늦으면 `TutorialFlowLogic`이 0.2초 간격으로 같은 단계를 재확인하며, 이 재확인은 진행 상태를 추가로 advance하지 않는다. 같은 시점에 본부 HUD의 generic `Load`가 이전 `RETURN_HOME`을 반환하면 `DE-TUTORIAL LOAD_STALE_IGNORED reason=STEP incoming=RETURN_HOME current=ENTER_EXPEDITION`이 남고, 2초 뒤에도 active step과 overlay가 `ENTER_EXPEDITION`으로 유지되어야 한다.

운영 관리에서 콘솔로 진입할 때는 이미 성공한 관리자 권한을 재사용하므로 콘솔 입력 화면이 즉시 보여야 한다. `OPEN_OPERATOR_COMMAND` 소유권인데 `OperatorCommandConsoleUILogic.ScreenRoot.Enable == false`인 빈 화면은 정상 상태가 아니다. 직접 진입의 추가 권한 확인이 실패하면 `CLOSE_OVERLAY`로 직전 운영 관리 화면을 복원한다.

화면 진입 검증은 `Navigate()` 직후 값을 읽지 않는다. normal 로그의
`DE-UI TRANSITION_DONE action=<ACTION> layer=<LAYER> screen=<SCREEN>`을 기다린 뒤 소유권을
판정한다. 세부 절차는 `Docs/Operations/Runtime_UI_Verification.md` §0.1을 따른다.

## 정상 부팅과 명시 QA

`PROJECT_READY`는 Catalog·registry·콘텐츠 검증 완료다. 서버 부팅에서 전체 시뮬레이션 fixture를 자동 실행하지 않는다. Maker Server에서 `_TestingFixtureRunnerLogic:RunReadinessDiagnostics()`를 명시 호출하고 `READINESS_DIAGNOSTICS_BEGIN trigger=EXPLICIT`, 하위 fixture 결과 및 완료 로그를 보존한다. 모든 `maker_execute_script` 뒤 normal 로그를 확인한다. 정상 부팅 시간과 QA 수행 시간은 분리한다.

`audit_release.cjs`의 하위 검사 목록은 `gateScripts.wired`가 정본이다. 보안·UI·최적화와 저장·요청 수명 회귀는 프로젝트 루트에서 `node tools/msw/tests/run_architecture_review.cjs --suite <선택한기능> --lua-deps <lupa 설치 경로>`로 묶어 실행한다. 기존 로컬 의존성 경로를 확인하고 사용하며 `.builder-work/ui-review-deps`는 한 환경의 예시다. 별도 실행은 `python tools/msw/security_hardening_regression.py`와 `python tools/msw/optimization_regression.py --lua-deps <lupa 설치 경로>`를 사용한다. Python 환경에 Lupa가 없다면 분리된 가상환경에 `tools/msw/security_test_requirements.txt`의 의존성을 설치한다.

이 호스트 검사는 실제 mLua 본문에 엔진·저장 서비스 대역을 연결한다. MSW 타입 검사·RPC 직렬화·컴포넌트 프록시와 실제 저장·결제를 증명하지 않는다. 명령·대상 커밋·추가 변경 유무·의존성 경로·종료 코드와 결과를 함께 보존하고, Maker·Private Release는 각자의 검증 절차로 확인한다.

저장 이관의 Maker 합성 검증은 `_PersistenceEvolutionFixtureLogic:Run()`과 `RunBootstrapFailureCases(owner)`를 사용한다. 후자는 테스트 계정의 gate와 payload를 잠시 변경한 뒤 복구하므로 격리된 검증 계정에서만 수행한다. 실제 결제·계정 저장 API 성공을 뜻하지 않으며, 각 호출 뒤 normal 로그의 scenario와 DONE, 원본 상태 복구를 확인한다. 실행 계획의 사용자 입력·계정 소유권은 현재 fixture 계약을 확인해 준비한다.

## 저장 장애

- 부분 성공이면 성공 key를 재기록하지 않고 dirty generation을 유지한다.
- schema가 없거나 손상된 payload는 기본값으로 덮어쓰지 않고 save를 차단한다.
- settlement는 operation ID로 마지막 미완료 단계부터 재개한다.
- 신규 자동 탐험은 시작 시 작은 `EPHEMERAL_RUN_V1` 헤더만 durable하게 저장하고 진행은 Player Entity RAM이 권위다. `AUTO_STEP`은 RAM에서 행동별로 진행하며 DataStorage 진행 저장을 하지 않는다. 미확인 전투는 같은 기록을 재생·확인한 뒤 진행하며, 종료·모든 전투 확인 후 `CLAIMABLE` 정산은 RAM 런타임 결과만 사용한다. 화면 이탈·접속 종료 중에는 진행하지 않는다. 기존 비-live 작업의 일괄 계산·정산 재개와 스카우트·치료·승급의 deadline 작업을 구분한다.
- 접속 종료 시 ACTIVE 판은 0보상·입장비 미환불로 정리하고 재접속에서 복구하지 않는다. 로그인 시 남은 `liveCheckpoint` 등 pre-ephemeral 저장본과 non-ephemeral AUTO_EXPLORATION job은 `LEGACY_RUN_DISCARD`로 폐기하며 관련 lock을 해제한다(보상 없음). 같은 접속의 자동→수동 인계(리그 포함)는 기존 Run과 잠금을 인계하며 인계 응답 유실은 `AUTO_LOAD`로 복구한다. 이미 terminal인 정산만 draft로 fence해 재개한다.
- 큰 자동 정산의 `auto-snapshot:*` 값은 schemaVersion=3 manifest일 수 있다. `AutoSnapshotRetentionLogic.LoadArchive/DeleteArchive` 경로를 사용해 상세를 복원·정리한다. 청크 삭제 실패 시 manifest를 보존하여 다시 정리할 수 있게 한다. 비정상 종료 후 참조 없는 임시 레코드의 자동 청소는 미구현이며, 저장 키 접두사만 보고 진행 중 기록을 일괄 삭제하지 않는다. 키·형식은 [저장 명세](../GDD_Appendices/02_DB_Table_Spec.md#탐험-전투-재생과-분할-체크포인트)를 따른다.
- 이전 UserId 저장은 첫 로그인에서 ProfileCode 저장소로 복사하고 원본은 자동 삭제하지 않는다.
- 로그인 write 예산은 bootstrap 1회 + 선택적 run-lock reconcile 1회, dirty autosave는 batch 1회다.
  clean login/timer tick의 0회 write는 정상이다. `DE-TEST STORAGE_WRITE_BUDGET_OK cases=7`과 실제
  `LOGIN_WRITE_BUDGET ... ok=true`를 함께 확인하며, fixture 검증을 위해 DataStorage를 추가 호출하지 않는다.

### 원자 저장·결제 오류 대응

- 저장 여부가 불확실한 오류·누락 ACK·예외에서는 `BlockUnsafeSaves`로 저장 gate가 닫힌 상태를 유지한다. 게시 월드는 재접속 후 저장소를 다시 읽고 영구 영수증을 대조한다. 메모리 롤백본을 임의 저장하거나 영수증을 삭제해 재지급하지 않는다.
- `RunAccountOperation`이 RPC·정기 지급·구매 콜백을 직렬화한다. 종료 시 `Closing`으로 신규 작업을 차단하고 `FlushOnLeave`가 최대 30초 대기 후 남은 dirty 집합을 다시 저장한다. 시간 초과·실패를 무시하지 않는다. 이 경계는 한 서버 세션 내부이며 강제 종료·서버 간 배타권의 보장은 아니다.
- 과거 `LEGACY_PARTIAL` 결제 누계는 확인 가능한 영수증 합계다. 실제 과금 총액으로 단정하거나 `COMPLETE`로 덮지 않는다. 누락 증거는 플랫폼 결제 기록과 별도로 대사한다. 전체 수집은 `PaidCrystalV1:*` 키와 고정 legacy 보관분을 함께 대상으로 하며 자동 내보내기·리셋·환급 도구는 미구현이다.
- 필드·보존·이관 순서는 [부록 02 §4.3~4.7](../GDD_Appendices/02_DB_Table_Spec.md#43-영구-결제-증거와-저장-확장), 실결제·응답 유실 시험은 [Private Release 매트릭스](Private_Release_Verification.md)를 따른다.

### 이적시장 미완료 거래 복구

- UI의 실패 응답만으로 환불하지 않는다. 로컬 `DEBITED` 금융 의도와 전역 operation의 매물·금액·소유권 지문, COMMITTED/COMPENSATED 결정을 대조한다. 판단이 불확실하면 미완료 상태를 유지하고 로그인/시장/우편 복구 경로로 재확인한다.
- 전역 결정을 확인하고 로컬 결과를 저장한 뒤 ACK한다. 미확정 입찰·ACK 전 기록·환불 영수증·방출 outbox는 일반 이력 정리 대상에서 제외한다. 로컬 저장이 확인되지 않은 방출은 활성화하지 않고, 다른 계정의 예약을 임의 정리하지 않는다. 방출은 실제 대원 제거를 확인해야 보상/outbox를 쓰며 공용 lastActionId를 방출 중복 증거로 사용하지 않는다.
- 용량 부족을 해결하려고 미완료 거래·미수령 권리·영수증을 삭제하지 않는다. CAS head는 일반 49,968 bytes·복구 50,000 bytes 한도를 지키며 큰 논리 상태는 `MARKET_PARTS_1` 불변 조각으로 저장한다. 최초 전환 원본 v1 백업은 남기고, 조각 누락·손상·부분 저장을 빈 시장으로 덮지 않는다. 분할 후 롤백에도 새 reader를 유지해야 한다. 원본 백업은 복구 조사용이며 이후 성립한 거래를 버리고 과거 상태로 되덮지 않는다. 장애 조사에서는 새 변경 요청을 제한하고 저장 증거를 대조하되 원문 개인 식별자·전체 저장 JSON을 콘솔에 남기지 않는다.
- 새 입찰 의도는 대상 `listingVersion`을 비교하며 다른 매물·우편의 전역 revision 증가만으로 보상하지 않는다. 해당 필드가 없는 구형 의도는 종전 `marketVersion` 비교를 유지한다. 경쟁 입찰 환불은 우편 수령으로만 새 지급하고, 이미 지급된 영수증은 공유 ACK만 복구한다. 일괄 환불은 기존 Resources 바이트 한도 안에서 묶음별 저장/ACK하며 뒤 묶음이 실패해도 앞선 지급을 되돌리지 않는다. 확정 CAS 충돌의 미게시 새 조각은 회수하지만 불확실 결과·재사용 조각·원본 백업은 보존한다. 삭제 실패 경고 `UNPUBLISHED_PARTS_PENDING`는 거래 결과와 별도로 조사한다.
- 미공개 방출은 타 유저의 REFRESH도 저장된 PendingJobs outbox로 복구한다. 최초 공개에서만 publishedAtUtcMs/7일 만료를 설정하고 구형 공개 매물은 그대로 둔다. 부분 staging 실패의 확인된 성공 키는 회수하되 성공 여부가 불명확한 키는 보존한다. Resources 완료 입찰 이력은 바이트 기준도 적용하고 신규 차감은 warnBytes 안에서만 시작한다. 운영자 MARKET 초기화가 미완료 입찰 정산 실패 시 보류되는지도 확인한다.
- 첫 전역 key의 동시 초기화, 서로 다른 서버의 CAS, 저장/ACK 전후 중단은 게시 환경에서 검증해야 한다. 호스트 대역의 성공을 실제 `UpdateAndWait` 동작 확정으로 쓰지 않는다. [저장 계약](../GDD_Appendices/02_DB_Table_Spec.md)과 [복구 상태 전이](../StateMachine_Matrix.md)를 함께 확인한다.

## 챔피언십·연맹 장애

- 추가 리뷰(2026-10-02): 시즌 전체의 최근 20개 제한이 다른 참가자의 최신 리플레이를 제거하던 문제를 25개 결과로 재현했다. `ChampionsMatchDomainLogic.PruneReplayBundles`는 실제 참가자별 최신 참조를 보호하고 남은 이력만 정리한다. 공동 viewer·AI·기존 인덱스 복구·저장 후 신규 환경 재로드를 포함해 전용 회귀 17건 통과. Maker 입력 `tools/msw/fixtures/champions_replay_retention_server.lua`로 `VERIFY_REPLAY_RETENTION owners=25 latestPreserved=25 legacyIndexRepaired=true metadataOnly=true`를 확인했다. 이 입력은 독립 메타데이터만 사용하며 실제 시즌·아카이브·계정을 수정하지 않는다. 검사 구간 실행 오류 0, 빌드 오류 0·경고 72건이다. 기존 리플레이 회귀 1건도 통과했다. 게시 다중 계정 검증은 여전히 별도다.
- 코드 리뷰 보완: 조회 실패가 시즌 초기화 카운터를 먼저 소비하던 순서를 수정했다. 알림 기반 조회의 응답 유실과 등록/대기열/편성 응답 시간 초과도 자동 조회로 재확인한다. 명령은 자동 재전송하지 않으며 늦은 응답은 폐기한다. Maker UI 입력 `tools/msw/fixtures/champions_shared_refresh_client.lua`는 실제 명령을 보내지 않고 클라이언트 응답 대기 상태만 주입해 중복 차단·시간 초과 후 읽기 전용 복구를 확인한다. `OPEN_CHAMPIONS` 전환과 첫 조회가 끝난 뒤 실행한다.
- 리뷰 후 검증(2026-10-02): 최초 조회 장애와 idle 화면의 조회 응답 유실을 수정 전 실패로 재현했다. 수정 뒤 전용 회귀 13건·UI 컨텍스트 회귀 5건 통과. Maker에서 `VERIFY_ACK_TIMEOUT duplicateBlocked=true commandRetired=true readOnly=true` 뒤 실제 GetSeason 응답으로 `VERIFY_ACK_RECOVERED needsRefresh=false uncertain=false pending=nil`을 확인했다. 네이티브 시즌 생성·중복/오래된 쓰기 거절 검사도 다시 통과했고 검사 키를 정리했다. 변경 경로 실행 오류 0·빌드 오류 0이며 기존 경고는 75건이다. 게시 다중 계정 검증과 전체 출시 감사의 미통과 항목은 별도로 남는다.

- **릴리즈 최대 플레이어 수는 1명**으로 설정한다. 챔피언십 6인 매칭은 공용 DataStorage의 경기 단위이며 같은 인스턴스 입장을 요구하지 않는다.
- `ChampionsSeasonPartStorageLogic`은 `DE_CHAMPIONS_INIT_V1`을 시즌 문서 최초 생성에만 사용한다. `SEASON_INITIALIZATION_PENDING/UNCONFIRMED`이면 실제 manifest 존재와 초기화 요청 완료 여부를 먼저 확인한다. 불확실한 Set이 남아 있는 상태에서 카운터를 삭제·재설정하지 않는다. 계정 세션 잠금이나 서버 수명 관리로 확대하지 않는다.
- 회귀: `python tools/msw/tests/league/champions_cross_instance_regression.py`. Maker 네이티브 저장 확인: `tools/msw/fixtures/champions_shared_storage_server.lua`를 `server_main`에서 실행하고 `VERIFY_NATIVE_SHARED` 및 정리 로그를 확인한다. 이 입력은 Maker에서만 고유한 검사 키를 사용한다.
- 게시 확인: 최대 인원 1로 접속한 서로 다른 계정의 대기열 합류·동일 경기 ID·편성 제출·자동 결과 갱신·재접속 리플레이를 확인한다. 호스트의 분리 Lua 환경·Maker 단일 인스턴스 검증을 실제 다중 게시 인스턴스 검증으로 보고하지 않는다.
- 검증 기록(2026-10-02): 전용 회귀 9건 통과. 네이티브 저장소를 대역으로 둔 분리 Lua 환경 6개에서 실제 작성된 매칭·제출·CAS 충돌 재적용·3라운드 종료·신규 환경의 리플레이 조회를 실행했다. 전투 계산 자체는 결정론적 대역이다. 기존 챔피언십 규칙 4건·리플레이 1건도 통과했다. Maker는 `GetAndWait`의 `0 + nil` 부재 반환, 최초 생성·중복 생성 거절·오래된 CAS 거절과 검사 키 정리를 확인했다. `OPEN_CHAMPIONS` 전환 완료 뒤 서비스 이벤트 수신→클라이언트 재조회 경로를 확인했다. 빌드 오류 0이며 실제 게시된 다중 인스턴스 전달·다중 계정 확인은 남아 있다. 전체 출시 감사는 구조 한도·미등록 기존 클래스·전투·UI QA 실패로 미통과다.

- 진행 중 Run과 등록 snapshot의 ruleVersion은 변경하지 않는다.
- snapshot pool 장애는 개인 13개 도메인 저장을 롤백하거나 수정하지 않는다.
- 연맹 보상은 사용자별 claim을 독립 재시도하며 전역 ACID/exactly-once를 주장하지 않는다.
- ranking은 정확한 순위 보상 대신 확정된 score 구간 보상을 사용한다.

## 보안·개인정보

- RPC는 sender, PlayerComponent.UserId, ProfileCode ownership, state, version, action ID를 검증한다.
- client에는 private UserId, DataStorage key, seed, 미발견 정보, 전체 장비 내부값을 보내지 않는다.
- 로그에 ProfileCode, token, 전체 save JSON을 남기지 않는다.
- 모든 Server RPC의 선언 Logic과 `RequestRateLimitData.logicName`을 대조한다. `SetServerFunctionRateLimitForLogic`의 함수별 제한과 총량 제한을 Room당 한 번 등록하고 계정별 로컬 token bucket도 같은 정책을 적용한다. Component 대상 등록으로 대체하지 않는다.

## 예산

값은 참고용이다. 판단·변경의 정본은 아래 **소유 데이터셋·키 또는 명시한 구현 경계**다. 코드의 저장·복구 한도를 밸런스 CSV 값으로 간주하지 않는다.

| 항목 | 소유 데이터셋·키 | 현재 값 | 성격 |
|---|---|---:|---|
| 전투 replay cue 상한 | `CombatRuntimeRuleData` · `MAX_CUES` | 1024 | 권위 cue 보존 상한 |
| 전투 cue 비상 예약 | `CombatRuntimeRuleData` · `CUE_CRITICAL_RESERVE` | 256 | `DAMAGE`·`DEATH`·`END` 등 필수 cue 슬롯 |
| 전투 cue 드롭·강등 | `HeadlessCombatResultLogic` + 위 키 | `droppedCues=0`, `budgetOk=true` 필수 | `droppedCues > 0` 또는 `budgetOk=false`는 릴리스 차단. 연출 전용 cue 강등(`degradedCues`)은 허용 |
| 자동 탐험 결정 기록 | `AutoExplorationScalarRuleData` · `AUTO_MAX_TRACE` | 128 | 자동 시뮬에 보존하는 결정 trace 행 상한 |
| 수동 런 저장 결정 기록 | `ExplorationNumericRuleData` · `MANUAL_DECISION_TRACE_MAX_ROWS` | 256 | 수동 탐험 run에 영속하는 trace 행 상한 |
| 자동 시뮬 스텝 | `AutoExplorationScalarRuleData` · `AUTO_MAX_STEPS` | 800 | 자동 탐험 1회 시뮬레이션 최대 스텝 |
| 수동 명령 후 NPC 진행 | `ExplorationNumericRuleData` · `MANUAL_RUN_ADVANCE_MAX_STEPS` | 500 | 수동 탐험에서 명령 1회 후 서버가 진행하는 최대 스텝 |
| Server RPC 함수별 제한 | `RequestRateLimitData` | 실제 선언과 동일한 행 집합의 `maxCalls`/`refillPerSecond` (현재 155행; 운영자 RPC 19개 140~158 포함) | functionName/logicName 1:1 매핑, native 및 계정별 로컬 제한에 같은 정책 적용 |
| Server RPC 총량 제한 | `PersistenceRuntimePolicyData` · `RPC_TOTAL_MAX_CALLS`/`RPC_TOTAL_REFILL_PER_SECOND` | 용량 80 / 초당 40 충전 | 함수별 한도와 별도로 적용. 계정 요청 FIFO 대기는 최대 16개 |
| 개인 도메인 저장 상한 | `PersistenceRuntimePolicyData` · `DATASTORAGE_SET_MAX_BYTES` | 300000 | MSW DataStorage set UTF-8 문자열 공식 상한 |
| 수동 미확인 전투 기록 | `ExplorationBattleReplayPersistenceLogic.Prepare` | 290000 bytes | JSON-safe 정규화 후 검사. 초과 시 결과 공개 차단 |
| 자동 진행·전투 이력·대형 정산 본문 | `ExplorationCheckpointStorageLogic` | 청크당 280000 bytes / 기록당 최대 8개 | UTF-8 경계 분할, 누락·총 바이트·코덱 검증. 정산은 290000 bytes 초과 시 manifest 사용 |
| 자동 UI 복구 | `LiveAutoExplorationUILogic.ScheduleRecovery` | 2/4/8초 뒤 최대 3회 | STEP 정지·서버 재조회, 조회 성공만으로 횟수 초기화하지 않음 |
| 일반 공유 저장 payload 상한 | `SharedStoragePolicyData` · `MAX_PAYLOAD_BYTES` | 32768 | 개인 13개 도메인과 별개. 챔피언십 아카이브·시장은 전용 경계 적용 |
| 챔피언십 아카이브 | `ChampionsReplayArchiveStorageLogic` | manifest + 최대 19개 조각 | UTF-8 바이트 분할·전체 키 원자 저장. 상세 계약은 부록 18 §18.3 |
| 시장 저장 payload | `TransferMarketStorageLogic` | 일반 49,968 / 복구 50,000 bytes | 버전 갱신에 32 bytes 예약. 미완료 거래 삭제로 크기를 맞추지 않는다 |
| 개인 저장 크기 | `PersistenceDomainData` 및 SaveCoordinator 계측 | 13개 도메인별 측정 | 과거 8-key/~5000 bytes 관측을 현행 용량으로 재사용하지 않는다 |
| 저장소 로드 재시도 | `PersistenceRuntimePolicyData` · `LOAD_RETRY_MAX_ATTEMPTS` | 3 | ProfileCode·구 UserId 주소의 일괄/페이지 읽기 실패에 같은 총 시도 상한 적용. 크레딧 소진(1000005)·대기 비활성화는 재시도하지 않음. 저장 CAS 재시도는 별 경로 |

## 출시 전 확인(미결 과제)

2026-09-11 통합 코드 `59fdece9`의 병합 검증 기준 전체 게이트는 **실패 532건·경고 118건**이다. 7월 종결 판정은 당시 이력이며 현재 출시 준비 완료를 뜻하지 않는다. 현행 지표는 [아키텍처 감사 보고서](../Architecture_Audit_Report.md) §2, Maker 검증 범위는 [통합 검증 기록](../../Archive/Operations/20260911/Develop_UI_Merge_Verification_20260911.md)을 따른다.

| 항목 | 관리 주체 | 확인 방법 |
|---|---|---|
| 레거시 persistence 코덱 sunset | `tools/msw/codec_sunset_status.cjs` | **종결 (2026-07-28)**. `operationalGate="SUNSET_COMPLETE"`, `legacyDecoderPresent=false`가 매 게이트 실행에서 재확인된다. 이 값이 뒤집히면 게이트가 실패한다 |
| `PlayerResource` 에너지·지갑 행위 로직 이관 | `Docs/Architecture_Audit_Report.md` §9 | **종결 (2026-07-27)**. 추가 이관 불필요로 판정 |
| 튜닝 후보 기준선 | `tools/msw/audit_baseline.json` | 2026-09-27 실측 1,491 / 기준선 143으로 실패(표현·플랫폼 계약 분류 정정 후). 과거 종결 수치를 재사용하거나 기준선을 올려 통과시키지 않는다. 남은 후보는 [하드코딩 정리 계획](../plan/DungeonExplorers_Hardcode_Tuning_Cleanup_Plan_20260927.md) H3·H4에서 이관한다 |

## 문서 보관 규칙

회차 검증 기록은 최근 2회차의 요약·대상·한계만 `Docs/Operations/Private_Release_Verification.md` 본문에 유지한다. 상세 결과는 `Archive/Verification/<주제>_YYYYMMDD.md`, 여러 기능을 함께 다룬 작업 보고는 `Archive/Operations/<보관일>/`에 두고 연결한다. 이전 회차에서 아직 유효한 미결 검증은 현행 매트릭스에 남긴다.

종결된 계획·집행·복구 문서는 `Archive/`로 보관하고 `Docs/`에는 정본만 남긴다. 보관 규칙:

1. 파일명에 보관 기준 날짜를 `_YYYYMMDD`로 붙인다 (예: `Codec_Sunset_Execution_Plan_20260728.md`).
2. `git mv`로 옮겨 이력을 보존한다.
3. 문서 상단에 아카이브 배너를 넣는다 — 보관 사유, **지시문 재실행 금지**, 현행 정본 링크.
4. 보관 문서에서 **여전히 유효한 규칙은 정본으로 이관**한다. 아카이브를 뒤져야 규칙을 알 수 있는 상태로 두지 않는다.
5. `Archive/README.md`의 목록과 "살아남은 규칙이 어디로 갔는가" 표를 같은 커밋에서 갱신한다.

`Docs/`의 기본 정본은 다음과 같다: `Architecture_Guide.md`(규칙) · `Architecture_Audit_Report.md`(실측·미결) ·
`Hardcode_Tuning_Exceptions.md`(예외 등록) · `Asset_Management_Guide.md`(콘텐츠 교체 절차) ·
`GameDesignDocument.md`(+ `GDD_Appendices/`). 전투 요약은 [GDD §5](../GameDesignDocument.md#5-전투와-결과-정산-요약), 상세는 기존 부록 10·13·14·16·17·18의 담당 절에 통합한다. 최초 외부 참고 분석은 [부록 18 §14.11](../GDD_Appendices/18_Technical_Design_Document.md#1411-최초-auto-battler-참고-분석-2026-08-31-이력)에 날짜와 함께 보존하며 현재 구현 계약과 구분한다. 실행 지시서는 수명이 끝난 뒤 보관하고 날짜가 있는 검증 결과를 현재 실행 결과로 소급해서 바꾸지 않는다.

PC/mobile 가독성, SafeArea, focus order, 색각 비의존 표현과 장시간 Private Release soak를 출시 전 확인한다.

인트로만 다시 확인하려면 같은 콘솔에서 `intro`(별칭 `intro.play`, `introreset`)를 실행한다. 메인 안내 버튼은 제거되었다. 이 명령은 튜토리얼 단계나 지급 세대를 바꾸지 않는다. 성공 로그는 `DE-INTRO REPLAY_COMMAND → QUEUED source=COMMAND → START → NODE script=INTRO_1`과 `TRANSITION_DONE action=OPEN_DIALOG ... screen=DIALOG`다. 신규 계정 자동 재생은 `QUEUED source=FIRST_LOGIN`, `PRESENTED_SAVED`로 구별한다.

### 세션 기능 검증 — 화면 종료·치료소·테스트 도구 (2026-09-14)

화면 진입은 [런타임 UI 검증](Runtime_UI_Verification.md)의 Navigate와 전환 완료 로그 규칙을 따른다. 아래는 재검증 절차이며 전체 항목의 실행 완료를 뜻하지 않는다.

| 대상 | 조작·확인 기준 |
|---|---|
| L 화면 | 좌상단 `<`와 ESC의 복귀가 같고 HOME에서 멈춘다. 탐험 준비의 던전→대원 선택처럼 L 경로가 두 단계 이상이면 오른쪽 홈 버튼으로 HOME에 바로 돌아온다. |
| 탐험 진행 | MANUAL_DUNGEON·AUTO_REPLAY·NODE에는 뒤로가기·홈을 표시하지 않는다. ESC는 열린 보조 창만 닫는다. |
| M·S 창 | M은 우상단 X, M·S는 바깥 클릭과 ESC로 최상위 창을 닫는다. 창 내부 빈 공간 클릭은 유지하며, 확인·구매를 대신 실행하지 않는다. |
| 치료소 | `OPEN_LIFECYCLE` → `MODAL/LIFECYCLE`. 빈 슬롯 +→대원 선택→확인 뒤 선택한 1~5 자리에 치료 작업과 작업 비용 스냅샷(등록 무료)이 함께 반영된다. 점유 자리 재등록·6번째 등록은 거절한다. 완료 수령·취소 후 해당 자리가 비는지 확인한다. |
| 시설 강화 | `OPEN_SCOUT` 및 치료소의 우측 하단 업그레이드 팝업에서 보유/필요 재료를 비교한다. Lv1→2는 스카우트 메소 30,000·하급 광석 100, 치료소도 메소 30,000·하급 광석 100이다. 팝업 상단에 현재→다음 레벨 효과가 표시되는지 확인한다. Lv5→6부터 원정대 레벨 10·20·30·40·50(Lv9→10)이 필요하며 미달이면 `EXPEDITION_LEVEL_LOW`로 거부되고 팝업 확정 버튼이 비활성이다. 팝업 X·바깥·ESC는 확정 없이 팝업만 닫는다. |
| 창고 재료 | `OPEN_MANAGEMENT` → 창고(GROWTH_ITEMS) → 재료(MATERIAL). 광석 2종·희귀 자원 수량이 지갑과 일치하고 마나석 3종은 목록에 없다. 기존 마나석 잔액은 로드 후 0이며 정리로 메소가 증가하지 않는다. |
| 제거 기능 | 치료소에 교관 해제·승급 인장·초월 핵을 표시하지 않는다. |

Maker HOME의 미니게임 테스트는 종류 선택→스탯(1~9999 정수)·등급·테마 설정→설정 적용→테스트 시작 순서다. 채광은 힘·감각, 자물쇠는 감각, 쇠창살 경로·화살 회피는 민첩·감각을 설정한다. `DE-MINIGAME_TEST CALCULATED/PREVIEW/START/COMPLETE`로 요청·실행을 구분한다. 설정 변경 시 이전 미리보기를 무효화하며, 실행 중 ESC는 테스트 타이머 정리 후 선택창으로 돌아간다. 실제 대원·보상·탐험은 변경하지 않는다.

운영자 콘솔에서 `invasion`(별칭 `invasionnext`, `invasion.next`)을 입력하면 `DE-INVASION TEST_ARMED remaining=1`이 남는다. 이후 정상 출발한 수동 또는 자동 탐험 한 번에 `TEST_ATTACHED firstTick=1`과 `DE-INVASION START ... tick=1 forced=true`를 확인한다. 신규 자동 탐험은 `RUNNING` 진입 후 정상 `AUTO_STEP`으로 첫 진행 틱까지 진행한다. 출발 응답만으로 침략 시작을 확인했다고 하지 않는다. 반복 명령은 예약을 누적하지 않고 출발 실패·중복 요청은 예약을 추가 소비하지 않는다. 다음 탐험부터 기본 확률로 돌아간다. `intro`·`invasion`·`leagueticket`·`reloadcatalog`는 FEATURE_ADMIN 권한과 Maker 전용 제한을 사용한다.

## 라이브 운영 확장 도구 (2026-09-21)

[라이브 운영·읽기 전용 분석](LiveOps_Console.md)의 accounts/opscase/opsbulk/opsrestrict/opsrole을 사용한다. 최초 제작자 로그인과 운영 기능 접근으로 `roster:v2`가 자동 생성되는지 확인한 뒤, 제작자가 친구의 ProfileCode에 `SECURITY_ADMIN`을 한 번 부여해 공동 관리자 등록을 끝낸다. 세 번째 보안 관리자부터의 승격과 활성 보안 관리자 해임은 서로 다른 기존 관리자 두 명의 7일 내 승인을 확인한다. `SECURITY_REVOKE`의 운영 역할 보존, `REVOKE`의 전체 해임, 마지막 보안 관리자 보호도 비공개 게시 환경에서 확인한다. 배포는 RELEASE 사건에 buildId·검증 결과·복구 참조를 기록한다. 계정 조회, 제한 정책 전파, 운영 계정의 결과 접근 범위를 확인하며 Maker 데이터와 게시 데이터는 분리한다. 새 관측은 5분 표본/30일 보존이므로 종료 직전 손실과 크레딧 비용을 고려한다. 기존 결제/저장 복구 검증은 유지하며 플랫폼 내부 장애를 임의 재현하는 출시 조건은 추가하지 않는다.

## MSW 언어 배포 확인

Default LocaleDataSet 8개는 ko/en 번역을 제공하며 Source와 WorldConfig.SourceLanguage는 한국어다. zh-cn(간체), zh-tw(번체), ja(일본어), es(스페인어)는 빈 번역 열로 준비했으며 LanguageOptionData.enabled=false다. 번역 완료 전에는 지원 언어로 등록하지 않는다. 고정 문구는 IsLocalizationKey·AllowAutomaticTranslation을 모두 켠다. 숫자 접미사가 붙은 이름 필드를 포함해 이름·계정 코드·입력값은 자동번역 대상에서 제외한다.

릴리즈 설정의 지원 언어에 ko/en을 등록하고, 게시 클라이언트의 MSW 메뉴 → 월드 언어에서 영어 및 미지원 언어 자동번역 선택을 확인한다. 외국 접속 자체가 자동번역 선택을 의미하지 않는다. Maker의 GetText/GetLocalizedText 확인은 게시 자동번역 서비스·릴리즈 언어 등록의 검증을 대신하지 않는다.
