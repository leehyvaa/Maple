> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/Operations/Runtime_UI_Verification.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# UI ScreenRoot 표시 상태 변경 전후 런타임 테스트

시험일: 2026-08-31  
대상 변경: `UIScreenStateLogic`의 화면 소유권 실측 로그와 누락 경로 경고  
테스트 환경: MSW Maker Play Test, client context

## 1. 시험 목적

상위 UIGroup을 활성 상태로 유지하면서 독립 화면의 자식 `ScreenRoot.Enable`만 배타적으로
전환하는 현재 구조가 정상인지 확인한다. 변경 후에는 기존 표시 동작을 유지하면서,
활성 모달 수가 계약과 다르면 로그에서 즉시 실패로 식별되는지도 확인한다.

화면 진입은 전부 `_UIScreenStateLogic:Navigate(...)`를 사용했다. 화면별 `Open()`이나
`OpenExclusive()`를 테스트 스크립트에서 직접 호출하지 않았다.

## 2. 시험 절차

1. Maker를 정지하고 로그를 지운 뒤 workspace를 Refresh했다.
2. Build Console에서 Error 수를 확인했다.
3. Play Test를 시작하고 client context를 확인했다.
4. `Navigate("OPEN_PRODUCT_HOME", "")` 실행 후 `DE-UI TRANSITION_DONE`을 기다렸다.
5. UIGroup과 Headquarters·Maintenance 자식 `ScreenRoot.Enable` 값을 기록했다.
6. 같은 세션에서 `Navigate("OPEN_MANAGEMENT", "")`를 실행했다.
7. 전환 완료 후 같은 엔티티 상태와 활성 모달 개수를 기록했다.
8. normal/build 로그의 오류와 화면 소유권 경고를 확인했다.

## 3. 변경 전 결과

| 단계 | CurrentLayer / CurrentScreen | 상위 UIGroup | 자식 ScreenRoot | 판정 |
|---|---|---|---|---|
| Product Home | `MODAL / PRODUCT_HOME` | HQ=`true`, Maintenance=`true`, Base=`true` | HQ=`true`, Maintenance=`false` | PASS |
| Management | `MODAL / MANAGEMENT` | HQ=`true`, Maintenance=`true`, Shop=`true` | HQ=`false`, Maintenance=`true`, Shop=`false` | PASS |

확인 로그:

- `DE-UI TRANSITION_DONE action=OPEN_PRODUCT_HOME layer=MODAL screen=PRODUCT_HOME`
- `DE-UI TRANSITION_DONE action=OPEN_MANAGEMENT layer=MODAL screen=MANAGEMENT`
- 두 단계 모두 대상이 아닌 자식 `ScreenRoot`가 `false`였다.
- 상위 UIGroup은 `true`로 유지되었다.

변경 전 구현은 `modalCount=1`을 고정 문자열로 출력했으므로, 로그 자체가 실제 활성 개수를
측정했다는 증거는 제공하지 못했다.

## 4. 변경 후 결과

### 4.1 빌드·초기화

| 항목 | 결과 | 판정 |
|---|---:|---|
| Build Console 전체 | 538건 (`Info` 529, `Warning` 9) | 참고 |
| Build Error | 0 | PASS |
| 초기 활성 모달 수 | `DE-UI STATE_READY ... modalCount=0` | PASS |

기존 Info/Warning은 이번 대상 변경의 Error가 아니며, `UIScreenStateLogic` 관련 새 빌드
진단은 없었다.

### 4.2 화면 전환

| 단계 | CurrentLayer / CurrentScreen | 상위 UIGroup | 자식 ScreenRoot | 실측 모달 수 | 판정 |
|---|---|---|---|---:|---|
| Product Home | `MODAL / PRODUCT_HOME` | HQ=`true`, Maintenance=`true`, Base=`true` | HQ=`true`, Maintenance=`false` | 1 | PASS |
| Management | `MODAL / MANAGEMENT` | HQ=`true`, Maintenance=`true`, Shop=`true` | HQ=`false`, Maintenance=`true`, Shop=`false` | 1 | PASS |

긍정 증거:

- `DE-UI OWNER_INVARIANT_OK layer=MODAL screen=PRODUCT_HOME modalCount=1`
- `DE-UI TRANSITION_DONE action=OPEN_PRODUCT_HOME layer=MODAL screen=PRODUCT_HOME`
- `DE-UI OWNER_INVARIANT_OK layer=MODAL screen=MANAGEMENT modalCount=1`
- `DE-UI TRANSITION_DONE action=OPEN_MANAGEMENT layer=MODAL screen=MANAGEMENT`

부정 조건 검사:

- `DE-UI ROOT_MISSING`: 0건
- `DE-UI OWNER_ROOT_UNREGISTERED`: 0건
- `DE-UI OWNER_INVARIANT_FAIL`: 0건
- `TRANSITION_ROUTE_FAILED` / `TRANSITION_RECOVER`: 0건
- 최종 normal 로그: 52건 모두 `Info`, Error 0
- `node tools/msw/audit_ui_qa.cjs`: `ok=true`, failure 0

UI QA audit의 기존 작은 글자 경고 3건은 `ManualExplorationUI`의 22px 상태 칩이며 이번
변경 범위와 무관하다.

Maker 스크린샷도 변경 전후 각각 캡처했지만, 화면 소유권 판정은 스크린샷이 아니라
`TRANSITION_DONE`, 엔티티 `Enable` 값, 실측 `modalCount` 로그를 근거로 했다.

## 5. 전후 비교와 최종 판정

| 비교 항목 | 변경 전 | 변경 후 |
|---|---|---|
| 화면 표시 전략 | UIGroup 유지 + 자식 ScreenRoot 전환 | 동일 |
| Product Home → Management 배타 전환 | 정상 | 정상 |
| 활성 모달 수 로그 | 고정 문자열 | 실제 엔티티 상태를 계산 |
| 잘못된 UI 경로 | 조용히 무시 | `ROOT_MISSING` 경고 |
| 계약 위반 식별 | 별도 수동 조회 필요 | `OWNER_INVARIANT_FAIL`로 즉시 식별 |

**최종 판정: PASS.** 현재 방식은 유지하는 것이 적절하며, 이번 변경으로 정상 동작을
바꾸지 않고 화면 소유권의 관측 가능성과 회귀 진단만 강화되었다.
