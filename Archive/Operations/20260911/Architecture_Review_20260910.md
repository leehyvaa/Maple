> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/Architecture_Guide.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 전반 구조·유지보수·성능 검토 — 2026-09-10

## 작업 기준

- 대상: `feature/ui`, 시작 HEAD `7fee356a`. **1차 검토** 시작 시 작업 트리는 깨끗했다. 아래 후속 재검토는 이 검토의 미커밋 변경을 보존한 상태에서 진행했다.
- Git 커밋·스테이징·브랜치 전환을 하지 않는다. 기존 작업용 복사본과 별도 worktree를 삭제하지 않는다.
- 등록된 mLua의 동작을 수정하고 공개 메서드·property의 이름/타입, 저장 스키마, 전투 난수 규약, 밸런스 수치는 유지한다. codeblock/UI/model/map/Global/Environment를 직접 수정하지 않는다.
- 범위: 전체 스크립트·의존성·릴리스 감사, 공용 값/컬렉션, 전투 배치, 활성 탐험, 저장/UoW/재화, bridge, 본부/정비/설정/도움말/HUD의 상태 수명.

## 구조 평가

계층과 책임의 기반은 있다. 영속 payload 소유자, 도메인 규칙, application 트랜잭션, 저장 adapter, 화면 presenter/support가 구분되어 있으며 기존 등록 화면과 공용 회귀 검사도 존재한다. 하지만 클래스가 나뉘어 있다는 사실만으로 변경 격리가 보장되지는 않는다. 실제 검토에서는 객체의 소유권 확인, 요청 응답의 방문 소유권, 손상된 값의 경계 검증과 수명 종료 참조 해제에서 결함을 확인했다.

정확한 인벤토리는 **532 scripts**다. 기존 집계가 extends 없는 Struct 6개를 누락해 526개로 보고했던 문제도 수정했다. 아키텍처 계약 검사는 payload 소유자 13개, 등록 화면 29개, support 계약 70개를 확인한다. 인벤토리 숫자의 증가는 이번 작업에서 새 게임 클래스를 만들었다는 뜻이 아니다.

`AutoExplorationDecisionLogic` 1,784줄/60메서드, `ChampionsMatchDomainLogic` 1,518줄/39메서드, `PlayerInventorySupportLogic` 1,166줄/24메서드 등은 변경·테스트의 집중 지점이다. 크기만으로 결함이나 즉시 분할 필요성을 확정하지 않는다. 역할 간 순환과 UI/도메인 역참조는 실제 변경 격리에 영향을 줄 수 있어 관찰 대상으로 남긴다. 상속 계층을 늘리거나 이름만 Support로 바꾸는 분할로 해결했다고 보지 않는다.

## 수정 내역

| 영역 | 확인한 문제 | 적용한 변경 |
|---|---|---|
| 공용 스키마 | 내부 인덱스가 빠진 배열도 `count == #values`를 만족할 수 있음 | 유효 정수 키의 개수와 최대 인덱스로 연속성 판정 |
| 컬렉션 | 우선순위 큐 Peek가 false를 nil로 바꿈 | 빈 큐 여부와 payload 반환을 분리; tie/FIFO 순서 유지 |
| 탐험 상태 | 무한대 버전 허용, 손상된 parties/party 값 접근 예외 | 유한성·중첩 형식·대원 배열 연속성 확인 |
| UoW | participant의 target과 domainKey 불일치 허용 | registry descriptor와 owner Entity의 실제 component가 일치해야 시작 |
| 재화 | 소수 수량을 조용히 내림, 골드/지갑 입력·범위 검증 불완전 | 정수·유한성·wallet 저장 종류·합산 범위 검증 |
| 캐시 | 에너지 회복 예약만 변경되면 dataVersion 유지 | 예약 시각 변경도 version에 반영 |
| Load 재시도 | 성공 후 남은 재시도 및 파괴된 bridge 지연 콜백 | 성공 시 타이머 해제, 콜백 유효성 검사 |
| 정비 화면 | 이전 방문의 Load가 새 화면을 덮음; 동기 캐시 응답보다 ID 등록이 늦음 | 호출 전에 ID 기록, 응답 ID 대조, reset/close/end에서 무효화 |
| 본부 화면 | 오래된 편의/기록/시즌/자원/기능 조회를 새 화면에 적용 | 최신 ID와 화면 범위 확인; 시즌 요청은 RefreshSeason으로 통일 |
| 설정 저장 | 실패 응답 중복 수신으로 재시도 예산 중복 소비 | 실패 응답 ID를 소비한 뒤 재시도 예약 |
| UI 수명 | 도움말 문맥 팝업과 HUD sink 참조가 reset/end 뒤 남음 | 팝업 닫기와 sink 핸들러 해제 |
| 오디오 | 동일 음량 이벤트마다 활성 SFX 재적용 | 실제 상태 변경 때만 reconcile |
| 전투 배치 | 좌표 중복 계산과 대상마다 거리 메서드 디스패치 | 기존 point 및 거리 행 재사용; 순서·난수 규칙 유지 |
| 생성기 | 기본 실행이 원본 덮어쓰기; 물리적 줄 단위 처리로 번역 손상 가능 | 기본 dry-run, 공용 논리 CSV 파서, 계획 후 트랜잭션 publish |
| 데이터 등록 | LoadingScreenData가 중앙 manifest에 없음 | 실제 데이터와 정확한 manifest 행 수 등록; 게임 데이터 값 불변 |
| 감사 도구 | 임시 worktree/백업을 고아 파일로 판정; RootDesk 접두어 형제는 놓침 | 개발 폴더 범위와 정확한 RootDesk 경계 사용 |
| 인벤토리 | Struct 누락, 주석 의존성 재수집, 클래스 Set 반복 구성 | 공용 추출기 및 하나의 Set 사용, 상속 없는 선언 집계 |

## 검증 근거

### 재현과 회귀

수정 전 실제 mLua 본문 실행으로 희소 배열 오판, false Peek 손실, 활성 탐험 무한대 버전, scalar parties 접근 예외를 재현했다. 전투 최적화도 수정 전 중복 호출 수 검사에서 실패하는 것을 확인하고 같은 회귀를 통과시켰다.

`gameplay_architecture_regression.py`는 배열 128개 키 조합을 두 생성 방식으로 검사하며, 33×33 셀의 거리와 후보 순서 및 초기화/이동 좌표 호출 수를 확인한다. 결과 동등성·호출 수의 근거이며 실기기 FPS 향상률의 근거는 아니다.

저장·UI 검사는 실제 소스 본문과 이벤트 핸들러를 실행한다. 기존 보안/UoW 테스트 더블에는 새 소유권 계약을 반영했다. 프로덕션 검증을 완화하거나 기존 성공/롤백 assertions를 삭제하지 않았다.

```powershell
node tools/msw/tests/run_architecture_review.cjs --lua-deps .builder-work/ui-review-deps
node tools/msw/builders/write_loading_catalogs.cjs --dry-run
node tools/msw/audit_release.cjs
git diff --check
```

호스트 검사: 신규 gameplay 7, persistence 7, UI 12; 기존 security 시나리오 172 + RPC 경계 372, UI 검사 72, optimization 26; Node 작업 폴더/로딩 생성기 검사 4. 각 집계는 서로 다른 검사 단위이므로 하나의 버그 개수로 합산하지 않는다.

### Maker와 릴리스 게이트

Maker 전체 반영 후 빌드 진단: Error 0, Warning 15, Info 652. Info는 런타임 로그 개수와 다르다. 시작 시 보관된 normal 로그 5,095개에는 과거 실행의 오류도 섞여 있었으므로 이번 실행 실패로 집계하지 않는다. 원본은 `.builder-work/full-review-maker-normal-before.json`에 보관했다.

전체 릴리스 감사의 시작값은 실패 1,591 / 경고 116이었다. 그중 1,064건은 개발용 복사본의 코드블록을 검사한 범위 오류였다. 해당 숫자가 줄었다고 1,064개의 게임 버그를 고쳤다는 뜻은 아니다. 기존 조건·예외 예산을 높여 검사를 통과시키지 않는다.

원본 증거와 비교 JSON은 `.builder-work/full-review-*`에 보관한다.

### 1차 검토 종료 시 검증 상태

| 검사 | 결과와 범위 |
|---|---|
| 호스트 회귀 | 위 신규/기존 검사 통과. 마지막 시즌 요청 공통화 후 UI 12개도 재실행하여 통과 |
| Maker 빌드 | 마지막 refresh 성공; Error 0 / Warning 15 / Info 652 |
| Maker 새 실행 시작 | PROJECT_READY 확인. 이 시점 normal 로그 220개 = Info 219 / Warning 1 / Error 0 |
| 실제 전투 반복 실행 | server_main에서 timer를 통해 등록된 RunDiagnostics 호출 요청은 수락됨. 이후 결과 로그 회수 요청이 도구에서 차단되어 최종 PASS/FAIL은 **미확인** |
| 실제 화면 탐색 | client의 OPEN_MANAGEMENT 요청은 수락됨. 이후 화면 상태/응답을 확인하지 못했으므로 재방문 검증 완료로 표시하지 않음 |
| Maker 복원 | maker_stop 성공, play_to_edit 응답 수신. 플레이 세션 종료 |
| 전투 기대 결과 | 기존 6개 fingerprint 및 저장된 runtime.log는 수정하지 않음. SourcePin property만 실제 계산한 현재 소스로 갱신했으며, 새 실행 증거를 검증하지 못했으므로 전투 gate는 실패 상태를 유지 |
| 전체 릴리스 감사 | 실패 526 / 경고 116. 시작 대비 1,065건 감소 = 개발 작업물 범위 오류 1,064 + LoadingScreenData 등록 1. 전체 PASS가 아님 |
| 변경 형식 | git diff --check 통과. 줄바꿈 정규화 안내는 있으며 공백 오류는 없음 |

전투 SourcePin: `7dcb73e7405a7a8cc52c80af258846048af35ab96e68fdf0188af7473c8bbdf5`. 이전에도 source/expected/runtime metadata가 서로 맞지 않아 전투 gate가 실패하고 있었다. 실행 요청 수락을 실행 성공으로 대체하거나, 오래된 로그의 fingerprint를 새 실행 결과인 것처럼 복사하지 않았다. 새 세션 전체의 Error 0 역시 확인하지 못했으므로 위의 시작 시점 Error 0과 구분한다.

주요 잔여 감사 묶음: 번역 참조 193, 역할 의존성 96, 메서드 길이 89, 클래스 길이 54, 상호 의존성 34, 순환 그룹 10, 클래스 메서드 수 8, 역할/폴더 6. 이 항목들은 서로 겹치는 구조 경고를 포함하므로 독립된 런타임 버그 개수로 해석하지 않는다.

## 남은 구조 부채와 판정 한계

핵심 잔여 항목은 큰 정책/UI/support 객체의 책임 집중, 순환 의존성, 역할/폴더 규칙 불일치, 번역 참조 및 UI 예산 감사다. 특히 `PlayerRunStateComponent → GameRequestBridgeComponent`의 배치 조회와 `ExpeditionMaintenanceActionControllerLogic → ExpeditionMaintenanceUILogic` 역참조는 아직 제거하지 않았다. 단순히 조회를 문자열/임시 테이블 뒤에 숨겨 감사만 통과시키지 않는다. 명시적 배치 상태 소유자와 화면 행동 포트를 정한 뒤 실제 기능·등록 자산까지 함께 검증해야 한다.

이 작업은 확인하고 재현한 경계 결함과 안전한 국소 개선을 적용한 것이다. 전체 기능·모바일 성능·장시간 다중 사용자·게시 환경 저장 장애를 전수 검증했다거나 구조 부채를 모두 해결했다는 판정은 아니다. 순환 의존성과 대형 클래스 경고가 남아 있는 동안 전체 릴리스 감사는 성공으로 보고하지 않는다.

## 후속 재검토 — 유의미한 수정으로 범위 제한

후속 검토는 같은 `feature/ui`, HEAD `7fee356a`에서 시작했다. 이미 수정되거나 새로 만들어진 39개 경로를 시작 상태로 기록하고, 기존 작업을 초기화하지 않았다. 시작 상태는 `.builder-work/meaningful-review-baseline.json`의 파일별 바이트·해시로 보관한다. 이 절의 변경은 위 1차 수정 내역을 다시 신규 작업으로 세지 않는다.

구조의 기본 방향은 유지한다. 저장 payload 소유자, application 트랜잭션, 도메인 규칙, 카탈로그와 화면 표현의 분리가 존재하고 실제 계약 검사도 있다. 공용 유틸리티의 높은 참조 수, 클래스 길이, 역할 이름만으로 상속 계층·래퍼·추가 클래스를 만들지 않는다. 실제 응답 순서나 잘못된 입력으로 동작 차이를 재현할 수 있고, 정상 게임 규칙을 유지하는 변경만 적용한다.

카탈로그 수치 검증에서는 두 불일치를 확인했다. `MasterDataValueLogic.IsInteger`가 무한대를 정수로 받아들여 CSV의 `1e309`가 초기 재화·정렬 순서에 게시될 수 있었다. 보상 사전 검증은 무한대와 JSON 정수 범위 초과를 통과시켰지만 실제 지급 분류기는 거부했다. 공용 정수 검증에 유한성 조건을 추가하고, 보상 검증은 이미 존재하는 요청 정수 범위를 재사용하도록 수정했다. 실제 카탈로그 로더와 지급 분류기를 함께 실행하는 회귀 3개가 수정 전 실패·수정 후 통과했다.

수정 전 Maker에서도 `DE-MEANINGFUL NUMERIC_BEFORE integerInf=true attachmentInfAccepted=true payoutInfAccepted=false attachmentUnsafeAccepted=true`를 회수해 호스트 더블만의 결과가 아님을 확인했다. 근거는 `.builder-work/full-review-maker-meaningful-numeric-before-results.json`이다. 실제 보유 재화나 저장 데이터를 시험값으로 수정하지 않았다.

활성 탐험의 `IsNonNegativeInteger`도 같은 요청 정수 범위를 사용하도록 맞췄다. 이전에는 유한한 `9007199254740992`가 저장 검증을 통과했으나, 탐험 RPC의 expectedVersion으로는 거부되어 정상 요청을 만들 수 없었다. 기존 숫자를 조용히 내리거나 플레이어 저장을 덮어쓰지 않고 잘못된 저장을 경계에서 거부한다. `active_run_integer_boundary_regression.py`는 실제 ValidatePayload의 dataVersion·상위 version·run.version과 허용 상한을 검사하며, 직접 유한성/음수 검사까지 5개 사례로 고정한다.

### UI 응답 소유권과 중복 조회

| 실제 재현 경로 | 수정 범위 |
|---|---|
| 본부 조회 중 SCOUT/MAILBOX로 이동하면 ID를 폐기하지만, 배경 본부 복귀는 조회를 재개하지 않음 | State가 본부 입력을 복원한 뒤 coordinator가 기존 HOME 열기 경로로 새 조회를 발행 |
| 정비를 닫고 다시 열어도 이전 판매 견적/승급 확인 상태가 남으며, 이전 견적이 새 확인 버튼을 바꿀 수 있음 | 방문 수명에서 확인 상태를 정리하고 판매 견적·실행 응답의 정확한 ID를 대조; 취소한 견적도 무효화 |
| 챔피언스 제출 후 HOME으로 돌아왔는데 늦은 결과가 자동 리플레이를 열 수 있음 | 등록·대기·라운드 제출에 ID와 CHAMPIONS 화면 소유권을 기록하고 첫 응답에서 소비 |
| HOME의 리그 조회가 내부 SETTINGS/CHAMPIONS로 이동한 뒤 프로필 설정을 열 수 있음 | GetLeague 및 티켓 충전 응답에 ID와 HOME 화면 소유권 적용 |
| 실제 OnBeginPlay → HOME 열기에서 기능 조회를 두 번 보내고 첫 응답의 ID를 폐기함 | 버튼 연결 단계의 조회를 제거하여 HOME 열기당 한 번만 발행 |

기존에 정상인 버튼 연결 수명, 정비 캐시의 동기 Load 응답 처리, 아바타 작업 취소, 오디오 설정의 변경 시 갱신, 저장 계정 작업 직렬화는 유지한다. 보이는 코드 중복이나 큰 클래스만을 이유로 재설계하지 않았다. 중복 조회 감소는 실제 메서드 실행의 호출 수로 확인하며 FPS·모바일 메모리 개선율로 환산하지 않는다.

### 후속 검토의 실제 Maker 검증

2026-09-10 13:49~13:51(KST), 최종 mLua를 refresh한 새 Play에서 검증했다. 앞의 **1차 검토 종료 시 검증 상태**에 남아 있던 전투·화면 미확인은 아래 새 실행 증거로 보완한다.

| 검사 | 직접 확인한 결과 |
|---|---|
| 최종 Maker 빌드 | Error 0 / Warning 15 / Info 652 |
| 새 실행 준비 | 13:49:21 PROJECT_READY; 시작 로그 Error 0 / Warning 1 / Info 219 |
| 실제 수치·컬렉션 경계 | NUMERIC 및 CORE ok=true. 잘못된 정수·희소 배열·false 큐 원소를 실제 등록 코드로 확인 |
| 실제 전투 | 6개 시나리오 반복 결과 일치, SUMMARY ok=true 및 전투 계약 통과. 기존 6개 기대 fingerprint와 정확히 일치 |
| 실제 화면 전환 | 정비 → 본부 → 우편함 → 본부 → 정비 → 본부의 6단계 모두 TRANSITION_DONE 및 idle/ready 확인. 모달 루트 개수는 1 → 1 → 2 → 1 → 1 → 1 |
| 본부 배경 복귀 | 우편함에서는 본부 입력이 잠기고, 복귀 후 소유권 복원·새 조회 응답 소비·HOME 상태 확인 |
| 실행 로그 회수 | 13:51:49까지 회수한 415개 로그: Error 0 / Warning 3 / Info 412. 단순 호출 수락이 아니라 UI_SUMMARY ok=true steps=6까지 확인 |

전투 검증의 현재 소스 핀은 `2699fcc417e9dbcd0c232caea6c11e54f05189dab2c4dab121e4a326afd5bc82`이다. `combat_regression.cjs`로 현재 소스·실행 로그·기대 결과를 먼저 대조해 PASS한 뒤, 실제 새 로그와 해당 소스 메타데이터만 게시했다. `tools/msw/fixtures/combat_expected_fingerprints.json`의 6개 시나리오 기대값은 변경하지 않았다. `tools/msw/fixtures/combat_determinism_runtime.log`는 이번 Maker에서 직접 회수한 증거다.

경고 3건은 배지 조회의 `LOAD_NOT_READY` 1건과 `ScreenRoot`의 CanvasGroup 부재로 인한 FADE_IN/FADE_OUT 경고 2건이다. 따라서 **런타임 Error 0**이지 **Warning 0**이나 모든 UI 연출 문제 해결을 뜻하지 않는다. 화면 전환 완료와 입력 소유권은 위 경고와 별도로 실제 확인했다. 등록 UI 자산을 임의로 수정하거나 경고 로그를 감추지 않았다.

원본 증거는 `.builder-work/full-review-maker-meaningful-build-final.json`, `full-review-maker-meaningful-native-results.json`, `full-review-maker-meaningful-ui-results.json`에 있고, 전투 게이트 결과는 `.builder-work/meaningful-combat-verified.json`에 있다. 호스트 회귀는 실제 소스 본문을 실행하지만 외부 서비스는 테스트 더블이므로, 이 Maker 검증 및 게시 환경의 다중 사용자·장시간·저장 장애 시험과 구분한다.

### 후속 검토 최종 통합 결과

최종 `run_architecture_review.cjs --lua-deps .builder-work/ui-review-deps`의 **11개 검사 묶음이 모두 통과**했다. 이번에 추가한 카탈로그 정수 3개, 활성 탐험 정수 5개, UI 응답 소유권 5개와 기존 gameplay 7개, persistence 7개, UI lifecycle 12개, security 172개 시나리오 및 RPC 경계 372개, 기존 UI 72개, optimization 26개, Node 도구 4개 및 아키텍처 계약 검사를 포함한다. 이 숫자들은 서로 다른 검사 단위이며 독립적인 버그 개수로 합산하지 않는다.

전체 릴리스 감사는 **실패 527 / 경고 116, PASS 아님**이다. 후속 시작의 실패 526에서 실제 전투 검증 실패 1개가 해소되었고, 응답 소유권 검사를 보강하면서 정비 handler의 메서드 길이 및 본부 UI의 클래스 길이 기준 초과가 각각 1개씩 추가되었다. 기존에 초과하던 항목들의 표시 줄 수도 일부 바뀌었다. 실제 안전성 검사를 삭제하거나 줄을 억지로 합치고, 허용 한도·예외를 늘려 수치를 낮추지 않았다. 남은 번역 참조·역참조·역할/순환 의존성·UI 예산 기준은 이 좁은 수정으로 해결되었다고 주장하지 않는다.

최종 요약은 `.builder-work/meaningful-review-final-summary.json`, 호스트 출력은 `.builder-work/meaningful-review-host-final.txt`, 전체 감사는 `.builder-work/meaningful-review-release-final.json`에 있다. `git diff --check` 통과, 시작 시 존재하던 39개 경로 모두 보존, 공개 메서드/프로퍼티 선언 변경 없음, `feature/ui` 및 HEAD `7fee356a63b0a5a7ac62c925c8c2ca937e05ccb1` 유지, 스테이징 없음·커밋 없음도 확인했다. 현재 미커밋 경로 49개에는 앞선 작업이 포함되어 있으며, 전부 이번에 새로 수정한 게임 파일이라는 뜻이 아니다.

검증 후 마지막 `maker_stop` 요청은 도구의 보안 상태 판정 단계에서 반복 차단되어 실행되지 않았다. 따라서 이번 최종 Play의 **편집 모드 복원은 미확인**이다. 실제 전투·UI 검증 통과와 종료 실패를 구분하며, Maker가 계속 Play 중이면 Maker의 Stop으로 종료해야 한다. 이 사실을 성공한 과거 Stop 기록으로 대체하지 않는다.

## 미커밋 변경 독립 재검토 — 2026-09-10

사용자가 위 두 보고서의 근거와 실제 수정이 일치하는지 검토하고 잘못된 부분을 되돌리도록 요청했다. 대상은 `feature/ui`, HEAD `7fee356a63b0a5a7ac62c925c8c2ca937e05ccb1`의 미커밋 49개 경로다. 원본 파일과 Git diff는 `.builder-work/review-uncommitted-20260910-211526/`에 보존했다. 브랜치 전환·스테이징·커밋은 하지 않았다.

### 유지한 변경

UoW 실제 소유 컴포넌트 확인, 유한한 정수/배열/중첩 탐험 검증, 재화 입력과 합산 범위 검증, 에너지 예약 변경의 버전 갱신, 설정 실패 응답 소비, 도움말/HUD 참조 정리, 전투 좌표 재사용과 오디오 중복 갱신 억제는 호출부와 현재 계약에 맞아 유지했다. 재화 명령은 `PlayerResourceComponent.CreateWorkingCopy`의 분리된 초안을 사용하므로, 실패한 support 함수가 초안의 일부를 변경했다는 이유만으로 실제 저장 데이터 오염이라고 판정하지 않았다.

로딩 생성기의 논리 CSV 처리·기본 dry-run·원자 게시와 누락된 manifest 등록도 타당하다. 실제 dry-run 결과는 5개 출력 모두 변경 없음이었다. 작업용 복사본 제외는 루트의 지정된 개발 폴더에 한정하고 `RootDesk-backup`은 계속 오류로 검출한다. Struct 인벤토리 누락 보정도 등록 스크립트 532개와 일치한다.

전투 6개 기대 fingerprint는 HEAD와 동일하다. 변경된 실행 로그 37행은 기존 Maker 원본 `full-review-maker-meaningful-native-results.json`에 모두 존재했고, 현재 소스 핀/기대값/저장된 실행 로그 대조도 통과했다. 이는 **보관된 이전 실행 증거의 대조**이며 이번 재검토에서 새 Maker 플레이를 수행했다는 뜻은 아니다. 검증 메타데이터와 전투 기대값을 추가로 덮어쓰지 않았다.

### 잘못되거나 부족해 보완한 부분

| 판정 | 재현된 문제 | 조치 |
|---|---|---|
| P2 · Load 성공 처리 회귀 | 어느 Load든 성공하면 단일 공유 타이머를 취소하여 다른 화면의 정확한 ID로 돌아와야 할 재시도가 사라짐. 별도 Load 실패끼리도 같은 타이머를 덮어씀 | 무조건 취소 로직을 제거하고 요청별 타이머·횟수로 분리. 완료된 ID만 취소 |
| P2 · 복구 누락 | 중복 LOAD_NOT_READY가 예산을 추가 소비하며, 한도 소진 후 실패도 UI에 전달되지 않음 | 대기 중 중복은 합치고, 예약 실패/한도 소진은 원래 요청 ID의 실패로 전달 |
| P2 · 파괴 검사 순서 | 추가한 `isvalid(self)`보다 먼저 `self.LoadRetryTimerId`를 써서 파괴된 컴포넌트 접근을 차단하지 못함 | 속성 접근 전에 검사. 종료 시 전체 타이머와 콜백 소유권 정리 |
| P2 · 내부 탭 방문 구분 누락 | CHAMPIONS → HOME → CHAMPIONS에서도 이전 제출·조회 ID가 남아 새 방문에서 오래된 응답을 수용할 수 있음 | 실제 내부 Navigate에서 화면별 ID 폐기. 전역 기능 조회는 보존 |
| P2 · HOME 조회 복구 누락 | 내부 화면 뒤로 가기는 HOME을 그리기만 하므로 버린 조회가 복구되지 않음. Open도 화면 전환 전에 새 조회를 발행함 | HOME 복귀는 기존 Open 경로를 사용하고, 화면 소유권 확정 후 조회 발행 |

파일 전체를 HEAD로 되돌리지 않고 위 문제 구간을 수정했다. bridge의 기존 단일 재시도 property 두 개는 요청별 `_T` 상태로 대체했고 `ScheduleLoadRetry`는 예약 여부를 반환한다. 서버 RPC, 저장 스키마, 보상량, 전투 규칙은 변경하지 않았다. 다른 보고서의 “공개 선언 불변”은 당시 수정 범위에 관한 기록이며 이 후속 수정의 선언 변경까지 포함한 주장이 아니다.

기존 테스트는 통과했지만 공유 타이머 간섭을 다루지 않았고, 파괴된 bridge도 계속 속성을 쓸 수 있는 일반 테이블로 모사했다. 기존 회귀 파일 안에서 실제 메서드에 교차 응답·중복·소진·접근 금지 대역·내부 탭 왕복 조건을 추가했다. 보관 원본을 읽는 호스트 재현에서도 타이머 취소/덮어쓰기, 파괴 후 쓰기, 내부 탭 ID 잔류와 Open의 발행 순서 문제가 확인됐다.

### 이번 재검토의 검증 결과와 한계

- 통합 호스트 검사 11개 묶음 모두 통과: 저장/재시도 10개, UI 요청 소유권 7개, 기존 UI 수명 12개, 카탈로그 정수 3개, 탐험 정수 5개, gameplay 7개, 보안 172개 시나리오/RPC 372개, 기존 UI 72개, 최적화 26개 및 도구·아키텍처 계약. 로그: `.builder-work/reviewer-host-after.txt`.
- `combat_regression.cjs` 통과: 현재 소스와 보관 실행 증거 일치. `write_loading_catalogs.cjs --dry-run`은 실제 데이터 변경 없음. `git diff --check` 통과.
- `audit_release.cjs`는 실패 527 / 경고 116으로 계속 미통과. 이전 `meaningful-review-release-final.json`과 실패·경고 문자열 집합까지 동일했다. 새 통과를 만들기 위해 감사 기준이나 예산을 완화하지 않았다. 결과: `.builder-work/reviewer-release-after.json`.
- 이번 `maker_stop` 및 `maker_refresh_workspace`는 모두 **Maker is not running**으로 실패했다. 따라서 이번 후속 수정의 Maker 컴파일·실제 화면 왕복·실제 타이머 동작은 미검증이다. 위 이전 에이전트의 Maker 기록을 이번 수정의 실행 성공 근거로 사용하지 않는다.
