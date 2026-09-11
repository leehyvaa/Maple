> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/Operations/Runtime_UI_Verification.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# UI ScreenRoot 표시 상태 보강 방안

작성일: 2026-08-31  
대상: `UIScreenStateLogic`과 독립 화면의 `ScreenRoot.Enable` 소유권

## 1. 결론

현재 구조인 **UIGroup 루트 활성 유지 + 자식 `ScreenRoot.Enable` 전환**을 유지한다.
항상 실행되는 UIShell `@Logic`이 각 독립 화면의 자식 루트를 관리하고, UIGroup 하위
엔티티의 생명주기가 루트 비활성화로 중단되지 않도록 상위 UIGroup을 일괄 비활성화하는
방식으로 변경하지 않는다. 화면 진입은 계속
`_UIScreenStateLogic:Navigate(action, payloadJson)`만 사용한다.

이번 변경은 표시 전략을 교체하는 작업이 아니라, 현재 전략이 깨졌을 때 런타임 로그가
즉시 실패를 드러내도록 화면 소유권 검증을 보강하는 작업이다.

## 2. 변경 전 실측

Maker Play Test에서 `Navigate()`로 동일 세션 안에서 전환했다.

| 단계 | 화면 소유권 | 상위 UIGroup | 활성 자식 ScreenRoot |
|---|---|---|---|
| `OPEN_PRODUCT_HOME` | `MODAL / PRODUCT_HOME` | Headquarters·Maintenance·Base 모두 `true` | Headquarters만 `true` |
| `OPEN_MANAGEMENT` | `MODAL / MANAGEMENT` | Headquarters·Maintenance·Shop 모두 `true` | Maintenance만 `true` |

`DE-UI TRANSITION_DONE`이 두 전환 모두 출력되었고, 대상이 아닌 자식 ScreenRoot는
비활성화되었다. 현재 화면 전환 동작 자체는 정상이다.

## 3. 수정 범위

`UIScreenStateLogic`에 다음 진단을 추가한다.

1. 등록된 모달 자식 루트 중 실제 활성 개수를 계산한다.
2. `ShowBase()`는 활성 모달 수가 0인지 실측해 로그로 남긴다.
3. `OpenExclusive()`는 활성 모달 수가 정확히 1인지 실측해 로그로 남긴다.
4. 등록 경로의 엔티티를 찾지 못하면 조용히 무시하지 않고 경고를 남긴다.
5. 시작 초기화 완료 로그에도 활성 모달 수를 포함한다.

## 4. 변경하지 않는 항목

- `.ui`의 UIGroup 루트 활성 정책
- 각 화면의 `ScreenRoot` 경로와 UUID
- `Navigate → Transition → Coordinator → OpenExclusive` 흐름
- 화면별 `Open()`의 데이터 렌더링 책임
- GroupOrder와 시각 레이아웃

## 5. 합격 기준

- Maker Build Console의 Error가 0이다.
- 시작 시 `DE-UI STATE_READY ... modalCount=0`이 출력된다.
- `OPEN_PRODUCT_HOME`, `OPEN_MANAGEMENT` 전환이 `DE-UI TRANSITION_DONE`으로 완료된다.
- 두 전환 모두 `DE-UI OWNER_INVARIANT_OK`를 출력한다.
- 모달 화면에서 활성 `ScreenRoot`는 정확히 하나다.
- `DE-UI ROOT_MISSING`, `DE-UI OWNER_INVARIANT_FAIL`, 전환 복구 또는 런타임 오류가 없다.

## 6. 롤백 기준

빌드 오류, 화면 전환 실패, 모달 활성 개수 불일치가 발생하면
`UIScreenStateLogic`의 진단 보강만 되돌린다. UI 파일과 화면별 컨트롤러는 이번 변경에
포함되지 않으므로 롤백 대상이 아니다.
