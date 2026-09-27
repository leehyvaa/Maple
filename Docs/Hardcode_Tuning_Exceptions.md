# Hardcode Tuning 예외 등록

## 현재 증분 보수 상태 (2026-09-27)

선택 `TUNING_CANDIDATE_REGRESSION` 실측은 **3479 / 기준선143, FAIL_OPEN**이다. 아래 7~8월 수치는 당시 이력이며 현재 수치가 아니다. 기준선을 올리지 않고 실제 후보의 이관/분류 검토를 계속한다.

`PersistenceTextKeyCodecLogic`의 Base64 비트 분해·패딩/그룹 폭 및 Adler32의 65521 모듈러·65536 합성만 `codec_algorithm_numbers.cjs`에서 정확한 파일·메서드·전체 수식·값으로 분류한다. 메서드나 파일 전체 면제가 아니며 계수/수식이 바뀌면 다시 후보가 된다. 입력280000·stream210000·논리 이력1048576·chunk512 등 제한은 이 예외에 포함하지 않는다. 제품 코덱과 저장 형식은 변경하지 않았다. 신규 회귀는 수식 변조/다른 파일·메서드/같은 행에 덧붙인 제한을 제외하지 않는지와 실제 scanner 분류를 확인했다.

선택 게이트는 scanner·helper·기준선과 실제 `.mlua` 내용 및 구성원의 전후 지문을 보존한다. 실행 중 소스 변경·추가·삭제 또는 helper 변경은 결과를 미인정한다.

## 과거 실측 및 분류 이력

최종 실측: **2026-07-30** (`node tools/msw/audit_release.cjs`의 `hardcode` 블록 = 게이트가 실행하는
`hardcode_inventory.cjs --summary`와 같은 코드)
운영자가 라이브 밸런스로 바꿀 값이 아닌 항목은 코드 유지가 정당합니다.

> **현재 `tuningNumberCandidates` = 142, 기준선 = 142 (여유 0 — 1건만 늘어도 게이트 실패).**
> "1건만 늘어도 실패"는 **이미 복원된 상태**다. 6차 `310c231`이 기준선을 151 → 142로 내렸고,
> 같은 기간 실측이 139 → 142로 늘어 두 값이 만났다. 추가로 조일 여유는 없다.
> 아래 파일별 판정표는 151건 시점 기록이므로 총계가 9건 많다.
>
> ⚠️ 7차 계획서 D-2는 "142 → 139 하향"을 지시하지만 **그 전제가 틀렸다.** 139는 2026-07-28
> 시점 값이고 2026-07-30 재실측은 142다. 내릴 여유가 없으므로 D-2는 **"이미 달성됨"으로 종결**했다.
> 더 줄이려면 기준선 숫자 조정이 아니라 튜닝 상수의 CSV/Rule 실이관이 필요하다 — 그것은
> 콘텐츠 저작 판단이므로 게이트 위생 작업과 같은 커밋에 넣지 않는다.

## 기준선 이력 — 왜 숫자가 세 번 바뀌었나

| 시점 | `tuningNumberCandidates` | 원인 |
|---|---:|---|
| 2026-07-26 (본 문서 초판) | 85 | 초판 등록. 당시 검출기는 fixture/algorithm/protocol 분리가 불완전 |
| 2026-07-26 (계획서 §0 실측) | 216 | 같은 날 독립 실측. 분류 버킷이 아직 분리되지 않아 fixture 상수까지 튜닝 후보로 집계 |
| 2026-07-27 | 151 | F12-1 이행 — `fixtureNumberReferences`(138) / `algorithmNumberReferences`(101) / `protocolNumberReferences`(55)가 별 버킷으로 분리됨. 기준선이 이 값으로 고정됨 |
| 2026-07-28 | 139 | W8 메서드 분해 + W13 레거시 코덱 3파일 제거의 부수 효과. 기준선 151은 아직 그대로였음 |
| **2026-07-30 (현재 정본)** | **142** | 6차 `310c231`이 기준선을 151 → **142**로 하향. 같은 기간 실측이 139 → 142로 늘어 **기준선과 실측이 일치**(여유 0). 7차 D-1에서 재실측 확인 |

> ⚠️ 5차 계획서(`Archive/Architecture_Improvement_Plan_5th_20260728.md`) §9 R-7 항목은
> "실측 216으로 갱신"이라고 지시하지만 **그 숫자는 오집계였다.** 216은 fixture·algorithm 상수까지
> 튜닝 후보로 센 값이다. 지시서의 숫자를 그대로 옮겨 적는 것은 "지표를 만들어내는 것과 문제 해결은
> 다르다"의 재발이므로 본 문서는 항상 **재실행한 실측값**을 기록한다.

## 분류 요약 (2026-07-27 실측, 총계만 2026-07-28 재측정)

| 분류 | 건수 | 판정 |
|---|---:|---|
| `presentationCopyCandidates` | 0 | 플레이어 노출 문자열은 LocaleDataSet 이관 완료 |
| `tuningNumberCandidates` | **142** (07-27 기준 151, 07-28 실측 139) | 아래 파일별 재심사 |
| `validationNumberReferences` | 189 | 카탈로그 파싱 상한·스키마 불변 — **코드 유지** |
| `fixtureNumberReferences` | 138 | 준비성 샘플·결정론 fixture — **코드 유지** |
| `algorithmNumberReferences` | 101 | 결정론/리플레이 salt·계수 — **코드 유지** |
| `protocolNumberReferences` | 55 | RPC 결과 코드·저장 식별자·RUID 길이 — **코드 유지** |
| `structuralNumberReferences` | 7,959 | `schemaVersion`·컬렉션 구조 — **감사 제외** |
| `gameplayIdCandidates` | 7,747 | 식별자. 반복 저작 목록만 typed catalog 대상 |
| `inlineTableCandidates` | 3,007 | 대부분 일회성 DTO. 저작된 조회표만 이관 대상 |

스캔 범위: 263파일 / 후보 보유 241파일.

## 튜닝 후보 상위 파일별 판정 (151건 시점 스냅샷)

| 파일 | 건수 | 판정 |
|---|---:|---|
| `Exploration/Catalog/DungeonCatalogParseLogic.mlua` | 32 | CSV 파싱 bound·필수 필드 검증. Phase 1 로더 분할로 `DungeonCatalogLogic`에서 이동해 온 몫이다 — **유지** |
| `Exploration/Catalog/DungeonCatalogLoaderLogic.mlua` | 19 | 그래프 확장 상한·노드 검증 — **유지** |
| `Exploration/Catalog/DungeonCatalogLogic.mlua` | 10 | 잔여 구조 상한 — **유지**. 신규 밸런스 키는 `ExplorationNumericRuleData`로만 추가 |
| `Exploration/Catalog/ExplorationRuleCatalogLoaderLogic.mlua` | 7 | 15개 데이터셋 파싱 bound — **유지** |
| `Combat/Catalog/HeadlessCombatLoadoutCatalogLogic.mlua` | 5 | 로드아웃 슬롯 상한 — **유지** |
| `Effects/PresentationEffectCatalogLogic.mlua` | 5 | 연출 기본값. 라이브 조정 대상이면 `PresentationAssetData` 이관 후보 — **재심사 대상** |
| `Combat/HeadlessCombatUnitTargetLogic.mlua` | 4 | 전투 상수는 `CombatSpatialRuleData`/`CombatRuntimeRuleData` 소유. 잔여는 검증 bound — **유지** |
| `Shared/Persistence/PersistenceDomainRegistrySupportLogic.mlua` | 4 | 도메인 키 길이·정렬 상한 — **유지** |
| `Facility/Policy/FacilityScoutPolicyLogic.mlua` | 3 | 스카우트 밴드 경계. `FacilityScoutBandData` 소유값 외 잔여 — **유지** |
| `Exploration/UI/ManualExplorationEncounterScenePresenterLogic.mlua` | 3 | 연출 타이밍 — **재심사 대상** |
| 기타 파일 | ≤2 each | 대부분 validation/algorithm — **유지** |

이관 완료로 0건이 된 항목: `ManualExplorationUILogic`, `ManualExplorationMapViewPolicyLogic`
(UI 타이머·지도 표시 폭·해시·레이아웃을 `ManualPresentationRuleData` / `UIPresentationRuleData` /
전용 Rule Catalog로 이관).

## 등록된 알고리즘 예외 — easing 곡선 계수 (2026-08-31)

`UIMotionRunnerSupportLogic:Ease`의 계수(`OUT_BACK`의 overshoot `1.70158`, `IN_OUT_CUBIC`의
중점 분기·3차 계수)는 `hardcode_inventory.cjs`에서 `easing-curve-polynomial`로 분류해
`algorithmNumberReferences`에 넣는다. **CSV로 빼지 않는다.**

근거: 이 숫자들은 조절값이 아니라 **곡선의 정의 자체**다. 기획자는 계수를 만지는 게 아니라
`UIMotionPresetData.easeKind` 열에서 **곡선을 이름으로 고른다.** 계수를 CSV로 열어 두면 한 행을
바꿨을 때 그 이름의 곡선이 프로젝트 전역에서 조용히 다른 곡선이 된다 — 운영자가 조절 가능한 값을
늘리는 게 아니라 이름의 의미를 불안정하게 만드는 변경이다. 실제 연출 감각은 preset 행의
`durationSeconds`·`from/to` 값으로 조절하며, 그쪽은 전부 CSV에 있다.

이 분류 도입으로 `algorithmNumberReferences`가 99 → 114로 늘고
`tuningNumberCandidates`는 671 → 647로 **줄었다**(UI 모션 수치의 CSV 이관 효과 포함).

> ⚠️ **미해결 (본 작업 범위 밖)**: 현재 게이트는
> `TUNING_CANDIDATE_REGRESSION:actual=647:baseline=143`으로 red다. 게이트가 읽는 실측은
> `summary.tuningNumberCandidates`(647)인데 비교 기준선은 `audit_baseline.json`의
> `tuningNumberCandidatesExFixture`(143)라서 **서로 다른 두 지표를 비교하고 있다**
> (같은 파일의 `tuningNumberCandidates` 키는 802다). 아래 "142 / 여유 0" 서술도 이 시점 실측과
> 맞지 않는다. 이 불일치는 UI 모션 작업 이전부터 존재했고 이번 변경으로 늘지도 줄지도 않았으므로,
> 기준선 숫자를 손대는 대신 사실만 기록한다. **기준선을 올려 green을 만드는 커밋은 계속 거부 대상이다.**

## 이관 완료 — 로딩 팁 회전 간격 (2026-08-31)

`UITransitionOverlaySupportLogic:AdvanceTips`가 들고 있던 회전 간격 리터럴 `1.5`를
`UIPresentationRuleData.csv`의 `UI_TRANSITION_TIP_ROTATE_SECONDS`(1.5 / 0.2~10)로 옮기고
`UIPresentationRuleCatalogLogic:RequiredRuleIds()`에 등록했다. 이 값은 플레이어가 팁을 읽는
속도이므로 아래 이관 기준 세 조건을 모두 만족한다 — 결정론 salt도 파싱 상한도 아니고, 대응 Rule
CSV와 getter가 같은 변경에 포함됐다.

리터럴은 UI 모션 모듈화 이전 `UITransitionLogic`에 있던 것이 새 클래스로 그대로 따라온
것이었다. 카탈로그가 fail-closed 화이트리스트라서 행과 `RequiredRuleIds()` 등록 중 하나만
빠지면 `DE-DATA UIPRESENTATION_RULE_CATALOG_INVALID`로 전체 로드가 거부된다.

## 신규 CSV 이관 기준

다음 조건을 **모두** 만족할 때만 CSV로 이관합니다.

1. 운영자/기획이 라이브에서 조정할 밸런스·연출 타이밍 값
2. 결정론 salt·프로토콜 코드·파싱 상한이 **아님**
3. 대응 Rule CSV 행과 Catalog getter가 이미 존재하거나 같은 커밋에서 추가

## 감사 연동

- `node tools/msw/inventory/hardcode_inventory.cjs --summary` — 후보 탐지
- `node tools/msw/audit_release.cjs` — 릴리스 게이트
- 본 문서 — 예외 근거 (분기별 재심사 시 갱신)

### `TUNING_CANDIDATE_REGRESSION` — 배선 완료 (2026-07-27)

**기준선 초과 시 게이트 실패** 규칙이 `audit_release.cjs`에 배선되어 있다.

- 임계값 정본: `tools/msw/audit_baseline.json`의 `tuningNumberCandidatesExFixture` = **142**
- 측정 방식: 게이트가 `tools/msw/inventory/hardcode_inventory.cjs --summary`를 실행해
  `summary.tuningNumberCandidates`를 읽는다. 분류기를 게이트에 복제하지 않았으므로
  **본 문서가 인용한 숫자와 게이트가 강제하는 숫자는 항상 같은 코드에서 나온다.**
- 규칙 발동 실증: 임계값을 실측보다 1 낮춰 재실행하면
  `TUNING_CANDIDATE_REGRESSION:actual=<n>:baseline=<n-1>`로 게이트가 red가 되는 것을 확인했다.
- 2026-07-30 실측은 **142**로 **기준선과 같다(여유 0)**. "1건만 늘어도 실패"가 이미 발동 상태이므로
  추가 하향 여유가 없다. 숫자를 추가해야 하면 같은 커밋에서 대응 Rule CSV로 이관해 총계를 유지한다.
  **기준선 값을 올리는 커밋은 거부 대상이다.**
