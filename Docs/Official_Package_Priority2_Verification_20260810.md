# Official Package Priority 2 최종 검증 기록

검증일: 2026-08-10

## 결론

`Official_Package_Priority2_Adoption_Plan.md`의 2순위 7개 패키지 도입 범위를 구현했고,
전용 정적 감사와 Maker 빌드·런타임 검증을 통과했다.

## 구현 중 런타임에서 발견해 수정한 문제

1. Priority-2 카탈로그 Logic이 클라이언트에서도 서버 전용 UserDataSet을 읽던 문제
   - `ParseBoolean`, `EnsureLoaded`, `OnBeginPlay`를 `ServerOnly`로 고정했다.
   - 재실행 후 `InvalidExecSpace`와 `CATALOGS_INVALID`가 사라졌다.
2. MSW가 빈 Lua 테이블의 JSON object/array 종류를 추론하지 못하는 문제
   - 퀘스트·업적·일반 우편·팩트 outbox 기본 페이로드를 명시적 JSON으로 변경했다.
   - 영속 컬렉션은 `schemaVersion` sentinel을 가진 map으로 정규화했다.
   - 빈 조회 목록은 `EncodeListPayload`에서 명시적으로 `[]`를 반환한다.
   - 구형 배열 형태의 시험 데이터도 로드 시 map으로 정규화한다.
3. 위 두 회귀를 `audit_priority2_adoption.cjs`의 fail-closed 규칙으로 추가했다.

## 정적 검증

- `node tools/msw/audit_priority2_adoption.cjs`: PASS
  - 공식 패키지 7개 SHA-256 검증
  - 신규/변경 UI 7개 구조 검증
  - persistence domain 12개
  - Server Request 91개와 rate-limit 91개 exact 일치
  - 실패 0
- `node tools/msw/audit_priority1_adoption.cjs`: PASS
  - 1순위 패키지 5개 및 8,470개 행위 사례 유지
  - 실패 0
- `git diff --check`: PASS

## Maker 빌드

- Workspace Refresh 후 Build Console
- Error 0
- Warning 0

## Maker 런타임

서버 초기화:

- `DE-P2 CATALOGS_READY sets=7`
- `DE-PERSIST DOMAIN_REGISTRY_OK domains=12`
- `DE-PH3 PLAYER_COMPONENTS_READY ... domains=12`
- `DE-PH3 ATOMIC_SAVE_OK reason=FACT_OUTBOX_APPEND keys=1`
- `DE-PH3 ATOMIC_SAVE_OK reason=FACT_OUTBOX_DRAIN keys=3`
- `DE-P2 FACTS_DRAINED count=2`
- `DE-PH3 LOAD_OK keys=12`
- 런타임 Error/Exception/InvalidExecSpace/NotSupported 0

정식 `_UIScreenStateLogic:Navigate` 경로:

| Action | 화면 소유권 | 서버 응답 | 결과 |
|---|---|---|---|
| `OPEN_LIVEOPS` | `MODAL/LIVEOPS` | `GetLiveOps OK` | PASS |
| `OPEN_OBJECTIVES` | `MODAL/OBJECTIVES` | `GetObjectives OK` | PASS |
| `OPEN_DIALOG` | `MODAL/DIALOG` | `StartDialog OK` | PASS |
| `OPEN_MAILBOX` | `MODAL/MAILBOX` | `GetGeneralMail OK` | PASS |
| `OPEN_OPERATIONS_ADMIN` | `MODAL/OPERATIONS_ADMIN` | 로컬 운영 셸 | PASS |
| `OPEN_OPERATOR_COMMAND` | `MODAL/OPERATOR_COMMAND` | `GetOperatorCommands OK` | PASS |

렌더 상태 로그:

- LiveOps visible rows: 0 (종료 상태 이벤트만 존재하며 빈 배열 응답 정상)
- Objectives: 전체 5, QUEST 탭 표시 3
- Dialog: `INTRO_1`, 화자 `길드 안내원`, 본문 길이 44
- General mail: 1
- Operator commands: 6
- 영속 상태: quest 1, achievement 1, mail 1, pending facts 0, fact receipts 2

Published Play의 운영 명령 권한은 운영자 roster가 연결되기 전까지 의도적으로 fail-closed다.

## 2026-08-11 재검토 보완 검증

이번 재검토에서 확인된 구조·런타임 문제를 모두 수정한 뒤 다시 검증했다.

- Maker Build Console: 511 logs, `Error 0`
- Maker 새 Play 세션 초기화: 런타임 `Error 0`
- `DE-P2 CATALOGS_READY sets=7 domains=5`
- `DE-P2 FLAGS_READY count=7`
- `RequestRateLimitData`: Server Request 95개와 exact 일치
- `LocalizedUIBindingData`: 640행 exact 계약 일치
- `node tools/msw/audit_priority2_adoption.cjs`: PASS, package hash 7/7, failures 0
- P2 UI 7개 lint: clean
- P2 UI suite 및 Mailbox builder 2회 연속 실행: 파일·바인딩 hash 변화 0
- `git diff --check`: PASS

정식 `Navigate` 경로 재검증 결과:

| Action | 화면 소유권 | 응답 | 런타임 오류 |
|---|---|---|---|
| `OPEN_LIVEOPS` | `MODAL/LIVEOPS` | `GetLiveOps OK` | 0 |
| `OPEN_OBJECTIVES` | `MODAL/OBJECTIVES` | `GetObjectives OK` | 0 |
| `OPEN_MAILBOX` | `MODAL/MAILBOX` | `GetGeneralMail OK` | 0 |
| `OPEN_DIALOG` | `MODAL/DIALOG` | `StartDialog OK` | 0 |
| `OPEN_OPERATIONS_ADMIN` | `MODAL/OPERATIONS_ADMIN` | `GetOperatorCommands OK` | 0 |
| `OPEN_OPERATOR_COMMAND` | `MODAL/OPERATOR_COMMAND` | `GetOperatorCommands OK` | 0 |

추가 통제 시험:

- 모든 기능 플래그가 `false`일 때 `OPEN_LIVEOPS`는 `DE-P2 ROUTE_BLOCKED`를 남기고 `PRODUCT_HOME`을 유지했다.
- 테스트 중 활성화한 플래그 7개는 검증 종료 전에 모두 `false`로 복원했고, 클라이언트 스냅샷 갱신 후 차단 상태를 재확인했다.
- 공유 저장 GET 장애 주입은 `LAST_KNOWN_GOOD`, `stale=true`, `injected=true`로 복구했다.
- Objective/Dialog/Operator의 MSW 중첩 테이블 `JSONEncode` 오류를 명시적 wire DTO 인코딩으로 제거했다.

전체 release/localization 감사에는 P1 및 미사용 공식 샘플 UI를 포함한 기존 전역 부채가 남아 있으나, P2 전용 감사와 P2 UI 경로에는 실패가 없다.

## 2026-08-11 최종 수정 검증

정적 검증:

- `audit_priority2_adoption.cjs`: PASS, package/archive/README hash 7/7, server RPC 99개와 rate-limit/owner mapping exact 일치
- `audit_priority1_adoption.cjs`: PASS, P1 회귀 0건, priority queue behavior 8,470 case 통과
- `audit_ui_qa.cjs`: PASS, 기존 production UI와 P2 modal UI를 함께 검사
- `audit_localization.cjs`: PASS, locale 1,920개, 현재 UI binding 549개, 실패 0건
- `git diff --check`: PASS

Maker 검증:

- Refresh 후 Build Console: 476 logs, `Error 0`
- Play 부팅: `DE-SECURITY RATE_LIMITS_READY ... functions=99`, `DE-P2 CATALOGS_READY sets=7 domains=5`, runtime `Error 0`
- 기능 비활성 상태 `OPEN_LIVEOPS`: `DE-P2 ROUTE_BLOCKED flag=EVENT_BOARD_ENABLED`, owner는 `MODAL/PRODUCT_HOME` 유지
- transient client snapshot으로 정식 Navigate 경로만 사용해 `OPEN_OBJECTIVES → OPEN_DIALOG → OPEN_LIVEOPS`를 검증했다. owner는 각각 `MODAL/OBJECTIVES`, `MODAL/DIALOG`, `MODAL/LIVEOPS`였고, Dialog 중단 시 `DE-UI OVERLAY_OWNER_ABANDONED action=OPEN_LIVEOPS screen=DIALOG`가 기록됐다.

## 2026-08-11 통합 회귀 보완 및 재검증

후속 UI 변경으로 발생했던 Dispatch RecycleScrollView 셀의 기본 알파 회귀와 제거된 정비 UI 경로 8개의 현지화 바인딩 잔존을 정본 builder/생성기에서 수정했다.

- `audit_priority1_adoption.cjs`: PASS, package hash 5/5, PriorityQueue 8,470 case, UI QA/localization 통합 gate 포함
- `audit_priority2_adoption.cjs`: PASS, package hash 7/7, RPC/rate-limit 99/99, UI QA/localization 통합 gate 포함
- `audit_ui_qa.cjs`: PASS, failure 0, warning 0
  - `PartyStatusHudUI`, `GMMessageBannerUI`를 검사 범위에 추가
  - PC `1920x1080`, Mobile landscape `960x540` 기준의 stretch SafeArea 계약 확인
  - P2 장문 표면 8곳의 `BestFit`, `MinSize >= 18`, wrap/ellipsis overflow 계약 확인
- `audit_localization.cjs`: PASS, 바인딩 537개, 누락 UI 경로 0
- 관련 UI builder 11개 산출물 반복 실행 hash 변화 0
- Maker Refresh 후 build log: Error 0 (`Info 450`, `Warning 7`)
- Maker Play runtime: Error 0 (`Info 3184`, package와 무관한 auto baseline 성능 Warning 1)

정식 Navigate 소유권 확인:

- P1 `OPEN_MANAGEMENT` → `MODAL/MANAGEMENT`
- P1 `OPEN_DUNGEON_EXPEDITION` → `MODAL/DUNGEON_EXPEDITION`
- P2 `OPEN_OBJECTIVES` → `MODAL/OBJECTIVES`
- P2 `OPEN_LIVEOPS` → `MODAL/LIVEOPS`
- P2 `OPEN_DIALOG` → `MODAL/DIALOG`
- P2 `OPEN_OPERATIONS_ADMIN` → `MODAL/OPERATIONS_ADMIN`
- P2 `OPEN_OPERATOR_COMMAND` → `MODAL/OPERATOR_COMMAND`
- P2 `OPEN_MAILBOX` with GENERAL payload → `MODAL/MAILBOX`

P2 화면 검증에는 영속 feature flag나 운영자 roster를 변경하지 않고 `Priority2FeatureClientLogic:ApplySnapshot`의 클라이언트 임시 스냅샷을 사용했다. 실제 published 권한·플래그 정책은 변경하지 않았다.
- 검증 snapshot은 `{}`/unauthorized로 복원하고 `OPEN_PRODUCT_HOME`으로 돌아간 뒤 `MODAL/PRODUCT_HOME`을 확인했다. 영속 operational flag는 변경하지 않았다.
