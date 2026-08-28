# feature/League 잔여 작업 계획서 (2026-08-27)

[`League_Structure_Improvement_Plan_20260827.md`](League_Structure_Improvement_Plan_20260827.md)
(이하 **1차 계획서**)의 단계 1~12 수행 결과를 실측 검증하고, **미달분 + 미배정분 + 단계 13 이후**를
다시 계획한다.

1차 계획서는 §10에 세션 1~5 진행 기록이 붙어 2,644줄이 됐고 이제 계획서와 작업 일지를 겸하고 있다.
**1차 계획서는 이 시점부터 "완료된 단계 1~12의 근거 기록"으로 동결하고**, 진행 중 계획은 이 문서가
승계한다. §2~§3(P0·P1 완료분)의 문제 서술과 §10 진행 기록은 여전히 정본이므로 삭제하지 않는다.

이 문서도 코드를 포함하지 않는다. 항목 형식은 1차 계획서와 같다.

---

## 0. 단계 1~12 검증 결과

### 0.1 총평 — 잘 수행됐다

29건이 해소됐고 **새로 유발된 failure는 0건이다.** 카테고리 단위로 대조했고, 사라진 항목과
`failures` 감소분(219 → 190)이 정확히 일치한다. 무엇보다 좋았던 점은 **1차 계획서의 전제를 실측으로
반증한 기록을 3곳에 남긴 것**이다(§10.7-(b) master 세대 표류, §10.11-(d) Bridge 74/110,
§10.11-(f)·§10.19-(c) 호이스팅·로그 빈도). 계획서를 따르되 계획서를 신뢰하지 않은 것이 옳았다.

커밋 위생도 대체로 지켜졌다 — `.mlua`/`.codeblock` 441/441 쌍 유지, 폴더 이동은 `git mv` 단독 커밋,
공개 표면 변경은 분리, 예산(`budgets`) 무변경. 스크래치 파일이 `git add -A`로 섞여 들어간 건을
스스로 발견해 별 커밋으로 제거한 것(`20fe31c3`)도 기록에 남아 있다.

### 0.2 지표 이동 실측

| 지표 | League 시작 | 현재 | 계약 | 판정 |
|---|---:|---:|---|---|
| `failures` | 219 | **190** | 0 | 🟡 −29 |
| `warnings` | 33 | 33 | — | 무변화 |
| classes / edges | 439 / 1,921 | 441 / 1,940 | — | +2 / +19 |
| `scc` | 5 | **4** | 0 | 🟡 −1 |
| `mutual` | 9 | 9 | 0 | ❌ 무변화 |
| `layerViolations` | 2 | 2 | 0 | ❌ 무변화 |
| `roleDependency.violations` | 13 | 13 | 0 | ❌ 무변화 |
| `oversizedClasses` | 40 | 40 | 0 | ❌ 무변화 (단계 16 미착수) |
| `masterData.driftedCsv` | 2 | **0** | 0 | ✅ |
| `hotPathCatalogLookup` | 76 | **67** | ≤36 | 🟡 −9 |
| `tuningNumberCandidates` | 798 | **802** | ≤143 | ❌ **역행 +4** |
| `selfInjectionParam` | 21 | 21 | 0 | ❌ 무변화 |
| `methodLineBudgetMax` | 598 | 598 | ≤80 | ❌ 무변화 (단계 17 미착수) |
| `silentValidationBail` / Gap | 113 / −69 | 113 / −69 | Gap ≤0 | 게이트 통과 |
| `uiEntityMax` | 200 | 200 | ≤173 | ❌ 미착수 (§5.2, 선행 조건 없음) |
| `.mlua` / `.codeblock` | 439 / 439 | 441 / 441 | 쌍 일치 | ✅ |
| `class_roles.csv` 행 | 432 | 441 | == classes | ✅ |
| 서버 RPC | 109 | 109 | — | 무변화 |

### 0.3 단계별 판정

| 단계 | 항목 | 판정 | 근거 |
|---|---|---|---|
| 1 | P0-1 게이트 신호 복구 | ✅ | 오탐 3종 소멸, `budgets` 9개 값 원본과 동일, `observed` 분리, 감사 보고서·Runbook 갱신 |
| 2 | P0-2 회귀 5종 | ✅ | 5종 전부 green. `audit_ui_qa` → Priority1/2 연쇄까지 해소. 런타임 실측 동반 |
| 3 | P0-3 master 생성기 | ✅ | `driftedCsv 0`. 110행을 `master/dungeon_monster_pools.json` + schema로 승격(지시한 4안), 역산 도구 2개 신설 |
| 4 | P1-4 역할 등록 7건 | 🟡 | `ROLE_UNREGISTERED` 0 ✅ / **`ROLE_DEPENDENCY` 13 무변화** — 완료 판정의 "드러난 위반 해소"가 남았다 |
| 5 | P1-5 RUID 이관 | ✅ | `RUID_LITERAL` 0, 중복 3RUID 데이터 단일화 |
| 6 | P1-1 단계 1 순환 끊기 | ✅ | `scc` 5→4, back edge 1개 제거 |
| 7 | P1-3 Bridge 템플릿화 | 🟡 | 10건 중 5건 전환. **"`Authorize*`가 헬퍼에만 존재" 미달** — 남은 5건은 실제 분기라는 근거 기록됨 |
| 8 | P1-1 단계 2~3 context 세션화 | 🟡 | 유닛 map 11개 → 레코드 1개 ✅, 단일 writer ✅, rebind 제거 ✅ / **`selfInjectionParam` 21 무변화**, **서버 권위 런 미완주** |
| 9 | P1-2 껍데기 제거 | ✅ | 8개 삭제, 재확인 0건 |
| 10 | P3-1 로그 가드 | ❌ | 첫 슬라이스만. **실측: 결합 로그 998 → 1,002, 가드 보유 파일 32 → 32** |
| 11 | P3-2 루프 조회 | 🟡 | 76→67. **36 도달 불가 판정에 근거 있음** — 호출 규약 변경 필요 |
| 12 | P3-3·P3-4 캐시·타이머 | ✅ | 타이머 단일 원장 + 중복 구현 3중복 해소, 엔티티 캐시 1곳(실측으로 범위 축소), 런타임 프로브 4줄 |
| 18 부분 | P2-5 Tutorial 봉합 | ✅ | 쌍 `git mv`, `Shared/UIShell` 튜토리얼 0개 |

계획 외로 처리된 것: 보스 재설계(§10.14), 신설 게이트 3개
(`audit_self_call_resolution.cjs` · `audit_builder_header_drift.cjs` · `gate_report.cjs`).
신설 게이트는 1차 계획서에 없던 항목이고, **사고를 잡는 방향으로 게이트를 늘린 것이므로 좋다.**

### 0.4 검증에서 새로 드러난 것 — 1차 계획서의 사각지대

단계 1~12를 마친 뒤 남은 190건을 분류하니, **그 중 66건이 1차 계획서에서 어느 단계에도 배정되지
않았다.** 계획서를 끝까지 수행해도 0이 되지 않는다는 뜻이다.

| 미배정 항목 | 건수 | 1차 계획서 취급 |
|---|---:|---|
| `PRESENTATION_COPY_ORPHAN` | 38 | §8에서 "기계적·저위험"이라며 **의도적 제외** |
| `ROLE_DEPENDENCY` (선재분) | 13 | 단계 4가 "새로 드러나는 것"만 다룸 |
| `MUTUAL_DEPENDENCY` | 9 | **단계 없음** |
| `DEPENDENCY_SCC` (리플레이 외) | 4 | 단계 6이 리플레이 1건만 |
| `CLASS_METHOD_BUDGET` | 5 | 단계 16이 `CLASS_LINE`만 |
| `LAYER_DIRECTION` | 2 | **단계 없음** |
| `SYSTEM_TEXT_ORPHAN` | 1 | §8 제외 |

`PRESENTATION_COPY_ORPHAN` 38 + `SYSTEM_TEXT_ORPHAN` 1 = **39건이 전체 190건의 21%**다.
"유의미하지 않다"는 §8의 판단은 비율을 보지 않은 것이고, 정정한다. 게이트를 0으로 만드는 것이
목표라면 21%를 제외 처리할 수 없다.

### 0.5 되돌려야 하는 역행 1건

`tuningNumberCandidates` **798 → 802**. 보스 재설계(§10.14)가 새 상수를 넣었고 단계 14가 아직
착수되지 않아 걸러지지 않았다. 크기는 작지만 **방향이 틀렸다** — 이 지표는 League가 develop에서
581 → 798로 이미 크게 악화시킨 항목이고, 개선 계획을 실행하는 중에 더 늘어난 것이다.
단계 14에서 함께 처리하되, **어느 커밋이 +4를 넣었는지 특정해서 기록**한다.

---

## 1. 우선순위 요약

기존 ID는 1차 계획서와 대조 가능하게 유지하고, 새로 배정한 항목은 `R-` 접두사를 쓴다.

| ID | 항목 | 분류 | 심각도 | 근거 |
|---|---|---|---|---|
| **R-0** | `tuningNumberCandidates` 역행 +4 원인 특정 | 회귀 | 최상 | §2.1 |
| **A-10** | 단계 10 잔여 — 로그 가드 본체 (실측 재산정 후) | 최적화 | 상 | §2.2 |
| **A-4** | 단계 4 잔여 — `ROLE_DEPENDENCY` 13건 해소 | OOP | 상 | §2.3 |
| **A-8** | 단계 8 잔여 — 서버 권위 런 완주 검증 | 검증 | 상 | §2.4 |
| **A-7** | 단계 7 잔여 — Bridge 5건 판정 확정 | OOP | 중 | §2.5 |
| **A-11** | 단계 11 잔여 — 스냅샷 인덱싱 (호출 규약 변경) | 최적화 | 중 | §2.6 |
| **R-1** | `MUTUAL_DEPENDENCY` 9건 + `DEPENDENCY_SCC` 4건 | OOP | 상 | §3.1 |
| **R-2** | `LAYER_DIRECTION` 2건 (Champions → Storage) | OOP | 중 | §3.2 |
| **R-3** | `PRESENTATION_COPY_ORPHAN` 38 + `SYSTEM_TEXT_ORPHAN` 1 | 데이터 | 중 | §3.3 |
| **R-4** | `CLASS_METHOD_BUDGET` 5건 | OOP | 하 | §3.4 |
| **P2-1** | 단계 13 — `Shared/UIShell` 분리 | 폴더 | 상 | §4.1 |
| **P4-1** | 단계 14 — 벤더드 태깅 + 튜닝값 이관 | 데이터 | 중 | §4.2 |
| **P4-2** | 단계 15 — 규칙 조회 조용한 0 폴백 제거 | 견고성 | 중 | §4.3 |
| **P4-3** | 단계 16 — 클래스 예산 초과 (+ 메서드 예산) | OOP | 중 | §4.4 |
| **P4-4** | 단계 17 — `TestingFixtureRunnerLogic` 분해 | 테스트 | 중 | §4.5 |
| ~~MERGE~~ | ~~`feature/UI&UX` 병합~~ — **유령 항목. 삭제** | — | — | §5.1 |
| **P4-6** | UI 엔티티 예산 3파일 | UI | 하 | §5.2 |
| **P2-2/3/4** | 역할↔폴더 / 레이어화 / `Priority2` | 폴더 | 하 | §5.3 |

---

## 2. 단계 1~12 미달분

### 2.1 [R-0] `tuningNumberCandidates` 798 → 802 역행

- 문제: 개선 작업 중 지표가 나빠졌다. 보스 재설계가 새 상수를 넣었고 단계 14 미착수로 걸러지지 않았다.
- 개선:
  1. `git log -p 408f5a8d..HEAD` 범위에서 `hardcode_inventory.cjs --name=<클래스>`로 +4의 출처를
     특정한다. 후보는 `ManualExplorationHiddenBossDomainLogic` /
     `ManualExplorationDimensionalBossDomainLogic` / 히든 드롭 확률 경로다.
  2. 4건 각각을 §4.2의 4분류로 판정한다. **라이브 튜닝값이면 CSV로 옮기고, 등급 디버프 계수처럼
     결정론·검증 계약이면 코드에 남기고 그 판정을 주석에 남긴다.** 무조건 옮기는 것이 답이 아니다.
  3. 결과를 §4.2(단계 14) 작업에 합류시킨다. 별도 단계로 만들지 않는다.
- 주의: 히든 보스 등급 디버프는 `combat_regression`의 `sourcePin` 대상과 인접하다. §10.12-2 규칙대로
  이 파일들을 건드리면 재핀이 필요하므로 **§4.2와 한 커밋 묶음**으로 처리한다.
- 완료 판정: +4의 출처가 문서에 기록되고, `tuningNumberCandidates`가 798 이하.

### 2.2 [A-10] 단계 10 잔여 — 로그 가드 본체

#### 실측 — 첫 슬라이스는 총량을 움직이지 못했다

| 지표 | 1차 계획서 측정 | 현재 |
|---|---:|---:|
| `log()` 호출 라인 | 1,398 | **1,406** |
| 그 중 문자열 결합 포함 | 998 | **1,002** |
| `ShouldLogHotPath` 또는 `IsPublishedPlay` 보유 파일 | 32 | **32 / 441** |

가드를 붙인 파일 수가 그대로다. 세션 5가 기존 가드 보유 파일 2개 안에서 개별 로그를 감쌌기 때문이고,
**작업 자체는 옳았지만 커버리지는 거의 0이다.**

계획서가 지목한 반복 경로의 현재 상태:

| 파일 | 결합 로그 | `ShouldLogHotPath` | `IsPublishedPlay` |
|---|---:|---|---|
| `ManualExplorationNodeDomainLogic` | 20 | ✗ | ✗ **가드 전무** |
| `AutoExplorationDecisionLogic` | 20 | ✗ | ✗ **가드 전무** |
| `ChampionsSimulationDomainLogic` | 14 | ✗ | ✗ **가드 전무** |
| `ManualExplorationSimulationDomainLogic` | 11 | ✗ | ✗ **가드 전무** |
| `AutoExplorationSimulationLogic` | 18 | ✗ | ✓ (일부 적용됨) |
| `PresentationEffectPlayerLogic` | 17 | ✗ | ✓ |
| `ManualExplorationMapGraphPresenterLogic` | 13 | ✓ | ✗ |
| `ExpeditionReplayCuePresenterLogic` | 5 | ✓ | ✓ |

#### 세션 5의 정정을 반영한다

§10.19-(c)의 지적이 맞다 — **1차 계획서 §5.1 표의 수치는 로그 줄 수이고 반복 빈도가 아니다.**
`ManualExplorationNodeDomainLogic`의 20개는 노드 도착당 1회이므로 핫패스가 아니라 진단이다.
따라서 목표를 "998개를 가드 안으로"에서 **"티어를 전부 명시적으로 배정"** 으로 바꾼다.

#### 개선 방향

1. **먼저 분류기를 만들어 티어를 실측 배정한다.** 손으로 998개를 판정하지 않는다. 판정 기준은
   호출 지점이 속한 메서드가 (a) `OnUpdate`/타이머 콜백에서 도달 가능한가, (b) 틱·cue·유닛·노드
   단위 루프 안인가, (c) 이벤트당 1회인가. 이 분류 결과 자체를 산출물로 남긴다.
2. **분류 결과에 따라 3티어를 배정한다.** 1차 계획서 §5.1의 3티어 정의(항상 / 진단 / 핫패스)를
   그대로 쓴다. 서버측 로직은 `ShouldLogHotPath`가 client 전용이므로
   `not Environment:IsPublishedPlay()`를 쓴다 — 세션 5가 확인한 사실이다.
3. **가드 없는 4파일부터 시작한다.** `ManualExplorationNodeDomainLogic` ·
   `AutoExplorationDecisionLogic` · `ChampionsSimulationDomainLogic` ·
   `ManualExplorationSimulationDomainLogic`. 이 4개는 가드 관용구가 아예 없어서 **어떤 티어에도
   배정되지 않은 상태**다. 진단 티어라도 명시적으로 붙이는 것이 목표다.
4. **`if guard then log(...) end` 형태여야 한다.** `log(guard and (...) or "")`는 결합이 그대로
   실행되므로 무의미하다.
5. **픽스처는 제외한다.** `TestingFixtureRunnerLogic` 160개는 결과 보고다.
6. 티어 배정 기준을 `Architecture_Guide.md`에 기록한다. 기록하지 않으면 다음 신규 코드가 다시
   무가드로 들어온다 — 이미 이번 작업 중 +4가 그렇게 늘었다.

#### 함께 붙일 게이트

이 작업은 커버리지가 늘어도 **다음 커밋에서 무가드 로그가 다시 들어오면 원위치**다. 세션 5가
`audit_self_call_resolution.cjs`를 만든 것처럼, **핫패스 후보 경로의 무가드 결합 로그를 경고로
계상하는 검사**를 붙이는 것을 권한다. 실패 승격은 커버리지 작업이 끝난 뒤.

#### 완료 판정

가드 전무 4파일이 0개, 티어 배정 기준이 `Architecture_Guide.md`에 기록, 분류 산출물이 저장되고,
Play에서 디버깅 가능한 로그가 남아 있음을 확인(과도 삭제는 §9.2-6에 역행).

### 2.3 [A-4] 단계 4 잔여 — `ROLE_DEPENDENCY` 13건

`ROLE_UNREGISTERED`는 0이 됐지만 `ROLE_DEPENDENCY` 13건은 그대로다. 단계 4의 완료 판정 중
"새로 드러난 위반을 각각 해소 또는 명시적 기한 부여"가 남았다. 현재 13건 전량:

| # | 위반 | 성격 |
|---|---|---|
| 1 | `PRESENTATION→UI` `ExpeditionCombatSessionOrchestratorLogic→PartyStatusHudUILogic` | 파티 HUD 계열 6건 |
| 2 | `PRESENTATION→UI` `ExpeditionReplaySpawnPresenterLogic→PartyStatusHudUILogic` | 동 |
| 3 | `PRESENTATION→UI` `ExpeditionReplayUnitViewLogic→PartyStatusHudUILogic` | 동 |
| 4 | `PRESENTATION→UI` `ManualExplorationMapGraphPresenterLogic→PartyStatusHudUILogic` | 동 |
| 5 | `PRESENTATION→UI` `ManualExplorationMapGraphPresenterLogic→ExpeditionPresentationUILogic` | 동 |
| 6 | `PRESENTATION→UI` `ManualExplorationMapGraphRequestPresenterLogic→ExpeditionPresentationUILogic` | 동 |
| 7 | `DOMAIN→STORAGE` `ChampionsMatchDomainLogic→SharedEndgameStorageLogic` | §3.2와 동일 원인 |
| 8 | `DOMAIN→STORAGE` `ChampionsSimulationDomainLogic→SharedEndgameStorageLogic` | 동 |
| 9 | `CATALOG→DOMAIN` `ChampionsLeagueCatalogLogic→SeasonRewardDomainLogic` | Champions 계열 |
| 10 | `COMPONENT→UISHELL` `UICompoundButton→AudioCueLogic` | **§4.1(단계 13)이 다룬다** |
| 11 | `BRIDGE→UISHELL` `GameRequestBridgeComponent→UIPresentationEventBusLogic` | 단건 |
| 12 | `STORAGE→DOMAIN` `AutoSnapshotRetentionLogic→AsyncSnapshotLogic` | 단건 |
| 13 | `UTIL→POLICY` `AutoExplorationPartyIdentityLogic→DungeonExplorationRulesLogic` | 단건 |

#### 개선 방향 — 원인별로 4묶음이다. 13건을 개별 처리하지 마라

**묶음 A: `PRESENTATION→UI` 6건 (#1~6)**

presenter가 화면 클래스를 직접 부르고 있다. 방향이 거꾸로다 — UI가 presenter를 부르고 presenter는
값을 반환해야 한다. 6건 중 4건이 `PartyStatusHudUILogic`을 향하고, 그 클래스는 단계 4에서 **막 등록된
신규 서브시스템**이다. 즉 등록되지 않은 동안 아무도 검사하지 않아서 이 방향이 굳었다.

- 우선 `PartyStatusHudUILogic`에서 presenter들이 호출하는 메서드가 무엇인지 전수 조사한다.
  HP 갱신·카드 표시 같은 "화면에 반영" 요청이면, **UI가 구독하고 presenter가 발행하는 방향**으로
  뒤집는다. 프로젝트에 `UIPresentationEventBusLogic`이 이미 있으므로 새 기구를 만들지 않는다.
- 6건을 한 커밋에 넣지 않는다. `PartyStatusHud` 4건 → `ExpeditionPresentationUI` 2건 순으로 쪼갠다.
- **런타임 검증 필수**: 파티 HUD는 리플레이 HP cue마다 도는 경로다(§10.19-(b)). 방향을 뒤집으면
  갱신 누락이 조용히 생길 수 있고 게이트로는 안 잡힌다. Play에서 전투 리플레이 중 HP 바가 실제로
  움직이는지 로그로 확인한다.

**묶음 B: Champions 3건 (#7~9)** — §3.2에서 함께 처리한다. 원인이 같다.

**묶음 C: `UICompoundButton→AudioCueLogic` (#10)** — §4.1(단계 13)의 벤더드 위젯 분리에 포함.
위젯이 클릭음을 직접 재생하지 않고 콜백/이벤트로 알리게 바꾼다.

**묶음 D: 단건 3건 (#11~13)** — 각각 판단이 필요하다. 특히 #11 `GameRequestBridgeComponent`는
`TOPIC_ROLE_CROSSING:BRIDGE→UI` 경고와 같은 뿌리이므로 함께 본다. #13 `UTIL→POLICY`는 UTIL이
규칙을 알아야 하는 상황이므로 **그 클래스가 UTIL이 아닐 가능성**을 먼저 검토한다(역할 오분류일 수 있다).

#### 완료 판정

`ROLE_DEPENDENCY` 0건. 각 묶음 커밋에 방향을 뒤집은 이유가 기록. 파티 HUD는 Play에서 HP 갱신 실측.

### 2.4 [A-8] 단계 8 잔여 — 서버 권위 런 완주

§10.15-(d)와 §10.20이 남긴 항목이다. 리플레이 프레젠테이션 계층은 실측했지만 **실제 런
(던전 선택 → 편성 → 수동 탐험 → 몬스터 노드 → 전투 → 결산)을 완주하지 않았다.**

이건 미룰 항목이 아니다. 단계 8은 유닛 상태 map 11개를 레코드 1개로 뒤집는 **대규모 구조 변경**이었고,
1차 계획서 §3.1 완료 판정이 요구한 것이 정확히 이 완주다. 프레젠테이션 프로브만으로는
**서버 권위 상태와 프레젠테이션의 불일치**를 잡을 수 없다 — 세션 5가 스스로 §10.15-(b)에서
"런타임 완주가 아니면 안 잡혔다"며 회귀 3건을 찾은 것과 같은 종류의 위험이다.

- 개선: Play에서 실제 런 1회. 확인 항목은 스폰 → 이동 → 피격/치명타 → 관통 → 사망 → 결산 화면까지,
  그리고 `maker_logs(kind="normal")` Error 0.
- 화면 진입은 프로젝트 규칙대로 `_UIScreenStateLogic:Navigate(...)` 경로만 쓴다. 뷰 `Open()` 직접
  호출 금지, 스크린샷으로 내용 판정 금지, `execute_script` 뒤에는 반드시 `maker_logs` 확인.
- **함정 기록됨**: Play 중 같은 컨텍스트에 `maker_execute_script`를 다시 호출하면 직전 스크립트가
  죽는다(세션 2 기록). 진행 확인 프로브를 중간에 끼워 넣지 말고, 한 스크립트에서 필요한 로그를
  모두 남기도록 설계한다.
- 같은 런에서 §4.5(P2-5) 잔여인 튜토리얼 3단계 진행도 함께 확인하면 런 1회로 두 항목이 닫힌다.
- 완료 판정: 완주 로그가 문서에 인용되고 Error 0.

### 2.5 [A-7] 단계 7 잔여 — Bridge 5건 판정 확정

세션 3이 10건 중 5건을 전환하고 5건(Exploration ×4 / Session `RequestLoad`)을 남겼다. 남긴 이유가
근거와 함께 기록되어 있다 — 인증 실패 envelope이 `expectedVersion`을 echo하거나 messageKey를 싣거나,
인증 성공 후 2단계 실패(`LOAD_NOT_READY`)가 있거나, `AuthorizeBootstrap`을 쓴다.

**이 판단을 받아들인다.** 1차 계획서 §3.3의 완료 판정("`Authorize*`가 헬퍼에만 존재")이 과했다.
보일러플레이트가 아니라 실제 분기인 코드를 헬퍼로 밀어넣으면 헬퍼가 5가지 예외를 아는 괴물이 된다.

다만 **한 가지는 닫아야 한다.** 지금 상태는 "헬퍼 경유 79건 + 직접 인증 5건"이고, 직접 인증 5건이
왜 예외인지는 **주석에만** 있다. 게이트는 두 형태를 모두 인정하므로(단계 1에서 그렇게 고쳤다)
**새 RPC가 아무 이유 없이 직접 인증 형태로 들어와도 통과한다.**

- 개선: 직접 인증이 허용되는 5건을 **명시적 허용목록으로 옮긴다**(`package_adoption_manifest.json`의
  면제 방식 또는 전용 CSV). 목록에 없는 RPC가 직접 인증하면 경고 또는 실패.
- 이렇게 하면 예외가 문서가 아니라 계약이 되고, 다음 사람이 복붙으로 6번째 예외를 만들 수 없다.
- 완료 판정: 허용목록 5행 존재, 목록 외 직접 인증 0건, 게이트에 검사 배선.

### 2.6 [A-11] 단계 11 잔여 — 스냅샷 인덱싱

세션 3의 판정을 받아들인다 — **호이스팅만으로 67 → 36은 불가능하다.** 상위 2파일
(`AutoExplorationDecisionLogic` 6 / `AutoExplorationPathfindingLogic` 4)의 조회는 루프 변수에서
파생된 인자를 쓰므로 호이스팅 대상이 아니고, 주변 불변값은 이미 호이스팅되어 있다.

현재 67건의 분포:

| 건수 | 파일 |
|---:|---|
| 6 | `Exploration/Auto/Policy/AutoExplorationDecisionLogic` |
| 5 | `Exploration/Domain/ManualProgressionCargoSupportLogic` |
| 4 | `Character/Domain/CharacterDataSupportLogic` |
| 4 | `Exploration/Auto/Domain/AutoExplorationPathfindingLogic` |
| 3 | `AutoExplorationSimulationLogic` / `ManualExplorationRunDomainLogic` / `SettlementRewardPolicyLogic` |
| 2 | `ChampionsSimulationDomainLogic` / `DungeonCombatCatalogLogic` / `DungeonCatalogLoaderLogic` / `DungeonExplorationRulesSupportLogic` / `ManualExplorationPartyDomainLogic` / `ManualExplorationProjectionPolicyLogic` |
| 1 | 27개 파일 |

#### 개선 방향 — 두 갈래 중 하나를 고른다. 섞지 마라

**갈래 ①: 호출 규약을 바꾼다 (본질 해결, 비용 큼)**

루프 전에 필요한 key를 모아 일괄 조회하거나 `Get*Snapshot()`을 루프 밖 1회로 받아 인덱싱한다.
`GetSnapshot` 표면이 이미 38곳에서 쓰이므로 그 패턴을 확장한다.

- **결정론을 깨지 않는다.** 조회 순서가 바뀌면 안 되고, `Ensure*`는 로드 게이트이므로 삭제 금지
  (루프 밖으로 옮기는 것은 정상).
- **`sourcePin` 대상 파일을 한 묶음으로 모아 마지막에 한 번만 재핀한다** — 세션 3이 §10.12-2로
  남긴 규칙이고, `DungeonCombatCatalogLogic` 2건이 그래서 의도적으로 되돌려져 있다.
- 상위 4파일(19건)만 해도 67 → 48이다. 27개 단건 파일은 비용 대비 효과가 나쁘니 손대지 않는다.

**갈래 ②: 게이트 정규식이 loop-variant를 구분하게 고친다 (측정 정확도 해결, 비용 작음)**

세션 3이 발견한 사실 — 게이트가 `for _, otherId in ipairs(...)` 다음
`local other = run.parties[otherId]`처럼 **루프 변수에서 파생된 인자**를 hoistable로 계상한다.
즉 67 중 일부는 "고칠 수 없는데 세는" 항목이다.

- 이 경우 `hotPathCatalogLookupMax` 36이 **애초에 도달 불가능한 예산**이었을 수 있다. 그렇다면
  예산을 올리는 것이 아니라 **측정을 고친 뒤 새 예산을 정하는 것**이 맞다.
- ⛔ 단, 순서가 중요하다. **측정을 고쳐서 수치가 내려가는 것을 "개선"으로 보고하지 마라.**
  게이트 수정 커밋과 코드 최적화 커밋을 분리하고, 게이트 수정 커밋에는 "수치 감소는 측정 정정이며
  런타임 비용은 그대로"라고 명시한다.

**권고: ② → ① 순서.** 먼저 측정을 정확히 만들어 "진짜 고칠 수 있는 건수"를 확정하고, 그 다음
그 건수만 ①로 처리한다. 지금은 67 중 몇 개가 실제 부채인지 아무도 모른다.

#### 완료 판정

측정 정정 후 실제 부채 건수가 확정되고, 그 수치에 맞는 예산이 근거와 함께 재설정되며
(`budgets` 변경은 **측정 정정 커밋에서만**, 코드 미달을 덮으려는 상향은 금지),
상위 파일의 부채가 해소되고 결정론 픽스처 green 유지.

---

## 3. 1차 계획서가 배정하지 않은 항목

### 3.1 [R-1] `MUTUAL_DEPENDENCY` 9건 + `DEPENDENCY_SCC` 4건

1차 계획서는 리플레이 순환 1건만 다뤘다(단계 6, 완료). 남은 13건은 **어느 단계에도 없다.**
이 계획서 전체에서 단일 항목으로는 가장 큰 구조 부채다.

#### 현황 — 사실상 2개의 덩어리다

**덩어리 1: Exploration 도메인 상호 참조 (mutual 6건 + SCC 2건)**

```text
MUTUAL  ExplorationCombatDefeatDomainLogic <-> ManualExplorationEncounterDomainLogic
MUTUAL  ExplorationCombatDefeatDomainLogic <-> ManualExplorationBossDomainLogic
MUTUAL  ExplorationCombatDefeatDomainLogic <-> ManualExplorationNodeDomainLogic
MUTUAL  ManualExplorationActivityDomainLogic <-> ManualExplorationNodeDomainLogic
MUTUAL  ManualExplorationBossDomainLogic <-> ManualExplorationPartyDomainLogic
MUTUAL  ManualExplorationEncounterDomainLogic <-> RivalEncounterPolicyLogic

SCC(14클래스)  AutoExplorationDecisionLogic → AutoExplorationPathfindingLogic →
  AutoExplorationRouteTableSupportLogic → AutoTreasureHunterStrategyLogic → DungeonEventLogic →
  ExplorationCombatDefeatDomainLogic → ManualExplorationActivityDomainLogic →
  ManualExplorationBossDomainLogic → ManualExplorationEncounterDomainLogic →
  ManualExplorationEnvironmentDomainLogic → ManualExplorationNodeDomainLogic →
  ManualExplorationPartyDomainLogic → RivalEncounterPolicyLogic → TreasureChestUnlockSupportLogic

SCC(5클래스)   AutoExplorationLogic → AutoExplorationSimulationLogic → ManualExplorationLogic →
  ManualExplorationSimulationDomainLogic → PlayerRunStateSupportLogic
```

`Exploration/Domain`은 25파일이고 이 도메인 안에서 **14클래스가 하나의 순환 덩어리**를 이룬다.
`ExplorationCombatDefeatDomainLogic`이 mutual 3건의 허브다.

**덩어리 2: 나머지 mutual 3건 + SCC 2건**

```text
MUTUAL  AutoExplorationPathfindingLogic <-> RivalEncounterPolicyLogic
MUTUAL  AutoExplorationPathfindingLogic <-> AutoExplorationRouteTableSupportLogic
MUTUAL  AutoExplorationDecisionLogic <-> RivalEncounterPolicyLogic
SCC     CommerceEntitlementDomainLogic → PlayerResourceSupportLogic →
        SeasonPassEntitlementLogic → SeasonRewardDomainLogic
SCC     DungeonExplorationRulesLogic → DungeonExplorationRulesSupportLogic →
        ExplorationFrozenLayoutSupportLogic
```

`RivalEncounterPolicyLogic`이 mutual 3건에 등장한다 — 두 번째 허브다.

#### 개선 방향 — 허브 2개부터. 13건을 개별로 세지 마라

단계 6이 증명한 것이 방법론이다 — **5클래스 SCC가 back edge 한 줄로 닫혀 있었고, 그 한 줄을 위로
올리자 풀렸다.** 같은 방식을 적용한다.

1. **허브를 먼저 처리한다.** `ExplorationCombatDefeatDomainLogic`(mutual 3건)과
   `RivalEncounterPolicyLogic`(mutual 3건). 이 둘의 역참조를 끊으면 6건이 사라지고,
   14클래스 SCC도 상당 부분 분해될 가능성이 높다.
2. **각 mutual에서 어느 방향이 "거꾸로"인지 판정한다.** 판정 기준은 1차 계획서 §3.1 단계 1과 같다 —
   **상위 세션/흐름 관심사를 하위가 직접 호출하고 있는지.** `ExplorationCombatDefeat`(패배 처리)가
   `Node`/`Boss`/`Encounter`를 부르는 것은 자연스럽고, 그 역방향(패배 처리를 노드/보스가 직접 호출)이
   거꾸로일 가능성이 높다. 코드를 읽고 확정한다.
3. **끊는 수단은 반환값 또는 이벤트다.** 하위가 "패배 처리가 필요하다"는 사실만 반환하고 호출은
   상위가 한다. 새 중간 클래스를 만들어 우회하지 않는다 — 그건 §3.2가 지목한 껍데기가 된다.
4. **`RivalEncounterPolicyLogic`은 역할이 POLICY다.** POLICY가 `AutoExplorationPathfinding`(DOMAIN)과
   상호 참조하는 것은 허용표상으로도 의심스럽다. **역할 오분류 가능성을 먼저 확인**한다.
5. `CommerceEntitlement` SCC(4클래스)와 `DungeonExplorationRules` SCC(3클래스)는 규모가 작고 독립적이다.
   허브 작업 뒤 개별 처리.

#### 왜 상(上) 심각도인가

이 덩어리가 살아 있으면 **탐험 도메인의 어떤 클래스도 단독 테스트가 불가능하다.** 14클래스가
서로를 알고 있어서 픽스처 하나를 만들려면 14개를 다 로드해야 한다.
`TestingFixtureRunnerLogic`이 2,107줄로 비대해진 이유의 일부가 여기 있고(§4.5), 그래서
§4.5보다 이 항목이 먼저다.

#### 위험 — 이 절이 이 계획서에서 가장 위험하다

탐험 도메인은 서버 권위 상태(`PlayerRunStateComponent` 1,046줄)와 저장 스키마에 직접 닿는다.
단계 8의 리플레이 재구성은 `ClientOnly` 프레젠테이션이라 안전했지만 **이건 다르다.**

- 커밋을 mutual 1건 단위로 쪼갠다. 절대 여러 건을 묶지 않는다.
- 각 커밋마다 `combat_regression` + `exploration_node_layout_regression` green 확인.
- 각 커밋마다 **실제 런 완주**(§2.4와 동일 절차). 정적 게이트로는 이 영역 회귀가 잡히지 않는다 —
  §10.15-(b)가 실증했다.
- 기존 저장 데이터 로드 확인. 스키마를 건드리지 않았어도 호출 순서가 바뀌면 migration 경로가 달라질 수 있다.

#### 완료 판정

`mutual` 0 / `scc` 0, 허브 2개의 역참조 제거 근거가 커밋별로 기록,
회귀 스크립트 2종 green 유지, 실제 런 완주 로그.

### 3.2 [R-2] `LAYER_DIRECTION` 2건 — Champions → Storage

```text
LAYER_DIRECTION  ChampionsMatchDomainLogic      → SharedEndgameStorageLogic
LAYER_DIRECTION  ChampionsSimulationDomainLogic → SharedEndgameStorageLogic
```

`ROLE_DEPENDENCY` #7·#8과 **같은 두 엣지**다(`DOMAIN→STORAGE`). 두 검사가 같은 사실을 다른 이름으로
보고하고 있으므로 **한 번 고치면 4건이 사라진다.** `ROLE_DEPENDENCY` #9
(`CATALOG→DOMAIN` `ChampionsLeagueCatalogLogic→SeasonRewardDomainLogic`)도 Champions 계열이라
같은 작업에서 본다.

#### 배경 — 이 영역은 검사 밖에 있었다

`ChampionsMatchDomainLogic`은 **단계 4에서 막 등록된 7클래스 중 하나**이고, 1,458줄로 DOMAIN
예산(600)의 2.4배다. 등록되지 않은 기간 동안 아무 검사도 받지 않아서 이 방향이 굳었다.
§2.3 묶음 A(`PartyStatusHud`)와 같은 패턴이다.

#### 개선 방향

- DOMAIN이 STORAGE를 직접 부르는 대신 **저장을 도메인 밖으로 내보내고** DOMAIN은 계산 결과만
  반환하게 뒤집는다. 프로젝트에 `PersistenceUnitOfWorkLogic`이 있고
  `AudioSettingsApplicationLogic`이 그 패턴의 예시다.

  > **정정 (단계 16 실행 시점).** 이 항목은 원래 "**APPLICATION이** 저장을 소유"라고 썼다. 실제 호출
  > 그래프를 뜬 결과 그 문자 그대로는 이 커밋 범위에서 달성할 수 없다 — 저장은
  > `EndgameApplicationLogic` → `ChampionsLeagueLogic`(FACADE) → `ChampionsSeasonDomainLogic`
  > → `ChampionsMatchDomainLogic:ProcessExpiredRoundPreps` → `ResolveRound` 사슬 **끝**에 있고,
  > 그 루프는 매치를 하나씩 돌면서 저장 결과로 라운드 중단 여부를 즉시 결정한다. APPLICATION까지
  > 끌어올리려면 스케줄러 사슬 전체를 재구성해야 하는데, 그건 아래 "먼저 쪼개지 마라" 지시와 충돌한다.
  >
  > **채택한 형태: 저장을 미루지 말고 순서를 뒤집는다.** `simulate → archive → apply`. 저장이 반영보다
  > **앞**에 오므로 "리플레이가 저장되지 않은 라운드는 반영하지 않는다"는 불변식이 그대로 지켜지고,
  > 되돌릴 것이 없어져 2단계 핸드셰이크도 필요 없다. 그 순서를 소유하는 자리는 **Champions 파사드**
  > (`ChampionsLeagueLogic`)다 — 5개 APPLICATION 호출부가 모두 이 파사드의 `AdvanceSchedule`을
  > 지나가므로, APPLICATION에 두면 같은 3단계를 5번 복제해야 한다. 역할표상 `FACADE → STORAGE`는
  > 허용 엣지이므로 새 위반도 만들지 않는다. 상세는 §9.4.
- **단, `ChampionsMatchDomainLogic` 1,458줄을 먼저 쪼개지 마라.** 분해(§4.4)와 방향 뒤집기를 같은
  커밋에 넣으면 회귀 원인을 구분할 수 없다. 방향만 먼저 고치고, 분해는 §4.4에서.
- 공유 저장소이므로 **CAS/경합 처리를 건드리는지** 확인한다. `SharedEndgameStorageLogic`은 633줄
  STORAGE이고 공유 상태 CAS를 다룬다. 호출 위치가 바뀌면 재시도 경로가 달라질 수 있다.
- 완료 판정: `layerViolations` 0, `ROLE_DEPENDENCY`에서 Champions 3건 소멸,
  Play에서 챔피언스 매치 1회 진행 + 결과 저장 확인.

### 3.3 [R-3] `PRESENTATION_COPY_ORPHAN` 38 + `SYSTEM_TEXT_ORPHAN` 1

**1차 계획서 §8의 판단을 정정한다.** "기계적이고 위험이 낮다"며 제외했지만, 이 39건은
**남은 190건의 21%** 다. 게이트 0을 목표로 하는 한 제외할 수 없다.

#### 현황

고아 key 38개가 `ui.manual.*`(29) · `ui.character.048` · 그리고 이름이 있는 것들
(`ui.manual.action_farming_busy` / `action_farming_cooldown_prefix` / `action_monster_busy` /
`action_monster_cooldown_prefix` / `node_function_cooldown_prefix` / `node_function_cooldown_suffix`)로
나뉜다. `SYSTEM_TEXT_ORPHAN`은 `endgame.champions_special_formation` 1건.

"고아"는 **CSV에 문구가 있는데 코드가 그 key를 참조하지 않는다**는 뜻이다.

#### 왜 기계적이 아닌가 — 두 가지 반대 원인이 섞여 있다

이게 1차 계획서가 틀린 지점이다. 고아 key는 원인이 정반대일 수 있다.

| 원인 | 올바른 처리 | 잘못 처리하면 |
|---|---|---|
| **A. 기능이 제거됐는데 문구가 남음** | CSV 행 삭제 | 문구를 살려두면 영구 잡음 |
| **B. 문구를 먼저 만들고 화면 연결을 잊음** | **코드에서 참조를 연결** | 행을 삭제하면 **미완성 기능을 은폐** |

`action_farming_cooldown_prefix` / `node_function_cooldown_prefix` / `..._suffix` 같은
**prefix/suffix 쌍**은 B의 냄새가 강하다. 접두·접미로 조립하는 문구를 일부러 만들어 두고 쓰지 않는
경우는 드물다. 반대로 `ui.manual.033`~`049` 연번 덩어리는 A(화면 개편으로 슬롯이 사라짐)일 가능성이 높다 —
League가 `ManualExplorationUI.ui`를 8,254/7,804줄 규모로 재작업했다.

#### 개선 방향

1. **38건을 A/B로 분류한다. 이게 이 항목의 실제 작업이다.** 판정 근거는 (a) key 이름이 가리키는
   기능이 현재 화면에 존재하는가, (b) `git log -S "<key>"`로 참조가 있었다가 사라졌는가,
   (c) 같은 계열 key 중 참조되는 것이 있는가.
2. **A는 CSV 행을 삭제**한다. `locale_partition_contract.cjs`가 소유 파일을 정하므로 해당
   `Locale*Data.csv`에서 지운다. 삭제 후 `audit_localization.cjs` green 확인.
3. **B는 코드 참조를 연결**한다. 이건 기능 완성 작업이므로 **A와 다른 커밋**이다. 쿨다운 문구
   6건이 여기 해당하면, 수동 탐험의 쿨다운 표시가 지금 문구 없이 동작하고 있다는 뜻이므로
   Play에서 실제 표시를 확인한다.
4. **B가 "지금 구현할 기능이 아니다"로 판정되면 삭제하되, 그 사실을 GDD에 남긴다.** 조용히 지우면
   기획 의도가 사라진다. 프로젝트 규칙(구현 변경 시 기획문서 동기화)이 이 경우에도 적용된다.
5. `SYSTEM_TEXT_ORPHAN:endgame.champions_special_formation`은 §3.2 Champions 작업과 같은 영역이므로
   그때 함께 판정한다.

#### 완료 판정

`PRESENTATION_COPY_ORPHAN` 0 / `SYSTEM_TEXT_ORPHAN` 0, A/B 분류 결과가 문서에 기록,
B로 연결한 문구는 Play에서 실제 표시 확인, 삭제 판정한 미구현 기능은 GDD에 기록.

### 3.4 [R-4] `CLASS_METHOD_BUDGET` 5건

1차 계획서 단계 16은 `CLASS_LINE_BUDGET`만 다뤘다. 메서드 개수 예산 5건이 빠져 있다.

| 클래스 | 역할 | 실측 | 예산 | 초과 |
|---|---|---:|---:|---:|
| `ManualExplorationUILogic` | UI | 81 | 80 | +1 |
| `ManualExplorationLogic` | FACADE | 71 | 70 | +1 |
| `AutoExplorationPolicyCatalogLogic` | CATALOG | 48 | 45 | +3 |
| `AutoExplorationPathfindingLogic` | DOMAIN | 37 | 35 | +2 |
| `DungeonExplorationRulesLogic` | POLICY | 73 | 65 | +8 |

초과폭이 작아서 **§4.4(단계 16) 분해 작업의 부산물로 대체로 해소된다.** 별 단계로 만들지 않고
§4.4에 합류시킨다. 단, 두 가지만 유의한다.

- `DungeonExplorationRulesLogic`(+8)은 폭이 크고 `DEPENDENCY_SCC`(3클래스)에도 등장한다.
  §3.1 작업과 겹치므로 그때 함께 본다.
- **메서드를 다른 클래스로 옮기는 것으로 개수를 맞추지 마라.** §3.2가 금지한 껍데기가 되거나,
  §9.1-6이 금지한 "예산 맞추기용 Support 신설"이 된다. 판정 기준은 옮긴 쪽이 자기 판단이나 상태를
  갖는지다.

---

## 4. 단계 13~17

1차 계획서 §4.1 / §6.1 / §6.2 / §6.3 / §6.4의 문제 서술은 여전히 정본이다. 여기서는 **현재 실측으로
갱신된 부분과 착수 전 확인할 것**만 적는다. 문제 배경은 1차 계획서를 참조한다.

### 4.1 [P2-1 / 단계 13] `Shared/UIShell` 분리

1차 계획서 §4.1 참조. **현재 실측: `UISHELL` 역할 46개, `Shared/UIShell/` 직속 파일은
Tutorial 1개가 빠져 66개.**

#### 착수 전 확인

- §10.21에서 `TutorialFlowLogic`이 빠져나갔으므로 §4.1의 "(d) 타 도메인 기능 6개" 목록에서
  튜토리얼을 제외한다. 남은 것: `RuleCodexUILogic` · `ContextAdviceLogic` ·
  `PowerChangeFeedbackLogic` + `PowerChangeFeedbackSupportLogic` · `Priority2Keyboard*` ×2 ·
  `Priority2UIScreenRouteLogic`.
- **`Priority2*` 3개는 §5.3(단계 21)의 이름 변경과 겹친다.** 단계 13에서는 **경로만** 옮기고
  이름은 그대로 둔다. 이동과 개명을 같은 커밋에 넣으면 `.codeblock` 재등록 실패와 이름 충돌을
  구분할 수 없다.
- `Priority2KeyboardInputComponent`는 `@Component`다. `.model`/`.map` 참조를 먼저 확인하고,
  있으면 `ModelBuilder`/`MapBuilder`로 함께 갱신한다.
- ~~`feature/UI&UX`가 같은 폴더에 파일을 추가했을 수 있으니 병합 순서를 고려한다~~ →
  **해당 없음.** 그 브랜치는 이미 흡수되고 삭제됐다(§5.1). 병합 충돌 표면 우려는 사라졌다.

#### 커밋 분할 (3커밋 유지)

1. `Widgets/` — 벤더드 위젯 킷 약 40개. 이동만.
2. `Screen/` — 스크린 셸·라우터 11개 + `Priority2Keyboard*`/`Priority2UIScreenRoute`. 이동만.
3. `Settings/` — 클라이언트 설정 4개를 새 도메인 폴더로. 이동만.

그 뒤 별 커밋으로: `UICompoundButton → AudioCueLogic` 참조 제거(§2.3 묶음 C).
클릭음을 위젯이 직접 재생하지 않고 콜백/이벤트로 밖에 알린다. 이걸로 `ROLE_DEPENDENCY` #10이 사라진다.

#### `Widgets/`에 함께 남길 규칙

- 이 폴더 클래스는 프로젝트 도메인 클래스를 참조하지 않는다.
- 출처(어느 레퍼런스에서 가져왔는지)와 로컬 수정 여부를 `Asset_Management_Guide.md` 또는 폴더
  README에 기록한다. 지금은 커밋 메시지(`0c8cb219` / `4668dfd9`)에만 있다.
- **이 폴더 경로가 §4.2(단계 14)의 벤더드 태깅 대상이 된다.** 즉 단계 13이 단계 14의 선행 조건이다.

#### 완료 판정

`Shared/UIShell/` 직속 `.mlua` 0개, `.mlua`/`.codeblock` 쌍 유지, Build Error 0,
Play에서 스크롤 리스트·페이지네이션·토글·팝업·토스트 각 1회 동작,
`ROLE_DEPENDENCY` #10 소멸.

### 4.2 [P4-1 / 단계 14] 벤더드 태깅 + 튜닝값 이관

1차 계획서 §6.1 참조. **현재 실측: 802 (기준선 143). §2.1의 역행 +4를 여기서 함께 처리한다.**

#### 순서가 중요하다

1. **먼저 벤더드 계층을 태깅한다.** 단계 13이 `Shared/UIShell/Widgets/`를 만든 직후.
   `hardcode_inventory.cjs`에 이미 `layer` 필터가 있으므로 그 경로를 `VENDOR`로 분류한다.
   `UICompoundButtonStyleLogic` 하나가 58건이고, 이것은 **CSV로 옮기지 않는다**(원본 갱신 가능성 보존,
   운영자가 바꿀 값이 아님).
2. **태깅 후 재측정해 프로젝트 코드의 실수치를 확정한다.** 이 수치가 실제 목표다.
   ⛔ 태깅으로 내려간 수치를 "개선"으로 보고하지 마라. §2.6과 같은 규칙 — 측정 정정 커밋과
   이관 커밋을 분리하고, 정정 커밋에 "런타임/데이터 부채는 그대로"라고 명시한다.
3. **그 다음 프로젝트 코드의 라이브 튜닝값을 기존 표로 옮긴다.** 새 CSV를 만들기 전에 기존 표의
   소유 범위를 확인한다 — `UIPresentationRuleData` / `PartyStatusHudPresentationRuleData` /
   `ExpeditionPresentationRuleData`가 이미 있다. 새 코드가 이 소유자를 쓰지 않고 상수를 다시 박은 것이 문제다.
4. **§2.1의 +4를 같은 작업에서 판정한다.** 히든 보스 등급 디버프 계수처럼 결정론·검증 계약이면
   코드에 남기고 판정을 주석에 남긴다.

#### 4분류를 반드시 거친다

`Architecture_Audit_Report.md` §1의 분류를 그대로 쓴다 — 라이브 튜닝 / 검증 계약 /
구조·프로토콜 계약 / 결정론·픽스처. **옮길 것은 첫 번째만.** 무조건 CSV화하면 결정론 계약이
데이터로 새어나가 replay가 깨진다.

#### `sourcePin` 주의

히든/차원 보스 파일은 `combat_regression`의 `sourcePin` 대상과 인접하다. §10.12-2 규칙대로
**이 파일들을 한 묶음으로 모아 마지막에 한 번만 재핀**한다. §2.6 갈래 ①의 `sourcePin` 묶음과
같은 커밋에 합칠 수 있으면 재핀 1회로 끝난다.

#### 완료 판정

`VENDOR` 계층 분리 후 프로젝트 코드 수치가 develop(581) 이하, 역행 +4의 출처 기록,
옮긴 값이 기존 CSV 표에 들어가고 `DataSetManifestData` 행 수 계약 정합, 결정론 픽스처 green.

### 4.3 [P4-2 / 단계 15] 규칙 조회 조용한 0 폴백 제거

1차 계획서 §6.2 참조. 착수 전 확인할 것만 적는다.

- **단계 8이 이 코드를 이미 재구성했다.** `context`가 단일 writer가 되고 유닛 레코드가 도입됐으므로,
  §6.2가 서술한 `self.Rules` 캐시 위치와 무효화 지점이 바뀌었을 수 있다. **착수 전에 현재 코드를
  다시 읽고 §6.2의 서술이 아직 맞는지 확인한다.** 이 계획서가 세 번 반복해 배운 것이 이것이다.
- 캐시 무효화 지점은 이제 명확하다 — 단계 8이 만든 세션 소유자의 세션 시작이 자연스러운 지점이다.
- `GetSnapshot` 38곳 중 문자열 키 + `or 0` 폴백 형태를 전수 조사한다. 리플레이 밖에도 있을 수 있다.
- **필수 키를 Catalog 로드 시점에 검증하는 것이 본질 해결**이다. 런타임 폴백을 고치는 것보다
  이쪽이 낫다. `ProjectReadinessLogic`이 같은 방식의 상위 게이트를 이미 한다.
- 완료 판정: `or 0` 무진단 폴백 0건, 필수 키가 Catalog 로드 시 검증, **의도적 오타 1회 실험으로
  `log_error`가 뜨는 것을 확인한 뒤 복구**.

### 4.4 [P4-3 / 단계 16] 클래스 예산 초과

1차 계획서 §6.3 참조. **현재 실측: `oversizedClasses` 40 무변화, `CLASS_LINE_BUDGET` 39건 +
`CLASS_METHOD_BUDGET` 5건(§3.4 합류).**

#### 대상 축소 — League가 악화시킨 4건만

1차 계획서의 우선순위를 유지한다. 40건 일괄 처리는 §9.2-4가 경고한 대량 커밋 사고로 직행한다.

| 클래스 | develop | League 시작 | 예산 |
|---|---:|---:|---:|
| `ExpeditionDispatchUILogic` | 962 | 1,323 | 900 |
| `CharacterDetailUILogic` | 1,043 | 1,268 | 900 |
| `PlayerResourceSupportLogic` | 884 | 1,001 | 650 |
| `PlayerRunStateComponent` | 1,013 | 1,046 | 900 |

착수 시점에 4개의 현재 줄 수를 재측정한다 — 세션 1~5가 이 파일들을 건드렸을 수 있다.

#### 방법론은 이미 검증됐다

`HeadquartersUILogic` 1,037 → 816 분리가 **좋은 사례**다(Navigation / Settings / Lifecycle /
Champions Support 4개). 각 Support가 실질 책임을 갖는다. 이걸 따른다.

판별 기준 하나만 지킨다 — **잘라낸 Support가 자기 판단이나 상태를 갖는가.** 위임만 하면
§3.2가 지목한 껍데기이고, 잘라낸 위치가 틀렸다는 뜻이다. 세션 5가 §10.19-(a)에서 view 타이머
메서드 8개 중 4개가 **호출자조차 없는 껍데기**였다고 기록했다 — 그런 것이 다시 생기지 않게 한다.

#### 별건으로 남길 것

- `ChampionsMatchDomainLogic` 1,458줄(예산 2.4배) — §3.2에서 방향을 먼저 고친 **뒤** 분해.
  두 작업을 같은 커밋에 넣지 않는다.
- `AutoExplorationDecisionLogic` 1,761줄 — §2.6 최적화 대상과 겹치므로 그때 함께.
- `TestingFixtureRunnerLogic` 2,107줄 — §4.5.

#### 완료 판정

4건이 develop 수준 이하, 새 Support가 전부 실질 책임 보유, `CLASS_METHOD_BUDGET` 부산물 해소,
공개 표면 변경이면 **1커밋 1클래스** + Maker Refresh + Play 확인.

### 4.5 [P4-4 / 단계 17] `TestingFixtureRunnerLogic` 분해

1차 계획서 §6.4 참조. **현재 실측: `methodLineBudgetMax` 598 무변화** —
`RunChampionsRevampFixture` 단일 메서드 598줄이 그대로다.

#### 왜 §3.1 뒤인가

1차 계획서는 이 항목을 단계 17에 뒀는데, 그 이유를 보강한다. **탐험 도메인 14클래스 순환(§3.1)이
살아 있으면 픽스처를 도메인별로 쪼갤 수 없다.** 픽스처 하나가 14클래스를 다 로드해야 하기 때문에,
지금 쪼개면 각 조각이 여전히 전체를 끌고 온다. §3.1이 선행 조건이다.

#### 개선 방향

- 도메인별 픽스처 파일로 분해 → `Testing/` 또는 `Shared/Testing/`(§5.3 폴더 규칙 적용).
- `TestingFixtureRunnerLogic`은 **실행 순서·실패 집계·보고 형식을 소유하는 러너**로 남는다.
  이때 남는 위임은 §3.2의 껍데기가 아니다 — 러너의 책임이 실제로 그것이기 때문이다.
- `RunChampionsRevampFixture` 598줄을 **시나리오 단위**로 쪼갠다.
- 로그 160개에 §2.2의 가드를 붙이지 않는다(픽스처 로그는 결과 보고다).
- `MILESTONE_PREFIX_REFERENCE` 실제 잔존 2곳(`ownerToken = "AI:G:M1:S2"` / `-- (M1)` 주석)을
  같은 작업에서 처리한다. `ownerToken`은 저장·비교에 쓰일 수 있으므로 **읽는 곳을 전수 확인**하고
  기존 데이터가 있으면 read-time alias를 함께 넣는다.
- §9.1-1을 지킨다 — `.mlua` 전체 재작성 금지. 지정 메서드 블록 이동/삭제만.

#### 완료 판정

≤900줄, 최대 메서드 ≤80줄, `methodLineBudgetMax`가 598에서 내려가 **다른 회귀를 볼 수 있는 값**이 됨,
분해 후 모든 시나리오가 동일 결과.

---

## 5. 단계 20~21 (구 번호)

### 5.1 ~~[MERGE / 단계 19] `feature/UI&UX` 병합~~ — **삭제. 유령 항목이었다**

**이 단계는 존재하지 않는 작업이었다.** 소유자 지적으로 실측했고 확인 결과:

```text
git log --oneline feature/League..origin/feature/UI&UX   → 0 커밋
git merge-base --is-ancestor origin/feature/UI&UX feature/League → exit 0 (완전 포함)
git branch --contains f04a6cdb --all → feature/League 포함
git fetch --all --prune → [deleted] origin/feature/UI&UX   (원격에서 이미 삭제됨)
```

`feature/UI&UX`(`f04a6cdb`)는 PR #1(`95105202`)로 `develop`에 병합되고, `feature/League`가
`f82216ef`로 그 `develop`을 흡수했다. **원격 브랜치는 이미 삭제된 상태였고 이번 `--prune`에서
로컬 추적 ref도 정리됐다.** 병합할 것이 없다.

#### 왜 이 유령이 생겼는가 — 근본 원인

1차 계획서 작성 시 `git branch -a` 출력에 `remotes/origin/feature/UI&UX`가 보이는 것을
**"살아 있는 = 미병합"으로 해석**했다. ref의 존재는 병합 여부와 무관하다.
`git log A..B` 한 줄이면 즉시 판별됐는데 실행하지 않았다.

그 위에 `Architecture_Guide.md:311`의 "`origin/feature/UI&UX`와 병합하기 전에는 …
대량 Builder 재직렬화를 피합니다"를 인용했다. **인용 자체는 정확했다** — 그 문장은 실제로 있었다.
문제는 **그 문장이 PR #1 병합(2026-08-26) 시점에 낡았는데 아무도 갱신하지 않았고, 나는 문서를
현재 사실로 취급했다**는 것이다.

이것은 이 계획서 §6.3이 워커에게 요구한 규칙과 정확히 같은 실패다 —
*"권장안을 제시할 때 그 대상 파일을 실제로 열었는지 확인한다."* 문서를 읽은 것은 파일을 확인한 것이
아니다. **문서가 서술하는 사실을 확인해야 한다.**

#### 조치

- `Architecture_Guide.md:311`의 제약을 해제 표기했다(취소선 + 해제 근거 + 현재 기준 지침).
- 아래 §5.2 · §5.3에서 이 단계에 걸려 있던 선행 조건을 제거했다.
- §6.2 실행 순서에서 MERGE 단계를 삭제하고 뒤 단계를 앞당겼다.

#### 파급 — 두 항목이 자유로워졌다

`.ui` 대량 재직렬화와 대량 경로 이동을 **미룰 이유가 없어졌다.** 원래 이 두 항목이 마지막이던
유일한 근거가 병합 충돌 회피였다. 다만 **우선순위가 올라가는 것은 아니다** — 기능 이득 0이라는
성격은 그대로이므로 여전히 후순위다. 달라진 것은 "선행 조건에 막혀 있다"가 아니라
"언제 해도 된다"는 점이다.

### 5.2 [P4-6] UI 엔티티 예산 3파일

1차 계획서 §6.6 참조. **현재 실측 무변화. §5.1에 따라 선행 조건이 없어졌다.**

| 파일 | 엔티티 | 예산 |
|---|---:|---:|
| `ui/ExpeditionPresentationUI.ui` | 200 | 173 |
| `ui/HeadquartersUI.ui` | 180 | 173 |
| `ui/ManualExplorationUI.ui` | 160 | 127 (static slot) |

- 방법은 이미 프로젝트가 실행한 적이 있다 — `ManualExplorationUI.ui` **799 → 123**.
  정적 슬롯을 프리팹(`NodePrefab`/`EdgePrefab`/`RivalPrefab`) + 런타임 `Clone` + `RecycleScrollView`로
  대체했다.
- `RecycleScrollView`가 이미 5곳에서 쓰인다. 적용 가능한 목록이 남아 있는지 확인한다.
- **`UIBuilder` 경유. `.ui` JSON 직접 편집·grep 금지.**
- ~~병합 이후에만 착수한다~~ → **선행 조건 없음**(§5.1). `Architecture_Guide.md`의 세 그룹
  `UIType` 전환 지침도 이제 현재 `feature/League` 상태를 기준으로 실행하면 된다.
- 완료 판정: 세 파일 예산 이하, `UI_ENTITY_MAX_BUDGET`·`UI_STATIC_SLOT_BUDGET` 0건,
  Play에서 해당 화면의 목록·슬롯 정상 렌더.

### 5.3 [P2-2 / P2-3 / P2-4] 역할↔폴더 · 레이어화 · `Priority2`

1차 계획서 §4.2 / §4.3 / §4.4 참조. 세 항목을 하나의 단계로 묶는다 — 전부 경로·이름 이동이고
같은 규칙 결정에 의존한다.

#### 규칙을 먼저 하나 고정한다 (이게 실제 작업의 절반이다)

1차 계획서 §4.2의 **후보 A(도메인 → 레이어)** 를 권한다. 이동량이 가장 적고 다수 도메인이 이미 그 형태다.
규칙은 한 문장이다 — **"파일의 폴더는 그 클래스의 `class_roles.csv` 역할과 일치한다."**

예외 2개를 함께 명시한다. 명시하지 않으면 다음 사람이 되돌린다.

- **`*SupportLogic`은 소유자 옆에 둔다.** Support는 정의상 소유 클래스와 같은 자리다.
  현재 23개 디렉터리에 흩어진 것이 정상이다.
- **도메인 파일 수 ≤3이면 루트 평면 유지**(`Effects` 2개). ≥4면 역할별 서브폴더.

#### 순서

1. 규칙을 `Architecture_Guide.md`에 기록 (코드 변경 0)
2. **역할↔폴더 일치 검사를 경고로 배선** — `class_roles.csv`에 역할이 있으므로 폴더명 대조로 충분.
   실패 승격은 이동 완료 후. 이 검사가 없으면 이동 진행률을 알 수 없다.
3. P2-2 명확한 모순 7건 이동 (1차 계획서 §4.2 목록)
4. P2-3 평면 배치 6개 도메인 레이어화 (`Player` `Settlement` `Inventory` `Squad` `Endgame` `Market`)
5. P2-4 `Priority2` 해소 — **이름 변경이므로 1커밋 1클래스**

#### `Priority2`에서 판단이 갈리는 1건

`GameRequestBridgePriority2Logic`은 18개 RPC의 진입 라우터다. **RPC 이름이 클라이언트 호출 계약**이므로
파일명·클래스명 변경이 RPC 이름에 영향을 주는지 먼저 확인한다. 영향이 있으면 이 파일은 유지하고
그 이유를 문서에 남긴다. 나머지 9개(`Priority2/Catalog/` 6개 + `Priority2Keyboard*`/`Priority2UIScreenRoute`)는
영향 없다.

`Priority2/Catalog/` 6개는 Dialog / LiveOps / Mail / Objective / Operator라는 **서로 무관한 5개
도메인**의 카탈로그다. 각 도메인 폴더가 이미 다 존재하므로 그쪽으로 분해한다.

#### `MILESTONE_PREFIX_*`에 `Priority\d` 추가는 마지막에

먼저 켜면 게이트가 즉시 10건 늘어난다. 이동이 끝난 뒤 켠다.

#### 우선순위 근거

기능 이득 0, 이동 리스크 실재. **다음 기능 착수 전까지만** 하면 된다. 다만 Priority3 기능이
시작되기 전에 P2-4를 끝내야 한다 — 그때는 20건이 된다.

---

## 6. 실행 순서

### 6.1 의존 관계

- **R-0(역행)이 최우선**인 이유: 개선 중 지표가 나빠진 것을 방치하면 다음 세션이 그 수치를 기준으로
  삼는다. 크기는 +4지만 방치의 비용이 크다. §4.2에 합류시키되 출처 특정은 먼저 한다.
- **A-8(런 완주)을 앞으로 당긴다**: 단계 8의 대규모 구조 변경이 검증되지 않은 상태로 그 위에 §3.1
  (더 위험한 도메인 변경)을 쌓으면, 회귀가 나올 때 어느 층인지 구분할 수 없다.
- **§3.1(순환)이 §4.5(픽스처)보다 먼저**: 순환이 살아 있으면 픽스처를 도메인별로 쪼개도 각 조각이
  전체를 끌고 온다.
- **§3.2(Champions 방향)가 §4.4(분해)보다 먼저**: 같은 클래스를 두 이유로 건드리므로 방향을 먼저 고친다.
- **단계 13이 단계 14보다 먼저**: `Widgets/` 경로가 없으면 벤더드 태깅 대상을 지정할 수 없다.
- ~~§5.1(병합)이 §5.2·§5.3보다 먼저~~ → **삭제.** 병합은 이미 끝나 있었다(§5.1). §5.2·§5.3에
  **선행 조건이 없다.** 후순위인 이유는 오직 "기능 이득 0 대비 이동 리스크"이며, 필요하면
  앞당겨도 무방하다.

### 6.2 권장 단계

| 단계 | 항목 | 성격 | 기대 효과 |
|---|---|---|---|
| **13** | A-8 서버 권위 런 완주 검증 | 검증만 | 단계 8 확정 |
| **14** | R-0 역행 출처 특정 (기록만) | 조사 | §4.2 입력 |
| **15** | A-4 `ROLE_DEPENDENCY` 묶음 A·D (7건) | 코드 | −7 |
| **16** | R-2 + A-4 묶음 B — Champions 방향 (3건 + `LAYER_DIRECTION` 2) | 코드 | −5 |
| **17** | **R-1 순환 허브 2개 → 나머지** (mutual 9 + scc 4) | 코드 대규모·최고위험 | −13 |
| **18** | A-10 로그 가드 본체 (분류기 → 4파일 → 나머지) | 코드 광범위·저위험 | 지표 외 |
| **19** | A-11 측정 정정 → 스냅샷 인덱싱 | 게이트 + 코드 | `hotPath` ↓ |
| **20** | A-7 Bridge 직접 인증 허용목록 | 게이트 | 예외를 계약으로 |
| **21** | R-3 locale 고아 39건 A/B 분류 → 처리 | 데이터 | −39 |
| **22** | **P2-1 단계 13** `Shared/UIShell` 3커밋 + `UICompoundButton` (A-4 묶음 C) | 경로 이동 | −1 |
| **23** | P4-1 단계 14 벤더드 태깅 → 튜닝 이관 (+R-0) | 게이트 + 데이터 | `tuning` ↓ |
| **24** | P4-2 단계 15 규칙 조회 진단화 | 코드 | 견고성 |
| **25** | P4-3 단계 16 예산 4건 + R-4 부산물 | 공개 표면 | `oversized` ↓ |
| **26** | P4-4 단계 17 픽스처 분해 | 코드 | `methodLineMax` ↓ |
| **27** | P4-6 UI 엔티티 3파일 | `.ui` | −3 |
| **28** | P2-2·P2-3·P2-4 규칙 고정 → 검사 배선 → 이동 | 경로·이름 | 없음 |

> **27·28은 선행 조건이 없다**(§5.1). 순서상 뒤에 둔 이유는 기능 이득 0 대비 이동 리스크뿐이므로,
> `.ui` 작업이나 폴더 정리를 먼저 하고 싶으면 앞당겨도 된다. 단 **28의 `Priority2` 개명은
> Priority3 기능 착수 전에** 끝내야 한다 — 그때는 대상이 10건에서 20건이 된다.

#### 2026-08-27 순서 확정 (단계 25 절반 시점)

**25 → 27을 붙이자는 제안은 기각한다. 전제가 실측과 다르다.**

| 검증 | 결과 |
|---|---|
| 단계 25 잔여 | `CharacterDetailUILogic` · `ExpeditionDispatchUILogic` |
| 단계 27 대상 | `ExpeditionPresentationUI.ui`(200) · `HeadquartersUI.ui`(180) · `ManualExplorationUI.ui`(160) |
| `ExpeditionDispatchUI.ui` 엔티티 | **125 — 예산 173 이하. 단계 27 대상이 아니다** |
| 두 클래스가 대상 3개 `.ui`를 참조하는가 | **0건** (grep 확인) |

`ExpeditionDispatch`(파병 지시)와 `ExpeditionPresentation`(전투 연출)은 다른 화면이다.
이름이 비슷한 것을 같은 화면으로 읽은 것이다. Play 검증 횟수는 줄지 않는다.

**단, 실제 인접성은 다른 곳에 있다.** 단계 27의 `HeadquartersUI.ui` 감축은 `HeadquartersUILogic`(816줄),
`ManualExplorationUI.ui` 감축은 `ManualExplorationUILogic`(1,033줄 · `CLASS_METHOD_BUDGET` 81/80)을
건드린다. 둘 다 남은 `CLASS_LINE_BUDGET` 36건에 포함된다. **묶을 것은 27 ↔ 이 두 클래스**이고
단계 25의 두 클래스가 아니다. 단계 27 착수 시 이 둘의 분해를 같은 Play 검증에 합치면 실제로 이득이 있다.

#### 삽입: 단계 25 잔여 직후 `UNGUARDED_HOT_PATH_LOG` 45건

단계 18이 만든 신설 게이트가 45건을 경고로 보고하고 있는데 **아직 처리되지 않았다**(warnings 33 → 67의
주 원인). 이 중 4건이 `OnUpdate` 안에 있다 — `LiveOpsEventLogic:OnUpdate` ·
`GMMessageScheduleLogic:OnUpdate` · `Priority2LiveOpsCatalogLogic:OnUpdate`. **프레임당 문자열 결합이고,
P3-1 항목의 원래 목적이 정확히 이것이다.**

우선순위 4묶음으로 처리한다.

1. **`OnUpdate` 4건** — 프레임당. 최우선.
2. **리플레이 HP 경로 4건** — `PartyStatusHudPresenterLogic:ApplyStatuses` ×2 ·
   `PartyStatusHudUILogic:PresentManual` ×2. cue당 반복.
3. **틱 시뮬레이션 6건** — `AutoExplorationSimulationLogic`(`StampActingDirectives` 2 ·
   `SimulateWithFrozenSnapshot` 4).
4. **나머지 31건** — 진단 티어 배정으로 충분한지 판정. `EnsureLoaded` / `RunStartupValidation` /
   `BuildDungeonContent`처럼 로드 1회짜리는 **가드가 아니라 게이트의 핫패스 판정을 좁히는 쪽**이
   맞을 수 있다. 그 경우 §2.6과 같은 규칙 — 게이트 수정 커밋과 코드 커밋을 분리하고 "수치 감소는
   측정 정정"이라고 명시한다.

#### 단계 26 선행 조건 재판정

§4.5는 "탐험 도메인 14클래스 순환이 살아 있으면 픽스처를 쪼갤 수 없다"고 했다. **이 조건은 대체로
해소됐다** — `mutual` 0, 14클래스 SCC는 3클래스 잔여
(`ExplorationCombatDefeat → ManualExplorationBoss → ManualExplorationParty`)로 축소됐다. 착수 가능하다.

단, 남은 5클래스 SCC(`AutoExplorationLogic → AutoExplorationSimulationLogic → ManualExplorationLogic
→ ManualExplorationSimulationDomainLogic → PlayerRunStateSupportLogic`)는 **자동/수동 탐험 파사드를
여전히 묶고 있다.** 즉 탐험 픽스처를 자동/수동으로 분리하려면 이 순환이 걸린다. 챔피언스·연합·관통
픽스처는 영향 없으니 **그쪽부터 쪼개고 탐험 픽스처는 마지막에** 둔다.

#### 함께 기록 — `methodLineBudgetMax` 598 → 605 (악화)

단계 26의 대상이 커졌다. 어느 메서드가 605인지 착수 시 재측정한다.

---

### 6.5 단계 26 검증 판정 (2026-08-27)

#### 판정: 커밋 진행. 전체 스위트 대조를 기다리지 않는다

단계 26의 검증 질문은 **"파일을 쪼갠 것이 픽스처 동작을 바꿨는가"** 다. 이 질문에 4개 픽스처가
케이스 수 일치로 정확히 답했다.

| 픽스처 | 결과 | 분해 전 정의 |
|---|---|---|
| `RunAllianceOwnershipFixture` | cases=7 failed=0 | 7 ✅ |
| `RunSupportAttributionFixture` | cases=1 failed=0 | 1 ✅ |
| `RunPierceSkillFixture` | cases=5 failed=0 | 5 ✅ |
| `RunChampionsReplayFixture` | cases=1 failed=0 | 1 ✅ |

줄 수 회계도 손실이 없다 — 러너 −1,299 / +9, 신규 4개 합 1,411줄(163 + 341 + 174 + 733).
차이 +112는 헤더·메서드 래퍼·헬퍼 중복이며 로직 유실 흔적이 아니다.

#### 리뱀프는 "건너뛰기 임시 코드"가 아니라 개별 호출로 채운다

시나리오 12만 제외하는 임시 호출(제안 2안)보다 **1~11 · 13~20을 개별 호출**하는 편이 낫다.
임시 코드를 넣지 않으므로 커밋에 섞일 위험이 없다.

단, **개별 호출 = 순차 실행과 동등하다고 주장하지 마라.** 시나리오가 가변 셋업 상태를 공유하면
순서 의존이 생긴다. 공유 여부를 확인하지 못했으면 "개별 호출로 19/20 pass, 순차 실행 등가성은
미검증"이라고 그대로 쓴다.

#### 3안(선행 결함 먼저)은 기각 — 범위 침범이다

검증된 리팩터링을 무관한 선재 문제 2건에 묶는 것은 잘못이다. 게다가 둘 중 하나는 결함인지도 불확실하다.

- **챔피언스 공유 라운드**: 로그 접두가 `DE-AUTO`다. 즉 `SimulateSharedChampionshipRound`가
  자동 탐험 시뮬레이션으로 들어가 **6파티 × 576스텝의 프로즌 스냅샷 던전 시뮬레이션**을 돌린다.
  이건 설계된 비용일 수 있고, 결함 판정에는 "이 경로가 요청 예산 안에서 도는가"라는 제품 질문이
  필요하다. 픽스처 관심사가 아니다.
- **`PLUNDER_LARGE`**: `DomainFixtureData.csv` 86행. supply 9,999 / 6종 × 1,000 / maxSupply 100,000이고
  기대값 itemUnits 3,000. **스트레스 값이므로 실제 게임플레이가 이 규모에 도달하는지 먼저 확인해야
  심각도가 정해진다.**
  - 조사 힌트: `AllocateLargestRemainder`(`ManualRewardSummaryDomainLogic:249`)는 **범인이 아니다.**
    `while remaining > 0` 루프는 매 반복에서 `remainderAwarded = true`를 세우고 전부 소진되면
    `best == nil`로 빠지므로 반복 횟수가 대상 수(≤6)로 상한된다. 최대잉여법의 정의상 그렇다.
    병목은 다른 곳이다.

두 건은 아래 신규 항목으로 분리한다.

### 6.6 [R-5] 픽스처 비종료 2건 — 신규 항목

- **문제**: `DomainFixtureData.csv` 86행 `PLUNDER_LARGE`가 85초 이상 반환하지 않는다(55~80행은 2초).
  리뱀프 시나리오 12 `VerifyStrategyLoggingSanitization`이 90초에 `SHARED_ROUND_STEP i=1`까지만 진행한다.
- **왜 유의미한가**: `DE-TEST DOMAIN_FIXTURE_OK cases=... failed=...`를 **지금 코드에서 관측할 수 없다.**
  즉 전체 도메인 픽스처 스위트가 사실상 실행 불가 상태이고, 이건 단계 26과 무관하게 이미 그랬다.
  회귀 안전망 하나가 죽어 있다는 뜻이다.
- **기준선이 없다**: 문서의 최근 기록은 2026-08-04 `cases=73`이고 그 뒤 픽스처가 늘었다.
  **따라서 "분해 전후 동일"을 전체 스위트로 증명하는 것은 애초에 불가능했다.** 이 사실을 기록한다.
- **개선 방향**:
  1. 두 지점을 **각각 프로파일링**한다. 벽시계 비용인지 무한 루프인지 먼저 구분한다
     (`i=1`까지만 진행 = 진행은 하고 있음 → 무한 루프가 아니라 비용).
  2. `PLUNDER_LARGE`의 실제 병목을 찾는다. 위 힌트대로 `AllocateLargestRemainder`는 제외하고 시작한다.
  3. **제품 경로 여부를 판정한다.** 실제 라이벌 약탈 화물이 도달 가능한 규모라면 제품 결함이고
     우선순위가 올라간다. 스트레스 전용 값이라면 픽스처의 상한을 낮추는 것이 답일 수 있다 —
     단 그 경우 **왜 낮추는지 CSV `note`에 남긴다.**
  4. 챔피언스 공유 라운드는 `AutoExplorationSimulationLogic`의 프로즌 스냅샷 경로 비용이다.
     §2.6(A-11) 최적화 대상과 같은 파일이므로 함께 본다.
- **완료 판정**: `RunDomainFixtures` 전체가 종료하고 `DOMAIN_FIXTURE_OK cases=/failed=`가 관측되며,
  그 수치가 **새 기준선으로 문서에 기록**된다.

### 6.7 진단 규칙 추가 (세션 6에서 얻음)

**규칙 1 — 런타임 nil을 등록 타이밍으로 진단하기 전에 로그 건수를 대조한다.**

신규 Logic이 런타임에 nil이면 `maker_logs(kind="build")`와 클라이언트 로그에서
`LEA-3016`(InvalidFormat) · `LEA-2007`(nil 참조) 건수를 세고 **신규 파일 수와 일치하는지 본다.**
일치하면 파일이 거부된 것이고 타이밍 문제가 아니다. 에러가 났다는 것 자체가 Maker가 파일을
읽었다는 증거다. 등록조차 안 됐다면 침묵한다.

> 실제 사례: 신규 픽스처 4개가 nil이라 "Maker가 세션 중 신규 엔트리를 등록하지 않는다"로 결론냈고
> 재시작을 요청했다. 실제 원인은 4개 파일에 **`@Logic` 어노테이션이 없었던 것**이고
> `[LEA-3016]` 4건이 정확히 그것을 말하고 있었다. `extends Logic` 파일 404개 중 400개가
> `@Logic`을 갖고 있었다. 재시작은 필요 없었다.

**규칙 2 — 신규 `.mlua`는 기존 동종 파일과 1행부터 대조한다.**

`.codeblock`만 비교하면 이 결함이 통과한다. 위 사례에서 `.codeblock`은 UUID·이름 외 전 필드가
동일했고 그래서 "형식 문제 아님"으로 잘못 판정됐다. **스크립트 타입은 `.codeblock`이 아니라
`.mlua`의 어노테이션에서 온다.** `extends Logic`은 mLua 상속 구문이며 Maker의 타입 판별 입력이 아니다.

**규칙 3 — `maker_logs`는 응답을 앞쪽에서 자른다.**

관측상 15~43건에서 잘리고 뒤를 주지 않는다. 따라서 **"로그가 없다 = 멈췄다"로 읽지 않는다.**
장시간 실행을 관측할 때는 (a) 로그 총량이 상한 미만인지 확인하고, (b) 진행 표시를 소량으로
설계한다. 세션 6에서 "멈췄다"고 본 것 중 일부가 잘림이었다.

**규칙 4 — 보고 수치도 재측정 대상이다.**

세션 6이 `ChampionsRevampFixtureLogic`을 555줄로 보고했으나 실측 **733줄**이다
(FIXTURE 예산 900 이하이므로 실패는 아니다). 자기 산출물의 줄 수도 보고 전에 다시 센다.

**13~16까지가 저위험 구간**이다(검증·조사·방향 뒤집기 소규모). **17이 이 계획서의 최대 위험**이고,
여기서 실패하면 18 이후로 넘어가지 말고 되돌린다. 21은 건수가 커서 눈에 띄는 진전을 준다(−39).
22·29는 기능 이득 0이므로 후순위.

산술상 13~26을 완주하면 `failures`는 190 → 약 100 이하가 된다(−7 −5 −13 −39 −1 −39(METHOD_LINE 일부)
−CLASS_LINE 일부). 나머지는 `METHOD_LINE_BUDGET` 71 + `CLASS_LINE_BUDGET` 39가 대부분이므로,
**0 도달은 §4.4·§4.5를 40건 전량으로 확장할 때만 가능하다.** 그 확장은 이 계획서 범위 밖이고,
`oversizedClasses` 0을 실제 목표로 삼을지는 소유자 판단이 필요하다.

### 6.3 모든 단계 공통 (1차 계획서 §7.3 + 세션 1~5가 추가한 것)

1차 계획서 §7.3이 정본이고, 세션 진행 중 실제 사고로 얻은 규칙을 추가한다.

- `.mlua` 전체 재작성 금지 / `.codeblock` 쌍 `git mv`만 / `.ui`·`.model`·`.map`은 Builder 경유
- `Global/` · `Environment/` 수정 금지 / `budgets` 상향 금지 / `any` 파라미터는 강제 게이트 문서 먼저
- 결정론 계약 유지 / 폴더 이동과 로직 변경 분리 / 일괄 치환 금지
- 세션 리셋에서 `OnBeginPlay` 등록 핸들러 해제 금지
- **완료 판정**: Maker Stop → Refresh → Build Error 0 → Play → runtime Error 0 + `ProjectReady`
- 런타임 UI는 `_UIScreenStateLogic:Navigate(...)` 경로만. `execute_script` 뒤 `maker_logs` 필수
- 구현 변경 시 기획문서 동기화. `Archive/` · `.ai-bridge/`는 건드리지 않음

**세션 1~5가 실측으로 추가한 규칙:**

- **다중행 표현식 중간을 기준으로 치환하지 않는다** (§10.12-1). 게이트는 통과하고 증상은
  "Play가 뜨지 않는 것"뿐이며 원인은 `maker_logs(kind="build")`에만 보인다.
- **`sourcePin` 대상 파일은 동작 무변경이어도 재핀이 필요하다** (§10.12-2). 최적화 커밋에서 따로 묶어
  **마지막에 한 번만** 재핀한다. 재핀은 매번 실제 동작 변경을 세탁할 기회를 만든다.
- **계획서의 "대부분/전부" 수량 주장은 착수 전에 게이트 파서로 재측정한다** (§10.12-3).
  1차 계획서에서 §2.3 · §3.3 · §5.1 · §5.2 · §5.3 네 곳이 실측과 달랐다.
  **이 계획서의 수량 주장도 같은 취급을 받아야 한다.**
- **Play 중 같은 컨텍스트에 `maker_execute_script`를 다시 호출하면 직전 스크립트가 죽는다**(세션 2).
  프로브를 중간에 끼우지 말고 한 스크립트에서 필요한 로그를 모두 남긴다.
- **게이트 baseline을 fresh worktree로 재측정하지 않는다** (§10.15(e)).
- **권장안을 제시할 때 그 대상 파일을 실제로 열었는지 확인한다.** 세션 2가 `dungeons.json`을 열지 않고
  1안을 권장으로 올렸고, 그 파일에는 던전이 1개뿐이었다.
- **`git checkout -- <path>`를 쓰기 전에 그 경로의 미커밋 변경을 확인한다** (§9.6.2-a). 단계 17-d가
  `tools/msw/class_roles.csv`를 되돌려 단계 15·16의 미커밋 역할 등록 3행을 날렸다. 특히
  `class_roles.csv` · `combat_expected_fingerprints.json` · `audit_baseline.json`처럼
  **여러 단계가 누적 편집하는 게이트 데이터 파일**은 되돌리기 전에 `git diff -- <path>`가 필수다.
- **파일의 기존 개행(LF/CRLF)과 인코딩을 확인한 뒤 편집한다** (§9.6.2-b). 개행 기준을 틀리면 분할·치환이
  파일을 통째로 깨뜨린다. 본문은 `fs_write`/`str_replace`로 쓰고, 셸로 mLua 본문을 만들지 않는다
  (§9.5.2의 같은 사고와 동일 뿌리). 복구가 필요하면
  `[System.IO.File]::WriteAllText` + `UTF8Encoding($false)`로 BOM·개행을 되돌린다.

### 6.4 단계별 종료 확인

```text
node tools/msw/gate_report.cjs        # 세션 5 신설 — 요약 보기
node tools/msw/audit_release.cjs
node tools/msw/inventory/architecture_inventory.cjs --summary
node tools/msw/inventory/hardcode_inventory.cjs --summary
node tools/msw/inventory/log_tier_inventory.cjs --summary   # 단계 18 신설 — 로그 티어 커버리지
```

`failures` 개수만 보지 말고 §0.2 표의 지표를 함께 본다. **이번 12단계에서 실제로 일어난 일이
그것이다** — `failures`는 −29인데 `mutual` · `layerViolations` · `roleDependency` ·
`oversizedClasses` · `selfInjectionParam` · `methodLineBudgetMax`가 전부 무변화이고
`tuningNumberCandidates`는 역행했다.

---

## 7. 이 계획서가 다루지 않은 것

- **런타임 성능 실측 없음.** §2.2 · §2.6의 비용 존재는 근거가 있지만 개선 폭은 추정이다.
  프레임 타임·메모리를 측정하지 않았다.
- **`METHOD_LINE_BUDGET` 71건 · `CLASS_LINE_BUDGET` 39건 전량 해소 계획 없음.** §4.4는 League가
  악화시킨 4건만 다룬다. 40건 전량은 별도 판단이 필요하다(§6.2 마지막 문단).
- **`AUGMENTED_*` 경고 19+5건.** 선재 부채로 노출만 하는 정책이고 실패가 아니다.
  단 `AUGMENTED_MUTUAL_DEPENDENCY`에 `ClientDisplaySettingsLogic`이 5회 등장하는 것은 §5.3
  설정 도메인 분리 때 함께 볼 만하다.
- **`TOPIC_ROLE_CROSSING` 1건**(`BRIDGE→UI` `GameRequestBridgeComponent→MailboxUILogic`) —
  경고이고 §2.3 묶음 D와 같은 뿌리다.
- **`AUDIO_SETTINGS` 발행자 단일화** — §10.11-(g)가 이벤트 흐름 변경이라 별건으로 남긴 것.
  §5.3 설정 도메인 분리 때 함께 보면 비용이 줄어든다.
- **`silentValidationBail` 113 절대값.** 게이트는 Gap(−69)으로 판정하므로 통과 상태다.
  절대값을 목표로 삼을지는 판단이 필요하고, §9.2-1의 일괄 치환 사고 영역이므로 서둘 이유가 없다.
- **개별 도메인 로직의 정합성.** 전투 수식·확률 분포·밸런스·저장 migration의 **내용**은 범위 밖이다.
- **보스 재설계(§10.14)의 밸런스 검증.** 세션 4가 구현했고 §10.14-(h)에 미실측 항목을 남겼다.
  이 계획서는 그 내용을 판정하지 않는다.

---

## 8. 참조

| 문서 | 관계 |
|---|---|
| [`League_Structure_Improvement_Plan_20260827.md`](League_Structure_Improvement_Plan_20260827.md) | **1차 계획서.** 단계 1~12 문제 서술 + §10 세션 1~5 진행 기록. 이 시점부터 동결 |
| [`Architecture_Guide.md`](Architecture_Guide.md) | 규칙 정본. §9 사고 기록 |
| [`Architecture_Audit_Report.md`](Architecture_Audit_Report.md) | 지표 정본 (단계 1에서 갱신됨) |
| [`Operations/Release_Runbook.md`](Operations/Release_Runbook.md) | 완료 판정 절차 + red 병합 정책 (단계 1에서 추가) |
| [`Operations/Runtime_UI_Verification.md`](Operations/Runtime_UI_Verification.md) | `Navigate` 경로 검증 절차 |
| [`Operations/Any_Parameter_Migration.md`](Operations/Any_Parameter_Migration.md) | `any` 작업 전 필수 Read |
| `tools/msw/gate_report.cjs` | 세션 5 신설 — 게이트 요약 |
| `tools/msw/audit_self_call_resolution.cjs` | 세션 5 신설 — 미선언 메서드 자기호출 검사 |
| `tools/msw/lib/audit_log_tier.cjs` · `tools/msw/inventory/log_tier_inventory.cjs` | 단계 18 신설 — 로그 티어 분류기 + CLI. 산출물 `tools/msw/fixtures/log_tier_inventory.json` |
| `tools/msw/migrations/guard_log_tiers.cjs` | 단계 18 신설 — 무가드 `log(` 문장을 서버 티어 가드로 감싸는 변환기 |
| `tools/msw/audit_builder_header_drift.cjs` | 세션 4 신설 — 빌더 헤더 드리프트 검사 |
| `tools/msw/audit_baseline.json` | `budgets`(불변) / `observed`(재기록) 분리 완료 |
| `master/dungeon_monster_pools.json` | 단계 3에서 신설 — 110행 authoring 정본 |
| `Archive/Architecture_Remaining_Work_Plan_20260728.md` | 과거 판정 인용 시 §24 → **§24.1까지** |
| `Archive/Boot_Failure_Recovery_Plan_20260726.md` | 일괄 치환 사고 원문 |

## 9. 실행 기록

### 9.1 단계 13 — A-8 서버 권위 런 완주 검증 ✅

- 착수 시각: 2026-08-27.
- 선행 빌드 차단 원인: `DungeonExplorationRulesLogic.ApplyRunBossTier`가 4인자 선언·호출로 소스상 정합했지만 Maker 빌드 캐시에 과거 3인자 공개 표면이 남아 두 호출부에서 `LEA 1102`가 발생했다.
- 조치: stale 공개 표면과 충돌하지 않도록 메서드를 `ApplyRunBossTierForGrade`로 명확화하고 수동·자동 탐험 호출부를 함께 갱신했다. 동작과 인자 계약은 변경하지 않았다.
- 재검증: Maker Stop → Refresh → `maker_logs(kind="build")` **Error 0**(잔여는 선재 `LIA` Info 599건 +
  `LWA 1111` 경고 8건). `ApplyRunBossTierForGrade` 개명으로 이전 `LEA 1102` stale-surface가 해소됐다.

#### 실제 런 완주 (Play, `server_main` 단일 스크립트)

프로젝트 규칙(§6.3)대로 프로브를 중간에 끼우지 않고 **한 스크립트가 런을 끝까지 몰았다.**
서버 권위 진입점(`_ManualExplorationApplicationLogic:StartRun` / `:ManualCommand`)을 직접 호출하고,
매 커맨드마다 `PlayerRunStateComponent:GetData()`의 대기 상태(pendingEncounter / pendingActivity /
deferredNodeFunction / bossEngaged)를 읽어 합법 커맨드를 선택하는 방식이다.

> **정정 (2026-08-27, 같은 날).** 이 절차는 상태 무결성 측면에서는 옳지만(§6.3의 요구는 유지된다),
> **`maker_execute_script` 동기 스택 안에서 런을 끝까지 모는 형태**라 명령어당 고정 비용을 그대로
> 문다. 이 세션이 남긴 "커맨드당 30~90초"류의 체감은 런의 성질이 아니라 이 구동 방식의 산물이다.
> 이후 런 검증은 **§6.3(한 논리적 드라이버가 런을 끝까지 몬다)을 지키면서 타이머 경계 뒤에서**
> 실행한다 — `maker_execute_script`는 드라이버를 등록하고 즉시 반환하는 얇은 트리거로만 쓴다.
> 근거·지침: `Docs/Operations/Maker_Runtime_Performance.md` §9.3.

```text
A8 SQUAD_NEED=3 chosen=squad-01
A8 DUNGEON id=DUN_LOW_FOREST enabled=true
A8 RUNSTATE state=CLAIMED version=1021
DE-MANUAL MATCH_READY parties=4 userRivals=0 generatedRivals=3 lower=1 similar=1 stronger=1
DE-MANUAL DUNGEON_CONFIG id=DUN_LOW_FOREST theme=FOREST grade=LOWER portTick=360 collapseTick=540
  graph=GRAPH_39_LOWER parties=4 layout=layout-v2:184406050
DE-ECON ENERGY_SPEND cost=10 current=90
DE-PH3 ATOMIC_SAVE_OK reason=MANUAL_DISPATCH keys=3 dirtyAfter=false
DE-APP MANUAL_START code=OK version=1022
A8 CMD i=1 node=N02 boss=N21 cmd=MOVE_PARTY arg=N24 ok=true code=OK hp=100 turn=4
DE-MANUAL NODE_FUNCTION_CHOICE_RESOLVED choice=USE party=P01 node=N24 stop=REPLAY
DE-COMBAT ENCOUNTER_POOL dungeon=DUN_LOW_FOREST tier=ELITE monsters=mon_stump,mon_horned_mushroom,mon_orange_mushroom
DE-COMBAT BATTLE_DONE cues=196 dropped=0 degraded=0 budgetOk=true damageCues=33 damageEvents=33
  firstWindup=11 winner=MONSTER endTick=146 decisions=58
DE-GDD10 REPORT_OK outcome=FAILED exit=ROUTED timeline=6 hints=2 requireTerminal=true
DE-APP MANUAL_COMMAND command=NODE_FUNCTION_CHOICE code=OK stop=SETTLEMENT version=1024
A8 FINAL state=FINISHED_UNCLAIMED version=1024
A8 FINAL_PARTY state=FORCED_ROUTED resourceScore=0 clears=0 retainedBp=3000
```

결산 클레임까지 같은 Play 세션에서 이어서 확인했다:

```text
A8B PRE state=FINISHED_UNCLAIMED version=1024
DE-ARCH SETTLEMENT_RESUME_CONTRACT domainBundle=true run=0224d4a6...
DE-SETTLEMENT INVENTORY_GRANTED / EXPERIENCE_GRANTED / HISTORY_UPDATED sequence=52 entries=21
DE-GDD09 EXPEDITION_RECORDED members=3 victory=false boss=false
DE-GDD09 BOND_REPORT_ATTACHED count=3
DE-PH3 ATOMIC_SAVE_OK reason=SETTLEMENT_ACK keys=6 dirtyAfter=false
DE-PH3 ATOMIC_SAVE_OK reason=FACT_OUTBOX_DRAIN keys=3 / DE-P2 FACTS_DRAINED count=1
A8B CLAIM ok=true code=OK version=1025   A8B POST state=CLAIMED version=1025
```

- **완주 경로**: 던전 선택 → 편성(squad-01 3인) → 수동 이동(`MOVE_PARTY N02→N24`) → 몬스터 노드
  (`NODE_FUNCTION_CHOICE USE`) → 전투(피격 33이벤트, cue 196 전량 전달, drop·degrade 0) → 파티 전멸
  (`winner=MONSTER` → `FORCED_ROUTED`) → 결산(`stop=SETTLEMENT`) → 클레임(`CLAIMED` v1025).
- **runtime Error 0** — 런·결산 전 구간 로그가 Info뿐이고 `log_error` 0건.
- 튜토리얼: 클라이언트 `A8C TUTORIAL ready=true flows=1`, 서버 지속 상태
  `flow=FLOW_MAIN step=SELECT_DUNGEON completed=true skipped=true rewardGranted=true generation=12`.
  **단, 이 계정은 이미 튜토리얼을 완료(skip)한 상태였으므로 3단계를 이 런에서 새로 통과시킨 것은 아니다.**
  §10.21 봉합 이후 `TutorialFlowLogic`이 런타임에 정상 등록되고 진행 상태가 지속된다는 것만 확인했다.
- 미확인으로 남긴 것: **치명타·관통의 개별 판정**. 서버는 cue를 집계만 하므로(`damageCues`) 이 런
  로그에서 크리티컬/관통 여부를 분리해 읽을 수 없다. 해당 프레젠테이션은 세션 5가 §10.20에서 실측했다.

### 9.2 단계 14 — R-0 역행 출처 특정 ✅ (조사 완료, 처리는 단계 23)

- 방법: `408f5a8d..HEAD` 범위에서 `Exploration/Domain`을 건드린 커밋 2개를 뽑고, `e8403abf`가 만진
  7파일에 대해 `hardcode_inventory.cjs`의 `tuningNumber` 분류 규칙(0·1·2 및 schema-version /
  collection-index / collection-structure / annotation 제외)을 커밋 전후 파일 내용에 적용해 차분을 냈다.
- **출처: 커밋 `e8403abf`("apply hidden boss grade debuffs and roll base drops on a hidden kill"),
  `Exploration/Domain/DungeonExplorationRulesLogic.mlua` 단일 파일에서 4 → 8 (+4).** 나머지 6파일은 ±0.

| 위치 | 리터럴 | 소스 |
|---|---:|---|
| L607 | `4` | `local gradeOrder = math.floor(dungeonGradeOrder or 4)` |
| L608 | `4` | `if gradeOrder < 1 or gradeOrder > 4 then` |
| L609 | `4` | `gradeOrder = 4` |
| L632 | `3` | `if stacks >= 3 then` |

- §4.2 4분류 판정: **4건 모두 라이브 튜닝값이 아니다.** `4`는 던전 등급 개수(HIGHEST 폴백 포함),
  `3`은 디버프 스택 최대 개수라는 **구조적 상한**이다. 실제 밸런스 계수는 이미 CSV에 있다
  (`HIDDEN_BOSS_DEBUFF_STACKS_GRADE_*` / `HIDDEN_BOSS_DEBUFF_STACK_{1,2,3}_*`를
  `_ExplorationRuleCatalogLogic:GetInteger`로 조회). 따라서 **CSV로 옮길 값은 없다.**
- 지표를 798 이하로 되돌리는 방법은 값 이관이 아니라 **상한 2개(등급 개수·스택 개수)를 카탈로그 키 또는
  명명 상수로 승격**해 코드에서 매직넘버를 없애는 것이다. 이때 리터럴이 사라지므로 `tuning` −4가 된다.
- `sourcePin` 인접 파일이므로 §2.1 주의사항대로 **단계 23과 한 커밋 묶음**으로 처리한다. 이 단계에서는
  코드를 건드리지 않았다.

### 9.3 단계 15 — A-4 잔여 `ROLE_DEPENDENCY` 13건 ✅

§2.3의 묶음 A(PRESENTATION→UI 6건) · 묶음 D(불필요한 파사드 우회 3건) 및 `TOPIC_ROLE_CROSSING` 1건을
처리했다. 묶음 B(Champions DOMAIN→STORAGE)는 §3.2 R-2와 같은 원인이라 단계 16으로 넘겼고,
`CATALOG->DOMAIN`(`ChampionsLeagueCatalogLogic->SeasonRewardDomainLogic`)과
`COMPONENT->UISHELL`(`UICompoundButton->AudioCueLogic`)도 그 단계에서 함께 본다.

#### 묶음 A — inbound port(Sink)로 PRESENTATION→UI 역전

프레젠터가 화면 클래스를 직접 부르는 6개 엣지를, 화면이 **클로저를 등록**하는 inbound port 두 개로 뒤집었다.

- 신규 `RootDesk/MyDesk/Shared/Presentation/PartyStatusHudSinkLogic.mlua`
  — `PresentManual` / `PresentRivalReplaySpawn` / `ApplyReplayHpCue` / `ApplyReplayStatusCue` /
  `EnterManualReplay` / `ClearCombatStatuses`
- 신규 `RootDesk/MyDesk/Expedition/Presentation/ExpeditionPresentationSinkLogic.mlua`
  — `ReleaseCombatPresentation` 단일 신호

기각한 대안 두 개를 기록해 둔다.

- **`UIPresentationEventBusLogic` 경유**: 매 메시지를 JSON 인코딩한다. `ApplyReplayHpCue`는 리플레이 HP
  cue마다 호출되는 hot path(§10.19-b)이므로, 정적 그래프 위반을 실제 프레임 비용으로 바꾸는 거래가 된다.
  §2.2가 비용을 **없애는** 방향이므로 기각.
- **Sink에 `self`(클래스 토큰)를 등록**: 엣지가 그대로 되살아나고 `selfInjection` 파라미터가 늘어난다.
  클로저만 등록해 어느 쪽 그래프에도 엣지를 만들지 않았다.

화면이 등록하지 않은 상태에서는 전 메서드가 no-op이다. HUD는 클라 전용이므로 **화면 부재 시 cue를 버리는
것이 올바른 동작**이다.

`ExpeditionPresentationUILogic`의 `RegisterHandlers`는 슬롯 materialization의 early-return **앞**에
놓았다. 에셋 검증이 실패한 화면에도 release 신호는 도달해야 한다.

#### 묶음 D — 파사드 우회 3건 (동작 동일)

| 호출자 | 변경 |
|---|---|
| `AutoExplorationPartyIdentityLogic` | `_DungeonExplorationRulesLogic:HashDeterministic` → `_DeterministicRandomLogic:HashV1` |
| `AutoSnapshotRetentionLogic` | `_AsyncSnapshotLogic:CopyValue` → `_MasterDataValueLogic:CopyValue` |
| `GameRequestBridgeComponent` | `NotifyGeneralMailChanged` 본체를 `GameRequestBridgeSupportLogic:PublishGeneralMailChanged(reason, revision)`로 위임 (역할표 note W11) |

#### ⚠ `@Logic` 어노테이션 누락 — 이 세션이 두 시간을 태운 함정

신규 두 Sink는 처음에 `@Logic` 없이 `script X extends Logic`만 작성했다. **빌드는 Error 0으로 통과하고
`.codeblock`도 정상 등록되지만, 전역 싱글턴 `_PartyStatusHudSinkLogic` / `_ExpeditionPresentationSinkLogic`이
생성되지 않아 런타임에 nil이다.** 조용한 실패다.

이 과정에서 기각한 가설(모두 무관): `.codeblock` 미등록 · `.directory` 매니페스트 항목 누락 ·
Maker 에디터를 경유해 생성해야 함.

**신규 `.mlua` Logic 클래스에는 `@Logic`이 필수다.** `extends Logic`만으로는 부족하다.

두 번째 함정도 같은 자리에 있었다. Sink의 `OnBeginPlay`가 `self.Handlers = nil`로 초기화했는데,
**Logic 간 `OnBeginPlay` 순서는 보장되지 않는다.** 화면 쪽 `OnBeginPlay`가 먼저 돌아 등록을 마친 뒤
Sink가 그것을 지워, 실측에서 `HUD_BOUND=false` / `EXP_BOUND=false`가 나왔다. property의 기본값이 이미
nil이므로 초기화 자체가 불필요했다 — 두 파일에서 제거했다.

#### 실측 (Play, client context)

```text
DE-CHK HudSink=true ExpSink=true
DE-CHK HUD_BOUND=true
DE-CHK EXP_BOUND=true
```

프로브 호출로 클로저 경로까지 확인했다. 스택 트레이스가 `Sink → 화면 클로저 → 화면 메서드` 순서를 그대로 찍는다.

```text
DE-PRESENTATION COMBAT_STAGE_RELEASED reason=DE_CHK_PROBE ...
  ExpeditionCombatSessionOrchestratorLogic.ReleaseCombatPresentation
  ExpeditionPresentationUILogic.ReleaseCombatPresentation
  ExpeditionPresentationUILogic.OnBeginPlay        <- 등록된 클로저
  ExpeditionPresentationSinkLogic.ReleaseCombatPresentation
DE-HUD CLEAR_COMBAT_STATUSES reason=DE_CHK_PROBE
  PartyStatusHudUILogic.ClearCombatStatuses
  PartyStatusHudUILogic.BindPresentationSink       <- 등록된 클로저
  PartyStatusHudSinkLogic.ClearCombatStatuses
```

build Error 0, runtime Error 0.

#### 지표

| 항목 | 단계 15 착수 전 | 현재 |
|---|---:|---:|
| `audit_release` failures | 190 | **181** |
| `ROLE_DEPENDENCY` | 13 | **4** |
| `TOPIC_ROLE_CROSSING` | 1 | **0** |

잔여 `ROLE_DEPENDENCY` 4건은 전부 단계 16 대상이다.

```text
CATALOG->DOMAIN:ChampionsLeagueCatalogLogic->SeasonRewardDomainLogic
COMPONENT->UISHELL:UICompoundButton->AudioCueLogic
DOMAIN->STORAGE:ChampionsMatchDomainLogic->SharedEndgameStorageLogic
DOMAIN->STORAGE:ChampionsSimulationDomainLogic->SharedEndgameStorageLogic
```

`tools/msw/class_roles.csv`에 두 Sink 클래스를 `PRESENTATION`으로 등록했다.

### 9.4 단계 16 — R-2 + 묶음 B: Champions → Storage 역행 제거 ✅

`LAYER_DIRECTION` 2건과 `ROLE_DEPENDENCY`의 `DOMAIN->STORAGE` 2건은 §3.2가 예고한 대로 **같은 두 엣지**였고,
한 번 고쳐 4건이 함께 사라졌다.

```text
LAYER_DIRECTION  ChampionsMatchDomainLogic      -> SharedEndgameStorageLogic   ✅ 제거
LAYER_DIRECTION  ChampionsSimulationDomainLogic -> SharedEndgameStorageLogic   ✅ 제거
ROLE_DEPENDENCY  DOMAIN->STORAGE (위 두 엣지)                                  ✅ 제거
```

#### 무엇이 실제로 잘못돼 있었나

위반은 성격이 다른 둘이었다. 이걸 구분하지 않으면 한쪽은 "게이트만 피하는" 수정이 된다.

| | 위반 | 성격 |
|---|---|---|
| 읽기 | `ChampionsSimulationDomainLogic`이 리플레이 **LRU 캐시**를 자기 property로 들고 durable 로드까지 했다 | **책임 오배치.** 소각 정책이 붙은 리플레이 창고는 라운드 시뮬레이션 판단이 아니다 |
| 쓰기 | `ChampionsMatchDomainLogic`이 라운드 반영 도중 durable 저장을 호출했다 | **순서 문제.** 판단과 영속이 한 메서드에 융합돼 있었다 |

#### 읽기 — 보관소를 제 자리로

신규 `RootDesk/MyDesk/Champions/Storage/ChampionsReplayArchiveStorageLogic.mlua` (role `STORAGE`)로
캐시 + durable 저장/로드를 모두 옮겼다. `BuildCacheKey` / `PutReplay` / `SaveReplay` / `LoadReplay`.
durable 키 형식의 소유자도 이제 여기 하나다 — 도메인은 키를 **받아서 참조로 기록**만 한다.

`_AsyncSnapshotLogic:CopyValue`는 쓰지 않았다. 그 클래스는 역할표상 `DOMAIN`이라 단순 깊은 복사 하나
때문에 레이어가 다시 역행한다. `_MasterDataValueLogic:CopyValue`(UTIL)로 대체했다. 캐시 상한도
POLICY 경유 대신 `_ChampionsLeagueCatalogLogic:GetRuleInteger`(CATALOG)로 직접 읽는다 —
`ChampionsLeaguePolicyLogic:GetRuleInteger`는 카탈로그로 그대로 전달만 하던 파사드였다.

#### 쓰기 — 미루지 않고 순서를 뒤집었다

```text
before:  simulate -> 점수 반영 -> (도중) 저장 -> 실패하면 라운드 되돌리기
after:   simulate -> 저장 -> (성공했으므로) 점수 반영
```

메서드 분해:

| 기존 | 이후 | 성격 |
|---|---|---|
| `ResolveRound` | `PrepareRound` + `ApplyRound` | 전자는 순수 계산·검증, 후자는 순수 시즌 변경 |
| `StoreChampionshipReplayBundle` | `ApplyChampionshipReplayBundle(..., cacheKey, durable)` | 저장이 빠지고 메타데이터 기록만 남음 |
| `ProcessExpiredRoundPreps` | `CollectExpiredRoundPreps` + `ExpireMatchForFailedRound` | 루프가 "어느 매치가 준비됐나"만 판단 |
| `ResolveOwnerChampionshipJob` | `ResolveOwnerReplayRef` + `BuildOwnerChampionshipJob(..., replay)` | 어느 항목을 볼 수 있나 / 이미 로드된 것으로 조립 |
| `SubmitRound` 끝의 `self:ResolveRound` | `pendingRound` 반환 | 마지막 제출이 라운드를 직접 해결하지 않음 |

`ChampionsSeasonDomainLogic:AdvanceSchedule`은 준비된 매치를 `pendingRounds`로 위로 올려보낸다.

순서를 소유하는 자리는 `ChampionsLeagueLogic`(FACADE)의 `ResolvePendingRound`다.
`AdvanceSchedule` / `SubmitRound` / `ProcessExpiredRoundPreps` / `ResolveOwnerChampionshipJob` /
`BuildOwnerMatchView`를 파사드 메서드로 노출했으므로 **APPLICATION 호출부 5곳의 `AdvanceSchedule`은
한 글자도 바뀌지 않았다.** 나머지 호출부는 `_ChampionsMatchDomainLogic:` → `_ChampionsLeagueLogic:`
치환만 했다.

#### 보존한 기존 동작 두 가지 (실수하기 쉬운 지점)

- **Maker(non-durable)에서 저장 실패는 라운드를 중단하지 않는다.** durable 경로가 프로세스 로컬 맵이므로
  이전 코드도 실패를 무시하고 진행했다. `SaveReplay`가 `retryable`을 durable 릴리스에서만 세우고,
  Maker에서는 `degraded = true`로 통과시켜 이 동작을 그대로 남겼다.
- **리플레이 없는 라운드는 언제나 중단된다.** 기존 코드에는 `humanCount > 0`을 보는 가드와, 저장
  메서드 안의 무조건 가드가 **둘 다** 있었고 실효는 후자였다. `PrepareRound`에서 무조건 가드로
  통일했다 — AI 전용 라운드가 조용히 통과하게 바꾸면 그건 동작 변경이다.

#### 게이트가 잡아준 것

메서드를 삭제했는데 `self:` 호출이 살아남은 곳이 **2군데** 있었다. `BuildOwnerMatchView` 안의
`self:ResolveOwnerChampionshipJob(...)` 두 호출이다. mlua에서 이건 빌드 에러가 아니라 수백 건 중
LIA-1115 Info 하나로 묻히고 런타임에 LEA-2011로 터진다. `audit_self_call_resolution.cjs`가
`SELF_CALL_UNRESOLVED`로 정확히 짚었다. 그래서 `BuildOwnerMatchView`는 `championshipJob`을
파라미터로 받도록 바꾸고, 파사드가 로드해 넘긴다.

#### 실측

build Error 0 (603 로그 전량 Info/Warning). Play, `server_main`:

```text
DE-CHK16 key=SEASON_STEP16_PROBE:M_PROBE:R1:VV1 saveOk=true durable=false
DE-CHK16 bundleOk=true cacheKey=SEASON_STEP16_PROBE:M_PROBE:R1:VV1
DE-CHK16 refFound=true refKey=SEASON_STEP16_PROBE:M_PROBE:R1:VV1
DE-CHK16 loadOk=true
DE-CHK16 jobOk=true jobId=J1 hasReplay=true
DE-CHK16 viewOk=true viewJob=true
```

스택 트레이스가 계층 순서를 그대로 찍는다:
`ChampionsReplayArchiveStorageLogic.SaveReplay → SharedEndgameStorageLogic.SaveChampionshipReplay`,
`ChampionsLeagueLogic.BuildOwnerMatchView → ChampionsMatchDomainLogic.BuildOwnerChampionshipJob`.

`RunChampionsRevampFixture`도 실제로 새 파이프라인을 타는 것을 확인했다 —
`ChampionsLeagueLogic.SubmitRound → ChampionsLeagueLogic.ResolvePendingRound →
ChampionsMatchDomainLogic.PrepareRound → ChampionsSimulationDomainLogic.SimulateSharedChampionshipRound`.
**단, 이 세션에서는 완주 판정(`cases`/`failed`)까지 받지 못했다.** 위 프로브가 그 대신 변경된 전
구간을 직접 통과시킨 증거다.

> **정정 (2026-08-27, 같은 날).** 원래 이 문장은 "6파티 × 최대 576스텝을 실제로 시뮬레이션해
> **수 분 이상 걸리므로**"라고 이유를 달았다. **그 이유는 틀렸다.** 픽스처를
> `maker_execute_script`에서 동기 호출했기 때문에 느렸던 것이고, 그 경과 시간은 전투·시뮬레이션
> 런타임 성능 자료가 아니다. 근거: `Docs/Operations/Maker_Runtime_Performance.md` §7.
> 완주 판정은 얇은 트리거로 전환해 받는다 — §9.6 참조.

runtime Error 0.

#### 지표

| 항목 | 단계 16 착수 전 | 현재 |
|---|---:|---:|
| `audit_release` failures | 181 | **178** |
| `LAYER_DIRECTION` | 2 | **0** |
| `ROLE_DEPENDENCY` | 4 | **2** |
| `CLASS_METHOD_BUDGET` | 5 | 6 |

`CLASS_METHOD_BUDGET` +1은 `ChampionsMatchDomainLogic` 35 → 39다. 융합 메서드를 쪼갠 직접적 결과이며
방향은 옳다. 이 클래스의 줄 수·메서드 수 예산은 §4.4(단계 25)가 담당한다 — 계획서 지시대로 방향
뒤집기와 분해를 같은 커밋에 넣지 않았다.

잔여 `ROLE_DEPENDENCY` 2건은 Champions 계열이 아니다.

```text
CATALOG->DOMAIN:ChampionsLeagueCatalogLogic->SeasonRewardDomainLogic
COMPONENT->UISHELL:UICompoundButton->AudioCueLogic     (단계 22 / P2-1 소관)
```

§3.2가 "`ROLE_DEPENDENCY` #9(`CATALOG→DOMAIN`)도 같은 작업에서 본다"고 했으나, 이 엣지는 Champions
카탈로그가 **시즌 보상 도메인**을 부르는 별개 사슬이고 리플레이 보관소와 접점이 없다. 같은 커밋에
묶으면 회귀 원인을 구분할 수 없어 **단계 17 이후로 이월**한다.

### 9.5 단계 17 — R-1 순환 의존: 허브 1(`ExplorationCombatDefeatDomainLogic`) ✅ (mutual 1~3/9)

> 이 절이 기록된 시점의 상태는 "진행 중"이었다. 단계 17은 §9.5.2(17-c) · §9.6(17-d)로 이어져
> **`mutual` 9건 전량 종료**로 끝났고, `scc`는 4건 남아 §9.6.1의 설계 결정으로 이월됐다.

§3.1이 지목한 허브 1의 역참조 3건 중 **2건을 끊었다.** `mutual` 9 → 7.

#### 방향 판정 — §3.1의 가설을 실측으로 뒤집었다

§3.1은 "`ExplorationCombatDefeat`가 `Node`/`Boss`/`Encounter`를 부르는 것은 자연스럽고 그 역방향이
거꾸로일 가능성이 높다"고 썼다. **실제 엣지를 뽑아 보니 반대다.**

| | 값 |
|---|---|
| `ExplorationCombatDefeatDomainLogic` 인바운드 | **8개** (`AutoExplorationCombat`, `AutoExplorationEncounter`, `Boss`, `Encounter`, `Node`, `ManualExplorationRun`, `PlayerRunStateComponent`, `PlayerRunStateSupport`) |
| 그중 Defeat가 되부르는 것 | Boss, Encounter, Node — 정확히 mutual 3건 |

호출자가 8개인 **공용 귀결 서비스**가 그중 3개를 되부르는 형태다. 따라서 back edge는
`Defeat → {Boss, Encounter, Node}` 쪽이다.

#### mutual 1/9 — `Defeat ↔ Encounter`: 함수가 남의 집에 있었다

`ManualExplorationEncounterDomainLogic:ChooseEncounterRetreatNode`는 이름만 encounter였다. 본체는
`GetAvailableNeighbors` → `lastNodeId` 우선 → `table.sort` → 폴백뿐이고 **encounter 개념을 하나도
쓰지 않는다.** 그런데 패배 시 밀려나는 목적지를 고르려면 Defeat가 이 함수를 불러야 했고, 그것이
순환을 닫고 있었다.

`AutoExplorationPathfindingLogic:ChooseRetreatNeighbor(run, nodeId, preferredNodeId)`로 옮겼다.
그 클래스는 Defeat를 부르지 않으므로 `Defeat → Pathfinding` 신규 엣지는 새 순환을 만들지 않는다.
우회용 중간 클래스를 만들지 않았다(§3.1 지시 3) — 제자리로 옮긴 것이다.

`Defeat → Encounter` 엣지가 **완전히 소멸**했다.

#### mutual 2/9 — `Defeat ↔ Node`: 오케스트레이션이 서비스 안에 있었다

`ApplyManualMonsterReplayOutcome`은 이름과 달리 패배 처리만 하지 않았다:

```text
전리품 기록 → Node:ResolveNodeBattle → 주간 변이 보상 → 종류별 패배 분기
```

가운데 한 단계가 Defeat → Node 의존의 유일한 이유였다. 노드 전투 해결은 패배 관심사가 아니라
**두 반쪽 사이에 호출자가 끼우는 단계**다. 단계 16의 `PrepareRound`/`ApplyRound`와 같은 모양으로 쪼갰다.

| 이후 | 소유 |
|---|---|
| `Defeat:BeginManualMonsterReplayOutcome` | 전리품·battleKey·replay 스탬프 |
| `Node:ResolveNodeBattle` | **호출자**(`PlayerRunStateSupportLogic`)가 호출 |
| `Defeat:FinishManualMonsterReplayOutcome` | 주간 변이 보상 + 패배 분기 |

호출자는 원래 이 메서드에 한 줄 위임만 하던 `PlayerRunStateSupportLogic:SupportApplyMonsterReplayOutcome`이다.
이 클래스는 **대칭 흐름인 라이벌 리플레이 결과를 이미 소유**하고 있었고 Node·Defeat 양쪽에 이미
의존했다. 줄 수가 큰 클래스로 본문을 옮기지 않고 약 10줄만 늘렸다.

`Defeat → Node` 엣지가 **완전히 소멸**했다.

#### 회귀 가드가 잡은 것 — 우회하지 않고 실제로 증명했다

`combat_defeat_regression.cjs`의 `SHARED_PUSHBACK_SELECTOR` 마커가 즉시 FAIL했다. 이 마커의 불변식은
"패배 경로는 자체 이웃 선택 로직을 만들지 말고 **공용** 선택자를 재사용한다"이고, 이동 후에도 그대로
지켜진다. 문자열만 새 이름으로 바꾸는 대신 **소유 클래스까지 고정**해 향후 인라인 중복도 잡히게 했다.

```js
marker(defeat, "_AutoExplorationPathfindingLogic:ChooseRetreatNeighbor", "SHARED_PUSHBACK_SELECTOR");
```

`combat_regression.cjs`는 `SOURCE_PIN_PROPERTY_STALE` + `RUNTIME_LOG_STALE` ×2로 FAIL했다.
`ManualExplorationEncounterDomainLogic`이 **전투 소스 핀 집합에 포함된 파일**이라, "전투 관련 소스가
바뀌었으면 실제 전투를 다시 돌려 지문이 같은지 증명하라"는 가드가 정당하게 발동한 것이다.
핀만 갈아끼우지 않고 **Play에서 6시나리오 전투 픽스처를 실제로 재실행**했다.

```text
DE-COMBAT-FIXTURE META simRuleVersion=headless-maple-flat-nopatrol-v9
  sourcePin=23b0423c824dfc17e6ce1eb8d72de2971f56f090ed467037dfd6796af3610f01
MIXED_ATTRIBUTES  match=true  PARTY:68:15:3:0:98:9:556:32:0:0:2:6:6:0:41
TEMP_REDUCTION    match=true  PARTY:71:15:3:0:103:9:574:42:0:0:2:7:7:0:41
BOSS              match=true  PARTY:105:22:3:0:134:9:857:75:0:0:2:10:10:0:41
MANY_UNITS        match=true  PARTY:71:23:3:0:127:9:859:76:0:0:3:10:10:0:41
RIVAL             match=true  PARTY:67:18:3:0:91:9:525:74:0:0:2:8:8:0:1
ZERO_HP_ENTRY     match=true  PARTY:68:11:3:0:98:11:481:15:17:32:2:5:5:0:41
DE-COMBAT-FIXTURE SUMMARY ok=true scenarios=6
```

**6개 지문 전부 이전 측정과 byte-identical.** 기대값은 재핀하지 않고 `sourcePin`만 갱신했다
(`combat_expected_fingerprints.json`의 `reason`에 근거 기록).

#### 실측

| 검사 | 결과 |
|---|---|
| `audit_self_call_resolution` | ok=true, failures 0 |
| `combat_regression` | failures 0 |
| `combat_defeat_regression` | PASS |
| `exploration_node_layout_regression` | failures 0 |
| Maker build | Error 0 |

Play, `server_main` — 살아있는 런에서 이동한 선택자를 직접 호출:

```text
DE-CHK17 runPresent=true
DE-CHK17 retreatFrom=N17 retreatTo=N01
DE-CHK17 beginExists=true finishExists=true
```

runtime Error 0.

여기까지의 증거는 (a) 실제 전투 6판 재실행 후 지문 byte-identical, (b) 살아있는 런에서 이동한
선택자 직접 호출 성공, (c) 회귀 3종 green이다. 분할된 몬스터 리플레이 이음매는 **실제 몬스터 전투가
해결될 때만** 타므로 (b)로는 덮이지 않는다 — 그 부분은 아래 §9.5.1에서 실제 런으로 받았다.

> **정정 (2026-08-27, 같은 날).** 위 괄호에 원래 "커맨드당 30~90초로 런 1회가 수 분 이상"이라고
> 적었다. **그 수치는 게임의 성질이 아니라 구동 방식의 산물이었다.**
> `maker_execute_script`가 만든 **동기 호출 스택** 안에서는 컴파일된 mLua까지 명령어당 고정 비용이
> 붙어 초당 약 2,900 반복으로 떨어진다. 타이머·RPC·UI/Bridge 경계를 한 번 넘기면 같은 코드가
> 초당 약 8,300만 반복으로 돌아온다(약 29,000배). 실제 UI→Bridge 자동탐험 계측은 탐험 1스텝
> 평균 **2.852 ms**, BT 1틱 평균 **1.385 ms**였다.
> 근거·재현 절차·향후 검증 지침: `Docs/Operations/Maker_Runtime_Performance.md`.
>
> 따라서 런 완주를 미룰 근거가 사라졌다. 얇은 트리거로 전환해 실제로 받았다 — §9.5.1.

#### 9.5.1 분할된 몬스터 리플레이 이음매 — 실제 런 완주 ✅

`_TimerService:SetTimerOnce` 안에서 런 전체를 돌리는 얇은 트리거 방식으로 받았다. **런 1회에
1초 남짓**이다(위 정정 문단의 근거대로).

진입 준비에서 걸린 것 하나: `squad-01`·`squad-02`는 이전 검증들이 남긴 `CHARACTER_HEAVY_INJURY`로
거부됐다. 미편성 상태였던 `squad-03`을 무부상 캐릭터 3명(`SCOUT_JOB_1/3/4`)으로 편성해서 진입했다.

몬스터 전투는 **`MOVE_PARTY`만으로는 안 탄다.** MONSTER 노드 도착은 `NODE_FUNCTION_CHOICE_OPENED`로
멈추고, `NODE_FUNCTION_CHOICE`(argument=`USE`)를 보내야 `HandleNode → SupportHandleCombatNode`가
`REPLAY`를 반환한다. 이전 시도가 `replaySeen=0`이었던 원인이 이것이다.

10커맨드로 REPLAY 5회(승 1 / 패 4)를 태우고 `FORCED_ROUTED → SETTLEMENT`까지 완주:

```text
DE-RUN17G steps=10 replaySeen=1
DE-RUN17G evidence=step=3 kills=3 lastBattleMonsterDefeated=0 pendingNodeBattleCleared=true
          combatStatus=COMPLETE winner=PARTY rewardBp=10000 replayPresentation=MONSTER
DE-RUN17G trace=NODE_FUNCTION_CHOICE,MOVE_PARTY,NODE_FUNCTION_CHOICE,MOVE_PARTY,
          NODE_FUNCTION_CHOICE,MOVE_PARTY,NODE_FUNCTION_CHOICE,MOVE_PARTY,
          NODE_FUNCTION_CHOICE,STATE=FORCED_ROUTED
```

(`replaySeen`은 `monsterKills` 증가를 세므로 승리 1건만 계상한다. 패배 4건은
`stop=COMBAT_DEFEAT_PUSHBACK` 로그로 별도 확인했다.)

**mutual 2/9 — Begin → ResolveNodeBattle → Finish 3단 순서가 실제로 실행됐다.** 스택 트레이스가
소유자까지 고정해준다:

```text
DE-DROP MONSTER_SOURCES_RECORDED battle=manual-monster-battle:v1:14:40:P01:3:N31:MONSTER count=3
  SettlementRewardSupportLogic.RecordDefeatedMonsterDrops
  ExplorationCombatDefeatDomainLogic.BeginManualMonsterReplayOutcome:14
  PlayerRunStateSupportLogic.SupportApplyMonsterReplayOutcome:5     <- 전반부

DE-GDD10 MONSTER_REWARD_LEDGER node=N31 eligible=true defeated=3
  ManualExplorationNodeDomainLogic.ResolveNodeBattle:54
  PlayerRunStateSupportLogic.SupportApplyMonsterReplayOutcome:11    <- 중간(호출자 소유)
```

즉 노드 전투 해결이 **Defeat 안이 아니라 호출자에서** 일어났다. 이것이 이 커밋이 끊으려던
back edge 그 자체다. 후반부(`Finish...`)는 승리 케이스에서 `rewardBp=10000` +
`DE-REWARD SUMMARY_COMMITTED source=MONSTER rows=3`, 패배 케이스에서
`stop=COMBAT_DEFEAT_PUSHBACK`(= `ApplyManualPlayerRegularCombatDefeat` 진입)로 확인된다.

**mutual 1/9 — 이동한 `ChooseRetreatNeighbor`도 같은 런에서 탔다.** 패배 밀어내기 계획은
`BuildRegularCombatInjuryPlan`이 `_AutoExplorationPathfindingLogic:ChooseRetreatNeighbor(run,
party.nodeId, party.lastNodeId)`로 목적지를 뽑는다. `COMBAT_DEFEAT_PUSHBACK` 4회가 그 경로다.

런타임 Error 0건. 런 상태는 `FINISHED_UNCLAIMED version=1063`.

#### mutual 3/9 — `Defeat ↔ Boss`: 강제 퇴각이 제 담당자에게 없었다

**§3.1 지시 3(반환값 역전)을 그대로 적용하지 않았다.** 적용 전에 호출부를 셌더니 6개 클래스 11곳이다
(`AutoExplorationCombatLogic`, `AutoExplorationEncounterLogic`×4, `ManualExplorationBossDomainLogic`×2,
`ManualExplorationEncounterDomainLogic`, `ManualExplorationNodeDomainLogic`,
`PlayerRunStateSupportLogic`×2). `ForfeitBossContributionOnExit`는 플래그 하나가 아니라
**파티 + 보스 세션 두 애그리게이트의 동기 트랜잭션**이다 — 세션 쪽에서 `participantOrder`를
재정규화하고, 비면 `status`를 `IDLE`로 되돌린다(안 하면 참가자 0명으로 승리가 확정된다). 지연·생략이
불가능하다. 따라서 반환값 역전은 **보스 세션 불변식을 알 이유가 없는 11개 호출부에 그 집행을
흩뿌리고**, 한 곳만 누락되면 몰수돼야 할 보스 보상이 조용히 지급된다. 수치 1건과 correctness를
맞바꾸는 거래다.

대신 **이탈 실행을 원래 담당자로 모았다.** 강제 퇴각은 이탈 사유 5종 중 하나이고, 나머지 4종은
이미 `ManualExplorationCommandDomainLogic`이 처리한다. 그런데 `forfeit → state = "FORCED_ROUTED"
→ retainedRewardBp` **똑같은 3줄이 3곳에 복제**돼 있었다:

| 위치 | 사유 |
|---|---|
| `ManualExplorationPartyDomainLogic:ApplyExhaustionIfNeeded` | `SUPPLY_EXHAUSTION` |
| `ManualExplorationEnvironmentDomainLogic` (폐쇄 타임아웃) | `DUNGEON_TIMEOUT` |
| `ExplorationCombatDefeatDomainLogic` ×2 (v2 부상 / v1·v2 공용 커밋) | `FORCED_ROUT` |

세 곳 모두 파티 생애주기 전이다. `ManualExplorationPartyDomainLogic`이 그중 하나를 이미 소유하고
있었으므로 그 클래스에 단일 구현을 두었다:

```lua
ApplyForcedRoutExit(run, party, reason, retainedRewardBp, injuryCause)
```

`run.stopReason`은 **일부러 여기서 세우지 않는다** — 한 파티의 퇴각이 원정 전체를 끝내는지는
호출자마다 다르다(플레이어 파티 한정, 챔피언스 공유 라운드 예외). 그 판단은 호출자에 남긴다.

신규 엣지 0건: `Defeat → Party`는 이미 있었고(`AfterPartyRelocated`), `Party → Boss`·`Environment → Party`도
이미 있었다. `Defeat → Boss` 호출은 2곳뿐이어서 **엣지가 완전히 사라졌다.**

기각한 대안: 반대 방향(`Boss → Defeat`) 역전. 보스 세션 정산의 패자 처리를
`FinalizeSharedBossSession → AdvanceBossSessionTick → 스케줄러`까지 끌어올려야 하는데, §3.1이
금지한 스케줄러 사슬 재구성이다.

#### 실측 (mutual 3/9)

정적:

| 검사 | 결과 |
|---|---|
| `audit_self_call_resolution` | ok=true, failures 0 |
| `combat_regression` | failures 0 (지문 6개 불변) |
| `combat_defeat_regression` | PASS |
| `exploration_node_layout_regression` | failures 0 |
| Maker build | Error(LEA) 0 |

Play — 실제 수동 런에서 강제 퇴각까지 완주(정산 후 재편성, `squad-03` = `SCOUT_JOB_1/2/3`):

```text
DE-CHK17I runState=FINISHED_UNCLAIMED version=1073 turn=17 stop=SETTLEMENT
DE-CHK17I party state=FORCED_ROUTED retainedRewardBp=3000 contributionBp=0
DE-CHK17I lastDefeat routed=true stop=SETTLEMENT kind=MONSTER node=N37 dest=N38
```

이 파티는 보스전 미참가라 몰수가 `NOT_A_PARTICIPANT`으로 short-circuit됐다 — 이전과 동일한 동작이다.
**몰수가 실제로 일어나는 경로는 이것으로 덮이지 않으므로** 보스 세션에 기여도가 있는 상태를 만들어
같은 런타임에서 직접 태웠다:

```text
DE-BOSS CONTRIBUTION_FORFEITED party=P01 reason=FORCED_ROUT forfeitedBp=4200 remaining=1
  ManualExplorationBossDomainLogic.ForfeitBossContributionOnExit:64
  ManualExplorationPartyDomainLogic.ApplyForcedRoutExit:20        <- 새 소유자 경유

DE-CHK17J party state=FORCED_ROUTED retainedRewardBp=3000 contributionBp=0
          forfeited=true reason=FORCED_ROUT rewardEligible=false engaged=false
DE-CHK17J session entryState=WITHDRAWN entryEligible=false entryBp=0
          withdrawReason=FORCED_ROUT remainingOrder=P02 status=ENGAGED

DE-BOSS SESSION_EMPTIED_BY_WITHDRAW turn=12 tick=240
DE-CHK17J second ok=true forfeited=true remaining=0 status=IDLE injuryCause=DUNGEON_TIMEOUT
```

즉 (a) 파티 쪽 몰수, (b) 세션 참가자 `WITHDRAWN` + 지분 0, (c) `participantOrder` 재정규화,
(d) **명단이 비면 `ENGAGED → IDLE`**, (e) `injuryCause` 전달까지 전부 보존됐다. (d)가 반환값 역전에서
누락되기 가장 쉬웠던 지점이다. 런타임 Error 0건.

#### mutual 4/9 — `Policy ↔ Encounter`: 가시성 규칙이 표시 코드 안에 있었다

허브2(`RivalEncounterPolicyLogic`)의 첫 커밋. §3.1 지시 4대로 **역할 오분류 확인을 먼저** 했다 —
결론은 **오분류 아님**이다. 이 클래스는 지시문·조우 행동 점수·파티 분류를 카탈로그만 읽고 계산하는
순수 판단 로직이고, role `POLICY`가 맞다. IN 8 / OUT 9로 허브인 건 사실이지만 그건 역할 문제가 아니다.

방향도 실측으로 명확했다:

| 방향 | 호출 수 |
|---|---:|
| 소비자 → 정책 (`Decision` 17, `Encounter` 6, `Pathfinding` 4) | **27** |
| 정책 → 소비자 (`Encounter` 1, `Pathfinding` 2, `Decision` 1) | **4** |

정책이 바깥으로 뻗은 4곳이 back edge다. 전부 "판단에 필요한 상황 사실을 정책이 직접 가져오는" 형태다.

이 커밋은 그중 `Encounter` 1건을 다뤘다. `EstimateLegalWin`이
`_ManualExplorationEncounterDomainLogic:BuildSquadEncounterIntel(party, other)`를 부르고 있었는데,
그 반환값에서 **구조 필드(`intelTier` / `powerBandKey` / `exactPowerVisible` / `otherPower`)만 읽고
표시 문자열(`otherPowerBand`)은 쓰지 않았다.** 즉 정책이 도메인의 표시 빌더를 빌려 자기 규칙을
계산하고 있었다.

그런데 `BuildSquadEncounterIntel`은 감지력 차이로 "무엇을 알 수 있는가"를 정하는 **가시성 규칙**이고,
`RivalEncounterPolicyLogic`은 이미 나머지 가시성 규칙 전부를 소유하고 있었다
(`CanSenseAdjacentRival`, `GetKnownRivalNodeId`, `TraceIntelHasDirection`). 규칙이 남의 집에 있었다.

그래서 **규칙과 표시를 쪼갰다:**

| 조각 | 소유자 |
|---|---|
| `ResolveSquadIntelVisibility(party, other)` — 임계값 판정 → tier / bandKey / exactPowerVisible / ratio | `RivalEncounterPolicyLogic` (POLICY) |
| `SupportEncounterPowerBandText(style, bandKey)` — 현지화 밴드 라벨 | `ManualExplorationEncounterDomainLogic` (DOMAIN) |
| `SupportBuildEncounterScoutEntries(other)` — 장비 정찰 행 | `ManualExplorationEncounterDomainLogic` (DOMAIN) |

정책은 **현지화 문자열을 만들지 않는다.** 대신 `bandLabelStyle`(`NONE`/`LOOKS`/`PLAIN`)을 반환한다 —
같은 `bandKey`가 BROAD에서는 "약해 보임", DETAILED/EXACT에서는 "약세"로 읽히는 차이를 원래 코드는
두 블록에 다른 텍스트를 써서 표현했는데, 그 구분을 구조값으로 승격시킨 것이다.

**정책의 신규 의존 0건**: `ResolveSquadIntelVisibility`는 `_ExplorationRunQueryLogic`과
`_ExplorationRuleCatalogLogic`만 쓰고 둘 다 이미 있던 의존이다. 도메인은 `Encounter → Policy` 엣지를
이미 갖고 있었으므로(6곳) 신규 엣지도 없다. `_SystemTextCatalogLogic`은 도메인에 그대로 남았다.

##### ⚠ `@Logic` 어노테이션을 또 떨어뜨렸다

`ManualExplorationEncounterDomainLogic.mlua`를 재구성하다가 **1행 `@Logic`을 빠뜨렸다.** 증상은
§9.3에 기록된 것과 동일하다 — **빌드 Error 0건인데 런타임에서 그 Logic 전역이 nil**이다
(`[LEA-2007] '_ManualExplorationEncounterDomainLogic'은 nil입니다`). `git show HEAD:<file>`의 1행과
대조해서 5분에 찾았다.

> **재발 방지**: 클래스 파일을 헤드부터 재작성할 때는 `git show HEAD:<path> | Select-Object -First 3`으로
> 1행을 대조한다. 어노테이션 누락은 **빌드 로그로 잡히지 않는다.**

##### ⚠ 셸로 mLua 본문을 쓰지 마라

PowerShell 배열에 탭으로 시작하는 문자열을 넣어 `Set-Content`로 쓰려다 **탭이 경로 보완으로
해석되어** 파일 72줄이 `.\.agents\@ExecSpace("ServerOnly")` 꼴로 망가졌다. 부수로 BOM 추가와
CRLF→LF 변환도 일어났다. 본문은 `fs_write`/`str_replace`로 쓰고, 셸은 줄 이어붙이기 같은
텍스트 조작에만 쓴다. BOM·개행은 `[System.IO.File]::WriteAllText` + `UTF8Encoding($false)`로 되돌렸고,
diff는 68 insert / 92 delete로 국소화됐다.

#### 실측 (mutual 4/9)

정적:

| 검사 | 결과 |
|---|---|
| `audit_self_call_resolution` | ok=true, failures 0 |
| `combat_regression` | ok=true, failures 0 |
| `combat_defeat_regression` | PASS |
| `exploration_node_layout_regression` | failures 0 |
| Maker build | Error(LEA) 0 |

Play — 임계값 5구간 × 전력비 3구간 = 15케이스로 정책 반환값과 도메인 반환값을 대조:

```text
DE-CHK17L encounterLogic=true visibilityMethod=true
DE-CHK17L thresholds presence=-5 broad=3 detailed=8 exact=13
DE-CHK17L broad/weak      tier=BROAD_POWER          band=WEAK      style=LOOKS label=[약해 보임]
DE-CHK17L detailed/weak   tier=DETAILED_POWER       band=WEAK      style=PLAIN label=[약세]
DE-CHK17L detailed/strong tier=DETAILED_POWER       band=DANGEROUS style=PLAIN label=[매우 위험]
DE-CHK17L exact/weak      tier=EXACT_POWER_EQUIPMENT band=WEAK     style=PLAIN label=[약세]
          equipVisible=true entries=2 topSlot=ACCESSORY topLevel=9
DE-CHK17L mismatches=0
```

`mirror=true`가 15/15 — 도메인이 되돌려주는 `intelTier`/`powerBandKey`/`powerRatio`/`otherPower`/
`senseDifference`/`exactPowerVisible`이 정책 반환값과 전부 동일하다. 같은 `WEAK`가 BROAD에서
"약해 보임", DETAILED/EXACT에서 "약세"로 갈리는 것도 보존됐다. 장비 행은 상한 2개, 레벨 9 동률에서
`ACCESSORY`가 `ARMOR`보다 앞서는 원래 우선순위 정렬도 그대로다.

전투 소스 핀은 `ManualExplorationEncounterDomainLogic`이 핀 집합 안에 있어 두 번 움직였다
(본문 분할 → `707da02a…`, `@Logic` 복원 → `6fd3f6c6…`). **최종 핀으로 6시나리오를 재실행해
`SUMMARY ok=true scenarios=6`, 지문 6개 전부 byte-identical**을 확인한 뒤 기대값은 재핀하지 않고
pin만 갱신했다. 런타임 Error 0건.

#### 지표

| 항목 | 단계 17 착수 전 | 현재 |
|---|---:|---:|
| `audit_release` failures | 178 | **172** |
| `MUTUAL_DEPENDENCY` | 9 | **5** |
| `DEPENDENCY_SCC` | 4 | 4 |

`audit_release`는 회귀 스크립트를 하위 감사로 함께 돌린다. 그래서 순환 3건 제거(mutual은 개별
항목이 아니라 엣지별 1건씩 계상)에 더해, 위에서 고친 `COMBAT_REGRESSION_FAILED` /
`COMBAT_DEFEAT_REGRESSION_FAILED` 2건이 함께 사라져 178 → 174가 됐다.

**허브1(`ExplorationCombatDefeatDomainLogic`)은 완전히 해소됐다** — 이 클래스가 참여하던 mutual 3건이
모두 사라졌다. 허브2도 3건 중 1건을 끊었다. 그런데 SCC 4건은 그대로다. 큰 덩어리는 여러 back edge가
함께 닫고 있어 한 엣지를 끊어도 안 끊긴다 — 다만 **덩어리 크기는 14 → 13 클래스로 줄었다**
(`ManualExplorationEncounterDomainLogic`이 빠졌다). 잔여 mutual 5건:

```text
ManualExplorationBossDomainLogic   <-> ManualExplorationPartyDomainLogic
ManualExplorationActivityDomainLogic <-> ManualExplorationNodeDomainLogic
AutoExplorationPathfindingLogic    <-> RivalEncounterPolicyLogic            (허브2 잔여)
AutoExplorationDecisionLogic       <-> RivalEncounterPolicyLogic            (허브2 잔여)
AutoExplorationPathfindingLogic    <-> AutoExplorationRouteTableSupportLogic
```

허브2 잔여 2건은 조우 행동 점수화 흐름에 몰려 있다 — `SupportScoreEncounterActions`가
`GetBossProximity`(Pathfinding)와 `GetNodeEvaluationKind`(Decision)를,
`SupportSelectEncounterActionFromScores`가 `GetAvailableNeighbors`(Pathfinding)를 직접 가져온다.
셋 다 `ChooseEncounterActionDetail` 한 사슬 안이라 **호출자가 상황 사실을 넣어주는 형태**가 유력하다.
다만 그 호출자인 `AutoExplorationEncounterLogic`은 현재 Pathfinding·Decision에 의존하지 않으므로
신규 엣지 2건이 생긴다 — 새 mutual이 되는지 먼저 확인해야 한다.

> `Boss ↔ Party`는 mutual 3/9 작업으로 **엣지 수가 늘지는 않았지만**(`Party → Boss`가 이미 있었다)
> 이제 그 방향에 호출이 3개다(`ApplyForcedRoutExit` 하나로 모였고, 나머지 2곳이 그것을 경유한다).
> 이 mutual을 다룰 때 `ForfeitBossContributionOnExit`의 **파티 쪽 절반과 세션 쪽 절반을 분리**하는
> 것이 유력한 방향이다 — 파티 필드 쓰기는 Party가, 세션 원장은 Boss가 각각 소유하고, 순서는
> 이탈 소유자가 잡는다. 단계 17-d에서 판정한다.

허브2(`RivalEncounterPolicyLogic`, mutual 3건)는 §3.1 지시 4대로 **역할 오분류 확인이 선행**이다 —
이 클래스는 role `POLICY`인데 `AutoExplorationDecisionLogic`(POLICY)·`AutoExplorationPathfindingLogic`(DOMAIN)과
상호 참조하고 인바운드 8·아웃바운드 9로 사실상 허브다.

### 9.5.2 단계 17-c — 허브2 mutual 2건 제거 (5·6/9)

대상 mutual 2건:

```
AutoExplorationPathfindingLogic <-> RivalEncounterPolicyLogic
AutoExplorationDecisionLogic    <-> RivalEncounterPolicyLogic
```

#### 원인

`RivalEncounterPolicyLogic`(role `POLICY`)의 조우 행동 점수화 경로가 **상황 사실을 스스로
캐내는 형태**였다. `SupportScoreEncounterActions`가 `GetBossProximity`(Pathfinding)와
`GetNodeEvaluationKind`(Decision)를, `SupportSelectEncounterActionFromScores`가
`GetAvailableNeighbors`(Pathfinding)를 직접 호출했다. 두 상대 클래스는 이미 정책을
호출하고 있어 양방향이 성립했다.

#### 처리

정책을 **순수 함수**로 되돌리고, 상황 사실 조립을 이미 Pathfinding 의존을 보유한
`AutoExplorationDecisionLogic`으로 옮겼다.

- `AutoExplorationDecisionLogic.mlua` — `method table BuildEncounterSituation(table run, table party)`
  신규(`@ExecSpace("ServerOnly")`). 반환 스키마:
  `{ schemaVersion = 1, bossVeryClose, nodeEvaluationKind, nodeEvaluationStage, retreatNeighborAvailable }`
- `RivalEncounterPolicyLogic.mlua` — `ChooseEncounterActionDetail` / `ChooseEncounterAction` /
  `SupportScoreEncounterActions` / `BuildCooperationResponseContext`에 `table situation`
  파라미터를 추가하고, 내부 `scoreContext.boss`를 `scoreContext.situation`으로 교체.
  Pathfinding·Decision 직접 호출은 전부 삭제.
- `AutoExplorationEncounterLogic.mlua` — passthrough 3곳에서 `BuildEncounterSituation` 주입.
- `ManualExplorationEncounterDomainLogic.mlua` — `BuildEncounterSituation(run, other)` 주입.

#### 기각안

- (a) `GetBossProximity` / `GetAvailableNeighbors`를 Policy로 이동 — 맵 탐색이 정책 소유가
  되어 역할 오분류가 새로 생긴다.
- (b) 우회 전용 중간 클래스 신설 — §3.1 지시 3 위반.
- (c) `AutoExplorationEncounterLogic`이 Pathfinding을 직접 호출 — 신규 엣지 2건 추가 +
  조립 로직 중복.

#### 전투 소스 핀 갱신

`ManualExplorationEncounterDomainLogic`이 전투 소스 핀 집합에 포함되므로, 핀만 갈지 않고
결정성 픽스처 6시나리오를 Play 모드에서 **실제 재실행**했다. 6/6 `match=true`, 지문은
변경 전과 byte-identical 이었다. 따라서 기대 지문은 재핀하지 않고 `sourcePin`만 갱신했다.

새 핀: `cea48e60453495ed81b4855a4fcaec8d3050243c3fc788601e819843e4b699d7`

갱신 위치 3곳:

- `RootDesk/MyDesk/Combat/Fixture/CombatDeterminismFixtureLogic.mlua` (`property string SourcePin`)
- `tools/msw/fixtures/combat_determinism_runtime.log` (META)
- `tools/msw/fixtures/combat_expected_fingerprints.json` (`sourcePin` + `reason`, 이전 사유는
  `Prior entry:` 로 누적 보존)

#### 실측 (Play 모드, `maker_execute_script` → `maker_logs(kind="normal")`)

```text
DE-PIN17B situation ok=true schema=1 kind=UNKNOWN stage=0 boss=false retreat=false
DE-PIN17B baseline pcall=true ok=true
DE-PERF AUTO_BASELINE_WARN samples=12 worstRunMs=316 worstSeed=6 worstLayoutMs=12
        layoutSumMs=59 sumMs=2048 baselineWorstMs=80 warnThresholdMs=240
        runOk=true replayMatch=true
```

`DE-PERF` 행은 `logType=Warning` 이며 임계 초과는 이번 변경 이전부터 존재한 성능 경고다.
동일 행의 `runOk=true replayMatch=true` 로 리플레이 동등성은 유지됨을 확인했다.

회귀 게이트: `combat_regression.cjs` 통과, `audit_self_call_resolution.cjs` 통과.

#### 지표

`MUTUAL_DEPENDENCY` **5 → 3**. `audit_release.cjs` 총 `failures=172`
(`METHOD_LINE_BUDGET` 70 / `PRESENTATION_COPY_ORPHAN` 38 / `CLASS_LINE_BUDGET` 38 /
`CLASS_METHOD_BUDGET` 6 / `DEPENDENCY_SCC` 6 / `MUTUAL_DEPENDENCY` 3 /
`ROLE_DEPENDENCY` 2 / 그 외 각 1~2). 신규 위반은 없다.

잔여 mutual 3건 — 단계 17-d 에서 처리한다:

```
ManualExplorationBossDomainLogic     <-> ManualExplorationPartyDomainLogic
ManualExplorationActivityDomainLogic <-> ManualExplorationNodeDomainLogic
AutoExplorationPathfindingLogic      <-> AutoExplorationRouteTableSupportLogic
```

잔여 `ROLE_DEPENDENCY` 2건: `CATALOG->DOMAIN:ChampionsLeagueCatalogLogic->SeasonRewardDomainLogic`
(이월), `COMPONENT->UISHELL:UICompoundButton->AudioCueLogic`(단계 22).

기획문서 영향: 없음. 몰수·가시성·조우 판단 규칙 서술은 소유 클래스를 지목하지 않는다
(`Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md` L669 등 확인).
### 9.6 단계 17-d — 잔여 mutual 3건 전량 제거 (7·8·9/9) ✅

`MUTUAL_DEPENDENCY` **3 → 0**. §3.1이 지목한 9건이 전부 종료됐다.

```
ManualExplorationBossDomainLogic     <-> ManualExplorationPartyDomainLogic       ✅
ManualExplorationActivityDomainLogic <-> ManualExplorationNodeDomainLogic        ✅
AutoExplorationPathfindingLogic      <-> AutoExplorationRouteTableSupportLogic   ✅
```

#### mutual 7/9 — `Boss ↔ Party`: 원장에 쓸 사실만 반환한다

단계 17(mutual 3/9)이 `ApplyForcedRoutExit`로 `Party → Boss` 방향을 정리하면서 그 방향에 호출을
모았고, 남은 역방향은 `Boss → Party` 단 하나 — 보스 격파 시
`_ManualExplorationPartyDomainLogic:RecordPartyTrace(run, party, "COMBAT")`였다.

§3.1 지시 3(반환값 역전)을 **여기서는 그대로 적용했다.** mutual 3/9에서 같은 지시를 기각한 것과
결론이 갈린 이유가 명확하다 — `run.traces`는 **Run의 원장이고 Party의 애그리게이트가 아니다.**
지연·누락 시 깨지는 불변식이 없고(추가만 하는 로그), 반환값을 무시하면 트레이스 한 줄이 빠질 뿐
보상이 잘못 지급되지 않는다. 반면 `ForfeitBossContributionOnExit`는 두 애그리게이트의 동기
트랜잭션이라 한 곳만 누락되면 몰수돼야 할 보상이 조용히 지급됐다.

- `ManualExplorationBossDomainLogic` — `ResolveHiddenBossBattle` / `ResolveDimensionalBossBattle`이
  `RecordPartyTrace` 호출 대신 `traceAction = "COMBAT"`을 반환한다(2곳).
- 호출자가 기록한다 — `ManualExplorationNodeDomainLogic` 2곳(L342·L357),
  파사드 `ManualExplorationLogic` 1곳(L252). 세 곳 모두
  `if resolved.traceAction ~= nil and resolved.traceAction ~= "" then` 가드를 둬서, 실패 반환에는
  트레이스가 붙지 않는다.

`Boss → Party` 엣지가 **완전히 소멸**했다. 신규 엣지 0건 — Node·파사드는 이미 Party에 의존했다.

#### mutual 8/9 — `Activity ↔ Node`: 원장이 소비자 안에 있었다

`run.nodeStates`(노드 기능의 전역 점유·쿨다운 원장)를 `ManualExplorationNodeDomainLogic`이 들고
있었고, Activity가 그 원장을 읽고 쓰려면 Node를 불러야 했다. Node도 Activity를 부르므로 양방향이
성립했다. 원장은 **어느 한 소비자의 관심사가 아니다.**

신규 `RootDesk/MyDesk/Exploration/Domain/ManualExplorationNodeFunctionLedgerSupportLogic.mlua`
(role `SUPPORT`, **243줄**)로 원장을 추출했다. **메서드 12개 이동**, 참조 **48곳**
(원장 자신을 제외한 11파일 — `ManualExplorationNodeDomainLogic` 17,
`AutoExplorationDecisionLogic` 6, `AutoExplorationCombatLogic` 3,
`AutoTreasureHunterStrategyLogic` 4, `ManualExplorationActivityDomainLogic` 4,
`ManualExplorationCommandDomainLogic` 4, `ManualExplorationRunDomainLogic` 3,
`ManualExplorationSimulationDomainLogic` 2, `TreasureChestUnlockSupportLogic` 2,
`PlayerRunStateComponent` 2, `AutoExplorationSimulationLogic` 1) 재배선.

**§9.1-6이 금지한 "예산 맞추기용 Support 신설"이 아니다.** 판별 기준(옮긴 쪽이 자기 판단이나 상태를
갖는가)을 만족한다 — 이 클래스는 점유 주체·만료 틱·쿨다운 계산을 소유하고, 소비자는 결과만 받는다.
줄 수 감소는 부산물이고 목적이 아니었다.

`Activity ↔ Node` 양방향이 함께 소멸했다. 부산물로
`CLASS_LINE_BUDGET:ManualExplorationNodeDomainLogic` **694 → 461**(예산 600)이 해소됐다.

#### mutual 9/9 — `Pathfinding ↔ RouteTableSupport`: 순수 리더가 산술 소유자 밖에 있었다

`AutoExplorationRouteTableSupportLogic:ReadRouteMetricsFromTable`은 확장 결과 테이블에서 cost/eta/
next를 읽는 **순수 산술**이고, 그 산술의 소유자는 `AutoExplorationPathfindingLogic`이다(같은 계산을
`DijkstraWeightedForParty`가 자체 탐색 뒤 반복한다). Support가 이 리더를 들고 있으면서 다른 메서드
전부는 Pathfinding에 위임하고 있었으므로, 방향은 하나뿐이었다.

메서드를 Pathfinding으로 옮기고 Support 내부 2곳(`ReadRouteFromTable` /
후보 경로 조회)을 `_AutoExplorationPathfindingLogic:ReadRouteMetricsFromTable`로 바꿨다.
`Support → Pathfinding` 엣지는 이미 있었으므로 신규 엣지 0건, `Pathfinding → Support` 엣지가 소멸했다.

#### 실측

정적:

| 검사 | 결과 |
|---|---|
| `audit_self_call_resolution` | ok=true (scripts=445), failures 0 |
| `combat_regression` | failures 0 |
| `combat_defeat_regression` | PASS |
| `exploration_node_layout_regression` | failures 0 |
| `rival_symmetry_ai_regression` | PASS |
| `monster_formation_collapse_regression` | PASS |
| Maker Refresh | 신규 원장 클래스의 `.codeblock` 생성 → `MLUA_CODEBLOCK_PAIR` 해소 (445/445) |
| Maker build | Error 0 |

Play, `server_main` — 이동·추출된 세 경로를 살아있는 런에서 직접 통과시켰다:

```text
DE-PIN17D L=true P=true kind=true/true ticks=true/60 status=true/false metrics=true/false
```

`L`/`P` = 원장·Pathfinding 전역 존재, `kind`/`ticks`/`status` = 원장의 점유 종류·쿨다운 만료 틱·
점유 상태 조회가 이관 전과 동일한 값을 반환, `metrics` = `ReadRouteMetricsFromTable`이 새 소유자에서
동일 결과. 런타임 Error 0건.

#### 지표

| 항목 | 단계 17-c 종료 | 현재 |
|---|---:|---:|
| `audit_release` failures | 172 | **166** |
| `warnings` | — | 23 |
| `MUTUAL_DEPENDENCY` | 3 | **0** |
| `DEPENDENCY_SCC` (F 행) | 6 | **4** |
| `CLASS_LINE_BUDGET` | 38 | **37** |
| classes / edges | 444 / — | 445 / 1,945 |

현재 166건 분류: `METHOD_LINE_BUDGET` 70 / `PRESENTATION_COPY_ORPHAN` 38 /
`CLASS_LINE_BUDGET` 37 / `CLASS_METHOD_BUDGET` 6 / `DEPENDENCY_SCC` 4 / `ROLE_DEPENDENCY` 2 /
`UI_ENTITY_MAX_BUDGET` 2 / 그 외 7종 각 1. **신규 위반 종류 0건** — 증가분은 전부 기존 초과 항목의
수치 변동이다.

잔여 `ROLE_DEPENDENCY` 2건은 변화 없다:
`CATALOG->DOMAIN:ChampionsLeagueCatalogLogic->SeasonRewardDomainLogic`(이월),
`COMPONENT->UISHELL:UICompoundButton->AudioCueLogic`(단계 22).

#### 9.6.1 잔여 `DEPENDENCY_SCC` 4건 판단 — 기계적 절단 불가, 설계 결정 필요

```text
ExplorationCombatDefeatDomainLogic -> ManualExplorationBossDomainLogic -> ManualExplorationPartyDomainLogic
DungeonExplorationRulesLogic -> DungeonExplorationRulesSupportLogic -> ExplorationFrozenLayoutSupportLogic
CommerceEntitlementDomainLogic -> PlayerResourceSupportLogic -> SeasonPassEntitlementLogic -> SeasonRewardDomainLogic
AutoExplorationLogic -> AutoExplorationSimulationLogic -> ManualExplorationLogic -> ManualExplorationSimulationDomainLogic -> PlayerRunStateSupportLogic
```

**§3.1 완료 판정의 `scc` 0은 이 단계에서 달성하지 못한다.** 첫 항목의 실제 사이클을 실측하면
게이트 출력 순서가 아니라 **`Defeat → Party → Boss → Defeat` 3-사이클**이고, 세 엣지가 전부
이 계획서가 **의도적으로 만들거나 유지한 방향**이다.

| 엣지 | 호출 | 이 방향인 이유 |
|---|---:|---|
| `Defeat → Party` | 2메서드 4곳 (`ApplyForcedRoutExit` ×2, `AfterPartyRelocated` ×2) | 단계 17(mutual 3/9)이 **의도적으로 만든** 방향. 파티 생애주기 전이는 Party 소유이고, 복제됐던 3줄을 단일 구현으로 모은 결과다 |
| `Party → Boss` | 1곳 (`ForfeitBossContributionOnExit`) | 이탈 시 몰수. 보스 세션 원장·`participantOrder` 재정규화는 Boss 소유이고, 반환값 역전은 mutual 3/9에서 **correctness 근거로 기각**됐다 |
| `Boss → Defeat` | 2곳 (`ApplyPlayerRegularCombatDefeat` / `ApplyRegularCombatDefeat`) | Defeat는 호출자 8개를 가진 **공용 귀결 서비스**다. 보스전 패배가 자체 패배 처리를 복제하면 `combat_defeat_regression`의 `SHARED_*` 불변식에 정면으로 반한다 |

어느 한 엣지를 끊으려면 (a) 보스 세션 불변식을 Party로 복제하거나, (b) 패배 처리를 Boss 안에
복제하거나, (c) 스케줄러 사슬을 재구성해야 한다. (a)·(b)는 이 단계가 없앤 중복을 되살리는 것이고
(c)는 §3.1이 금지했다. **기계적 절단으로 지표를 맞추면 correctness를 잃는다** — mutual 3/9과 같은
거래이고, 같은 이유로 거절한다.

따라서 이 3-사이클은 **소유자 판단이 필요한 별도 설계 결정**으로 남긴다. 가능한 방향(비용순):

1. **`run` 애그리게이트 상위에 이탈 오케스트레이터를 둔다** — 몰수·상태 전이·재배치 순서를 한 클래스가
   소유하고 세 도메인은 각자 절반만 노출. §3.2가 금지한 "위임만 하는 껍데기"가 되지 않는지가 판정
   기준이고, 오케스트레이터가 **순서를 소유**하므로 껍데기는 아니다(단계 16 파사드와 같은 형태).
2. **예산을 근거와 함께 재설정한다** — `scc` 0이 아니라 "의도된 사이클을 허용목록으로 등록"
   (§2.5가 Bridge 직접 인증에 쓴 방식). 지표를 덮는 상향이 아니라 **계약화**다.

나머지 3건은 §3.1-5가 예고한 대로 규모가 작고 독립적이다.
`DungeonExplorationRules`(3클래스)는 §3.4가 지적한 `CLASS_METHOD_BUDGET`(+8)과 같은 클래스이므로
단계 25에서 함께 보고, `CommerceEntitlement`(4클래스)와 `AutoExploration`(5클래스)은 이 계획서가
아직 착수하지 않은 영역이다.

#### 9.6.2 사고 2건 — 재발 방지 규칙으로 승격한다

**(a) `git checkout --`로 미커밋 역할 등록 3건을 날렸다.**
`tools/msw/class_roles.csv`를 되돌렸는데, 그 파일에는 단계 15·16이 등록한 미커밋 3행이 있었다 —
`PartyStatusHudSinkLogic`(PRESENTATION) · `ExpeditionPresentationSinkLogic`(PRESENTATION) ·
`ChampionsReplayArchiveStorageLogic`(STORAGE). 게이트가 즉시 알려줬다 — `ROLE_DEPENDENCY`가
**2 → 10**으로 튀었다(등록되지 않은 클래스는 위반으로 계상된다). 3행을 복원한 뒤 2로 돌아온 것을
같은 게이트로 확인했다. **게이트가 데이터 손실을 잡아준 사례**이지만, 애초에 일어나지 않아야 했다.

**(b) LF 파일을 CRLF로 분할해 두 파일을 깨뜨렸다.**
`AutoExplorationPathfindingLogic` / `AutoExplorationRouteTableSupportLogic`이 LF 개행인데 CRLF 기준으로
텍스트를 쪼개서 두 파일이 손상됐다. 손상 텍스트의 첫 조각이 원본이어서 전량 복구했고, 이번 세션
작업분 23줄이 보존된 것을 `git diff`로 확인했다. §9.5.2의 "셸로 mLua 본문을 쓰지 마라"와 같은
뿌리다 — 개행·인코딩을 셸이 결정하게 두면 안 된다.

두 사고 모두 §6.3에 규칙으로 추가했다.

### 9.7 단계 18 — A-10 로그 가드 본체 ✅

§2.2가 요구한 순서(분류기 → 티어 배정 → 가드 전무 4파일 → 기준 기록 → 게이트)를 그대로 따랐다.
**가드 전무 4파일이 0개**가 됐고, 티어 배정 기준은 `Architecture_Guide.md` §8.1에 남겼다.

#### 1) 분류기를 먼저 만들었다 — 손으로 판정하지 않았다

- `tools/msw/lib/audit_log_tier.cjs` — 분류 엔진.
- `tools/msw/inventory/log_tier_inventory.cjs` — CLI(`--summary` / `--tier=` / `--file=` /
  `--unguarded` / `--write`).
- 산출물: `tools/msw/fixtures/log_tier_inventory.json` (§2.2-1이 요구한 "분류 결과 자체").

**도달성은 호출 그래프로 계산한다.** `self:` / `_Class:` 엣지로 (클래스, 메서드) 그래프를 세우고
`OnUpdate` + `SetTimer(Repeat|Once)(self.X)` 콜백을 루트로 **전이적 도달성**을 구한다. 메서드 이름
휴리스틱을 쓰지 않은 이유가 §10.19-(c)에 있다 — 로그 **줄 수**를 호출 **빈도**로 오독한 것이 1차
계획서 §5.1 표의 오류였고, 이름 기반 추정은 같은 오류를 반복한다.

루프 판정은 `for`/`while` 블록 스택으로 하고, 가드 판정은 (a) 같은 줄 인라인 가드,
(b) 감싸는 `if <guard> then` 블록, (c) 메서드 상단의 `if ... IsPublishedPlay() then return end`
세 형태를 모두 인정한다.

#### 2) 실측 — 계획서의 수량 주장을 정정한다

§6.3의 "계획서의 수량 주장은 착수 전에 재측정한다"에 따라 다시 셌다. §2.2 표의 수치와 다르다.

| 항목 | §2.2 기재 | 실측 (분류기) |
|---|---:|---:|
| 로그 호출 지점 | 1,406 | **1,319** (픽스처 5파일 제외 후) |
| 문자열 결합 포함 | 1,002 | **956** |
| 가드 관용구 보유 파일 | 32 / 441 | **32 / 445** → 작업 후 **36** |

차이의 정체는 **픽스처 제외 여부**다. `TestingFixtureRunnerLogic` 하나가 로그 161개(그중
`ALWAYS` 140)를 갖고 있고, §2.2-5가 이를 명시적으로 제외하라고 했다. 제외 규칙은
`*FixtureLogic` / `Fixture/` 디렉터리 / `TestingFixtureRunnerLogic`이다.

티어 분포(픽스처 제외, 작업 후):

| 티어 | 건수 | 그중 무가드 |
|---|---:|---:|
| `ALWAYS` (`log_error` 473 · `log_warning` 포함) | 473 | 468 (정상 — 가드하지 않는 티어) |
| `HOTPATH` | 58 | 50 |
| `DIAGNOSTIC` | 788 | 698 |

#### 3) 가드 전무 4파일 — 52개 전량 배정

| 파일 | 감싼 `log(` | 배정 결과 |
|---|---:|---|
| `AutoExplorationDecisionLogic` | 20 | `DIAGNOSTIC` 20 |
| `ChampionsSimulationDomainLogic` | 13 | `DIAGNOSTIC` 13 |
| `ManualExplorationNodeDomainLogic` | 12 | `DIAGNOSTIC` 12 (+ `ALWAYS` 2는 그대로) |
| `ManualExplorationSimulationDomainLogic` | 7 | `HOTPATH` 5 + `DIAGNOSTIC` 2 (+ `ALWAYS` 5 그대로) |

네 파일 모두 서버 로직이므로 `not Environment:IsPublishedPlay()`를 썼다 — `ShouldLogHotPath`는
client 전용이라는 세션 5의 확인 사실을 따랐다. `log_error` / `log_warning`은 티어 `ALWAYS`이므로
**한 건도 건드리지 않았다.**

**§2.2의 "`ManualExplorationNodeDomainLogic`의 20개는 진단이지 핫패스가 아니다"는 정정이 실측으로
확인됐다** — 이 파일의 로그는 도달성·루프 어느 기준에도 걸리지 않아 전부 `DIAGNOSTIC`으로 나왔다.
반대로 `ManualExplorationSimulationDomainLogic`은 5건이 실제 `HOTPATH`였다(런 진행 루프 안).

##### 손으로 52곳을 고치지 않았다

`tools/msw/migrations/guard_log_tiers.cjs`로 변환했다. 이유는 §6.3에 기록된 사고다 —
**다중행 표현식 중간을 기준으로 치환하면 게이트는 통과하고 증상은 "Play가 뜨지 않는 것"뿐이며
원인은 `maker_logs(kind="build")`에만 보인다**(§10.12-1). 스크립트는 주석·문자열을 제거한 텍스트에서
괄호 균형으로 문장 끝을 찾으므로 5줄에 걸친 로그도 한 단위로 감싼다. 파일별 기존 개행(CRLF 3개 /
LF 1개)을 감지해 보존한다 — §9.6.2-(b)의 사고를 도구가 막게 했다.

##### ⚠ 줄 수 증가가 새 failure를 만들었다 — 형태를 바꿔 되돌렸다

처음에는 가드를 3줄(열기 / 본문 / 닫기)로 감쌌다. 그 결과
**`CLASS_LINE_BUDGET:ManualExplorationSimulationDomainLogic` 596 → 610(예산 600)이 신규로 떴다.**
`failures` 166 → 167. §0.1의 기준선 규칙("새로 유발된 failure 0건")을 티어 주석이 깨는 것은
받아들일 수 없고, 이 클래스의 줄 수 예산은 단계 25(§4.4) 소관이다.

**가드를 문장의 첫 줄에 열고 마지막 줄에서 닫는 형태로 바꿔 줄 수 증가를 0으로 만들었다.**
§2.2-4가 요구한 `if guard then log(...) end` 형태를 문자 그대로 만족하고, 네 파일 모두
`git diff --numstat`이 삽입=삭제(20/20 · 33/33 · 20/20 · 14/14)로 대칭이다. 이 코드베이스는 이미
120열 초과 줄이 2,279개이고 줄 길이 게이트가 없다는 것을 확인한 뒤 택했다.

> 이 형태는 `-- 주석`이 붙은 로그 줄에서 `end`가 주석 안으로 들어가는 위험이 있다. 4파일에서
> 해당 사례 0건을 확인했고(`end`로 끝나는 줄 중 문자열 밖 `--` 보유 0), 만약 있었다면 Maker
> 빌드가 즉시 LEA로 잡는다.

#### 4) 게이트 배선 — 경고로 계상

`audit_release.cjs`가 `runLogTierAudit`을 실행하고, **핫패스 티어의 무가드 결합 로그**를
`UNGUARDED_HOT_PATH_LOG:<파일>:<줄>:<메서드>` 경고로 계상한다(45건). 결과 JSON에 `logTier` 지표
블록도 추가했다.

**실패로 올리지 않았다.** §2.2가 "실패 승격은 커버리지 작업이 끝난 뒤"라고 지시했고, 지금 올리면
선재 부채 45건이 신규 회귀를 가린다. 이 검사의 목적은 **다음 커밋에서 무가드 핫패스 결합 로그가
다시 조용히 들어오는 것을 막는 것**이다 — 첫 슬라이스가 커버리지를 0만큼 움직인 이유가 그것을
막는 장치가 없었기 때문이다.

`GATE_SCRIPT_UNWIRED` 가드와 충돌하지 않는다 — 엔진은 `lib/`, CLI는 `inventory/`에 두었다.

#### 5) 기준 기록

`Architecture_Guide.md`에 **§8.1 로그 티어 배정 규칙**을 신설했다(3티어 정의 / 실행 측별 가드
관용구 / 형태 규칙 3개 / 픽스처 제외 / 분류기 명령 / 경고 코드). §2.2-6이 요구한 "기록하지 않으면
다음 신규 코드가 다시 무가드로 들어온다"에 대한 대응이다.

같은 절의 낡은 서술도 함께 고쳤다 — "**회귀·감사 스크립트 9종**"이라고 이름까지 나열돼 있었는데
실측 `gateScripts.wired`는 **21종**이다. 이름 목록을 지우고 정본을
`audit_release.cjs`의 `regressionScripts`로 지목했다(복제하면 다시 낡는다).

#### 실측

정적:

| 검사 | 결과 |
|---|---|
| `audit_release` | failures **166** (단계 17-d와 동일 분포, 신규 0), warnings 23 → **68** |
| `audit_self_call_resolution` | ok=true (scripts=445), failures 0 |
| 회귀 5종 (`audit_release` 하위 감사) | 전부 green |
| Maker Refresh → build | **Error(LEA) 0** (625행 전량 LIA Info / LWA Warning) |
| 가드 개시 지점 | 52 / 52, 주석 오염 0 |

Play, `server_main`:

```text
DE-PIN18 server published=false
DE-PIN18 logics node=true decision=true championsSim=true manualSim=true ledger=true
DE-AUTO PARTY_HUNT mode=HIDE party=P_PIN18
  AutoExplorationDecisionLogic.LogPartyHuntMode:8
DE-PIN18 guardedDiagnostic call=true mode=HIDE lastMode=HIDE
```

- `published=false` — Maker Play에서 서버측 가드가 열려 있다.
- 세 번째 줄이 §2.2 완료 판정의 "**Play에서 디버깅 가능한 로그가 남아 있음**"이다. 감싼 진단 로그를
  실제로 통과시켜 스택 트레이스까지 확인했다(과도 삭제로 §9.2-6에 역행하지 않았다는 증거).
- 네 Logic 전역이 모두 non-nil — §9.3·§9.5.2에서 두 번 밟은 `@Logic` 누락류 조용한 실패가 없다.

runtime Error 0건.

#### 지표

| 항목 | 단계 17-d 종료 | 현재 |
|---|---:|---:|
| `audit_release` failures | 166 | **166** (무변화, 의도한 대로) |
| `warnings` | 23 | **68** (+45 `UNGUARDED_HOT_PATH_LOG` — 신규 가시성) |
| 가드 관용구 보유 파일 | 32 | **36** |
| 가드 전무 4파일 | 4 | **0** |

#### 남은 것 (§2.2 범위 밖)

무가드 핫패스 결합 로그 **45건 / 27파일**이 남아 있다. 상위: `AutoExplorationSimulationLogic` 6 ·
`ChampionsMatchDomainLogic` 4 · `AvatarAppearanceUILogic` 3 · `ManualExplorationRequestPollSupportLogic` 3.
§2.2 완료 판정은 "가드 전무 4파일 0개"이므로 이 45건은 이 단계의 미달이 아니라 **경고로 드러난
잔여 부채**다. 클라이언트측 파일(`AvatarAppearanceUILogic` 등)은 `ShouldLogHotPath`를 써야 하므로
서버측과 같은 일괄 변환을 쓸 수 없다 — 실패 승격 전에 별도로 처리한다.

기획문서 영향: 없음. 로그 가드는 규칙 서술이 아니라 구현 계층 관심사이고,
`Docs/Architecture_Guide.md` §8.1이 그 규칙의 소유자다(위에서 신설).

### 9.8 단계 19 — A-11 측정 정정 → 스냅샷 부채 해소 ✅

§2.6의 권고 순서(**② 측정 정정 → ① 실제 부채 처리**)를 그대로 따랐다. `HOT_PATH_CATALOG_LOOKUP_BUDGET`
실패가 사라졌고, 예산은 근거와 함께 **36 → 0**으로 재설정했다.

#### ⛔ 먼저 밝힌다 — 수치 감소를 "개선"으로 보고하지 않는다

§2.6이 요구한 분리다. 이 단계에는 성질이 다른 두 변경이 섞여 있다.

| | 변경 | 성격 |
|---|---|---|
| ② | 지표 정의 교체 (`countHotPathCatalogLookups`) | **측정 정정.** 런타임 비용은 1도 바뀌지 않는다 |
| ① | 루프 불변 카탈로그 조회 **30곳** 호이스팅 | **실제 최적화.** 조회 횟수가 실제로 줄었다 |

②만으로는 지표가 내려가도 부채는 그대로다. ①이 실제로 없앤 것은 **30개 조회 지점**이고, 그중
14개는 몬스터 1마리당 반복되던 것이다. 두 변경을 한 커밋에 넣지 말고, 정정 커밋에는
"런타임 비용은 그대로"라고 명시한다.

#### ② 측정을 고쳤다 — §2.6 갈래 ②의 가설이 실측으로 확인됐다

기존 지표는 **루프 안의 모든 카탈로그 조회**를 셌다. 그건 성질이 다른 둘을 한 숫자에 섞은 것이다.

- **호이스팅 가능**: 인자가 루프와 무관 → 루프 밖으로 올리면 사라지는 **실제 부채**
- **루프 변이**: 인자가 루프 변수에서 파생 → **올릴 수 없다.** 세어도 고칠 수 없다

§2.6이 지목한 상위 2파일(`AutoExplorationDecisionLogic` 6 / `AutoExplorationPathfindingLogic` 4)은
**정정된 계측에서 호이스팅 가능 0**으로 나왔다. 세션 3의 "호이스팅만으로 36 도달 불가" 판정은
**혼합 지표에 대해서는 옳았고**, 정정 후에는 무의미해졌다.

**스코프 추적도 양방향으로 틀려 있었다.** 이걸 고치지 않으면 "고칠 수 있는 건수" 자체를 알 수 없다.

| 기존 버그 | 결과 |
|---|---|
| 루프 안 중첩 `if ... end`의 `end`가 루프 프레임을 조기 pop | 이후 실제 in-loop 조회가 **누락** |
| 한 줄 `for ... do ... end`는 pop이 안 됨(`^\s*end` 미매치) | 그 뒤 파일 전체가 **in-loop으로 오계상** |
| `for _, x in ipairs(_Cat:GetRows()) do` 반복자 표현식 | 1회 평가인데 **부채로 계상** |
| 다중행 호출의 인자를 같은 줄만 읽음 | 루프 변이를 **호이스팅 가능으로 오판** |
| 루프-반송 변수(`c = :LowerGrade(c)`가 조회보다 아래) | 순서 때문에 **오판** |

고친 방식: 토큰 기반 블록 스택(`for`/`while` 프레임은 `do`에서 열림 — 반복자 표현식이 자연히 바깥
스코프가 된다), 괄호 균형으로 다중행 인자 읽기, 루프별 taint 집합을 공유하는 **3패스 고정점**.
`local`뿐 아니라 루프 안 **모든 평문 식별자 대입**을 loop-variant로 본다(`party.x = ...` 같은 필드
대입은 베이스를 오염시키지 않는다).

정정 전후 실측:

| | 기존 지표 | 정정 후 |
|---|---:|---|
| 루프 내 조회 총계 | 67 | **84** (스코프 정정으로 숨어 있던 것이 드러났다) |
| 그중 호이스팅 가능 | (구분 없음) | **39** |
| 그중 루프 변이 | (구분 없음) | 45 |

**총계가 67 → 84로 늘었다.** 정정이 일방적으로 유리하게 작동하지 않았다는 증거다.

게이트 지표는 **호이스팅 가능만** 계상하고, 원본 총계는 `hotPathCatalogLookupInLoopTotal`로
계속 노출한다(`selfInjectionWriteRaw`와 같은 raw/gated 분리 패턴).

#### ① 실제 부채 30곳 호이스팅

정정 후 확정된 39건 중 **30건**을 처리했다(나머지 9건은 위 정정 과정에서 오판으로 판명돼 사라졌다).

**비-핀 파일 (14곳 / 8파일)** — 전부 리터럴 키 또는 루프와 무관한 인자다.

| 파일 | 건수 | 내용 |
|---|---:|---|
| `CharacterMetaDomainSupportLogic` | 5 | `VETERAN_EXPEDITION_COUNT` + 페어 루프 4건(멤버² 루프라 밀도가 가장 높았다) |
| `ChampionsSimulationDomainLogic` | 2 | `dungeon.my_squad` / `dungeon.rival_squad` 라벨 |
| `ManualExplorationRunDomainLogic` | 2 | 동일 두 라벨 (`GENERATED` 라벨은 index를 쓰므로 루프에 남김) |
| `CharacterDataSupportLogic` | 2 | `STARTER_HIGH_POTENTIAL` / `STARTER_STANDARD_POTENTIAL` |
| `FacilityScoutPolicyLogic` | 2 | `SCOUT_STAT_ROLL_BASE_OFFSET` / `_STRIDE` (이미 호이스팅된 5건 옆) |
| `EndgameApplicationSupportLogic` | 1 | `SOURCE_SQUAD_MEMBER_COUNT` |
| `ManualExplorationPartyDomainLogic` | 1 | `GetDungeonPartyModifiers` — trace가 아니라 mover에 의존하므로 relocation당 1회 |
| `ManualProgressionCargoSupportLogic` | 1 | 히든 드롭 배수 (키가 이미 호이스팅된 `dungeonGradeOrder`로 조립된다) |

**핀 파일 (16곳 / 2파일)** — §10.12-2 규칙대로 **한 묶음으로 모아 마지막에 한 번만 재핀**했다.

- `HeadlessCombatUnitTargetLogic:AppendMonsterUnits` **14곳 → 13 로컬**
  (`MONSTER_DEFAULT_RANGE_MILLI`는 몬스터당 2번 읽혔다). 프로젝트에서 가장 밀도 높은 in-loop
  카탈로그 블록이었다.
- `DungeonCombatCatalogLogic` **2곳** — `MONSTER_CENTER_X` / `MONSTER_SPAWN_SPACING`.
  §2.6이 "세션 3이 재핀을 피하려 의도적으로 되돌렸다"고 기록한 그 호이스팅이고, 이번 묶음에 합쳐
  재핀 1회로 처리했다.

##### ⚠ 여기서도 줄 수가 새 failure를 만들었다 (단계 18과 같은 함정)

13개 로컬을 한 줄씩 넣으니 `AppendMonsterUnits`가 65 → 83줄이 되어
**`METHOD_LINE_BUDGET`(80) 신규 1건**이 떴다. 로컬을 줄당 2개씩 묶어 75줄로 되돌렸다.
단계 18에서 배운 것과 같은 형태다 — **최적화가 다른 예산을 새로 넘기면 그건 순이익이 아니다.**

#### 전투 소스 핀 — 2회 이동, 최종 핀으로 실측

핀 집합 파일을 두 번 건드렸다(호이스팅 → `0f1c9b3f…`, 줄 수 압축 → `6369e7f4…`).
**최종 핀으로 6시나리오를 Play에서 실제 재실행**했다. 얇은 트리거(`SetTimerOnce`)로 돌려
`maker_execute_script` 동기 스택 밖에서 실행했다(§9.4·§9.5의 정정 지침).

```text
DE-COMBAT-FIXTURE META simRuleVersion=headless-maple-flat-nopatrol-v9
  sourcePin=6369e7f406b56e35b77ab8506202ce346bc5094412a2b83dee33ce589d2417b2
MIXED_ATTRIBUTES  match=true  PARTY:68:15:3:0:98:9:556:32:0:0:2:6:6:0:41
TEMP_REDUCTION    match=true  PARTY:71:15:3:0:103:9:574:42:0:0:2:7:7:0:41
BOSS              match=true  PARTY:105:22:3:0:134:9:857:75:0:0:2:10:10:0:41
MANY_UNITS        match=true  PARTY:71:23:3:0:127:9:859:76:0:0:3:10:10:0:41
RIVAL             match=true  PARTY:67:18:3:0:91:9:525:74:0:0:2:8:8:0:1
ZERO_HP_ENTRY     match=true  PARTY:68:11:3:0:98:11:481:15:17:32:2:5:5:0:41
DE-COMBAT-FIXTURE SUMMARY ok=true scenarios=6
DE-PIN19B done ok=true
```

**6개 지문 전부 이전 측정과 byte-identical.** 같은 카탈로그 키가 같은 정수로 풀리고 조회 횟수만
줄었으므로 산술이 그대로라는 예측이 실측으로 확인됐다. 기대값은 재핀하지 않고 `sourcePin`만
갱신했다(3곳: 픽스처 property / runtime log META / `combat_expected_fingerprints.json` +
`reason`에 근거, 이전 사유는 `Prior entry:`로 누적 보존). 런타임 로그는 META 한 줄만 바뀌었다 —
나머지 12줄이 fresh 런과 문자 단위로 같다는 것이 지문 불변의 직접 증거다.

#### 예산 재설정 — 36 → 0

정정된 지표에서 실제 부채가 0이므로 **0**으로 내렸다. 이것은 상향이 아니라 하향이고,
§9.1-5("예산을 올려 게이트를 통과시키지 않는다")와 §2.6("코드 미달을 덮으려는 상향은 금지")에
모두 부합한다. `audit_baseline.json`의 `observed.hotPathCatalogLookupNote`에 정의 교체 사실과
"0은 '루프 안에서 카탈로그를 읽지 않는다'는 뜻이 아니라 **새 루프 불변 조회에 대한 래칫**"이라는
해석을 남겼다.

> 남은 한계: taint가 필드 경유(`party.x = <변이>` → `:Get(party.x)`)를 추적하지 않으므로 향후
> 오탐이 가능하다. 그 경우 답은 예산 상향이 아니라 **분류기 개선**이다.

#### 실측

| 검사 | 결과 |
|---|---|
| `audit_release` | failures **165** (166 −1), warnings 68 |
| `audit_self_call_resolution` | ok=true (scripts=445), failures 0 |
| `combat_regression` | **ok=true**, failures 0 (지문 6개 불변) |
| 회귀 5종 (하위 감사) | 전부 green |
| Maker Refresh → build | Error(LEA) 0 (622행 전량 LIA Info / LWA Warning) |
| Play 런타임 | Error 0 |

#### 지표

| 항목 | 단계 18 종료 | 현재 |
|---|---:|---:|
| `audit_release` failures | 166 | **165** |
| `HOT_PATH_CATALOG_LOOKUP_BUDGET` | 1건 (67 / 예산 36) | **0건** (0 / 예산 0) |
| `hotPathCatalogLookup` (게이트, 호이스팅 가능) | 67 (혼합 정의) | **0** |
| `hotPathCatalogLookupInLoopTotal` (신규 raw) | — | 68 |
| `METHOD_LINE_BUDGET` | 70 | 70 (압축으로 신규 0 유지) |

기획문서 영향: 없음. 호이스팅은 조회 횟수만 바꾸고 규칙·수치를 바꾸지 않았으며, 지표 정의는
`tools/msw/audit_baseline.json`의 note가 소유한다.

### 9.9 단계 20 — A-7 Bridge 직접 인증을 계약으로 ✅

§2.5의 지시대로 **예외를 주석에서 허용목록으로 옮겼다.** 세션 3의 "남긴 5건은 실제 분기다"라는
판단은 그대로 받아들이고, 판단이 게이트에 없다는 문제만 고쳤다.

#### ⚠ 먼저 정정 — "직접 인증 5건"이 아니라 **12건**이다

§6.3의 "계획서의 수량 주장은 착수 전에 재측정한다"에 따라 세어 봤다. §2.5는
"헬퍼 경유 79건 + 직접 인증 5건(Exploration ×4 / Session `RequestLoad`)"이라고 썼지만, 서버 RPC
109건 중 **`Dispatch*` 헬퍼를 거치지 않고 `Authorize*`를 인라인 호출하는 것은 12건**이다.

| 파일 | 건수 | RPC |
|---|---:|---|
| `GameRequestBridgeExplorationLogic` | 7 | `RequestStartRun` · `RequestChooseNode` · `RequestManualCommand` · `RequestClaimResult` · `RequestGetRunHistory` · `RequestGetManualRunDetail` · `RequestGetManualReplay` |
| `GameRequestBridgeSeasonLogic` | 2 | `RequestRegisterSeason` · `RequestRegisterChampionsRoster` |
| `GameRequestBridgeEndgameLogic` | 1 | `RequestPublishPublicSnapshot` |
| `GameRequestBridgeMarketLogic` | 1 | `RequestReleaseCharacter` |
| `GameRequestBridgeSessionLogic` | 1 | `RequestLoad` |

§2.5의 5건은 Exploration의 mutation 4건과 Session 1건만 센 것으로 보인다 — 같은 파일의 read 3건,
Season 2건, Endgame 1건, Market 1건이 빠졌다. **허용목록은 실측 12건으로 만들었다.**

#### 왜 이 12건이 헬퍼를 못 쓰는가 — 사유를 코드에서 확인했다

`GameRequestBridgeSupportLogic`의 6개 `Dispatch*` 헬퍼는 실패 envelope을 **`messageKey = ""`,
`version = 0`** 으로 고정하고, 성공 경로는 애플리케이션 클로저 1개를 감싼다. 12건은 각각 이 형태에서
벗어나는 **실제 분기**를 갖는다(허용목록의 `deviation` 열).

| deviation | 건수 | 무엇이 다른가 |
|---|---:|---|
| `AUTH_ENVELOPE` | 6 | 인증 실패 envelope이 `expectedVersion`을 echo하거나 `messageKey=error.auth_invalid`를 싣는다. 헬퍼를 쓰면 클라이언트의 버전 재조정 또는 실패 사유 표시가 사라진다 |
| `SECOND_STAGE` | 4 | 인증 통과 후 2단계 실패가 있다 — `LOAD_NOT_READY`(재시도 정책 payload 포함), `CHAMPIONS_LEAGUE_INVALID`, 응답 전 리텐션 정리 + 원자 저장 |
| `SUCCESS_VERSION` | 1 | 성공 envelope이 `result.version`을 싣는다. `DispatchJsonMutation`은 0으로 고정한다 |
| `NO_APPLICATION_CALL` | 1 | `RequestRegisterSeason`은 애플리케이션을 부르지 않고 항상 `CHAMPIONS_ROSTER_REQUIRED`로 답한다. 감쌀 클로저가 없다 |

즉 **12건 전부 "헬퍼로 밀어넣으면 헬퍼가 예외를 알아야 하는" 형태**다. §2.5가 받아들인 판단이
12건 전체에 대해서도 성립한다.

#### 계약화

- 신규 `tools/msw/rpc_direct_auth_allowlist.csv` — `bridgeFile,rpc,authorization,deviation,reason`
  **12행**. 사유는 위 표의 근거를 행마다 문장으로 적었다.
- `audit_release.cjs`에 검사 4종을 **실패**로 배선했다:
  `RPC_DIRECT_AUTH_UNREGISTERED`(목록 밖 인라인 인증) ·
  `RPC_DIRECT_AUTH_ALLOWLIST_STALE`(코드에서 사라졌는데 남은 행) ·
  `..._ALLOWLIST_REASON_EMPTY`(사유 없는 행 = 주석에서 파일로 숨긴 것) ·
  `..._ALLOWLIST_SCHEMA` / `..._DUPLICATE` / `..._MISSING`.

경고가 아니라 실패로 올린 근거: 현재 미등록 0건이므로 즉시 red가 되지 않고, §2.5가 요구한
"예외가 문서가 아니라 계약"은 실패여야 성립한다. `POLLING_UNREGISTERED` / `POLLING_ALLOWLIST_STALE`와
같은 선례 형태를 그대로 따랐다.

기존 `RPC_AUTH` 검사는 그대로다 — 인라인 인증도 여전히 유효한 인증으로 인정한다. 새 검사는
"인증했는가"가 아니라 **"인라인인 이유가 등록되어 있는가"** 를 본다.

#### 실측

| 검사 | 결과 |
|---|---|
| `audit_release` | failures **165**(무변화), warnings 68, `serverRpcCount` 109 |
| `RPC_*` 실패 | 0건 (미등록 0 / 고아 0 / 사유 누락 0) |
| **역테스트** | `RequestLoad` 행을 임시로 지우자 `RPC_DIRECT_AUTH_UNREGISTERED:GameRequestBridgeSessionLogic.mlua:RequestLoad`로 failures 165 → 166. 확인 후 원본 복원(BOM 없는 UTF-8, 개행 보존) |

역테스트를 남긴 이유: 검사가 **배선만 되고 물지 않는 것**이 이 계획서가 반복해 잡아온 실패 유형이다
(§0.3 단계 1의 오탐 3종, `GATE_SCRIPT_UNWIRED` 신설 배경). 통과만으로는 살아 있다는 증거가 아니다.

`Architecture_Guide.md` §8 감사 목록에 새 실패 코드와 "인라인 인증은 금지가 아니라 등록 대상"이라는
정책 한 줄을 추가했다.

기획문서 영향: 없음. RPC 이름·인자·응답 형태를 바꾸지 않았다(코드 변경 0, 게이트·데이터만 추가).


### 9.10 단계 21 — R-3 locale 고아 39건 A/B 분류 → 전량 A 삭제 ✅

§3.3의 지시대로 39건을 **A(기능 제거로 남은 문구) / B(문구만 만들고 연결 누락)** 로 분류했다.
분류를 손감으로 하지 않고 **`git log -S "<key>" -- RootDesk/MyDesk`로 각 key의 코드 참조 이력을
전수 조회**했고, 참조가 사라진 커밋의 diff를 열어 사라진 이유를 확인했다.

#### ⚠ 먼저 정정 — §3.3의 "prefix/suffix 쌍은 B의 냄새가 강하다"는 실측으로 반증됐다

§3.3은 `action_farming_cooldown_prefix` / `node_function_cooldown_prefix` / `..._suffix` 같은
prefix·suffix 쌍을 **B(미완성 기능 은폐 위험)** 로 추정했다. 실측 결과 **6건 전부 A**다.

`0bcd2b70`("탐험 UI 수정중3")이 쿨다운 표시를 **버튼 라벨 안 → 버튼 아래 별도 텍스트**로 재설계하면서
kind별 문구 조립(`prefixKey` 분기 + `..suffix`)을 **통합 3키**로 대체했다:

| 제거된 key (kind별) | 대체 key (통합) |
|---|---|
| `action_monster_busy` · `action_farming_busy` | `ui.manual.node_function_busy` |
| `action_monster_cooldown_prefix` · `action_farming_cooldown_prefix` · `node_function_cooldown_prefix` | `ui.manual.cooldown_remaining_prefix` |
| `node_function_cooldown_suffix` | (접미 없음 — 숫자로 끝난다) |

현재 `ManualExplorationMapViewPolicyLogic:BuildContextActions`가 `node_function_busy` /
`node_function_unavailable` / `cooldown_remaining_prefix` 3키만 쓴다. 즉 **쿨다운 표시는 문구 없이
동작하는 상태가 아니라 다른 문구로 동작 중**이고, 연결할 미완성 기능이 없다.

#### 분류 결과 — 39건 전량 A

| 묶음 | 건수 | 참조가 사라진 커밋 | 사라진 이유 |
|---|---:|---|---|
| `ui.manual.033`~`049` (15) + `155`~`165` (11) | 26 | `461033c4` "탐험UI추가중" | 헤더 상태 HUD 재구현. 한 줄로 이어붙이던 `gauge`/`closureLabel` 문자열 조립을 구조화된 HUD로 교체 |
| `ui.manual.083` | 1 | `fbcc4946` "UI 버그 수정" | 컨텍스트 액션 라벨 정리 |
| `ui.manual.085` | 1 | `fa1b0ad9` "탐험UI 수정2" | 2번 버튼 문구 교체 |
| `ui.manual.095` | 1 | `0bcd2b70` "탐험 UI 수정중3" | 동 |
| `ui.manual.144` · `145` | 2 | `2e4bce78` "이벤트 스토리 자연스럽게 수정" | 이벤트 스토리 문구 재작성 |
| `ui.manual.action_*_busy` · `*_cooldown_prefix` · `node_function_cooldown_*` | 6 | `0bcd2b70` | 위 표 — 통합 3키로 대체 |
| `ui.character.048` | 1 | `e53625eb` "성격특성 개선" | 성격 표기 재작성 |
| `endgame.champions_special_formation` | 1 | `ed5d788e` "챔피언십 기획 수정 및 구현중" | 특수 편성 표시명 사용 중단 |

**B 0건.** 전부 "기능·표현이 교체되면서 문구만 남은" 형태이므로 §3.3-4의 "미구현 기능을 은폐하는
삭제"는 발생하지 않는다. GDD에 남길 미구현 항목도 없다.

#### 삭제 전 안전 확인 — 동적 dispatch로 되살아날 경로가 없다

게이트의 고아 판정은 "코드에 리터럴이 없다"만 본다. 그래서 삭제 전에 **문자열 조립·데이터 주입으로
이 key가 런타임에 만들어질 수 있는지**를 따로 확인했다.

- 전 저장소(`.mlua`/`.cjs`/`.csv`/`.ui`/`.json`/`.model`/`.map`, `Archive`·`.ai-bridge` 제외) 스캔:
  39개 key는 **locale CSV 3개 + `ContentLocaleKeys.csv` + `SystemTextData.csv` 안에만** 존재.
  `.ui`·빌더·`LocalizedUIBindingData.csv`에는 0건.
- `Text(변수)` 형태의 동적 호출 43곳 전수 확인: 인자는 모두 **CSV의 `localeKey`/`titleKey` 등 데이터 열**
  또는 `"ui.autobattler.category." .. lower(category)`뿐이다. 삭제 대상 key를 만들 수 있는 조립은 없다.
- `"ui.manual." .. index` 형태의 번호 조립은 존재하지 않는다(연번 key는 전부 리터럴이었다).

#### 삭제

| 파일 | 삭제 |
|---|---:|
| `LocaleAdventureData.csv` | 37행 (848 → 811) |
| `LocaleCharacterData.csv` | 1행 (422 → 421) |
| `ContentLocaleKeys.csv` | 38행 (2,276 → 2,238) |
| `SystemTextData.csv` | 1행 (30 → 29) |

`DataSetManifestData.csv`의 `minRows`도 같이 내렸다 — `ContentLocaleKeys` 2276 → 2238,
`SystemTextData` 30 → 29. **이건 예산 상향이 아니라 행 수 계약의 실측 반영**이고, 내리지 않으면
`MINIMUM` 계약이 즉시 red가 된다. 개행·인코딩은 파일별 원본 유지(`SystemTextData`만 CRLF).

#### 실측

| 검사 | 결과 |
|---|---|
| `audit_release` | failures **165 → 126** (−39), warnings 68 무변화 |
| `PRESENTATION_COPY_ORPHAN` / `SYSTEM_TEXT_ORPHAN` | 38 / 1 → **0 / 0** |
| 신규 failure | **0건** (`LOCALE_CONTRACT_*` · `PRESENTATION_COPY_KEY_MISSING` · `DATASET_*` 전부 0) |
| `audit_localization` | `ok: true`, localeKeys 2,238, routing assigned 2,238, uiBindings 600 |
| `locale_catalog_regression` | `ok: true` (중복·정렬·라우팅·파티션 인벤토리 전부 green) |
| Maker | `refresh_workspace` ok → build 로그 **Error 0건**(LIA advisory·LWA warning만, 선재분) |

코드 변경 0건이므로 런타임 표시 변화가 없다(삭제한 문구는 어느 경로에서도 조회되지 않는다).

기획문서 영향: **없음.** 39개 key는 `Docs/` 어디에도 인용되지 않았고(스캔으로 확인),
삭제된 문구에 대응하는 미구현 기능도 없다.

### 9.11 단계 22 — P2-1 `Shared/UIShell` 분리 + 위젯 클릭음 의존 역전 ✅

§4.1의 3커밋 분할을 지키고, 계획서가 배정하지 않은 잔여 파일까지 포함해 **직속 `.mlua` 0개**를 달성했다.

#### 배치 — 66개 전량

| 목적지 | 개수 | 내용 |
|---|---:|---|
| `Shared/UIShell/Widgets/` | 38 | 벤더드 위젯 킷 + 스타일 struct 4 + 위젯 이벤트 5 + enum 4 |
| `Shared/UIShell/Screen/` | 20 | 스크린 셸 11 + `Priority2Keyboard*`·`Priority2UIScreenRoute` 3 + 셸 공용 프레젠테이션 6(`UIPresentationEvent`·`EventBus`·`Motion`·`WidgetMotion`·`ScreenShakePresenter`·`LocalizedUIBinding`) |
| `Settings/` (신규 도메인) | 4 | 클라이언트 표시·오디오 설정. `DisplaySettingsApplicationLogic`(APPLICATION)이 UI 셸 폴더를 벗어났다 |
| `Expedition/Presentation/` | 2 | `PowerChangeFeedbackLogic` + Support — 소비자가 Expedition 프레젠테이션·UI뿐이다 |
| `Replay/Presentation/` | 1 | `ContextAdviceLogic` — 소비자는 `CombatReportUILogic` |
| `Help/` (신규 도메인) | 1 | `RuleCodexUILogic` |

**1차 계획서 §4.1의 (a)~(d) 분류는 61개만 덮었다.** 나머지 6개(셸 공용 프레젠테이션)는 어느 묶음에도
없었고, 성격상 프로젝트 고유 셸 서비스이므로 `Screen/`에 뒀다. 배치 판단은 **호출자 전수 조회**로 했다
(위 표의 근거 열). `Priority2*` 3개는 §4.1 지시대로 **경로만** 옮기고 개명은 단계 28로 미뤘다.

커밋: Widgets → Screen → Settings → 도메인 4개 → 게이트 데이터 → 클릭음 역전 → 폴더 메타데이터.
전부 `git mv` 쌍 이동이고 이동 커밋에는 내용 변경이 0줄이다.

#### ⚠ 폴더 이동이 게이트를 3곳에서 깨뜨렸다 — 경로가 계약인 파일들

이동만으로 failures가 **126 → 195**로 뛰었다. 원인은 전부 **경로를 키로 쓰는 게이트 데이터**다.

| 실패 | 건수 | 원인 |
|---|---:|---|
| `ROLE_OWNER_STALE` | 66 | `class_roles.csv`의 `owner` 열이 선언 폴더다. 단계 17-d가 이 열을 실제 경로와 비교하는 검사를 켜 뒀다 |
| `PRIORITY1_ADOPTION_AUDIT_FAILED` | 1 | `audit_priority1_adoption.cjs`가 `MaplestoryToast` · 위젯 스타일 9개 · `UICompoundButtonStyleLogic` · 제외 파일 4개를 **경로 문자열로** 읽는다 |
| `PRIORITY2_ADOPTION_AUDIT_FAILED` | 1 | `audit_priority2_adoption.cjs`가 `UIScreenOverlayOwner` · `UIScreenCoordinator` · `Priority2UIScreenRoute`를 경로로 읽는다 |
| `RUID_LITERAL` | 1 | `package_adoption_manifest.json`의 RUID 리터럴 면제가 경로 키다 |

`class_roles.csv` 66행은 실제 파일 위치를 스캔해 일괄 갱신했고, 나머지는 새 경로로 고쳤다.
`build_auto_battler_adoption_ui.cjs`의 `RuleCodexUILogic` 바인드 경로도 함께 옮겼다(게이트가 아니라
빌더라 red는 아니지만 다음 빌드에서 깨질 자리였다). 갱신 후 **126으로 복귀, 신규 실패 0건.**

> **다음 폴더 이동에 적용할 규칙**: 이동 전에 `class_roles.csv` owner ·
> `package_adoption_manifest.json` · `audit_priority*_adoption.cjs` · `tools/msw/builders/*` ·
> `tools/msw/fixtures/*.json`을 경로 문자열로 검색한다. 이동 커밋과 경로 갱신 커밋을 분리하면
> 어느 쪽이 red를 만들었는지 즉시 구분된다.

#### A-4 묶음 C — 위젯이 프로젝트 클래스를 부르지 않게 뒤집었다

`UICompoundButton`(COMPONENT)이 `_AudioCueLogic`(UISHELL)을 직접 불러 `ROLE_DEPENDENCY`를 만들고 있었다.
§4.1의 지시대로 **위젯은 알리고 소비자가 재생한다**로 바꿨다.

- 신규 `@Event` `UIWidgetSoundCueEvent`(`Widgets/`, `CueKey`·`SoundRUID`·`Volume`).
- `UICompoundButton:PlaySound`는 로컬 플레이어에 이 이벤트를 발행한다.
- **소비자는 `AudioCueLogic` 자신**이다 — 이미 `@EventSender("LocalPlayer")`로
  `UIPresentationEvent`(오디오 설정)를 구독하던 클래스이므로, 같은 방식의 핸들러 1개를 추가했다.
  **새 중간 클래스를 만들지 않았다** — §3.1-3이 금지한 껍데기 우회를 피하려고 의도적으로 이 형태를 골랐다.
- 이벤트 타입 참조는 의존 엣지로 계상되지 않는다(`UICompoundButtonValueChangedEvent`가 이미 같은 조건에서
  위반으로 잡히지 않는 것으로 확인). 따라서 `Widgets/`는 프로젝트 클래스 호출 0건이 된다.

##### ⚠ 여기서도 줄 수가 새 failure를 만들었다 (단계 18·19와 같은 함정)

핸들러 4줄을 넣자 `AudioCueLogic`이 **251줄 / UISHELL 예산 250**으로 `CLASS_LINE_BUDGET`을 새로 띄웠다.
가드 조건을 한 줄로 합쳐(`if ... ~= "" then ... end`) 250 이하로 되돌렸다. **예산을 올리지 않았다.**

#### 실측 (Play, client context, `execute_script` → `maker_logs(kind="normal")`)

| 확인 | 증거 |
|---|---|
| 클릭음 경로 동작 | 이벤트 발행 후 `AudioCueLogic.LastPlayedAtMsByCue["UI_CLICK_DYNAMIC"]` **nil → 81408**. 직후 같은 인자로 `PlayDynamicScaled` 직접 호출 시 `true` / 81923 — 이벤트 경로가 직접 호출과 동일한 쿠 정책을 통과한다 |
| 사전 조건 정정 | 첫 프로브에서 `SettingsReady=false`라 두 경로 모두 무재생이었다. 오디오 설정 스냅샷이 아직 발행되지 않은 상태이고 **변경과 무관한 선재 조건**이다. 두 번째 프로브에서 마스터/SFX 볼륨과 `SettingsReady`를 세션 값으로 채운 뒤 측정했다 |
| 이동한 위젯 등록 | `/ui/PartyStatusHudUI/.../HPBar`의 `script.UIFilledProgressBar` 해석 **true**, `/ui/MailboxUI/.../ListPanel`의 `script.RecycleScrollView` **true** |
| 이동한 셸 동작 | `_ToastPresenterLogic:ShowText` → `MaplestoryToast.Show`(`DE-TOAST SHOW duration=2`). `Navigate("SHOW_BASE")` → `UITransitionLogic` → `UIScreenCoordinatorLogic` → `UIScreenSessionResetLogic` → `NoticePopupLogic.ResetSession` → `DE-UI OWNER layer=BASE` → `DE-UI TRANSITION_DONE action=SHOW_BASE layer=BASE`, 이어 `CHK moved shell layer=BASE` |
| 오류 | normal 로그 Error 0건. Maker `refresh` 후 build 로그 Error 0건 |

토글 위젯은 별도 클릭 대신 위 클릭음 경로(=`UICompoundButton` 본체)로 검증했다 — 엔진 UI 버튼은
`maker_mouse_input`으로 누를 수 없다(프로젝트 규칙 R4). 페이지네이션 엔티티 경로 추정은 틀렸고
(`CHK pagination entity=false`) **위젯 이동과 무관한 내 경로 오류**다. 이 항목은 미확인으로 남긴다.

#### 지표

| 지표 | 이전 | 이후 |
|---|---:|---:|
| `failures` | 126 | **125** |
| `roleDependency.violations` | 2 | **1** (`CATALOG→DOMAIN` Champions 1건만 남음) |
| `Shared/UIShell/` 직속 `.mlua` | 66 | **0** |
| `.mlua` / `.codeblock` | 445 / 445 | **446 / 446** (신규 이벤트 1쌍) |
| `class_roles.csv` 행 | 445 | 446 (== classes) |

기획문서: `Asset_Management_Guide.md`에 **벤더드 위젯 킷 절**을 신설했다(출처 커밋 2개, 로컬 패치 2건,
"도메인 참조 금지 + 이벤트로 알린다" 규칙, RUID 리터럴 허용 위치). `README_MAINTENANCE.md`의 폴더 트리와
화면 전환 경로, `Docs/UIUX_Exploration_Redesign/Implementation_5.1-5.6.md`의 코디네이터 경로를 갱신했다.
`tools/msw/fixtures/log_tier_inventory.json`(단계 18 산출물)은 경로가 박혀 있어 `--write`로 재생성했다.
1차 계획서는 동결 기록이라 손대지 않았다.

### 9.12 단계 23 — P4-1 벤더드 태깅 → 튜닝값 이관 + R-0 역행 판정 ✅

§4.2의 순서(태깅 → 재측정 → 이관)를 지켰고, R-0의 +4 출처를 **실측으로 특정**했다.

#### ⛔ 먼저 밝힌다 — 802 → 700은 개선이 아니라 측정 정정이다

`Shared/UIShell/Widgets/`(단계 22가 만든 경로)를 `VENDOR` 계층으로 분류해 별 버킷
(`vendorNumberReferences`)으로 보고하게 했다. **런타임·데이터 부채는 1건도 줄지 않았다.**
근거: 이 폴더는 외부 레퍼런스 킷이고 `package_adoption_manifest.json`이 아카이브 해시로 원본
비교 가능성을 계약하고 있다. 위젯 내부 상수를 CSV로 옮기면 그 계약이 깨지고, 운영자가 만질 값도
아니다. 측정 정정 커밋과 이관 커밋을 분리했다(커밋 메시지에 MEASUREMENT CORRECTION ONLY 명시).

| 단계 | `tuningNumberCandidates` |
|---|---:|
| 착수 시점 | 802 |
| VENDOR 태깅 후 (= 프로젝트 코드 실수치) | **700** |
| 팔레트·클램프 이관 후 | **571** (develop 기준선 581 이하) |

#### R-0 — +4의 출처는 `e8403abf`다 (worktree 실측)

§2.1은 후보를 히든/차원 보스 도메인으로 추정했다. 커밋별 worktree에서 **그 시점의 분류기로**
측정해 구간을 좁혔다:

| 커밋 | 수치 |
|---|---:|
| `408f5a8d` (League 기준점) | 798 |
| `ec4e5f36` (P3-2 호이스팅) | 798 |
| **`e8403abf`** (hidden boss grade debuff) | **802** |
| `d60cb913` (단계 17 진행) | 802 |

파일 단위 delta를 뜬 결과 +4는 **`DungeonExplorationRulesLogic`
`SupportApplyHiddenBossGradeDebuff`** 한 메서드다 — 등급 클램프 `4` ×3과 스택 티어 `3` ×1.
§2.1의 추정(보스 도메인 로직·히든 드롭 확률)은 **인접했지만 틀렸다.**

**판정: 라이브 튜닝값이 아니라 검증 계약이므로 코드에 남긴다.** `4`는 authored
`HIDDEN_BOSS_DEBUFF_STACKS_GRADE_1..4` 행 수이자 HIGHEST의 인덱스이고, `3`은 `STACK_1..3_*` bp 키의
티어 수다. 데이터로 옮기면 **클램프가 자기가 클램프하는 행 집합과 어긋날 수 있다.**
이 판정을 해당 메서드 주석에 기록했다(§4.2의 4분류 중 "검증 계약").

#### 이관 — 이미 있는 소유자 표를 쓰지 않고 상수를 다시 박은 것이 문제였다

§4.2-3의 지적이 정확했다. 색 팔레트 표가 **이미 두 개 존재**하는데
(`ManualStyleColorData` / `ExpeditionPresentationColorData`, 둘 다 `styleId,r,g,b,a` + 접근자
`GetColor`) 새 코드가 `Color(0.20, 0.45, 0.88, 1.0)`을 직접 박고 있었다.

| 파일 | 이관 | 이후 |
|---|---|---:|
| `ManualExplorationMapPresenterLogic` | 색 12개 → `ManualStyleColorData` 12행 (포트 배지/라벨, 2번 액션 버튼, 탈출 버튼 3상태) + 스프라이트/텍스트 적용 헬퍼 2개 | 48 → **2** |
| `ExpeditionFormationPresenterLogic` | 색 13개 → `ExpeditionPresentationColorData` 13행 (편성 슬롯·로스터 카드·상태 라벨). 팔레트 조회는 이미 있던 `_ExpeditionDispatchRosterPresenterLogic:ResolveColor`로 통일 | 39 → **1** |
| `ExpeditionDispatchUILogic` | 선택/비선택 버튼 4상태 색 8개 → 같은 표 8행 | 45 → **13** |
| `PartyStatusHudPresenterLogic` | 툴팁 화면 클램프 3값(margin 24 / 960 / 540) → `PartyStatusHudPresentationRuleData` (기존 `HUD_TOP_INSET` 옆) + `RequiredRuleIds()` 등록 | 24 → **19** |

남긴 것: 퍼센트 항등(`math.min(100, ...)`), bp 단위(`0.0001` / `10000`), 피벗 `0.5`,
스쿼드 3인·슬롯 4개 같은 **구조 계약**. HUD의 HP/상태 아이콘 색 11개는 전용 색 표가 없어 남겼다 —
스칼라 표에 r/g/b/a를 44행으로 펴는 것은 설계 악화이고, 새 데이터셋은 Maker에서 UUID를 발급해야
하므로 별건으로 남긴다(§7 "이 계획서가 다루지 않은 것"에 준하는 잔여).

##### ⚠ 또 줄 수가 새 failure를 만들었다 (단계 18·19·22와 같은 함정, 이번엔 2회)

`ExpeditionFormationPresenterLogic`에 팔레트 래퍼 메서드를 넣자 **459줄 / PRESENTATION 예산 450**으로
`CLASS_LINE_BUDGET`이 새로 떴다. 래퍼를 지우고 호출부가 기존 `ResolveColor`를 직접 부르게 바꿔
449줄로 되돌렸다(예산 미변경). 진단 로그는 래퍼 대신 **`ResolveColor` 한 곳**에 넣었다 —
누락된 팔레트 행이 조용히 흰색으로 대체되던 것을 `log_error`로 드러낸다(§4.3 방향과 같은 취지).

#### 실측

| 검사 | 결과 |
|---|---|
| `failures` | 125 유지 (신규 실패 0). 값만 이동: `TUNING_CANDIDATE_REGRESSION` 802 → **571** |
| 행 수 계약 | `PartyStatusHudPresentationRuleData` EXACT 23 → **26**으로 갱신(실측 반영). 색 표 2개는 MINIMUM이라 무변경 |
| Play 실측 | 신규 팔레트 **33행 전부 `missing=0`**, 값 일치 확인(`ESCAPE_PORT_CARD` = 0.2/0.45/0.88/1, `CHOICE_SELECTED_NORMAL` = 1/0.78/0.36 — 삭제한 리터럴과 동일). HUD 규칙 `margin=24 clampX=960 clampY=540` |
| 오류 | `*_STYLE_COLOR_MISSING` 0건, normal 로그 Error 0건 |

기획문서 영향: 없음(색·클램프 값은 동일하고 소유자만 코드 → 데이터로 이동). `Asset_Management_Guide.md`
§3 "가장 빠른 RUID 교체"의 색 교체 절차는 이 두 표를 이미 정본으로 지목하고 있어 수정이 필요 없다.

### 9.13 단계 24 — P4-2 규칙 조회 조용한 0 폴백 제거 ✅

§4.3의 지시대로 **착수 전에 현재 코드를 다시 읽었고**, 그 결과 계획서의 3개 위험 중 **2개는 이미
해소되어 있었다.** 남은 1개(무진단 폴백)만 실제 작업이다.

#### 착수 전 재측정 — 계획서 서술 3건 중 2건이 낡았다

| 1차 계획서 §6.2의 위험 | 현재 실측 |
|---|---|
| ① `or 0` 폴백이 오타·삭제를 조용히 0으로 만든다 | **여전히 유효.** 스냅샷 기반 `Rule()` 4곳 + 카탈로그 `GetInteger` 2곳 |
| ② 필수 키가 로드 시 검증되지 않는다 | **이미 해소.** `ExpeditionPresentationRuleCatalogLogic`이 `requiredRules` **60개**를 로드 시 전수 확인하고, 실측상 **CSV 60행 == 목록 60개**이며 코드가 쓰는 모든 id가 등록되어 있다(전 저장소 `Rule("X")`/`GetNumber("X")` 리터럴 스캔). `GetNumber`도 이미 `log_error`를 낸다 |
| ③ 캐시 무효화가 없어 낡은 값을 계속 쓴다 | **현재 코드에서는 발생 불가.** 이 카탈로그는 로드 후 `IsReady`를 다시 `false`로 쓰는 경로가 **없다**(`DungeonCatalogLogic`·`SkillCatalogLogic`·`EquipmentCatalogLogic` 등은 있다). 세션 중 스냅샷이 낡을 수 없으므로 무효화 기구를 추가하지 않았다 — 없는 문제에 기계를 붙이지 않는다. **단, 이 카탈로그에 무효화를 추가하는 변경은 프리젠터 4곳의 스냅샷 캐시를 함께 재설정해야 한다** |

#### 처리 — 빠른 경로는 유지하고, nil일 때만 진단으로 보낸다

스냅샷은 핫패스 비용을 줄이려고 존재한다(단계 19가 그 방향으로 최적화했다). 그래서 조회를
카탈로그 호출로 바꾸지 않고 **테이블 인덱스는 그대로 두고, nil인 경우에만** 카탈로그가 소유한
진단 메서드를 부른다.

| 대상 | 변경 |
|---|---|
| `ExpeditionPresentationRuleCatalogLogic` | `MissingSnapshotRuleZero(ruleId)` 신설 — `GetNumber`와 같은 `DE-DATA EXPEDITION_PRESENTATION_RULE_MISSING` 코드에 `source=snapshot`을 붙여 발생 위치를 구분 |
| `ExpeditionReplayUnitViewLogic` · `ExpeditionReplayCuePresenterLogic` · `ExpeditionReplayCueSupportLogic` · `ExpeditionReplayMotionPresenterLogic` | `return self.Rules[ruleId] or 0` → 값이 있으면 즉시 반환, 없으면 위 진단 경로 |
| `CombatSpatialCatalogLogic:GetInteger` | `DE-DATA COMBAT_SPATIAL_RULE_MISSING` |
| `CalendarRuleCatalogLogic:GetInteger` | `DE-DATA CALENDAR_RULE_MISSING` |

`UITransitionLogic:Rule(key, fallback)`은 **호출자가 폴백을 명시하는 형태**이므로 그대로 뒀다 —
조용한 0이 아니라 선언된 기본값이다. `self.Snapshot.<field> or 0` 형태(서버 스냅샷의 없는 필드)는
데이터 계약이 아니라 DTO 기본값이므로 대상이 아니다.

#### 실측 — 의도적 오타 6건으로 진단이 실제로 뜨는 것을 확인

`execute_script`로 존재하지 않는 id 6개를 호출했다(코드를 훼손하지 않는 방식이라 복구가 필요 없다).

| 호출 | 결과 |
|---|---|
| `Rule("REPLAY_TICK_SECONDS")` | 0.05 (정상, 로그 없음) |
| `Rule("REPLAY_TICK_SECONDS_TYPO")` | 0 + **Error** `...RULE_MISSING id=REPLAY_TICK_SECONDS_TYPO source=snapshot` |
| `Rule("ARENA_TRAVEL_X")` / `..._TYPO` | 2280 / 0 + Error |
| `ExpeditionReplayUnitViewLogic` · `CuePresenter` 오타 | 각각 0 + Error (4개 프리젠터 전부 확인) |
| `_CombatSpatialCatalogLogic:GetInteger("..._TYPO")` | 0 + **Error** `COMBAT_SPATIAL_RULE_MISSING` |
| `_CalendarRuleCatalogLogic:GetInteger("UTC_DAY_MILLISECONDS")` / `..._TYPO` | 86400000 / 0 + **Error** `CALENDAR_RULE_MISSING` |

#### ⚠ 소스 핀 — 재핀에 실측 2회가 필요했다 (다음 세션이 밟지 않도록 기록)

`CombatSpatialCatalogLogic`은 `combat_regression`의 **핀 대상 안**이라 진단 한 줄만 추가해도
`SOURCE_PIN_PROPERTY_STALE` + `RUNTIME_LOG_STALE` ×2로 red가 됐다. 재핀 절차에서 두 가지를 배웠다.

1. **핀 계산식을 그대로 복제해야 한다.** 처음에 `normalize()`를 `\s+$` 제거로 잘못 흉내 내
   틀린 핀(`1a1dbd…`)을 만들었다. 정본은 `[ \t]+$` (**개행은 보존**)이고 BOM 제거도 한다.
   틀린 핀으로 픽스처를 한 번 돌려 8분을 버렸다.
2. **런타임 로그의 META 줄은 손으로 고치면 안 된다.** 그 줄은 픽스처가 자기 `SourcePin` 속성을
   찍은 것이므로, 핀을 고쳤으면 **Play에서 다시 돌려 새 로그를 받아야** 한다. 손으로 핀만 바꿔
   넣으면 게이트는 통과하지만 그것은 측정이 아니라 위조다.

정본 핀 `6b14d63b…`로 6시나리오를 재실행했고 `SUMMARY ok=true scenarios=6`, **6개 지문 전부
이전 측정과 바이트 동일**이므로 기대값은 재핀하지 않았다(`combat_expected_fingerprints.json`의
`sourcePin`/`reason`/`updatedAt`만 갱신). 커밋은 코드와 재핀을 분리했다.

#### 지표

| 검사 | 결과 |
|---|---|
| `failures` | **125 유지** (신규 0) |
| `combat_regression` | `ok: true`, `failures: []` |
| `silentValidationDiagnostics` | 182 → **185** (진단 3종 증가), `silentValidationBail` 113 무변화 |
| 무진단 `or 0` 규칙 폴백 | **0건** (스캔 재확인) |

기획문서 영향: 없음(값·동작 무변경, 없는 키에 대한 로그만 추가).

### 9.14 단계 25 — P4-3 클래스 예산: 4건 전부 착수 완료 ✅

§4.4의 지시대로 **착수 시점에 4개 파일의 줄 수를 재측정**했다(단계 21~24가 3개를 이미 건드렸다).
4건 모두 분해했고, **2건은 예산 이하, 2건은 develop 기준선 이하**다. 예산은 올리지 않았다.

| 클래스 | develop | 착수 시점 | 현재 | 예산 | 판정 |
|---|---:|---:|---:|---:|---|
| `PlayerResourceSupportLogic` | 884 | 1,001 | **778** | 650 | 🟡 develop 이하 (예산 초과 잔존) |
| `PlayerRunStateComponent` | 1,013 | 1,046 | **644** | 900 | ✅ **예산 이하** |
| `CharacterDetailUILogic` | 1,043 | 1,268 | **862** | 900 | ✅ **예산 이하** |
| `ExpeditionDispatchUILogic` | 962 | 1,328 | **957** | 900 | 🟡 develop 이하 (예산 −57 잔존) |

#### 1) `PlayerResourceSupportLogic` — 저장 payload 마이그레이션 분리

`SupportMigrateResourceSchemaVersions` · `SupportMigrateResourceEnergyWallet` ·
`SupportMigrateToCurrent` 223줄을 `PlayerResourceMigrationSupportLogic`(신규, SUPPORT)로 옮겼다.
**실질 책임**: "저장된 payload를 현재 스키마로 다시 쓴다". 외부 호출자는
`PlayerResourceComponent:MigrateToCurrent` 한 곳뿐이었고, 남은 4개 헬퍼
(`SupportEncodePayload` · `SupportIsNonNegativeInteger` · 원장 정규화 2종)는 클래스 경계를 넘는
호출로 바뀌었다.

**부수 효과 — `DEPENDENCY_SCC` 1건이 사라졌다.**
`CommerceEntitlementDomainLogic → PlayerResourceSupportLogic → SeasonPassEntitlementLogic →
SeasonRewardDomainLogic` 순환이 **마이그레이션 코드를 지나가고 있었다**(§9.6.1이 "기계적 절단
불가, 설계 결정 필요"로 남긴 4건 중 하나). 예산 분해가 순환을 끊은 것이므로, 남은 3건도
분해 과정에서 같은 방식으로 풀릴 수 있다.

#### 2) `PlayerRunStateComponent` — 클라이언트 투영 분리 (self 주입 3개 제거)

투영 블록 402줄(`IsPrivateClientField` · `CopyClientSafe` · `ProjectClient*` · 노드 가시성 판정)은
**payload의 순수 함수**였다(실측: `self.<property>` 접근 0건). `PlayerRunStateClientProjectionSupportLogic`
(신규, SUPPORT)로 옮겼고, 여기에 `ManualExplorationProjectionPolicyLogic`이 갖고 있던 투영 규칙
8개(추적 정보·발견 노드·방문/가시 노드 집합·인접·라이벌 마커·파티 HUD 2종)를 **함께** 모았다.

그 결과:

- 정책의 **projector 파라미터 3개가 전부 사라졌다** — `any projector` 1개(**self 주입**),
  `PlayerRunStateComponent projector` 2개. 정책은 이제 지원 클래스를 직접 부른다.
- 지원 클래스에 있던 **정책으로 되돌아가는 6개 pass-through 껍데기를 삭제**했다(§3.2가 금지한 형태).
- 방향이 **정책 → 지원 한 방향**이 됐다. 중간에 `MUTUAL_DEPENDENCY` 1건이 생겼다가(지원↔정책)
  위 정리로 **mutual 0** 복귀. 정책은 487 → 331줄.

##### ⚠ 이 영역에서 확인한 게이트 사실 2가지

- **`selfInjectionParam` / `selfInjectionWrite`는 `any` 타입 파라미터만 센다**
  (`audit_mlua_extract.cjs`의 `countSelfInjectionParam`은 `param.type !== "any"`면 continue).
  따라서 **타입이 있는 `view`/`component` 파라미터로 넘기는 형태는 게이트가 penalize하지 않는다** —
  UI 2건을 분해할 때 쓸 수 있는 형태다. (`Docs/Operations/Any_Parameter_Migration.md` §4와 일치)
- 반대로 **컴포넌트 상태(`self.PayloadJson` 등)를 만지는 메서드**를 Logic으로 빼면 소유자를
  인자로 넘겨야 하고, 그것이 `any`면 지표가 올라간다. 그래서 `MigrateToCurrent`(89줄,
  `self.PayloadJson` 기록)는 컴포넌트에 남겼다 — 예산은 이미 충족했다.

#### 실측 — 서버측 2건 직후

| 검사 | 결과 |
|---|---|
| `failures` | 125 → **123** (`CLASS_LINE_BUDGET` 2건 소멸: PlayerResourceSupport / PlayerRunStateComponent) |
| `mutual` / `scc` | 0 / **3** (SCC 4 → 3) |
| `selfInjectionParam` | 21 유지 (제거한 `any projector`는 이미 허용목록/미계상분이었다 — 수치는 안 움직였다) |
| `.mlua` / `.codeblock` | 446 → **448 / 448** (신규 2쌍) |
| Play 실측 | `CopyClientSafe`가 `ownerProfileCode`·`settlementId`·`nodeSeed`·중첩 `traceLog`를 제거하고 공개 필드는 유지. `ProjectClientEnvironment`·`IsManualNodeAdjacent` 정상. 정책 경유 `ProjectClientManual`이 parties/nodeStates/environment를 반환(정책 → 지원 사슬 동작). 유일한 Error는 내 합성 픽스처가 HP 레코드를 안 넣어 나온 `MEMBER_HP_PARTY_EMPTY` |

#### 3) `CharacterDetailUILogic` — 성격 표시 + 외형 선택 분리 (1,268 → 862)

두 묶음을 **타입 있는 `CharacterDetailUILogic view` 파라미터**로 넘겨 각각 지원 클래스로 옮겼다.

| 신규 클래스 | 줄 | 옮긴 책임 |
|---|---:|---|
| `CharacterPersonalityDisplaySupportLogic` | 183 | 성격 태그 정규화·표시명·설명·수정치 문구·툴팁 3종 |
| `CharacterAppearanceSelectionSupportLogic` | 247 | 외형 선택/미리보기/적용 흐름 |

`OnBeginPlay` 108줄의 `METHOD_LINE_BUDGET`은 **남겼다** — 바인딩 조회 나열이라 쪼개면
"조회 절반 + 조회 절반"이 되어 경계가 생기지 않는다. 예산 목표(클래스 900)는 이미 충족했다.

#### 4) `ExpeditionDispatchUILogic` — 배경/로스터 렌더 분리 (1,321 → 957)

| 신규·수정 클래스 | 줄 | 옮긴 책임 |
|---|---:|---|
| `ExpeditionDispatchBackgroundSupportLogic` (신규) | 102 | 던전 선택 배경 capture/apply/restore + 콘텐츠 엔티티 해석 |
| `ExpeditionDispatchRosterViewSupportLogic` (신규) | 208 | 로스터·분대 카드 렌더, 아바타 예열, 리사이클 셀 갱신 |
| `ExpeditionDispatchLifecycleSupportLogic` (수정) | 513 | `OnDispatchRequestResult` 본문을 `ApplyDispatchRequestResult`로 인수 |

`Rename`은 view에 남겼다 — `ConnectEvent(ButtonClickEvent, self.Rename)`이 콜백으로 참조한다.

##### ⚠ Play에서 실제로 잡은 회귀 1건 (게이트는 못 잡는다)

1차 Play에서 `[LEA-2011] AttemptToCall : 'RenderSquadRow'은 nil입니다`가 났다.
`ExpeditionDispatchLifecycleSupportLogic:SupportRenderSquadOverview`가 **옮겨간 4개 메서드를 아직
`view:` 로 부르고 있었다**(`UpdateMemberRecycleCell` · `UpdateSquadRowStatus` · `RenderSquadRow` ·
`ApplySquadPreviewAvatars`). `_ExpeditionDispatchRosterViewSupportLogic:…(view, …)` 로 고쳤다.
**교훈: 메서드를 옮길 때 view 자신의 호출부만 고치면 안 된다 — 같은 view를 받아 쓰는 다른 지원
클래스의 `view:` 호출도 전부 따라가야 한다. 정적 게이트는 이걸 실패로 만들지 않는다.**

##### 게이트 경로 갱신

`audit_priority1_adoption.cjs`의 `dispatch-star-1..5`(작성자 명명 `Star1`~`Star5` 계약) 검사 대상을
`ExpeditionDispatchRosterViewSupportLogic.mlua`로 옮기고, 새 파일에도
`forbidSource(/PromotionStar/)`를 걸었다. **계약은 코드가 있는 곳을 따라간다.**

#### 실측 — 단계 25 종료

| 검사 | 결과 |
|---|---|
| `failures` | 125 → **122** (`CLASS_LINE_BUDGET` 3건 소멸: PlayerResourceSupport·PlayerRunStateComponent·CharacterDetailUILogic) |
| `mutual` / `scc` | 0 / 3 |
| `selfInjectionSupportEdges` | **0 유지** (새 메서드에 `Support` 접두어를 쓰지 않았다) |
| `.mlua` / `.codeblock` | 446 → **452 / 452** (신규 6쌍) |
| `audit_priority1_adoption` | `ok: true`, `failures: []` |
| Play 실측 (Dispatch) | 재검증에서 `RenderSquadRow` 에러 소멸. `UI_CONTENT_BACKGROUND_CAPTURED/APPLIED/RESTORED` 정상, `SelectDungeon` → `DUN_LOW_FOREST` 정상 |
| 로스터 아바타 타이밍 | 진입 직후 `rosterCharacters=0`이 관찰됐다. `WarmRosterAvatars`를 다시 부르면 `0 → 12` + `ROSTER_AVATAR_READY count=12`. **회귀가 아니라 스냅샷 도착 타이밍**으로 확정했다(추정으로 넘기지 않고 재호출로 확인) |

#### 잔존 실패 (세탁하지 않고 적는다)

| 실패 | 사실 |
|---|---|
| `CLASS_LINE_BUDGET:ExpeditionDispatchUILogic:957:limit=900` | develop 962 이하 달성. 예산까지 −57 남았다 |
| `CLASS_LINE_BUDGET:PlayerResourceSupportLogic:778:limit=650` | develop 884 이하 달성. 예산까지 −128 남았다 |
| `METHOD_LINE_BUDGET:ExpeditionDispatchLifecycleSupportLogic:ApplyDispatchRequestResult:85` | 해소가 아니라 **이동**이다 (원래 view의 `OnDispatchRequestResult` 95줄) |
| `METHOD_LINE_BUDGET:CharacterDetailUILogic:OnBeginPlay:108` | 위 3)의 이유로 유지 |
| `SupportMigrateToCurrent`의 `METHOD_LINE_BUDGET` | 마찬가지로 새 클래스로 **이동** |

`CLASS_METHOD_BUDGET` 부산물은 아직 6건 그대로다(§3.4).

### 9.15 단계 25 후속 — `UNGUARDED_HOT_PATH_LOG` 45건 가드 삽입 ✅

단계 25와 26 사이에 끼운 작업이다. `log_tier_inventory`가 세는
`unguardedConcatenatingHotPath`(문자열 연결이 들어간 핫패스 `log()` 호출)를 **45 → 0**으로 만들었다.
커밋 `bc6ceea1`, `.mlua` 29개 + 픽스처 1개 = **30 파일 1커밋**.

#### 관용구와 선택 이유

```lua
if not Environment:IsPublishedPlay() then log("DE-XX ..." .. tostring(v)) end
```

**한 줄 로그는 `end`를 같은 줄에 붙였다.** 블록으로 3줄로 펼치는 대안을 기각한 이유는 하나다 —
45건이 흩어져 있는 클래스에는 `ShopUILogic`(990) · `ManualExplorationUILogic`(1,033) ·
`ContentValidatorLogic`(796)처럼 **이미 `CLASS_LINE_BUDGET`을 초과한 파일이 섞여 있다.**
블록 형태면 파일당 최대 +2n줄이 붙어 단계 25가 겨우 내린 예산을 되밀어 올린다.
지금 방식은 **줄 수 증가 0**이고, 실제로 `failures`가 한 건도 움직이지 않았다.

44건은 스크립트로 일괄 래핑하고, 조건이 이미 붙어 있던 1건만 손으로 합쳤다:

```lua
-- LiveOpsEventLogic.mlua
if (isInit or previous ~= nextStatus) and not Environment:IsPublishedPlay() then log("DE-P2 EVENT_STATUS …") end
```

##### ⚠ 한 번 밟은 함정 — 단일 행에서 `end` 접미가 사라진다

첫 시도에서 **단일 행 로그의 `end`가 소실**됐다. 접두(`if not … then`) 치환과 접미(` end`) 치환이
같은 줄을 대상으로 돌면서 뒤쪽이 앞쪽 결과에 덮였다. `git checkout -- RootDesk`로 되돌리고
"시작 줄 == 끝 줄이면 한 번에 감싼다" 분기를 넣어 재적용했다.
**교훈: 줄 범위를 다루는 일괄 편집은 단일 행 케이스를 별도 분기로 두지 않으면 조용히 깨진다.**

#### 구조 검증 — `end` 균형을 전후 비교로 확인했다

전체 `.mlua`를 훑어 `if/then/end` 균형을 세는 스크래치 검사를 **편집 전(`git stash`) / 후** 각각
돌려 불균형 집합을 비교했다. 두 집합이 **완전히 동일**했다(도구 자체의 오탐 36건, 신규 0건).
"오탐이 36건 있으니 통과"가 아니라 **"편집이 새 불균형을 만들지 않았다"**가 판정 근거다.

#### 실측

| 검사 | 결과 |
|---|---|
| `unguardedConcatenatingHotPath` | 45 → **0** |
| `warnings` | 67 → **22** |
| `failures` | **122 유지** (예산 한 건도 안 움직였다 — 줄 수 증가 0의 확인) |
| `mutual` / `scc` | 0 / 3 |
| `.mlua` / `.codeblock` | 452 / 452 유지 (신규 파일 없음) |
| Build 로그 | 신규 Error 0. 581건 전부 기존 nil-주석 계열 Info/Warning |
| Play 실측 | `PROBE guard=false` — 에디터 Play에서 `IsPublishedPlay()`가 false라 가드된 로그가 **그대로 출력**된다(가드 식 자체가 정상 평가되고, 개발 중 관측성은 유지된다는 확인) |
| Play 실측 (UI 4경로) | `Navigate`로 `OPEN_DUNGEON_EXPEDITION` → `OPEN_CHARACTER_META` → `OPEN_SHOP` → `OPEN_MANUAL` 순회. 4건 모두 `DE-UI TRANSITION_DONE` 도달, Error/Warning 0건 |
| 가드 사이트 실제 발화 | `DE-UI BADGE_REFRESH`(NotificationBadge) · `DE-SHOP HEADER/HUD`(ShopUI) · `DE-HUD SESSION_RESET`(PartyStatusHudPresenter) · `DE-MANUAL TRANSIENT_RESET`(ManualExplorationUI) · `DE-PRESENTATION RESOURCE_HUD` · `DE-AUDIO BGM_STATE` — 래핑한 45건 중 6개 클래스의 출력을 로그로 직접 확인했다 |

`OPEN_MANUAL`이 `SHOW_MANUAL_SETTLEMENT` / `layer=BASE screen=RESULT`로 끝난 것은 이전 런의
미정산 결과가 남아 있어서다. 가드와 무관한 기존 동작이다.

#### 픽스처

`tools/msw/fixtures/log_tier_inventory.json`은 `log_tier_inventory.cjs --write`로 재생성했다(손편집
아님). 수치가 이 30개 파일에서 파생되므로 **같은 커밋**에 넣었다 — 쪼개면 중간 커밋에서 게이트가
깨진다.

---

### 9.16 단계 26 — 픽스처 러너 4클래스 분해 ✅

커밋 `43cd2f96`(코드 10파일 1커밋). §6.5 판정(1안)에 따라 전체 스위트 대조를 기다리지 않고 커밋했다.

#### 결과

| 지표 | 전 | 후 |
|---|---|---|
| `TestingFixtureRunnerLogic` 줄 수 | 2,114 | 823 |
| `failures` | 122 | **117** |
| `methodMax` | 605 | **182** |
| `CLASS_LINE_BUDGET:TestingFixtureRunnerLogic` | 실패 | 소멸 |

새 최대 메서드는 `ManualExplorationUIViewBindingLogic:Bind:182`(생성 바인딩)이고 단계 26 완료 조건을
충족한다. 신규 4클래스는 `class_roles.csv`에 `role=FIXTURE, owner=RootDesk/MyDesk/Testing`으로 등록했다.

| 신규 클래스 | 줄 수 | 옮긴 것 |
|---|---|---|
| `AllianceFixtureLogic` | 163 | `RunAllianceOwnershipFixture`(7 Case), `RunSupportAttributionFixture` |
| `CombatFixtureLogic` | 341 | `RunPierceSkillFixture`(5 Case), 효과·스텝·커맨드 픽스처 |
| `ChampionsFixtureLogic` | 174 | `RunChampionsReplayFixture`, `RunChampions6PlayerBenchmark` |
| `ChampionsRevampFixtureLogic` | 733 | 605줄 메서드 → 20 시나리오. 공유 상태는 `table ctx` 파라미터 |

`any` 파라미터를 쓰지 않았다 — 게이트의 `countSelfInjectionParam`은 `any`만 계상하므로 타입 있는
`ctx`는 안전하다(`selfInjParam` 21 무변동). 새 메서드에 `Support` 접두어를 쓰지 않아
`selfInjSupport`도 0을 유지했다.

#### 실측 (Play, `server_main`, `execute_script` → `maker_logs(kind="normal")`)

`refresh_workspace` → Play. build 로그 538건 중 Error 0, 신규 4클래스의 `LIA-1113` 소멸,
`DE-ARCH {ALLIANCE,COMBAT,CHAMPIONS,CHAMPIONS_REVAMP}_FIXTURE_READY` 확인.

| 픽스처 | 실측 | 분해 전 정의 |
|---|---|---|
| `RunAllianceOwnershipFixture` | cases=7 failed=0 (7 Case 전부 `pass=true`) | 7 ✅ |
| `RunSupportAttributionFixture` | cases=1 failed=0 | 1 ✅ |
| `RunPierceSkillFixture` | cases=5 failed=0 (5 Case 전부 `pass=true`) | 5 ✅ |
| `RunChampionsReplayFixture` | cases=1 failed=0 | 1 ✅ |

#### 리뱀프 — 개별 호출로 17/20, 순차 실행 등가성은 미검증

§6.5 지시대로 건너뛰기 임시 코드를 넣지 않고 시나리오를 개별 호출했다. `BuildQueueFixtureContext()`로
`ctx`를 한 번 만들고 원래 순서대로 호출했다.

- 시나리오 1~7 · 9~17 (16개): **cases=35 failed=0**
- 시나리오 20 `VerifyClientViewAndReplayDeletion` 단독: **cases=2 failed=0**
- 합계 **17/20 시나리오 cases=37 failed=0**

**"19/20"이 아니다.** 계획서가 상정한 제외 대상은 1건이었지만 실측에서 `PrepareRound` →
`SimulateSharedChampionshipRound` 경로로 들어가는 시나리오가 3건이었다.

| 미측정 | 사유 |
|---|---|
| 8 `VerifyStrategyLoggingSanitization` | `SHARED_ROUND_STEPS max=576 parties=6`. `STEP_TIMING`이 파티당 ~4.8초 |
| 18 `VerifyPlanFreezeAndFutureRound` | 위 8을 건너뛰면 `userPlan`이 nil이 되어 `[LEA-2007]`로 중단 — **순서 의존이 실제로 존재한다** |
| 19 `VerifyRoundPrepExpiration` | 자체적으로 같은 공유 라운드 경로에 진입. 20초 내 미반환 |

즉 **개별 호출은 순차 실행과 동등하지 않다.** 시나리오 18이 그 반례이고, 미측정 3건의 케이스 수도
알 수 없으므로 리뱀프의 분해 전후 총 케이스 수 일치는 **증명되지 않았다.** 분해가 옮긴 것은 본문이고
호출 순서·`ctx` 전달 순서는 원본과 동일하지만, 그 사실은 정적 대조로만 확인했다.

#### 전체 스위트가 실행 불가라는 사실을 여기서 확정한다

- 행 55~80은 2초에 완주하고 **행 85 `PLUNDER_LARGE`에서 85초 이상 무진행**이다.
- 러너 diff에 `Plunder` 문자열 변경은 0줄 — 이번 분해와 무관한 선재 상태다.
- 따라서 `DE-TEST DOMAIN_FIXTURE_OK cases=/failed=`는 관측 불가. §6.6 [R-5]로 분리했고
  단계 26에서는 손대지 않았다.

#### ⚠ `@Logic` 누락 — 이번 단계에서 실제로 밟은 함정

신규 4파일에 `@Logic` 어노테이션이 없어 런타임에 전부 nil이었고, 나는 이것을 **등록 타이밍 문제로
오진하고 Maker 재시작을 요청했다.** 실제 원인은 `[LEA-3016]` 4건이 정확히 지목하고 있었다.
`extends Logic` 404개 중 400개만 `@Logic`을 갖고 있었다(사용자가 4파일에 1행씩 추가해 404/404).
단계 25에서 신규 6개가 등록된 것도 재시작 때문이 아니라 그 파일들에 `@Logic`이 있었기 때문이다.
`.codeblock`은 UUID·이름 외 전 필드가 동일했으므로 **`.codeblock` 대조만으로는 이 결함이 통과한다.**
재발 방지 규칙은 §6.7 규칙 1·2에 있다.
---

### 9.17 단계 27 — UI 엔티티 예산 (27a·27b 완료, 27c 미착수) 🔶

커밋 `b132fc3f`(HeadquartersUI) · `19653457`(ExpeditionPresentationUI) · `406c1292`(HQ 빌더 동기화).

| 대상 | 전 | 후 | 판정 |
|---|---:|---:|---|
| `HeadquartersUI.ui` | 180 | **172** | `UI_ENTITY_MAX_BUDGET` 소멸 (limit 173) |
| `ExpeditionPresentationUI.ui` | 200 | **146** | `UI_ENTITY_MAX_BUDGET` 소멸 |
| `ManualExplorationUI.ui` | 160 | 160 | **미착수** — `UI_STATIC_SLOT_BUDGET` 잔존 (limit 127) |

`failures` 117 → **115**. `methodMax` 182 유지, `selfInjParam` 21 유지.

#### 관용구 — "1개만 저작하고 런타임 Clone"

이 파일들이 이미 쓰던 패턴(`NodePrefab` / `EdgePrefab` / `RivalPrefab` / `ItemTemplate` / `SpikePanel/Cell1`,
`ExpeditionPresentationSupportLogic`의 `Monster4/5` 지연 Clone)을 반복 슬롯에 확장한 것이다.

- HQ: `Roster1Button` 1개만 남기고 `HeadquartersUILogic:GetChampionsRosterButtons()`가 8개를 Clone.
  좌표는 원본 3×3(x −280/0/280, y −86/−150/−214) 그대로.
- Expedition: `Candidate1`(자녀 5개) 1개만 남기고 `EnsureFormationCandidateSlots()`가 9개를 Clone.
  5열 × 2행이고 **2행만 높이가 188**(1행 198)이라 `RectSize`도 행별로 복원해야 했다.

참조 방식이 달라서 대응도 달랐다. HQ는 **바인딩 프로퍼티**(`ChampionsRoster2~9Button`)여서 프로퍼티·
`ViewBindingLogic` 주입·연결/해제 루프를 함께 고쳤고, Expedition은 **경로 문자열**
(`"Window/RosterArea/Candidate" .. index` → `_EntityService:GetEntityByPath`, 캐시 없음)이어서
이름이 같은 클론이 그대로 해석돼 바인딩 변경이 0건이었다.

#### 실측 (Play, client, `Navigate` → `maker_logs(kind="normal")`)

- `Navigate("OPEN_PRODUCT_HOME")` → `CHK_HQ_ROSTER n=9`, 9슬롯 좌표가 제거 전 `.ui` 값과 동일.
- `Navigate("OPEN_SQUAD_FORMATION")` → `DE-UI TRANSITION_DONE ... screen=SQUAD` 확인 후
  `CHK_CAND 1~10` 전부 `found`, 좌표·`RectSize`·자녀 `Name` 노드 존재가 제거 전과 동일.

#### ⚠ 예산이 1줄만 남은 클래스에 메서드를 넣으면 실패가 이동한다

Clone 로직을 처음 `ExpeditionFormationPresenterLogic`(경로 소유자)에 뒀더니 449 → 469줄이 되어
`CLASS_LINE_BUDGET:...:limit=450` **신규 실패**가 생겼다(`UI_ENTITY` 1건 소멸 + 1건 발생 = failures 무변동).
되돌리고 `ExpeditionPresentationUILogic`(823/900, 여유 77)로 옮겨 해결했다.
**착수 전에 대상 클래스의 남은 여유를 재보라** — 이 프로젝트에는 예산 경계에 1줄 붙은 클래스가 있다.

#### ⚠ `.ui`와 `tools/msw/builders/*`는 이미 어긋나 있었다

`canonical_ui_registry.json`의 `sourceOfTruth`는 `tracked-ui-plus-idempotent-builders`다.
`.ui`만 고치면 캐노니컬 빌더 재실행이 제거한 엔티티를 되살린다.

- `build_headquarters_ui.cjs`는 `for (index = 1..9)`로 명단 버튼을 저작하고 있었다 → **1개만 저작**으로 동기화(`406c1292`). 바인딩 맵 8행도 제거.
- `build_expedition_presentation_ui.cjs`는 **`SquadScreen/Window/RosterArea/Candidate*`를 아예 저작하지 않는다.** 즉 그 서브트리는 빌더 밖에서 추가된 것이고 빌더와 tracked `.ui`가 이미 어긋나 있다. 27b는 빌더 변경이 불필요했다.
- 부수 발견: HQ 빌더의 명단 버튼 `rect_size`는 `[250, 56]`인데 tracked `.ui`는 `[250, 88]`이다. 이 드리프트는 이번 범위에서 손대지 않았다(빌더 재실행이 곧 회귀가 되므로 **캐노니컬 스위트를 돌리지 않았다**).

#### 27c 미착수 — 두 경로 모두 대규모다 (수치 실측)

`ManualExplorationUI.ui`는 160 → **≤127이 필요(−33)**. 번호 형제 프리팹화만으로는 부족하다.

| 후보 | 절감 |
|---|---:|
| `MiniGamePopup/ArrowPanel/Arrow2~6`(+`Head`) | −10 |
| `ActivityRoot/Ore2~3`, `Rival2~3` | −4 |
| `CommandPanel/Action2Button`, `Action2CooldownText` | −2 |
| `HeaderStatus` 칩 3종(각 `Icon`/`Value`) 중 2종 | −6 |
| `AbandonConfirmRoot` ↔ `NodeFunctionChoiceRoot`(구조 동일 7엔티티) 중 1개 | −7 |
| 각 루트의 `Dim` 5개 중 4개 | −4 |
| 합계 | **−33 → 127** |

또는 **`MiniGamePopup` 서브트리(33엔티티)를 별도 `.ui`로 분리** → 160 − 33 = **127**.
분리 시 추가 비용: 새 UIGroup + `canonical_ui_registry.json` `productionUi` 등록 +
`build_manual_exploration_ui.cjs` 수정 + `MiniGamePopup` 이하 **바인딩 프로퍼티 16개** 재주입
(`MiniGameTitle`/`MiningNeedle`/`LockNeedle`/`SpikeDragSurface`/`ArrowPlayer` 등) +
하드코딩 경로 1건(`ManualExplorationMiniGameMotionLogic:59`의 `SpikePanel/Cell` 경로) 수정 +
레이어 순서 재확인.

두 경로 모두 **정확히 127(여유 0)** 에 도달하므로, 어느 쪽을 택하든 여유 확보용으로
`Ore`/`Rival` 프리팹화(−4)를 함께 넣어 123으로 내리는 것을 권한다.

같은 단계에 묶기로 한 `ManualExplorationUILogic` 분해(1,032/900 · 메서드 81/80)는 아직 남아 있다.
반면 **`HeadquartersUILogic` 분해는 불필요하다** — §6.2의 "816줄, 남은 `CLASS_LINE_BUDGET` 36건에 포함"은
낡은 서술이고 실측 815줄 / limit 900으로 현재 실패 목록에 없다.
