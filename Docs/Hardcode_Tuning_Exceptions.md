# Hardcode Tuning 예외 등록 (2026-07-26)

`node tools/msw/hardcode_inventory.cjs` 기준 **튜닝 후보 85건** 재심사 결과입니다.  
운영자가 라이브 밸런스로 바꿀 값이 아닌 항목은 코드 유지가 정당합니다.

## 분류 요약

| 분류 | 건수(근사) | 판정 |
|---|---:|---|
| validationNumbers | 197 | 카탈로그 파싱 상한·스키마 불변 — **코드 유지** |
| algorithmNumbers | 96 | 결정론/리플레이 salt·계수 — **코드 유지** |
| protocolNumbers | 60 | RPC·저장 식별자·RUID 길이 — **코드 유지** |
| fixtureNumbers | 33 | 준비성 샘플·프로브 — **코드 유지** |
| tuningNumberCandidates | 85 | 아래 상위 파일 재심사 |
| structuralNumbers | 7348 | schemaVersion 등 — **감사 제외** |

## 튜닝 후보 85건 — 파일별 판정

| 파일 | 건수 | 판정 |
|---|---:|---|
| `DungeonCatalogLogic.mlua` | 28 | 대부분 그래프/노드 구조 상한·검증 — **유지**. 신규 밸런스 키는 `ExplorationNumericRuleData`로만 추가 |
| `DungeonCatalogLoaderLogic.mlua` | 18 | CSV 파싱 bound·필수 필드 검증 — **유지** |
| `ManualExplorationUILogic.mlua` | 13 | UI 레이아웃·타이머 간격 — Presentation Rule CSV 이관 **후보**(우선순위 낮음) |
| `MonsterNodeCombatFSMLogic.mlua` | 12 | `MONSTER_FSM_UPDATE_SECONDS` 등 — **이관 완료** (`ExpeditionPresentationRuleData`) |
| `ManualExplorationMapViewPolicyLogic.mlua` | 9 | 맵 뷰 정책 — Rule CSV 연동 **후보** |
| 기타 40+ 파일 | ≤5 each | 대부분 validation/algorithm — **유지** |

## 신규 CSV 이관 기준 (향후)

다음 조건을 **모두** 만족할 때만 CSV로 이관합니다.

1. 운영자/기획이 라이브에서 조정할 밸런스·연출 타이밍 값
2. 결정론 salt·프로토콜 코드·파싱 상한이 아님
3. 대응 Rule CSV 행과 Catalog getter가 이미 존재하거나 같은 PR에서 추가

## 감사 연동

- `node tools/msw/hardcode_inventory.cjs` — 후보 탐지
- `node tools/msw/audit_release.cjs` — 릴리스 게이트 (combat_regression 포함)
- 본 문서 — 85건 예외 근거 (분기별 재심사 시 갱신)


<!-- MAPLE_FLAT_COMBAT_V4 -->
## 2026-07-26 이관

`ManualExplorationUILogic` 13개와 `ManualExplorationMapViewPolicyLogic` 9개 표시 튜닝 후보는 각각 `ManualPresentationRuleData`와 지도 표시 정책 데이터의 소유 항목으로 분류했다. 신규 전투 상수는 코드 리터럴이 아니라 `CombatSpatialRuleData`/`WeaponReachRuleData`에서만 관리한다.
