# 탈출 포트·보스 협동 세션 전역 틱 리팩터링 계획

> 대상: `run.turn`에 남아 있는 탈출 포트 개방과 보스 협동 세션 타이밍을 `run.elapsedTicks` 기반 던전 전역 시계로 통일한다.  
> 본 문서는 구현 계획서이며, 기존 저장 Run/자동 탐험 스냅샷의 결정론을 깨지 않는 것을 최우선 호환성 원칙으로 한다.

## 0. 현행 구현 확인과 미션 입력 정정

2026-08-18 현재 워크스페이스 소스와 데이터셋을 직접 대조한 결과, 미션 문서의 예시 수치 중 두 항목은 현행과 다르다. 구현은 미션의 예시가 아니라 현재 카탈로그/GDD를 기준으로 계획한다.

| 항목 | 미션 문서 예시 | 실제 현재 값 | 계획 기준 |
|---|---:|---:|---|
| `ExplorationGradeRuleData.portOpenTurn` | 20 / 25 / 30 / 35 | **20 / 22 / 24 / 26** | 새 tick 값으로 교체 |
| `MANUAL_BOSS_SESSION_DURATION_TICKS` | 예: 120 | **10** | **10 유지** |
| `collapseTick` | - | **300 / 330 / 360 / 390** | 포트 tick 밸런스 기준 |
| 폐쇄 경고/불안정 | - | 80 / 40 tick 남음 | 포트 개방과 순서 검증 |

현행 GDD도 포트 개방을 하급/중급/상급/최상급 **20/22/24/26턴**으로 설명하고, 보스 공용 공략은 **던전 전략 맵 10틱**으로 명시한다. 따라서 이번 작업은 단순 필드명 변경이 아니라 다음 두 오류를 동시에 제거하는 시간 모델 정리다.

1. 공용 포트가 파티 행동 횟수(`turn`)에 종속되는 문제.
2. `durationTicks`, `remainingTicks`, `activeTicks`라는 이름과 달리 보스 세션이 실제로는 `run.turn`으로 진행되는 단위 혼용.

또한 이미 폐쇄 시계는 `closureClockVersion=2`, `collapseTick`, `elapsedTicks`로 전환되어 있으나 현재 저장 Run은 동시에 `portOpenTurn`을 가진다. 그러므로 **포트의 clock version을 `closureClockVersion`으로 추론해서는 안 된다.** 별도 `portClockVersion`이 필요하다.

---

## 1. 목표 상태와 불변식

### 1.1 새 Run의 권위 시간축

새 `manual-dungeon-v11-port-boss-ticks` Run에서 시간 의미를 아래처럼 고정한다.

- `run.turn`: 플레이어/파티가 실제로 소비한 **행동 횟수**. 감사 로그, 이벤트 seed 등 행동 순서 의미에만 사용한다.
- `run.elapsedTicks`: 던전 인스턴스의 **전역 전략 틱**. 이동 게이지 충전, 폐쇄, 노드 cooldown, 포트 개방, 보스 협동 세션 지속 시간의 권위 시계다.
- 일반 몬스터/라이벌 전투 내부 combat tick은 기존처럼 별도 시간축이며 던전 전역 tick과 혼합하지 않는다.

### 1.2 포트 불변식

새 v2 포트 시계는 다음을 만족해야 한다.

- 개방 조건: `run.elapsedTicks >= run.environment.portOpenTick`.
- 같은 던전의 모든 파티가 동일한 순간에 같은 포트 개방 상태를 본다.
- 기동력/행동 횟수가 달라도 같은 `elapsedTicks`에서는 개방 여부가 동일하다.
- `portOpenTick`은 Run 생성 시 등급 카탈로그에서 한 번 freeze하고 이후 live catalog 변경에 영향받지 않는다.
- 기존 `portsUsed[nodeId]`의 1회성 사용/비상 탈출 규칙은 그대로 유지한다.
- legacy v1 Run은 `portOpenTurn`을 끝까지 기존 의미로 사용하고 중간 변환하지 않는다.

### 1.3 보스 세션 불변식

새 `bossSession.schemaVersion=2`는 다음을 만족해야 한다.

- 첫 참가 시 `startTick = run.elapsedTicks`.
- `endTick = startTick + durationTicks`.
- 늦은 합류자는 `joinedTick = run.elapsedTicks`를 저장한다.
- `remainingTicks = max(0, endTick - run.elapsedTicks)`는 파생값이다.
- 기여도 참여 시간은 `activeTicks = clamp(endTick - joinedTick, 1, durationTicks)`로 계산한다.
- 늦은 합류가 세션 마감 시각을 연장하지 않는다.
- `elapsedTicks >= endTick`인 순간 세션은 다음 행동을 기다리지 않고 마감된다.
- 폐쇄 tick과 보스 종료 tick이 동일하면 **폐쇄를 먼저 적용**한다. 보스가 아직 살아 있는 상태의 강제 이탈은 기존 규칙대로 기여도 전량 상실이다.
- legacy v1 세션은 기존 `startTurn/endTurn/joinedTurn` 계약을 해당 Run이 종료될 때까지 유지한다. 손실 변환(turn→tick)은 하지 않는다.

---

## 2. 카탈로그·밸런스 설계

### 2.1 `ExplorationGradeRuleData.csv`

`portOpenTurn` 컬럼을 신규 Run용 `portOpenTick`으로 교체한다.

권장값:

| grade | 현재 `portOpenTurn` | 신규 `portOpenTick` | `collapseTick` | 기본 개방 후 탈출 창 |
|---|---:|---:|---:|---:|
| LOWER | 20 | **180** | 300 | 120 tick |
| MIDDLE | 22 | **210** | 330 | 120 tick |
| UPPER | 24 | **240** | 360 | 120 tick |
| HIGHEST | 26 | **270** | 390 | 120 tick |

선정 이유:

1. 미션에서 제안한 하급 기본 180tick을 출발점으로 삼는다.
2. 현재 폐쇄 값 300/330/360/390과 정확히 120tick 간격을 유지해 등급별 탈출 창을 동일하게 만든다.
3. 기본 주간 상태에서 포트는 폐쇄 경고(80tick 남음)보다 40tick 먼저 열린다.
4. 현재 `closureAccelerated`가 폐쇄를 30tick 당기더라도 개방 후 최소 90tick이 남고, 경고 시작보다 10tick 먼저 열린다.
5. 기존 turn 값을 mobility에 따라 기계적으로 tick으로 환산하지 않는다. 그렇게 하면 현재 문제인 파티별 행동 속도 편향을 새 수치에 다시 내장하게 된다.

카탈로그 validator 규칙:

- `portOpenTick`은 0 이상의 정수.
- 등급 순서에 따라 strictly increasing.
- 각 등급에서 `portOpenTick < collapseTick`.
- 현재 주간 가속 규칙까지 적용한 최소 collapse deadline에서도 `portOpenTick < acceleratedCollapseTick`인지 정적 검증한다.
- 120tick 간격 자체는 밸런스 값이므로 parser의 영구 schema invariant로 하드코딩하지 않는다.

### 2.2 `ExplorationNumericRuleData.csv`

신규:

- `MANUAL_DEFAULT_PORT_OPEN_TICK = 180`
  - min 0, max 10000, integerOnly true.
  - maintainer note: `Fallback global elapsed tick for v2 port opening; new runs freeze grade portOpenTick.`

유지/격리:

- `MANUAL_DEFAULT_PORT_OPEN_TURN = 20`은 당장 삭제하지 않는다.
- note를 `Legacy v1 port opening fallback turn; never used by v2 runs.`로 명확히 한다.
- legacy 저장 Run을 더 이상 지원하지 않는 별도 migration 시점에만 제거한다.

보스:

- `MANUAL_BOSS_SESSION_DURATION_TICKS = 10` **값 유지**.
- note를 `Dungeon-global shared boss duration. v2 sessions measure elapsedTicks; v1 sessions retain legacy turn timing only for compatibility.`로 갱신한다.
- `MANUAL_BOSS_SESSION_MAX_PARTIES = 3`, 40/30/30 기여 가중치, 10% 보상 자격 등은 이번 리팩터링에서 변경하지 않는다.

### 2.3 자동 탐험 정책 카탈로그도 함께 정리

현재 자동 탐험은 `AutoExplorationScalarRuleData.csv`의 `DEFAULT_PORT_OPEN_TURN=20`을 별도 fallback으로 참조한다. 수동 카탈로그만 바꾸면 단위 혼용이 남으므로 아래도 같이 수행한다.

- `DEFAULT_PORT_OPEN_TICK = 180` 신규.
- `DEFAULT_PORT_OPEN_TURN = 20`은 legacy v1 전용으로 유지.
- `BOSS_SESSION_DEFAULT_TICKS = 10`, `PROCESSING_BOSS_DEFAULT_TICKS = 10`은 유지.
- `AutoExplorationPolicyScalarSchemaSupportLogic.mlua` required-ID 목록에 tick 상수를 추가하고 legacy turn 상수는 호환 기간 동안 유지한다.

---

## 3. 버전·스키마 설계

### 3.1 Run/version tuple

`RootDesk/MyDesk/Exploration/ExplorationRunVersionLogic.mlua`:

- `RunRuleVersion`: `manual-dungeon-v11-port-boss-ticks`
- `RunRulesVersion`: `RUNTIME_CONTRACT_2.1.0`
- `AutoSnapshotRuleVersion`: `auto-node-simulation-v5`
- graph shape는 변하지 않으므로 `GraphSchemaVersion=7`, `NodeLayoutVersion=2`는 유지.
- `PendingJobSupportLogic`의 `snapshotRuleVersion`은 `auto-snapshot-v4`로 올린다.

버전의 목적은 "새 시간 단위"를 저장 상태/결정론 경계로 명시하는 것이다. 오래된 snapshot을 새 의미로 재해석하지 않는다.

### 3.2 `run.environment` 포트 스키마

신규 v2:

```text
portClockVersion = 2
portOpenTick = <frozen absolute elapsed tick deadline>
portsUsed = { ... }
```

legacy v1:

```text
portClockVersion = 1   # hydrate 시 명시적으로 backfill 가능
portOpenTurn = <existing frozen action deadline>
portsUsed = { ... }
```

중요:

- `closureClockVersion`을 포트 버전으로 재사용하지 않는다. 현재 pre-refactor Run은 `closureClockVersion=2` + `portOpenTurn` 조합이 정상적으로 존재한다.
- v2 Run에 `portOpenTurn`을 새로 생성하지 않는다.
- v1 Run의 `portOpenTurn`을 `portOpenTick`으로 환산하지 않는다.

`ManualExplorationRunEnvironmentSchemaSupportLogic`에 `SupportEnsurePortClockSchema(run)`을 분리한다.

권장 판별 순서:

1. `portClockVersion == 2` 또는 `portOpenTick ~= nil` → v2.
2. `portClockVersion == 1` 또는 `portOpenTurn ~= nil` → v1.
3. 둘 다 없으면 `run.runRuleVersion`/자동 snapshot version을 확인한다.
   - v11/v5 이상: v2 grade/default tick 생성.
   - 알려진 legacy version: v1 `MANUAL_DEFAULT_PORT_OPEN_TURN` fallback.
   - 알 수 없는 future version: 임의 추정하지 말고 recovery-required/fail closed.

### 3.3 서버 공용 포트 시계 helper

중복 비교를 없애기 위해 `ManualExplorationEnvironmentDomainLogic`에 단일 상태 조회를 둔다.

```text
GetPortClockState(run) ->
  {
    clockVersion = 1|2,
    opened = bool,
    remainingTicks = integer,   # v2에서만 의미 있음
    remainingTurns = integer    # v1에서만 의미 있음
  }
```

- v2: `elapsedTicks`와 `portOpenTick`만 비교.
- v1: `turn`과 `portOpenTurn`만 비교.
- Command/Auto/Simulation은 직접 필드 비교하지 않고 이 helper를 사용한다.

### 3.4 `bossSession` 스키마 v2

새 Run:

```text
bossSession = {
  schemaVersion = 2,
  attempt = 1,
  status = "IDLE"|"ENGAGED"|"VICTORY"|"FAILED",
  maxParties = 3,
  durationTicks = 10,
  startTick = <when engaged>,
  endTick = <startTick + durationTicks>,
  participants = {
    [partyId] = {
      partyId = ...,
      joinedTick = ...,
      state = ...,
      ... contribution/combat fields ...
    }
  },
  participantOrder = [...]
}
```

`elapsedTicks`, `remainingTicks`, `activeTicks`는 저장하더라도 cache/감사 편의를 위한 파생값이며 권위 원본은 `startTick/endTick/joinedTick`이다.

legacy v1:

- `schemaVersion=1`, `startTurn/endTurn`, participant `joinedTurn`을 그대로 해석한다.
- 기존 Run의 v1 bossSession을 in-place v2로 바꾸지 않는다. 현재 모든 pre-refactor Run이 초기 bossSession schema v1을 가질 수 있으므로 Run 단위로 grandfather한다.
- v1 Run에서 실패 후 재도전해도 같은 Run 안에서는 v1 timing을 유지한다. 새 Run부터 v2다.
- v1 기여도 참여 시간은 기존 계산을 그대로 유지해 저장된/자동 snapshot의 결정론을 보존한다.

### 3.5 클라이언트 DTO는 최소 공개

서버 저장용 `bossSession.participants` 전체를 클라이언트로 보내지 않는다. `ProjectClientEnvironment`는 UI에 필요한 집계만 공개한다.

권장 DTO:

```text
portClockVersion
portOpenTick          # v2
portOpenTurn          # v1 only

bossSession = {
  schemaVersion,
  status,
  durationTicks,
  remainingTicks,
  participantCount
}
```

- participant metrics, joinedTick 목록, 절대 boss HP는 비공개.
- 기존 `bossHealth.hpPercent`의 `PERCENT_ONLY` 정책 유지.

---

## 4. 전역 tick 진행 경로 정리 — 반드시 함께 해야 하는 핵심 작업

단순히 `endTurn`을 `endTick`으로 바꾸는 것만으로는 정확하지 않다. 현재 `elapsedTicks`를 직접 증가시키는 세 지점은 tick마다 `UpdateClosureClock()`만 호출하고 보스 세션은 행동 후 `UpdateEnvironment()`에서 뒤늦게 갱신한다.

현재 직접 증가 지점:

1. `ManualExplorationRunDomainLogic:PrepareActionGauge()`
2. `ManualExplorationSimulationDomainLogic:SelectNextActingParty()`
3. `ManualExplorationSimulationDomainLogic:SelectNextRivalParty()`

이 상태로 `endTick`만 도입하면 `endTick`을 이미 통과한 뒤 다음 행동/늦은 합류가 한 번 끼어들 수 있다.

### 4.1 단일 `AdvanceDungeonTick` 도입

`ManualExplorationRunDomainLogic`에 한 tick 증가를 담당하는 helper를 추가하고 위 세 곳의 직접 증가 코드를 제거한다.

권장 순서:

1. `run.elapsedTicks += 1`
2. `ManualExplorationEnvironmentDomainLogic:UpdateDungeonGlobalClocks(run)`
   1. `UpdateClosureClock(run)`
   2. timeout이면 즉시 반환
   3. `ManualExplorationBossDomainLogic:AdvanceBossSession(run)`
3. terminal이 아니면 ACTIVE 파티 gauge 충전
   - `bossEngaged == true` 파티는 충전하지 않는다.
   - node-function freeze 파티도 기존처럼 충전하지 않는다.

이로써 GDD의 "보스 교전 중 행동 게이지는 증가하지 않는다"도 실제 global tick 경로에서 보장된다.

### 4.2 `UpdateEnvironment` 순서

`UpdateEnvironment()`는 명령 후 상태 동기화를 위해 보스 세션을 다시 호출해도 되지만 idempotent해야 한다.

권장:

```text
UpdateDungeonGlobalClocks(run)  # closure -> boss
UpdateEarthquake(run)
UpdateFog(run)
Expire traces / hidden boss / collapse ...
```

같은 tick에서 closure와 boss end가 겹치면 closure가 선행한다. 이는 현재 폐쇄가 hard deadline이라는 계약과 "보스 생존 상태 강제 이탈 시 기여도 상실" 규칙을 보존한다.

### 4.3 `RESOLVE_BOSS_TICK` 의미 정리

v2에서는 이 command가 더 이상 `run.turn`을 늘려 세션 시간을 흉내 내면 안 된다.

권장 계약:

- `RESOLVE_BOSS_TICK`는 v2에서 **행동(turn)을 소비하지 않는다**.
- 필요 시 `AdvanceDungeonTick(run)`을 정확히 1회 호출하는 wait/pacing command로 유지한다.
- v2 scheduler가 비보스 파티 행동을 자동 진행할 수 있으면 그 경로에서 자연스럽게 tick이 흐른다.
- 모든 파티가 보스에 묶여 global tick이 정지할 상황에서는 `RESOLVE_BOSS_TICK`가 1 global tick을 진행시켜 deadlock을 방지한다.
- legacy v1 Run은 기존 command/turn semantics를 유지해야 결정론이 변하지 않는다.

---

## 5. 파일별 코드 수정 명세

### 5.1 카탈로그/파서

#### `RootDesk/MyDesk/Data/Catalogs/ExplorationGradeRuleData.csv`
- `portOpenTurn` → `portOpenTick`.
- 180 / 210 / 240 / 270 적용.

#### `RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv`
- `MANUAL_DEFAULT_PORT_OPEN_TICK=180` 추가.
- legacy `MANUAL_DEFAULT_PORT_OPEN_TURN=20` 유지/주석 강화.
- `MANUAL_BOSS_SESSION_DURATION_TICKS=10` 값 유지, note에 v2 elapsed tick 의미 명시.

#### `RootDesk/MyDesk/Data/Catalogs/AutoExplorationScalarRuleData.csv`
- `DEFAULT_PORT_OPEN_TICK=180` 추가.
- `DEFAULT_PORT_OPEN_TURN=20` legacy 유지.
- boss fallback 10tick 유지.

#### `Exploration/Catalog/ExplorationRuleCatalogParseLogic.mlua`
- grade integer field를 `portOpenTick`으로 교체.
- monotonic 검사도 tick 기준.
- `portOpenTick < collapseTick` 검증 추가.

#### `Exploration/Catalog/ExplorationRuleCatalogLoaderSupportLogic.mlua`
- `MANUAL_DEFAULT_PORT_OPEN_TICK` required ID 추가.
- turn ID는 legacy branch가 남아 있는 동안 유지.

#### `Exploration/Auto/Catalog/AutoExplorationPolicyScalarSchemaSupportLogic.mlua`
- `DEFAULT_PORT_OPEN_TICK` required ID 추가.

### 5.2 Rule/Run 초기화

#### `Exploration/Domain/DungeonExplorationRulesLogic.mlua`
- `GetPortOpenTurn(grade)` 신규 경로에서 제거.
- `GetPortOpenTick(grade)` 추가 → `GetGrade(grade).portOpenTick`.
- legacy turn fallback은 grade live catalog가 아니라 저장 `environment.portOpenTurn` 또는 `MANUAL_DEFAULT_PORT_OPEN_TURN`만 사용한다.

#### `Exploration/Domain/ManualExplorationRunDomainLogic.mlua`
- `BuildInitialEnvironmentState()`:
  - `portClockVersion=2`
  - `portOpenTick=MANUAL_DEFAULT_PORT_OPEN_TICK`
  - bossSession schema 2.
- `ConfigureDungeonSession()`:
  - `portOpenTick = GetPortOpenTick(run.dungeonGrade)` freeze.
  - log를 `portTick=`으로 변경.
- `BuildInitialRunState()`의 `elapsedTicks=0` 유지.
- `AdvanceDungeonTick()` helper 도입 및 직접 tick 증가 지점 통합.
- version tuple bump.

#### `Exploration/Domain/ManualExplorationRunEnvironmentSchemaSupportLogic.mlua`
- `SupportEnsurePortClockSchema()` 추가.
- 기존 `if portOpenTurn == nil then grade turn` 로직 제거/legacy 분기화.
- `SupportEnsureRunBossSessionSchema()`는 v1을 v2로 강제 승격하지 않는다.
- v11 Run에 누락 bossSession이 있으면 v2 생성.
- unknown future schema/version은 fail closed.

### 5.3 수동 포트 command

#### `Exploration/Domain/ManualExplorationCommandDomainLogic.mlua`
- `OPEN_REST_PORTS` precondition의 직접 `run.turn` 비교 제거.
- `GetPortClockState(run).opened` 사용.
- `PORT_NOT_OPEN_YET` 오류 코드는 유지해 RPC 계약을 깨지 않는다.
- `OPEN_REST_PORTS`는 기존처럼 추가 행동권을 소비하지 않는다.
- `RESOLVE_BOSS_TICK`는 v2에서 action turn을 증가시키지 않는 별도 pacing 경로로 분리한다.

### 5.4 보스 도메인

#### `Exploration/Domain/ManualExplorationBossDomainLogic.mlua`

`RegisterBossParticipant`:

- v2 첫 참가:
  - `session.startTick = run.elapsedTicks`
  - `session.endTick = startTick + durationTicks`
  - `entry.joinedTick = run.elapsedTicks`
  - `party.bossSessionJoinTick = run.elapsedTicks`(감사/진단용, 필요 시)
- log: `startTick/endTick/joinedTick`.
- 이미 `elapsedTicks >= endTick`이면 참가 등록 전에 `AdvanceBossSession`을 먼저 수행하고 stale join을 거절한다.
- 늦은 합류는 endTick을 절대 재설정하지 않는다.

`ResolveSharedBossSession`:

- v2 로그 `elapsed = run.elapsedTicks - startTick`.
- battle 결과/공유 HP 적용 로직은 변경하지 않는다.

`AdvanceBossSession`:

- v2: `remainingTicks = max(0, endTick - run.elapsedTicks)`.
- `run.elapsedTicks >= endTick`에서 정확히 한 번 finalize.
- v1: 현재 `endTurn - run.turn` branch 유지.

`SupportAggregateBossSessionMetrics`:

- v2 `activeTicks = clamp(endTick - joinedTick, 1, durationTicks)`.
- v1은 기존 `endTurn - joinedTurn` 계산을 그대로 grandfather.
- 계산 후 `entry.activeTicks` 기록은 가능하나 권위 field로 사용하지 않는다.

`ForfeitBossContributionOnExit`:

- 행동 순서 감사용 `withdrawnTurn`은 유지해도 된다.
- 시간 감사가 필요하면 `withdrawnTick=run.elapsedTicks`를 추가한다.
- timing 판단에는 turn을 사용하지 않는다.

### 5.5 global tick scheduler

#### `Exploration/Domain/ManualExplorationRunDomainLogic.mlua`
- `PrepareActionGauge`의 `run.elapsedTicks += 1`을 `AdvanceDungeonTick()`로 교체.
- boss-engaged 파티는 gauge charge 대상에서 제외.

#### `Exploration/Domain/ManualExplorationSimulationDomainLogic.mlua`
- `SelectNextActingParty`, `SelectNextRivalParty` 직접 tick 증가/charge를 helper로 교체.
- boss-engaged 파티를 일반 행동 후보로 취급하지 않는다.
- boss wait 진행이 필요할 때 v2 `RESOLVE_BOSS_TICK`/global tick 경로를 사용한다.
- maxAdvanceSteps guard는 유지해 무한 진행을 막는다.

#### `Exploration/Domain/ManualExplorationEnvironmentDomainLogic.mlua`
- `UpdateDungeonGlobalClocks()` 추가: closure → timeout check → boss session.
- `UpdateEnvironment()`도 같은 precedence를 재사용.

### 5.6 자동 탐험 AI

#### `Exploration/Auto/Domain/AutoExplorationPathfindingLogic.mlua`
- `GetKnownEscapeNodes()`의 `run.turn >= portOpenTurn` 제거.
- server port clock helper를 사용한다.
- `GetBossProximity()`의 live session 잔여량:
  - v2 `max(0, endTick - elapsedTicks)`.
  - v1 snapshot/run은 기존 endTurn branch.
- `safeWindow = remainingClosureTicks >= path.etaTicks + bossRemainingTicks + safetyBuffer`에서 새 v2 값은 전부 동일한 tick 단위가 된다.

#### `Exploration/Auto/Policy/AutoExplorationDecisionLogic.mlua`
다음 port 사용처를 모두 server clock helper로 치환한다.

- `GetBaseNodeValue`
- `GetDirectiveAdjustment`
- `GetSurvivalAdjustment`
- `GetClosurePenalty`
- 그 밖의 `DEFAULT_PORT_OPEN_TURN` 참조

`GetTargetProcessingTicks()`:

- v2 ENGAGED boss는 `endTick - elapsedTicks`.
- 새 Run에서는 turn 값을 tick ETA와 비교하는 코드가 없어야 한다.

#### `Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua`
- 현재 port open 직접 turn 비교 제거.
- 공용 clock helper 사용.
- summary `bossElapsedTicks`는 v2에서 실제 elapsed tick 경과량이 되도록 보장.

### 5.7 frozen snapshot / 자동 job

#### `Exploration/State/PendingJobSupportLogic.mlua`
새 snapshot environment:

```text
schemaVersion = 3
closureClockVersion = 2
portClockVersion = 2
collapseTick = frozenCollapseTick
portOpenTick = GetPortOpenTick(dungeon.grade)
...
```

- `portOpenTurn`을 새 snapshot에 저장하지 않는다.
- snapshot rule/version bump.

#### `Exploration/Domain/ExplorationFrozenLayoutSupportLogic.mlua`
`BuildFrozenInitialEnvironment()`:

- v5/v4-new snapshot: `portClockVersion=2`, `portOpenTick` 보존.
- legacy snapshot에 `portOpenTurn`만 있으면 v1 그대로 보존.
- bossSession schema는 snapshot/run version에 따라 1 또는 2로 초기화.

`ApplyFrozenDispatchMetadata()`:

- `portOpenTick`을 snapshot에서 그대로 복구.
- snapshot이 새 필드를 갖는데 live grade catalog를 다시 읽어 deadline을 바꾸지 않는다.
- legacy snapshot은 `portOpenTurn` 유지.

결정론 규칙:

- 과거 `auto-node-simulation-v4` / old snapshot은 기존 port/boss timing을 재생할 수 있어야 한다.
- 신규 `auto-node-simulation-v5`부터 tick timing을 사용한다.

### 5.8 Champions/테스트/폴링의 누락 사용처

미션에 직접 적히지 않았지만 현재 grep에서 발견된 추가 영향 범위도 함께 수정한다.

#### `RootDesk/MyDesk/Champions/Domain/ChampionsSimulationDomainLogic.mlua`
- frozen `environmentSnapshot.portOpenTurn` → v2 `portClockVersion=2, portOpenTick=GetPortOpenTick(grade)`.

#### `Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua`
- replay fallback environment에 v2 port fields 추가.
- legacy payload는 projected clock version에 따라 그대로 처리.

#### `RootDesk/MyDesk/Testing/TestingFixtureRunnerLogic.mlua`
- 현재 legacy fixture `{ collapseTurn, portOpenTurn=20 }`은 legacy 호환 fixture로 이름/의도를 명확히 유지.
- 별도의 v2 tick fixture 추가.

---

## 6. 클라이언트 projection/UI 명세

### 6.1 `PlayerRunStateComponent:ProjectClientEnvironment`

현재는 `portOpenTurn`만 항상 보충하고 boss session clock은 projection하지 않는다.

변경:

- `portClockVersion` 공개.
- v2는 `portOpenTick`, v1은 `portOpenTurn`만 의미 있게 공개.
- `bossSession`은 집계 DTO만 공개:
  - `schemaVersion`
  - `status`
  - `durationTicks`
  - `remainingTicks`
  - `participantCount`
- server participant metrics/absolute boss HP는 계속 비공개.
- 기존 `bossHealth`/`hiddenBossHealth` PERCENT_ONLY 계약 유지.

### 6.2 `ManualExplorationMapViewPolicyLogic:BuildHeader`

포트:

- v2 `portRemaining = max(0, portOpenTick - manual.elapsedTicks)`.
- v1 `portRemaining = max(0, portOpenTurn - manual.turn)`.
- 표시 단위를 구분한다.
  - v2: `N틱 후 개방` / `Opens in N ticks`
  - v1: legacy `N행동 후` 의미 유지.
- `ui.manual.046`를 무조건 tick 의미로 덮지 않는다. legacy 표현을 위해 별도 tick locale key를 추가하는 것이 안전하다.

보스:

- player party가 `bossEngaged`이고 projected session status가 ENGAGED이면 header에 `보스 공략 · N틱 남음` 표시.
- v1 legacy session은 필요 시 `legacy` 단위 copy 또는 단위 중립 문구로 표시해 tick으로 오인시키지 않는다.

### 6.3 PORT/BOSS 노드 상태 표시

현재 별도의 tooltip 메서드는 없고 `BuildNodeDTOs()` → `ManualExplorationMapPresenterLogic:RenderNodes()`가 `TypeBadge/TypeText`를 렌더링한다. 따라서 "노드 툴팁" 요구는 기존 노드 badge를 확장하는 방향으로 구현한다.

`BuildNodeDTOs()` 신규 DTO 예:

```text
portOpened
portRemaining
portClockUnit = "TICK"|"ACTION"
bossSessionRemainingTicks
statusText
```

표시:

- 방문/현재 PORT: `탈출 포트 · 24틱 후 개방`, `탈출 포트 · 개방`, `탈출 포트 · 사용됨`.
- 인접/현재 BOSS이며 session ENGAGED: HP 퍼센트와 함께 `공략 6틱 남음`.
- fog/intel 범위를 넘는 정보는 새로 노출하지 않는다.

필요하면 `ManualExplorationMapPresenterLogic:RenderNodes()`가 `TypeText`에 두 번째 행 또는 ` · ` 상태문을 붙인다. 신규 UI entity가 필요하다면 UIBuilder를 통해 생성하며 `.ui`를 직접 수동 편집하지 않는다.

### 6.4 localization

`LocaleAdventureData.csv`, `ContentLocaleKeys.csv`:

- `ui.manual.018` 오류 문구를 unit-neutral로 변경:
  - KO: `탈출 포트가 아직 열리지 않았습니다. 개방까지 남은 시간을 확인하세요.`
  - EN: `The escape port is not yet open. Check the remaining time until it opens.`
- v2 tick suffix/보스 countdown용 신규 locale key 추가.
- legacy action suffix는 기존 키를 유지하거나 명확히 분리한다.
- localization audit가 0 missing으로 통과해야 한다.

---

## 7. GDD 최신화 명세

대상: `Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md`

### 7.1 포트 조항

현재 20/22/24/26 **턴**을 언급하는 모든 조항을 전역 **tick** 기준으로 바꾼다.

주요 위치/문맥:

- 휴식 후 포트 사용 조건.
- 탈출 수단 표의 개방 조건.
- 휴식 노드 탈출 포트 상세.
- 감각 기반 포트 탐지의 "개방까지 남은 턴".
- 포트 로그 예시.
- 자동/수동 공통 규칙 요약.

신규 기획 문구 핵심:

- 하급 180 / 중급 210 / 상급 240 / 최상급 270 **던전 전역 tick**에 개방.
- 파티 행동 수/기동력과 무관하게 같은 던전 인스턴스의 모든 파티에 동시에 개방.
- 한 번 사용된 포트가 닫히는 경쟁 규칙 및 비상 탈출은 기존과 동일.

로그 예시는 `180틱: 하급 던전 ... 개방` 식으로 교체한다.

### 7.2 보스 조항

현행 GDD의 "보스전 10틱" 자체는 이미 맞으므로 120으로 바꾸지 않는다.

추가로 구현 계약을 명확히 적는다.

- 첫 참가 시점의 global dungeon tick이 session start.
- 종료 deadline은 `start + 10tick`이며 late join으로 리셋되지 않는다.
- late join 기여 시간은 실제 `joinedTick`부터 `endTick`까지의 비율.
- 보스 교전 중 해당 파티 action gauge는 증가하지 않음.
- 다른 파티의 이동/행동 때문에 전역 tick은 계속 흐름.
- closure deadline과 boss end가 같은 tick이면 closure hard deadline을 우선.

`Docs/GDD_Appendices/05_Formulas.md`의 "실제 보스 세션 참여 틱 비율" 문구는 이미 목표 모델과 맞으므로, 코드와 불일치가 없는지 검증만 한다.

---

## 8. Phase 1~6 구현 순서와 검증 체크리스트

## Phase 1 — 카탈로그, 버전, schema foundation

작업:

- grade `portOpenTick` 180/210/240/270.
- manual/auto default tick 추가.
- parser/loader/schema required ID 갱신.
- run/auto snapshot version bump.
- `portClockVersion` 및 bossSession v2 schema helper 구현.

검증:

- [ ] 모든 grade `portOpenTick` 파싱 성공.
- [ ] 값 strictly increasing.
- [ ] 모든 grade에서 port tick < base/accelerated collapse tick.
- [ ] 새 Run `portClockVersion=2`, legacy Run `portClockVersion=1` 판별.
- [ ] 새 Run bossSession schema 2, old Run schema 1 보존.
- [ ] future unknown schema는 fail closed.

## Phase 2 — 수동 포트 + global tick primitive

작업:

- `AdvanceDungeonTick()` 단일화.
- 3개 직접 `elapsedTicks` 증가 루프 치환.
- tick마다 closure → boss 순서 갱신.
- v2 port command를 `elapsedTicks` 기준으로 전환.
- boss-engaged gauge charge 차단.

검증:

- [ ] LOWER tick179에서 포트 사용 거절.
- [ ] LOWER tick180에서 같은 turn이어도 포트 사용 허용.
- [ ] 서로 다른 mobility/turn을 가진 두 run이 같은 elapsedTick에서 같은 포트 상태.
- [ ] port use 자체는 추가 turn을 소비하지 않음.
- [ ] accelerated closure에서도 port deadline이 freeze되고 유효 escape window 존재.
- [ ] 모든 `elapsedTicks` 증가가 공용 helper를 통과.

## Phase 3 — 보스 session v2

작업:

- startTick/endTick/joinedTick.
- remaining/active tick 계산 전환.
- `RESOLVE_BOSS_TICK` v2 pacing semantics.
- stale late join 차단.
- closure same-tick precedence.

검증:

- [ ] tick100 첫 참가 → endTick110.
- [ ] run.turn을 임의로 바꿔도 endTick/remainingTicks 불변.
- [ ] tick104 late join → activeTicks 6.
- [ ] late join 후 endTick 110 유지.
- [ ] tick109 ENGAGED, tick110에서 다음 행동 전에 finalize.
- [ ] v2 session elapsed가 정확히 10tick.
- [ ] 보스 참가 파티 gauge가 session 중 증가하지 않음.
- [ ] `collapseTick == endTick`이면 closure가 먼저 적용되고 생존 보스 기여도 상실.
- [ ] participantCount/HP reward 기존 결과 규칙 회귀 없음.

## Phase 4 — auto/frozen/Champions

작업:

- Pathfinding/Decision/Simulation port helper 사용.
- boss remaining tick 계산 전환.
- frozen snapshot port tick/version freeze.
- Champions snapshot 전환.

검증:

- [ ] 새 snapshot에는 `portOpenTurn`이 아니라 `portOpenTick` 저장.
- [ ] dispatch 후 live catalog를 바꿔도 snapshot deadline 불변.
- [ ] old snapshot은 기존 turn timing으로 동일 결과 재생.
- [ ] v2 auto AI의 route ETA/boss remaining/closure safe window가 모두 tick 단위.
- [ ] tick179/180 전후 target score와 escape candidate가 기대대로 변경.
- [ ] Champions simulation도 같은 v2 environment contract 사용.

## Phase 5 — projection/UI/localization/GDD

작업:

- client environment DTO.
- header port/boss countdown.
- PORT/BOSS node status text.
- locale keys/audit.
- GDD 10장 갱신.

검증:

- [ ] v2 UI에 `N틱` 표시, legacy UI에 action 단위 오표기 없음.
- [ ] boss countdown 10→0이 server projection과 일치.
- [ ] absolute boss HP/participant metrics leak 없음.
- [ ] PORT 상태가 미발견 fog 정보로 새로 노출되지 않음.
- [ ] localization missing 0.
- [ ] GDD 포트의 `20/22/24/26턴` 표현이 신규 180/210/240/270tick으로 모두 최신화.
- [ ] GDD boss 10tick과 코드 상수 일치.

## Phase 6 — legacy/regression/Maker release gate

정적 검사:

- [ ] 신규 v11/v5 코드 path에서 `run.turn`과 port deadline 직접 비교 0건.
- [ ] v2 boss path에서 `session.endTurn`, `joinedTurn` 계산 0건.
- [ ] 남은 `portOpenTurn/endTurn/joinedTurn` 참조는 명시적 legacy branch/test/GDD 역사 문맥만 허용.
- [ ] `elapsedTicks` 직접 증가 지점은 `AdvanceDungeonTick` 내부 1곳만 존재.

결정론 fixture:

- [ ] v1 port turn19/20 boundary 보존.
- [ ] v1 active boss session endTurn behavior 보존.
- [ ] v2 port tick179/180 boundary.
- [ ] v2 boss 100→110 boundary.
- [ ] v2 late join activeTicks.
- [ ] old auto snapshot golden unchanged.
- [ ] new auto snapshot golden 두 번 동일.

Maker runtime:

- [ ] `Environment/config` CoreVersion 26.7.0.0 확인.
- [ ] refresh/build Error 0.
- [ ] play runtime Error/Warning 0.
- [ ] 수동 LOWER Run에서 `portOpenTick=180`, `collapseTick=300` 로그.
- [ ] boss start/end log가 `duration=10 elapsed=10`.
- [ ] late join log `joinedTick`, `endTick` 불변 확인.
- [ ] 자동 탐험 claim/replay/settlement 정상.
- [ ] stop 후 edit mode 복귀.

권장 positive evidence 로그:

```text
DE-PORT CLOCK version=2 tick=<n> deadline=<portOpenTick> opened=<bool>
DE-BOSS SESSION_START version=2 startTick=<n> endTick=<n+10> duration=10
DE-BOSS JOIN party=<id> joinedTick=<n> endTick=<same>
DE-BOSS SESSION_RESULT winner=<bool> duration=10 elapsed=10
DE-BOSS LEGACY_CLOCK version=1 ...   # legacy fixture only
```

---

## 9. Legacy 호환성 테스트 매트릭스

| 입력 상태 | 포트 처리 | 보스 처리 | 기대 결과 |
|---|---|---|---|
| 새 v11 manual | port v2 tick | bossSession v2 tick | 전부 elapsedTicks |
| pre-v11 manual, `portOpenTurn` 존재 | port v1 turn | bossSession schema1 | 기존 행동 기반 결과 유지 |
| 새 auto v5 snapshot | frozen portOpenTick | v2 boss | 새 결정론 golden |
| old auto v4 snapshot | frozen portOpenTurn | legacy boss timing | 기존 golden 유지 |
| v2 field + legacy field 동시 존재 | 명시 version 우선, 모순 시 validation/error | schemaVersion 우선 | silent 혼합 금지 |
| unknown future version | 추정 금지 | 추정 금지 | recovery required/fail closed |

핵심 원칙: **legacy를 새 단위로 환산하지 않는다.** old run은 old clock, new run은 new clock으로 완주한다.

---

## 10. 현재 확인된 영향 파일 목록

구현 시 최소 아래 파일을 다시 grep/read한 뒤 수정한다.

### Data/catalog

- `RootDesk/MyDesk/Data/Catalogs/ExplorationGradeRuleData.csv`
- `RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv`
- `RootDesk/MyDesk/Data/Catalogs/AutoExplorationScalarRuleData.csv`
- `RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv`
- `RootDesk/MyDesk/Data/Catalogs/ContentLocaleKeys.csv`

### Catalog/version/schema

- `RootDesk/MyDesk/Exploration/Catalog/ExplorationRuleCatalogParseLogic.mlua`
- `RootDesk/MyDesk/Exploration/Catalog/ExplorationRuleCatalogLoaderSupportLogic.mlua`
- `RootDesk/MyDesk/Exploration/Auto/Catalog/AutoExplorationPolicyScalarSchemaSupportLogic.mlua`
- `RootDesk/MyDesk/Exploration/ExplorationRunVersionLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationRunEnvironmentSchemaSupportLogic.mlua`

### Manual/domain/global clock

- `RootDesk/MyDesk/Exploration/Domain/DungeonExplorationRulesLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationRunDomainLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationEnvironmentDomainLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationCommandDomainLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationBossDomainLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationSimulationDomainLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationPartyDomainLogic.mlua` (gauge freeze/clock invariant 검토)

### Auto/frozen/other simulation

- `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationPathfindingLogic.mlua`
- `RootDesk/MyDesk/Exploration/Auto/Policy/AutoExplorationDecisionLogic.mlua`
- `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua`
- `RootDesk/MyDesk/Exploration/State/PendingJobSupportLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ExplorationFrozenLayoutSupportLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsSimulationDomainLogic.mlua`

### Client/presentation/testing/docs

- `RootDesk/MyDesk/Exploration/State/PlayerRunStateComponent.mlua`
- `RootDesk/MyDesk/Exploration/Presentation/ManualExplorationMapViewPolicyLogic.mlua`
- `RootDesk/MyDesk/Exploration/Presentation/ManualExplorationMapPresenterLogic.mlua`
- `RootDesk/MyDesk/Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationActivitySupportLogic.mlua` (unit-neutral error copy 확인)
- `RootDesk/MyDesk/Testing/TestingFixtureRunnerLogic.mlua`
- `Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md`
- `Docs/GDD_Appendices/05_Formulas.md` (기존 참여 tick 공식과 일치 여부 검증만)

---

## 11. 구현 완료 판정 기준

이번 리팩터링의 성공 기준은 단순히 필드명이 `Tick`으로 바뀌는 것이 아니다. 아래가 모두 참이어야 완료다.

1. 새 Run의 포트 개방 여부가 `turn`/mobility와 무관하고 오직 global elapsed tick에 의해 결정된다.
2. 새 보스 세션의 10tick이 실제 dungeon elapsed tick 10이며 행동 10회가 아니다.
3. 세션 마감은 tick boundary에서 즉시 적용되어 마감 이후 late join/action이 끼어들 수 없다.
4. boss-engaged party의 action gauge가 global tick 중 증가하지 않는다.
5. auto AI의 이동 ETA, 폐쇄 잔여량, 포트 상태, boss remaining이 동일한 tick 단위로 계산된다.
6. snapshot은 dispatch 당시 port deadline을 freeze하고 live catalog drift를 받지 않는다.
7. legacy v1 Run/snapshot은 손실 변환 없이 기존 timing으로 완주한다.
8. client는 tick countdown을 정확히 표시하면서 절대 boss HP/비공개 contribution 정보를 노출하지 않는다.
9. GDD의 포트 단위/수치와 코드 카탈로그가 일치하고 boss duration은 10tick으로 일치한다.
10. build/runtime/static/determinism regression gate가 모두 통과한다.

이 기준을 만족한 뒤에만 `portOpenTurn`, `endTurn`, `joinedTurn` legacy 지원 제거를 별도 후속 migration으로 논의한다. 이번 리팩터링에서는 호환성 때문에 즉시 삭제하지 않는다.
