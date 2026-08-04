# 세션 노드 레이아웃 — 후속 결함 수정 계획서 (2026-08-04)

> 이 문서는 **무엇을·왜·어떤 방향으로**만 규정한다. 구현 코드는 포함하지 않는다.
> 선행 문서: [`Session_Node_Layout_Fix_Plan_20260804.md`](Session_Node_Layout_Fix_Plan_20260804.md) (F-1~F-5, 집행 완료).
> 대상: 커밋 `97d5a89` (= 선행 계획서 집행 결과) 이후 잔존 결함.
>
> **이 계획서는 선행 계획서를 폐기하지 않는다.** 선행 F-1~F-5는 모두 이행되었다(§1).
> 본 문서는 (a) 이행 후에도 남은 결함과 (b) 이번 변경이 새로 들여온 결함만 다룬다.

---

## 0. 요약

| # | 항목 | 우선순위 | 성격 |
|---|---|---|---|
| **G-1** | `SupportProcessPendingReplayDeletes` 파라미터 타입 불일치 (`LEA 1103`) | **P0** | 이번 변경 신규 회귀 |
| **G-2** | `AUTO_BASELINE_WARN` 잔존 (`worstRunMs=906`, 임계 240) | P1 | 선행 F-5 목표 미달 |
| **G-3** | 레이아웃 생성 비용의 계측 부재 | P1 | 프로세스 결함 (G-2의 근본 원인) |
| **G-4** | `RequestGetManualReplay` / `LoadManualReplay` 소비처 미배선 | P2 | 의도된 범위 밖 (등록만) |
| **G-5** | 판정 절차 결함 — diff 대조 없는 단면 판정 | P1 | 본 세션에서 실제 오판 2회 발생 |

작업 항목: **G-1 ~ G-5** + **W-1 ~ W-5**(검증).

---

## 1. 선행 계획서 집행 결과 — 재확인

### 1.1 F-5는 이행되었다 (오판 정정)

본 세션 초기에 "F-5 가설이 반증되었다 / C-4를 집행하지 말라"고 판정했으나
**이는 오판이었다.** git 대조 결과 F-5 §6.3의 1번 지시는 정확히 이행되어 있었다.

| 커밋 | `SelectNodeLayoutPorts` 재시작 루프 내부 |
|---|---|
| `6310e2b` (랜덤화 도입) | `local ordered = _AsyncSnapshotLogic:CopyValue(eligibleIds)` — 매 회 전체 복사 |
| `97d5a89` (HEAD) | `for index, nodeId in ipairs(eligibleIds) do ordered[index] = nodeId end` — 루프 밖 배열 재사용 |

셔플 시드 도메인 `"PORT_GREEDY:" .. minimumDistance .. ":" .. restart`도 원문대로 유지되어,
선행 계획서가 "지문·리플레이 호환의 유일한 보증"으로 규정한 조건까지 지켰다.

**따라서 선행 §6.3의 1번은 종결이다.** 본 문서는 그 이후를 다룬다.

### 1.2 이행 후 실측 (Play 모드, seed=11 = worstSeed)

| 구간 | 측정값 | 판정 |
|---|---|---|
| `BuildNodeLayoutDistanceIndex` (BFS) | `distanceIndexMs=0` | 선행 §6.2-**2번은 병목 아님. 착수 불필요** |
| `SelectNodeLayoutPorts` | `portsMs=206`, `states=0`, `attempts=1`, `fallback=false` | 이행 완료분. 백트래킹 미진입 |
| 그래프 규모 | `movable=32`, `portCount=5`, `GRAPH_13_COMPACT` | — |
| 탐색 예산 | `minDist=3`, `restartLimit=64`, `maxStates=200000` | 예산 대비 실사용 0 |

`states=0` / `attempts=1`은 **시드 그리디가 첫 시도에 성공**하여
`SearchNodeLayoutPorts`(완전탐색)에 진입조차 하지 않음을 뜻한다.

### 1.3 게이트 현황 (신규 실패 없음)

| 검증 | 결과 |
|---|---|
| `tools/msw/exploration_node_layout_regression.cjs` | `ok: true`, failures 없음 |
| `tools/msw/audit_release.cjs` | 실패 목록이 선행 계획서 §1.3의 기존 미변경 UI 파일 항목과 **문자열 동일** → 신규 실패 0 |
| 빌드 로그 (`maker_logs kind=build`, 390건) | **Error 1건** = G-1. 그 외 전량 `Info`(LIA 1114/1115) |

## 2. G-1 — `SupportProcessPendingReplayDeletes` 타입 불일치

**우선순위: P0. 유일한 빌드 Error이며 이번 변경이 들여온 회귀.**

### 2.1 실측

```
logType: Error
<MODIssueFormat>LEA&Default&1103&0</MODIssueFormat>
<MODIssueArg>table</MODIssueArg><MODIssueArg>Component</MODIssueArg>
stackTrace: RequestGetRunHistory : methodLineNum 13
```

`maker_logs(kind="build")` 390건 중 `logType="Error"`는 **이 1건뿐**이다.
나머지는 전량 `Info`(LIA 1114/1115) 오탐이다.

### 2.2 원인

호출부 — `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua:174-175`

```
local history = bridge.Entity:GetComponent("script.RunHistoryComponent")   -- 반환: Component
local cleanup = _SettlementRewardSupportLogic:SupportProcessPendingReplayDeletes(bridge.Entity, history)
```

수신부 — `RootDesk/MyDesk/Settlement/SettlementRewardSupportLogic.mlua:357`

```
method table SupportProcessPendingReplayDeletes(Entity owner, table history)
```

`RunHistoryComponent`는 `@Component`(`RootDesk/MyDesk/Replay/State/RunHistoryComponent.mlua:1-2`)다.
**`Component`를 `table` 파라미터에 전달**하므로 `LEA 1103`이 발생한다.

`git diff ee4217f HEAD`로 확인한 결과 해당 6줄은 **이번 커밋에서 새로 추가**되었다.
선행 계획서 F-1~F-5 어디에도 없는 항목이므로 **신규 유입 결함**으로 분류한다.

### 2.3 기각된 가설 (기록 보존)

본 세션에서 처음 제기한 "`bridge.Entity`가 플레이어 엔티티가 아니어서 `nil`이 전달된다"는
가설은 **틀렸다.** 같은 파일 `:169`가 동일한 `bridge.Entity`로 `PlayerDBManagerComponent`를
정상 취득하며, 그 직후 `manager.LoadComplete` 분기가 정상 동작한다. 엔티티는 올바르다.

오판 원인은 §6(G-5)에 기록한다.

### 2.4 수정 방향

- **수신부 선언을 구체 타입으로 맞춘다** — `table history` → `RunHistoryComponent history`.
- 이 프로젝트는 이미 동일 관례를 갖고 있다. `RootDesk/MyDesk/Exploration/State/PlayerRunStateSupportLogic.mlua`의
  `SupportApplyManualCommand`(`:11`) / `SupportStartRun`(`:227`) / `SupportCancelBeforeFirstAction`(`:369`) 등
  **9곳이 `PlayerRunStateComponent`를 파라미터로 직접 선언**한다.
  `ManualExplorationProjectionPolicyLogic.mlua:148,164`도 같다.
- `CLAUDE.md` 실측 근거(유저 `@Component` 파라미터 선언 시 빌드 에러 델타 0)와도 일치한다.
- ⛔ **`any`로 낮추지 않는다.** 관례에 역행하며, `CLAUDE.md`가 `any`를 정당화하는 경우는
  `UserDataSet`(`@Misc`/`---@sealed`) 표면 하나로 한정된다. `RunHistoryComponent`는 유저 `@Component`다.
- 함수 본문 `:359`의 `history == nil` 가드는 **그대로 둔다.** 타입이 맞아도 컴포넌트 미부착
  상황은 여전히 가능하며, `REPLAY_RETENTION_NOT_READY` 반환은 정상 방어다.

### 2.5 부수 확인 필요

`SupportProcessPendingReplayDeletes` 호출처는 현재 **1곳뿐**이다(`Grep` 확인).
`Settlement/SettlementRewardSupportLogic.mlua` 내부의 정산 경로에서도 같은 함수를 쓰는지
재확인하고, 쓰는 경우 그 호출부의 인자 타입도 함께 정합화한다.

## 3. G-2 — `AUTO_BASELINE_WARN` 잔존

**우선순위: P1. 경고만 내며 부팅을 막지 않는다. 정확성·결정론은 정상.**

### 3.1 실측

```
[SERVER] DE-PERF AUTO_BASELINE_WARN samples=12 worstRunMs=906 worstSeed=11
  sumMs=3969 baselineWorstMs=80 warnThresholdMs=240 runOk=true replayMatch=true
```

경로: `TestingFixtureRunnerLogic:RunAutoExplorationPerformanceBaseline`
→ `RunDomainFixtures` → `ProjectReadinessLogic:EnsureReady`

### 3.2 이행 전후 변화

| 시점 | worstRunMs | sumMs |
|---|---|---|
| 선행 계획서 §6.1 (이행 전) | 881~1114 | 4837~5339 |
| 현재 (`97d5a89`, 이행 후) | **906** | **3969** |

`sumMs`는 개선되었으나(4837~5339 → 3969) `worstRunMs`는 범위 내다.
선행 §6.3의 목표(`worstRunMs <= 240`)는 **미달**이다.

### 3.3 선행 계획서가 이 경우를 이미 산정했다

> 선행 §6.3: "2·3번은 1번 처리 후 재산정하고, 여전히 `warnThresholdMs`를 넘으면 착수한다.
> 목표 달성 못 하면 **베이스라인 값을 올리지 말고** 현 수지와 원인을
> `Docs/Architecture_Audit_Report.md`에 기록한다."

단 §1.2 실측에 따라 **2번(`BuildNodeLayoutDistanceIndex`)은 착수 대상에서 제외**한다
(`distanceIndexMs=0`). 남은 후보는 3번과 §3.5다.

### 3.4 상향 금지 재확인

`tools/msw/audit_baseline.json` 또는 `warnThresholdMs`/`baselineWorstMs` 상향으로
경고를 지우는 방식은 **금지**한다. 근거: 선행 계획서 §7-R4,
`Docs/Hardcode_Tuning_Exceptions.md` 명문.

### 3.5 착수 전 필수 산정 — 무엇을 곱하는가

`worstRunMs`는 `_AutoExplorationLogic:Simulate(seed, snapshots, directive)` **1회 전진**이다
(`TestingFixtureRunnerLogic:28-31`). 내부는 효율적으로 다음 두 가지의 합이다.

1. **레이아웃 생성** — `BuildDungeonLayoutSnapshotForSession` → `BuildSessionNodeLayout`
2. **시뮬레이션** — 노드 진행·전통·정산

**어느 쪽이 지배적인지 아직 모른다.** 이것이 G-3이며, 산정 전 착수 금지를 개별
조치보다 우선하는 이유다.

### 3.6 잠재 원인 후보 (미확정 — 단정 금지)

`BuildSessionNodeLayout`(`DungeonExplorationRulesSupportLogic.mlua:502-552`) 본문에서
`SelectNodeLayoutPorts`(206ms)와 distanceIndex(0ms)를 제외한 작업은 다음이다.

| 후보 | 지점 | 성질 |
|---|---|---|
| (a) 그래프 전외 복사 | `:507` `_AsyncSnapshotLogic:CopyValue(graph)` | 1회, 그래프 전잴 |
| (b) 노드별 복사 | `:521` `nodeLayout[nodeId] = CopyValue(node)` | `nodeOrder` 룰플 내 매 노드 |
| (c) 지문 생성 | `:550` `BuildNodeLayoutFingerprint` → `:485-499` | 전 노드 문자열 연산 + `HashV1` |
| (d) 핸들러 검증 | `AutoExplorationSimulationLogic:209-215` | 노드별 `GetEncounter` + `ValidateNodeHandler` |

선행 §6.2-3번(`ValidateSessionNodeLayoutGraph` 매 `Simulate` 전수 재검증)도 여전히
후보다. 단 §1.2에서 단독 실측 시 `validateOk=true`가 지연 없이 나왔으나,
그것만으로 배제하기엔 부충분하다(단발 호출 1회 관찰).

⛔ **본 세션의 `buildMs=14372` 치를 병목 근거로 사용하지 않는다.**
해당 치는 `maker_execute_script` 및 생통 단발 호출로 재엔 스크립트 브리지
오버헤드가 섞여 있어 `RunAutoExplorationPerformanceBaseline` 내부 재기값(906ms)와
**15배 교리되며 직접 바광할 수 없다.**

### 3.7 수정 방향

1. **G-3(구간 계측)을 상향 없이 선행한다.** 기준선은 그대로 둔다.
2. 산정 결과 지배 구간이 (b)/(c)로 특정되면, 해당 구간만 조치한다.
3. 지배 구간이 생성이 아니라 **시뮬레이션**이면, 이번 변경과 무관한
   기존 특성이므로 별건으로 분리하고 본 계획에서는 기록만 한다.
4. 어느 경우든 **결정론 보증 조건을 깨지 않는다** — 셀프 시드 도메인
   `"PORT_GREEDY:" .. minimumDistance .. ":" .. restart`, `"START_ORDER"`, `"ROLE_BUNDLES"`,
   지문 시드 `DUNGEON_NODE_LAYOUT_FINGERPRINT_SEED`는 변경 미대상이다.
   변경이 부득이하면 `NodeLayoutAlgorithmVersion`을 v3으로 상향하고
   `fixtures/exploration_node_layout_expected.json`을 함께 갱슱한다.
5. 목표 미달 시 `Docs/Architecture_Audit_Report.md`에 현 수치·산정 결과·미달 이유를 기록한다.

---

## 4. G-3 — 레이아웃 생성 비용 계측 부재 (프로세스 결함)

**우선순위: P1. G-2의 근본 원인.**

### 4.1 문제

세션별 레이아웃 생성은 이번 변경의 핵심 신기생 부하이다. 그러나 현재

- 생성 단계별 비용을 남기는 계측 로그가 **없다**
- `SelectNodeLayoutPorts`는 `searchStates`/`attemptCount`/`achievedDistance`/`fallbackUsed`를
  반환하지만, 호출층은 이를 `metadata.restSpacing`에 싱기만 하고 **경고 기준에 쓰지 않는다**
- 때문에 "생성이 느린가, 시뮬레이션이 느린가"를 로그로 답할 수 없다

### 4.2 이 부재가 실제로 오판을 만들었다

선행 계획서 §6.2는 병목 1순위를 "재시작 룰플 안쓽 깊은 복사 — 우약 3 × 64 = 192회"로
단정했다. 실제 실측은 `attempts=1`, `states=0` — **재시작이 1회로 끝나며 192회는
발생하지 않는다.** 가설의 방향(복사 제거)은 유용했으나 근거로 삼은 횟수는
사실이 아니었다. 계측이 있었다면 이 가정을 직전에 깨버렸을 것이다.

### 4.3 수정 방향

- `RunAutoExplorationPerformanceBaseline`이 보고하는 경고에 **구간 비용을 포함**한다.
  최소한 "레이아웃 생성 ms" vs "전체 ms"가 구분되어야 한다.
  이는 기준선 상향이 아니며 진단 정보 추가다.
- 계측은 **생산 경로에 상주 로그를 남기는 방식을 피한다.** 경고 초과 시에만
  상세 비용을 담는 방식이 `Docs/Architecture_Guide.md`의 로그 정책과 충돌하지 않는다.
- **`methodLineBudgetFailThreshold=80`을 넘기지 않는다.**
  `RunAutoExplorationPerformanceBaseline`은 현재 `:11-64`(약 54줄)이다. 여유가 있으나
  비용 집계를 모두 다 집어넣으면 위험하다. 필요시 `Support*` 보조 메서드로 분리한다
  (`TestingFixtureRunnerLogic`는 role=FIXTURE, 상한 900줄/60서드, 현재 896줄/31서드 —
  **줄 상한에 4줄만 남았으니 이 파일에 새 본문을 늘리기 전 반드시 잔여를 재확인한다**).
- 계측 자체는 결정론에 영향을 주지 않아야 한다 — 시드 소모나 난수 호출을 추가하지 않는다.

## 5. G-4 — 리플레이 조회 경로 미배선

**우선순위: P2. 결함이 아니라 미완성 표면이다. 이번에 배선하지 않는다.**

### 5.1 현황

이번 변경은 리플레이 조회 경로를 신설했다.

- `GameRequestBridgeExplorationLogic:RequestGetManualReplay` (신규, `:209-221`)
- `ExplorationSettlementApplicationLogic:LoadManualReplay`
- 짝을 이루는 `SaveManualReplayArchive` / `ValidateManualReplayArchive`

생성·저장·검증·조회 API는 완성되었으나 **클라이언트 소모처가 없다.**

### 5.2 이는 의도된 결정이다

선행 계획서 결정 R6: "`RequestGetManualReplay` / `LoadManualReplay` 소모처는 만들지 않는다 —
요잭 범위 밖, `Docs/Architecture_Audit_Report.md`에 '소모처 미배선 표면'으로 듁록만".

### 5.3 수정 방향

- **새 UI나 프리젠티를 만들지 않는다.**
- `Docs/Architecture_Audit_Report.md`에 등록한다. 등록 내용은 다음을 포함한다.
  - 표면 이름과 진입점(`RequestGetManualReplay`)
  - 미배선 상태임을 명시하고, 그것이 **의도적**이라는 사실
  - 배선 시 필요한 전제(어떤 화면이 어떤 payload로 호출하는가)
- 향후 배선 시에는 `CLAUDE.md`의 런타임 UI 검증 원칙을 따른다 —
  뷰 `Open()` 직접 호출 금지, `_UIScreenStateLogic:Navigate` 경로만 사용.

---

## 6. G-5 — 판정 절차 결함 (본 세션 오판 2회)

**우선순위: P1. 코드 결함이 아니라 진단 절차 결함이나, 재발 시 보고 전제를 오염한다.**

### 6.1 발생한 오판

| # | 오판 | 사실 | 원인 |
|---|---|---|---|
| 1 | "`bridge.Entity`가 플레이어 엔티티가 아니어서 `nil` 전달" | 엔티티는 정상. 진짜 원인은 `Component`→`table` 타입 불일치 | 호출부 1행만 보고 수신부 시그니처를 안 읽었다 |
| 2 | "선행 F-5 가설이 반증되었다 / C-4 집행 금지" | F-5는 이밌 이행됨. 206ms는 수정 **결과** | HEAD 단면만 보고 `6310e2b`와 diff 대조하지 않았다 |

둘 다 "현재 파일에 X가 없다" → "그러니 Y다"로 넘어간 **단면 판정**이다.

### 6.2 수정 방향 — 진단 절차 원칙

본 계획서 집행과 이후 진단에 다음을 강제한다.

- **D1. "이번에 생겼다"는 주장은 diff로만 한다.**
  `git diff <기준커밋> HEAD -- <파일>`로 해당 줄이 실제 새 줄임을 보이기 전엔
  "신규/회귀"로 분류하지 않는다.
- **D2. "이번에 수정되지 않았다"는 주장도 diff로만 한다.**
  특훈 2가 이것이다. 계획서 항목을 "미이행/반증"으로 판정하려면
  **수정 전 커밋과 대조**해야 한다. HEAD만 보면 "이미 고칠진 상태"와
  "원래 없던 상태"를 구분할 수 없다.
- **D3. 함수 경계를 넘는 타입 진단은 양쪽을 다 읽는다.**
  호출부와 수신부 시그니처를 한 번에 생기게 하여 `Grep`한다.
- **D4. 계획서 인용 시 자기정정 절을 갖이 확인한다.**
  `CLAUDE.md`가 이미 명문한 사례(§24 → §24.1)가 있다. 상단 요약과 본문 자기정정이
  어긋나는 본 프로젝트 별로 흔하다.
- **D5. `execute_script`로 잰 시간을 런타임 내부 시간과 동일시하지 않는다.**
  브리지 오버헤드가 섞인다(§3.6). 바꿔가 필요하면 상주 경로에서 동일한 방식으로 재긴다.
- **D6. 로그 미도달을 실패로 단정하지 않는다.**
  본 세션에서 `PERFCHK STEP2`가 안 보여 "중단"으로 판정했으나 사실은 14초 지여이었다.
  장시간 구간을 계측할 때는 생성 진입·이탈 로그를 짝으로 남긴다.

## 7. 집행 단위 — 커밋 분할

| 커물 | 범위 | 게이트 조건 |
|---|---|---|
| **H-1** | G-1 (타입 불일치) | `maker_logs(kind="build")` Error 0건 |
| **H-2** | G-3 (구간 계측 추가) | 계측 로그가 구간 비용을 보이고, `replayMatch=true` 유지 |
| **H-3** | G-2 (산정 결과에 기반한 조치 또는 기록) | `worstRunMs` 재산정치 기록 |
| **H-4** | G-4 (감사 보고서 등록) | 문서만 변경 |

⚠️ **H-1을 단독 커밋한다.** G-2/G-3과 섞으면 "Error가 사라진 이유"가 모토해진다.

---

## 8. 검증 (W-1 ~ W-5)

### W-1. 빌드 Error 0건

`maker_refresh_workspace` → `maker_logs(kind="build")`.
**`logType=="Error"` 개수를 산다.** 현재 기준은 1건(G-1)이므로 목표는 0건이다.

⛔ `count` 토털(390)을 지표로 쓰지 않는다. 대부분이 `Info` 오탐이라 충감된다.

### W-2. 레이아웃 회귀 하네스

```
node tools/msw/exploration_node_layout_regression.cjs
```

`ok: true` · failures 없음. 지문·시드 도메인을 건드렸다면 이 하네스가 먼저 깨진다.

### W-3. 릴리스 게이트 — 신규 실패 0

```
node tools/msw/audit_release.cjs
```

상향 금지. 실패 목록을 선행 계획서 §1.3 목록과 **문자열 대조**한다.
기존 미변경 UI 파일(`ManualExplorationUILogic`, `ExpeditionMaintenanceInteractionSupportLogic`,
`UIScreenCoordinatorLogic`, `ExpeditionReplay*Presenter`) 항목 이상이 뒤지 않았는지 확인한다.

### W-4. 런타임 부팅 + 성능 재측정

1. `maker_clear_logs()` — **필수.** 부팅 로그가 500건 이상이라 계측이 묻힌다.
2. `maker_play()`
3. `maker_logs(kind="normal")`에서 다음을 확인한다.
   - `PROJECT_READY` 도달 (`PROJECT_NOT_READY` / `CATALOG_NOT_READY` 부재)
   - `DE-TEST DOMAIN_FIXTURE_OK cases=<n> failed=0`
   - `DE-PERF AUTO_BASELINE_*` — `runOk=true`, `replayMatch=true` **및 새 구간 비용 필드**

`replayMatch=false`가 나오면 결정론이 깨진 것이다 — 지문 입력을 바꿨는지 재점검한다.

### W-5. 리플레이 조회 경로 미회귀 (G-1 지점)

G-1은 `RequestGetRunHistory` 경로다. 이 경로가 살아 있음을 확인한다.

```lua
_UIScreenStateLogic:Navigate("OPEN_MANUAL", "")
log("CHK layer=" .. tostring(_UIScreenStateLogic.CurrentLayer)
 .. " screen=" .. tostring(_UIScreenStateLogic.CurrentScreen))
```

- `Navigate` 경로만 사용하고 뷰 `Open()`을 직접 호출하지 않는다(`CLAUDE.md`).
- 이어 `maker_logs(kind="normal")`에서 `CHK ...` 증거와 `REPLAY_RETENTION_NOT_READY` 유무를 확인한다.
- 상태는 반드시 `log()` 텍스트로 확인한다. **스크린샷에서 화면 내용을 읽었다고 서술하지 않는다.**

---

## 9. 실행 제약 (필수 준수)

### R1. 상향 금지

`tools/msw/audit_baseline.json`, `baselineWorstMs`, `warnThresholdMs`,
`methodLineBudgetFailThreshold` 상향으로 게이트를 통과시키는 방식을 금지한다.
근거: `Docs/Hardcode_Tuning_Exceptions.md`, 선행 계획서 §7-R4.

### R2. 결정론 보증을 깨지 않는다

다음은 변경 미대상이다.

- 셀프 시드 도메인: `"PORT_GREEDY:" .. minimumDistance .. ":" .. restart`, `"START_ORDER"`, `"ROLE_BUNDLES"`
- 지문 상수 키: `DUNGEON_NODE_LAYOUT_FINGERPRINT_SEED`
- 고정 노드: N20(hidden boss anchor) / N21(boss) / N59(center approach)
- `movable` 판정 집합 (MONSTER/ELITE/FARMING/EVENT/PORT, `hiddenBossAnchor ~= true`, `nodeId ~= "N59"`)

부득이 변경하면 `NodeLayoutAlgorithmVersion`을 v3으로 상향하고
`fixtures/exploration_node_layout_expected.json`을 함께 갱슱한다. 조용한 변경은 금지다.

### R3. 생산 로직을 테스트 편의로 오염하지 않는다

선행 F-1이 부팅을 막은 원인은 **테스트 스텁 1곳**이었다
(`TestingFixtureRunnerLogic:617` run 스텁에 `frozenEncounterLayout` 부재).
반대로, 프로덕션 코드를 테스트가 편하도록 고치는 일도 금지한다.
스텁 보간은 `RunPathfindingRouteFixture`(`:798-809`)의 frozen 3종 주입 선례를 따른다.

### R4. 파일 생산 한도

Studio Write 단일 호출 14336 bytes 제한. 긴 변경은 스샷 Write 후 Edit로 분할한다.

### R5. 서술 및 증거 무결성

- `maker_execute_script`의 `ok`는 "전달됨"이다. **반드시 `maker_logs(kind="normal")`로 확인**한다.
- 확인하지 못한 것은 "확인하지 못했다"고 쓴다. 추로를 사실로 섞지 않는다.
- §6.2의 D1~D6을 적용한다.

---

## 10. 집행 순서

1. **G-1** (H-1) → W-1으로 Error 0 확인 → 커밋
2. **G-3** (H-2) → W-2/W-4 → 구간 비용 수치 확보
3. **G-2** (H-3) → 2번 산정 결과에 기반해 조치 또는 기록 → W-3/W-4
4. **G-4** (H-4) → 감사 보고서 등록
5. 전수 종료 후 본 문서를 완료 표기하고 `Archive/`에 유지한다.

**G-2를 1번으로 올리지 않는다.** 계측(G-3) 없이 성능을 건드리면
선행 계획서 §6.2가 개산을 틀렸던 상황이 그대로 반복된다.

---

## 11. 문서 산출물

| 문서 | 변경 |
|---|---|
| `Docs/Architecture_Audit_Report.md` | G-4 미배선 표면 등록 + G-2 최종 수치·원인 |
| `Docs/Hardcode_Tuning_Exceptions.md` | 상향 없으므로 **변경 없음** |
| 본 문서 | 집행 완료 시 결과 추기 |

정본은 `Docs/`, 완료 계획서는 `Archive/`에 남긴다(프로젝트 관례).

---

## 12. 집행 결과 (완료, 2026-08-04)

- **H-1 / G-1:** 수신부를 `RunHistoryComponent`로 구체화하고 호출부에 `---@type RunHistoryComponent`를 추가했다. Maker Refresh 후 Build Console 388건 중 Error 0. 커밋 `0218cc1`.
- **H-2 / G-3:** fixture 경고에 `worstLayoutMs`와 `layoutSumMs`를 추가해 레이아웃 생성과 전체 실행 시간을 분리했다. 생산 로직 로그·임계값·결정론 상수는 변경하지 않았다. 커밋 `41e56ea`.
- **H-3 / G-2:** 실측은 `worstRunMs=846`, `worstLayoutMs=6`, `sumMs=3962`, `layoutSumMs=43`, `runOk=true`, `replayMatch=true`. 레이아웃 생성은 최악 실행의 약 0.7%, 합계의 약 1.1%로 지배 구간이 아니므로 기존 시뮬레이션 비용 특성으로 감사 보고서에 기록했고 기준선을 올리지 않았다.
- **H-4 / G-4:** `RequestGetManualReplay` 미배선 상태가 의도적임을 명시하고, 미래 배선 화면(`OPEN_MANUAL`)과 요청 payload(`runId`, `requestId`), 응답 `payloadJson` 소비 전제를 등록했다.
- **W-2:** `exploration_node_layout_regression.cjs` → `ok: true`, failures 0.
- **W-3:** `audit_release.cjs`의 실패 배열은 기존 15건과 동일하며 신규 실패 0, `methodLineBudgetOver80=0`.
- **W-4:** `DE-TEST DOMAIN_FIXTURE_OK cases=73 failed=0`, `DE-ARCH PROJECT_READY`, 새 구간 필드와 `runOk=true replayMatch=true` 확인.
- **W-5:** `Navigate("OPEN_MANUAL", "")` 후 `DE-UI OWNER layer=MODAL screen=MANUAL_DUNGEON modalCount=1`, `CHK layer=MODAL screen=MANUAL_DUNGEON`; `ROUTE_UNKNOWN`과 런타임 Error 없음.
