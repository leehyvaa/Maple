# Hardcode Tuning 예외 등록

최종 실측: **2026-07-27** (`node tools/msw/inventory/hardcode_inventory.cjs --summary`)
운영자가 라이브 밸런스로 바꿀 값이 아닌 항목은 코드 유지가 정당합니다.

## 기준선 이력 — 왜 숫자가 세 번 바뀌었나

| 시점 | `tuningNumberCandidates` | 원인 |
|---|---:|---|
| 2026-07-26 (본 문서 초판) | 85 | 초판 등록. 당시 검출기는 fixture/algorithm/protocol 분리가 불완전 |
| 2026-07-26 (계획서 §0 실측) | 216 | 같은 날 독립 실측. 분류 버킷이 아직 분리되지 않아 fixture 상수까지 튜닝 후보로 집계 |
| **2026-07-27 (현재 정본)** | **151** | F12-1 이행 — `fixtureNumberReferences`(138) / `algorithmNumberReferences`(101) / `protocolNumberReferences`(55)가 별 버킷으로 분리됨 |

> ⚠️ 계획서 §9 R-7 항목은 "실측 216으로 갱신"이라고 지시하지만 **그 숫자는 이미 낡았다.**
> 216은 fixture·algorithm 상수를 튜닝 후보로 오집계한 값이고, F12-1이 이행된 뒤의 실측은 151이다.
> 지시서의 숫자를 그대로 옮겨 적는 것은 §9.4-9(지표를 만들어내는 것과 문제 해결은 다르다)의 재발이므로
> 본 문서는 **재실행한 실측값**을 기록한다.

## 분류 요약 (2026-07-27 실측)

| 분류 | 건수 | 판정 |
|---|---:|---|
| `presentationCopyCandidates` | 0 | 플레이어 노출 문자열은 LocaleDataSet 이관 완료 |
| `tuningNumberCandidates` | **151** | 아래 파일별 재심사 |
| `validationNumberReferences` | 189 | 카탈로그 파싱 상한·스키마 불변 — **코드 유지** |
| `fixtureNumberReferences` | 138 | 준비성 샘플·결정론 fixture — **코드 유지** |
| `algorithmNumberReferences` | 101 | 결정론/리플레이 salt·계수 — **코드 유지** |
| `protocolNumberReferences` | 55 | RPC 결과 코드·저장 식별자·RUID 길이 — **코드 유지** |
| `structuralNumberReferences` | 7,959 | `schemaVersion`·컬렉션 구조 — **감사 제외** |
| `gameplayIdCandidates` | 7,747 | 식별자. 반복 저작 목록만 typed catalog 대상 |
| `inlineTableCandidates` | 3,007 | 대부분 일회성 DTO. 저작된 조회표만 이관 대상 |

스캔 범위: 263파일 / 후보 보유 241파일.

## 튜닝 후보 151건 — 상위 파일별 판정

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

## 신규 CSV 이관 기준

다음 조건을 **모두** 만족할 때만 CSV로 이관합니다.

1. 운영자/기획이 라이브에서 조정할 밸런스·연출 타이밍 값
2. 결정론 salt·프로토콜 코드·파싱 상한이 **아님**
3. 대응 Rule CSV 행과 Catalog getter가 이미 존재하거나 같은 커밋에서 추가

## 감사 연동

- `node tools/msw/inventory/hardcode_inventory.cjs --summary` — 후보 탐지
- `node tools/msw/audit_release.cjs` — 릴리스 게이트
- 본 문서 — 151건 예외 근거 (분기별 재심사 시 갱신)

### `TUNING_CANDIDATE_REGRESSION` — 배선 완료 (2026-07-27)

계획서 §6 / F12-3이 요구한 **기준선 초과 시 게이트 실패** 규칙이 `audit_release.cjs`에 배선되었다.

- 임계값 정본: `tools/msw/audit_baseline.json`의 `tuningNumberCandidatesExFixture` = **151**
- 측정 방식: 게이트가 `tools/msw/inventory/hardcode_inventory.cjs --summary`를 실행해
  `summary.tuningNumberCandidates`를 읽는다. 분류기를 게이트에 복제하지 않았으므로
  **본 문서가 인용한 숫자와 게이트가 강제하는 숫자는 항상 같은 코드에서 나온다.**
- 실측 확인: 151 == 151 → 통과. 임계값을 150으로 낮춰 재실행하면
  `TUNING_CANDIDATE_REGRESSION:actual=151:baseline=150`으로 게이트가 red가 되는 것까지 확인했다.
- 기준선이 정확히 현재 실측과 같으므로 **새 튜닝 후보 숫자 1건만 늘어도 게이트가 실패한다.**
  숫자를 추가해야 하면 같은 커밋에서 대응 Rule CSV로 이관해 총계를 유지한다.
  기준선 값을 올리는 커밋은 §6 규정대로 거부한다.
