# Hardcode Tuning 예외 등록

## 현재 상태 (2026-09-29, H0~H5 완료)

[하드코딩 정리 계획](../Archive/DungeonExplorers_Hardcode_Tuning_Cleanup_Plan_20260927.md)에서 밸런스·운영·콘텐츠 수치를 데이터로 이관했다. 정식 선택 `TUNING_CANDIDATE_REGRESSION`은 **actual=0 / limit=0, PASS_NEW**다. 기준선은 올리지 않고 143에서 0으로 내렸다. 신규 파일 및 기존 파일별 후보 증가도 별도 경고한다.

최종 inventory는 697파일, 튜닝 후보 0, 개별 원문 예외 955건이다. 표현 1,308·플랫폼 448·형식 163·공학 한계 107을 별도로 보고한다. 코드에 남긴 수치 2,981건의 원장 대조는 미대조 0·위반 0이다. 이는 모든 숫자를 없앴다는 의미가 아니라 아래 사용자 결정과 J1~J5 계약을 보존한 결과다.

### 사용자 결정 (2026-09-27)

- **연출·색상·UI 좌표는 코드에 둔다.** 튜닝 후보가 아니라 `presentationNumberReferences`로 따로 센다. 요약에 계속 숫자로 보고하되 게이트는 걸지 않는다.
- 판정은 파일 이름이 아니라 `tools/msw/class_roles.csv`의 역할(`UI`·`UISHELL`·`PRESENTATION`) 기준이다.
- 표현 역할 클래스라도 가격·보상·확률·경험치·레벨·에너지·재화·피해·HP·파티 규모 같은 게임 의미 단어가 있는 줄, 서버 요청·응답과 관련된 줄, `x.field or N` 형태의 기본값, `#x` 길이 비교는 튜닝 후보로 남는다.
- 서버가 점수를 받아 보상에 쓰는 미니게임 표현 클래스(`ManualExplorationMiniGame{Timing,Hazard,Motion,Controller}Logic`)는 역할 전체 규칙을 적용하지 않는다. 색상·UI 좌표 인자만 표현으로 간다.
- 라이브 중 바꿀 법한 값(J6 밸런스·J7 운영 정책·J8 코드 안 콘텐츠 정의)은 이관한다. 애매하면 이관 쪽으로 판정한다.

### H2 분류 당시 기록 (2026-09-27, `tools/msw/lib/retained_number_patterns.cjs`)

기존 분류 규칙이 모두 튜닝 후보로 남긴 숫자에만 적용한다. 기존 버킷(structural·validation·fixture·algorithm·protocol·vendor)의 구성원은 H2 전후로 한 줄도 달라지지 않았다. 파일·메서드 전체 면제는 없고 값과 식의 위치로만 판정한다.

| 버킷 | 건수 | 판정 근거 |
|---|---:|---|
| `tuningNumberCandidates` | 1491 | 이관 대상 (게이트) |
| `presentationNumberReferences` | 1290 | `Color(...)` 인자, UI 트랜스폼에 대입되는 `Vector` 인자, `FontSize`·`GroupAlpha`·모션 키, 표현 역할 클래스의 게임 의미 없는 줄 |
| `platformContractNumberReferences` | 426 | DataStorage 결과 코드, 정수 한계(2^53−1 등), 초기값 센티넬, 시간 단위·basis point·4000바이트 크레딧 단위 변환, 달력 필드, 최상위 형제 순서 |
| `encodingNumberReferences` | 158 | `string.sub/byte/char/rep` 위치 인자, UTF-8 바이트 범위, RUID 길이 |
| `engineeringLimitNumberReferences` | 108 | 같은 줄에서 입력을 거부하는 깊이·노드 수·식별자 길이·payload 바이트 상한, 재시도 횟수 |

운영자가 바꿀 만한 한도(수신자 1800, 첨부 420000바이트, 보관 일수, 요청 간격, 대기열 크기)는 어느 규칙에도 걸리지 않게 두어 튜닝 후보로 남겼다. 반올림 단계(`ceil(x / 100) * 100`), 크기로 쓰인 `2000000`도 마찬가지다.

### H1 초기 판정 원장과 검증 (2026-09-27)

- 원장: `tools/msw/fixtures/tuning_candidate_ledger.json`. H2 전 튜닝 후보 3473건 전부에 J1~J8을 붙였다. 분포는 J1 1269, J2 445, J3 309, J4 237, J5 27, J6 772, J7 298, J8 116.
- 판정 규칙(`tools/msw/probes/tuning_candidate_ledger.cjs`)은 분류기와 따로 작성했고 게임 의미 단어가 더 넓다. H2가 코드 유지로 옮긴 1982건은 모두 원장에서 J1~J5다(`--check`, 미대조 0).
- `PlacementCombatGridLogic`의 격자 좌표는 `unit.positionMilli`로 들어가 전투 거리·사거리 판정에 쓰이므로 J6(이관)으로 판정했다. 기본 배치 셀 표와 공유 보스 배치 표는 J8이다.
- 회귀: `tools/msw/tests/tooling/retained_number_patterns.test.cjs`. UI 클래스의 `price = 1200`·`rewardGold = 300`은 튜닝 후보로 남고, 도메인 클래스에서는 `Color(...)` 인자만 표현으로 가며, 파일 이름이 아니라 역할로 판정하고, 새 파일의 밸런스 숫자는 튜닝 후보로 잡힌다. 원장 대조도 같은 테스트에서 한다. 분류기를 약하게 만든 변형 4종(게임 의미 단어 검사 제거, 반올림 단계 예외 제거, 결과 코드 규칙 확대, 도메인 모션 키 허용)은 모두 테스트가 실패로 잡았다.
- 선택 게이트 입력 지문에 `retained_number_patterns.cjs`와 `class_roles.csv`를 추가했다. 실행 중 둘 중 하나가 바뀌면 결과를 인정하지 않는다.

### 전투·리플레이 기준값

기존 v11 기대 지문 6개를 유지한다. 2026-09-29 Maker에서 6종×2회 실행, 전체 cue 동일·계약 28개 true·dropped=0을 확인했다. 실제 진단 로그는 `tools/msw/fixtures/combat_determinism_runtime.log`, 검증한 sourcePin은 `combat_expected_fingerprints.json`에 기록하며 `combat_regression.cjs`로 현재 소스와 대조한다. 최종 17:44~17:50 실행은 소스 지문 변화 없이 통과했으며 상세 근거는 계획서 §9.14가 정본이다.

### 정확한 원문 예외와 파일 경고

`tuning_line_exceptions.json`은 파일·메서드·정규화한 전체 원문·값·숫자 순번·같은 원문 순번을 모두 대조한다. 파일/메서드 전체 면제는 없고 stale·중복·J6~J8 등록은 실패한다. `tuning_file_baseline.json`은 현재 모든 파일과 신규 파일의 기준을 0으로 둔다. 총합 감소가 다른 파일의 증가를 숨기지 못하도록 inventory·선택 감사·전체 감사가 파일별 경고를 보고한다.

## 이전 서술 정정 (2026-09-27)

아래 2026-08-31 항목의 "게이트가 `summary.tuningNumberCandidates`와 `tuningNumberCandidatesExFixture`라는 **서로 다른 두 지표를 비교**한다"는 서술은 틀렸다. 과거 11개 시점의 코드에 당시 분류기와 현재 분류기를 각각 돌리면 결과가 거의 같고(차이 최대 약 40건), 기준선 143은 2026-08-07 실측과 같은 지표다. 143 → 3473 증가는 `.mlua`가 277개에서 682개로 늘어난 실제 코드 증가다(계획서 §1.1). `Docs/plan/DungeonExplorers_Incremental_Audit_Repair_Plan_20260925.md`의 "지표 불일치 blocker" 기록도 이 서술을 인용한 것이다.

## 증분 보수 기록 (2026-09-27 이전)

H2 전 선택 실측은 3479 / 기준선143, FAIL_OPEN이었다.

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
> (같은 파일의 `tuningNumberCandidates` 키는 802다).
>
> **2026-09-27 정정:** 위 "서로 다른 두 지표" 판단은 틀렸다. 143과 647은 같은 지표이며 차이는 코드
> 증가다. 문서 맨 위 "이전 서술 정정"을 본다.
>
> 아래 "142 / 여유 0" 서술도 이 시점 실측과
> 맞지 않는다. 이 불일치는 UI 모션 작업 이전부터 존재했고 이번 변경으로 늘지도 줄지도 않았으므로,
> 기준선 숫자를 손대는 대신 사실만 기록한다. **기준선을 올려 green을 만드는 커밋은 계속 거부 대상이다.**

## 이관 완료 — 로딩 팁 회전 간격 (2026-08-31)

`UITransitionOverlaySupportLogic:AdvanceTips`가 들고 있던 회전 간격 리터럴 `1.5`를
`UIPresentationRuleData.csv`의 `UI_TRANSITION_TIP_ROTATE_SECONDS`(1.5 / 0.2~10)로 옮기고
`UIPresentationRuleCatalogLogic:RequiredRuleIds()`에 등록했다. 이 값은 플레이어가 팁을 읽는
속도이므로 아래 이관 기준 세 조건을 모두 만족한다 — 결정론 salt도 파싱 상한도 아니고, 대응 Rule
CSV와 getter가 같은 변경에 포함됐다.

> 현재 상태: 이후 구 전환 presenter(`UITransitionOverlaySupportLogic:AdvanceTips`)와 함께 이 행도
> 제거됐다. 지금의 `IllustratedLoadingLogic`은 시작 시 팁 하나를 골라 회전하지 않으므로 대응 리터럴·규칙이 없다.

리터럴은 UI 모션 모듈화 이전 `UITransitionLogic`에 있던 것이 새 클래스로 그대로 따라온
것이었다. 카탈로그가 fail-closed 화이트리스트라서 행과 `RequiredRuleIds()` 등록 중 하나만
빠지면 `DE-DATA UIPRESENTATION_RULE_CATALOG_INVALID`로 전체 로드가 거부된다.

## 신규 CSV 이관 기준

다음 조건을 **모두** 만족할 때만 CSV로 이관합니다. 2026-09-27부터는 계획서 §2의 J1~J8 판정이 우선하며, 연출·색상·UI 좌표(J1)는 1번에 해당하더라도 코드에 둡니다.

1. 운영자/기획이 라이브에서 조정할 밸런스·운영 정책 값 또는 코드 안 콘텐츠 정의
2. 결정론 salt·프로토콜 코드·파싱 상한이 **아님**
3. 대응 Rule CSV 행과 Catalog getter가 이미 존재하거나 같은 커밋에서 추가

## 감사 연동

- `node tools/msw/inventory/hardcode_inventory.cjs --summary` — 후보 탐지
- `node tools/msw/probes/tuning_candidate_ledger.cjs --check` — H2 분류가 코드 유지로 옮긴 숫자와 H1 원장 대조
- `node tools/msw/audit_release.cjs` — 릴리스 게이트
- 본 문서 — 예외 근거 (분기별 재심사 시 갱신)

### `TUNING_CANDIDATE_REGRESSION` — 배선 완료 (2026-07-27)

**기준선 초과 시 게이트 실패** 규칙이 `audit_release.cjs`에 배선되어 있다.

- 임계값 정본: `tools/msw/audit_baseline.json`의 `tuningNumberCandidatesExFixture` = **0** (2026-09-29 실측 통과 후 143→0 하향; 2026-07-27 배선 당시 142)
- 측정 방식: 게이트가 `tools/msw/inventory/hardcode_inventory.cjs --summary`를 실행해
  `summary.tuningNumberCandidates`를 읽는다. 분류기를 게이트에 복제하지 않았으므로
  **본 문서가 인용한 숫자와 게이트가 강제하는 숫자는 항상 같은 코드에서 나온다.**
- 규칙 발동 실증: 임계값을 실측보다 1 낮춰 재실행하면
  `TUNING_CANDIDATE_REGRESSION:actual=<n>:baseline=<n-1>`로 게이트가 red가 되는 것을 확인했다.
- 2026-07-30 실측은 **142**로 **기준선과 같다(여유 0)**. "1건만 늘어도 실패"가 이미 발동 상태이므로
  추가 하향 여유가 없다. 숫자를 추가해야 하면 같은 커밋에서 대응 Rule CSV로 이관해 총계를 유지한다.
  **기준선 값을 올리는 커밋은 거부 대상이다.**
# 2026-09-29 정확한 줄 단위 등록

`tools/msw/fixtures/tuning_line_exceptions.json`은 파일·메서드·공백 정규화 전체 원문·숫자·같은 숫자의 순번·동일 원문의 순번으로만 예외를 지정한다. J1~J5만 허용하며 stale·중복·잘못된 등록은 감사 실패다. 파일/메서드 단위 면제는 없다.

은퇴한 `unique_first_job_*`의 전투 계수·ID 해석은 J3로 보존한다. `CharacterDomainLogic.BackfillCharacterSkills`가 기존 주 고유를 현행 계열로 전환하며 신규 고유 풀은 `UniqueSkillEvolutionCatalogLogic`이다. 구 저장 스냅샷·리플레이·기존 전승 정의의 해석을 바꾸지 않는다. 공유 보스 `PresentationAnchor`는 화면 배치 전용 J1이며 권위 좌표는 `cellResolver(cell)`에서 계산한다. 각인 확률 합과 추첨의 10000은 bp 척도 J2다.

## 정확한 수치 예외 재검사 (2026-10-01)

낡은 파일 경로·메서드·식을 가리킨 등록을 정리한 뒤, 그 오류 때문에 가려졌던 신규 후보 302곳을 다시 검토했다. 실제 밸런스·보관·요청 값은 기존 CSV로 옮기고 기본값을 보존했다. 나머지는 UI 표현, BP/시간/크레딧 단위, 저장 코덱, 유한 입력 검증, 생성 스키마 범위 또는 Maker 시험의 정확한 식·값·발생 순서로 등록했다. J6~J8을 예외 등록하지 않으며 파일/메서드 전체 면제와 기준선 상향을 하지 않는다.

퇴각의 preferred/visited/discovered/unknown 순번은 정렬 비교의 범주 코드(J3)다. 생성 상대의 장비 선택 비용처럼 실제 합산되는 가중치는 SnapshotMatchRuleData로 분리한다. 구형 FragmentStoneRate는 과거 저장 형식 해석에만 남는다. 스킬 효과 스키마의 min/max는 생성된 입력 검증 범위이며 실제 스킬 계수는 UniqueSkillEvolutionData에 남는다.
