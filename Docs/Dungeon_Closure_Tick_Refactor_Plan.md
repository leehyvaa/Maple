# Dungeon Closure Tick Refactor Plan

## 1. 목적과 결론

이 문서는 수동/자동 던전 탐험의 **확정 타임아웃인 던전 폐쇄(Dungeon Closure)** 를 `run.turn` 기반에서 던전 전역 시계인 `run.elapsedTicks` 기반으로 전환하기 위한 구현 계획이다.

현재 코드는 노드 기능 사용 후 행동 지연, 노드 기능 쿨다운, 지진 복구, 자동 탐험 경로 ETA 등 주요 시간 규칙이 이미 tick을 사용하지만, 폐쇄만 `run.turn` / `collapseTurn`을 사용한다. 그 결과 기동력이 달라도 폐쇄 전 행동 수가 거의 같고, 사냥/채광의 10 tick 행동 지연이 폐쇄 시간에 반영되지 않으며, 자동 탐험에서는 `remainingTurns`를 `etaTicks`와 직접 비교하는 단위 혼용까지 발생한다.

최종 목표는 다음 네 가지다.

1. **새 Run의 폐쇄 권위 시계는 오직 `run.elapsedTicks`다.**
2. `run.turn`은 행동 순번/결정론적 seed/행동 횟수 기록용으로 유지하며 폐쇄 판정에는 사용하지 않는다.
3. 새 폐쇄 필드는 `collapseTick`, `closureWarningTicks`, `closureUnstableTicks`로 통일한다.
4. 기존 저장 Run과 기존 자동 탐험 frozen snapshot은 손실성 환산 없이 legacy turn-clock으로 grandfathering하여 하위 호환을 보장하고, 모든 신규 Run/snapshot부터 tick-clock을 사용한다.

> 용어 주의: 코드의 `collapseActive` / `suddenCollapseTriggered`는 저확률로 이동 목적지를 뒤트는 **던전 붕괴(Dungeon Collapse)** 이며, 이 문서의 `collapseTick`은 확정 타임아웃인 **던전 폐쇄(Dungeon Closure)** 의 마감 tick이다. 새 메서드명과 로그는 가능한 한 `Closure`를 사용하여 두 시스템을 분리한다.

---

## 2. 현재 구조에서 확인된 문제

### 2.1 권위 시계가 둘로 갈라져 있다

- `run.turn`
  - 행동권을 실제로 소비하는 명령 뒤 `+1` 된다.
  - 포트 개방, 행동 순번, 일부 결정론적 seed와 기록에 사용된다.
  - 현재 폐쇄 deadline도 `collapseTurn - run.turn`으로 계산한다.
- `run.elapsedTicks`
  - 행동 게이지 fast-forward 중 1 tick씩 증가한다.
  - 파티 기동력에 따라 행동권 획득 속도를 결정한다.
  - 몬스터/자원 기능 사용 후 10 tick 게이지 동결, 노드 쿨다운 60 tick, 지진 180 tick 복구 등 실제 던전 시간축을 담당한다.

폐쇄만 `turn`에 남아 있기 때문에 `elapsedTicks` 기반 시스템과 체감 시간이 분리된다.

### 2.2 게이지 fast-forward 경계에서 한 행동을 초과 실행할 수 있다

현재 `ManualExplorationCommandDomainLogic:SupportApplyCommandCore()` 흐름은 대략 다음 순서다.

```text
PrepareActionGauge()  -- elapsedTicks가 여러 tick 증가할 수 있음
행동 게이지 차감
commandIndex + 1
run.turn + 1
실제 행동 Execute
UpdateEnvironment()
```

따라서 폐쇄 조건만 `elapsedTicks >= collapseTick`으로 바꾸고 기존 호출 순서를 유지하면, 게이지를 채우는 도중 폐쇄 tick에 도달해도 그 뒤 행동 1회가 실행된 후 TIMEOUT이 적용될 수 있다.

**폐쇄 deadline은 행동 실행 전 hard boundary여야 한다.** `PrepareActionGauge()`/스케줄러가 tick을 증가시키는 즉시 폐쇄 시계를 갱신하고, deadline에 닿으면 행동을 실행하지 않은 채 정산으로 빠져야 한다.

### 2.3 자동 탐험에는 실제 단위 혼용이 있다

`AutoExplorationPathfindingLogic:GetRemainingTurns()`는 현재 `collapseTurn - run.turn`을 반환하지만 다음 값들과 비교/연산된다.

- `targetPath.etaTicks`
- `escapeTicks`
- `CLOSURE_SAFETY_BUFFER_TICKS`
- `FORCED_ESCAPE_BUFFER_TICKS`
- `CLOSURE_PENALTY_PER_TICK`

즉 현재 자동 탐험의 폐쇄 경로 평가식은 turn과 tick을 동일 수치축으로 취급한다. 이번 전환에서 `GetRemainingTurns()`를 `GetRemainingClosureTicks()`로 바꾸면 이 단위 부채를 함께 제거할 수 있다.

### 2.4 확정 폐쇄와 저확률 붕괴가 한 메서드에 섞여 있다

`ManualExplorationEnvironmentDomainLogic:SupportApplyEnvironmentCollapse()`는 현재 다음 두 책임을 동시에 가진다.

1. `ShouldTriggerCollapse(seed, turn, ...)` 기반의 저확률 공간 붕괴 이벤트 활성화
2. `run.turn >= run.environment.collapseTurn` 기반의 확정 던전 폐쇄 TIMEOUT

두 시스템은 GDD상 별개다. 이번 리팩터링에서 확정 폐쇄를 별도 `SupportApplyDungeonClosureTimeout()` 또는 `UpdateClosureClock()` 책임으로 분리하면 `collapseActive`와 `collapseTick`의 혼동을 줄일 수 있다.

---

## 3. 핵심 아키텍처 원칙

### 3.1 `run.turn`의 역할

`run.turn`은 계속 유지한다. 다음 책임은 turn 기반 그대로 둔다.

- 행동 소비 횟수/순번
- 포트 개방 `portOpenTurn`
- 행동 단위 alliance/trace/결정론적 seed 중 기존 설계가 turn을 명시한 항목
- 의사결정 로그와 `commandIndex`
- 저확률 Dungeon Collapse의 기존 seed/turn 결정론이 GDD에 명시된 부분

이번 작업에서 `run.turn`을 일반적인 시간축으로 재정의하지 않는다.

### 3.2 `run.elapsedTicks`의 역할

`run.elapsedTicks`를 다음 규칙의 단일 dungeon-global clock으로 정의한다.

- 행동 게이지 충전
- 노드 기능 사용 후 행동 지연
- 노드 기능 cooldown
- 지진 임시 edge 복구
- 보스 session tick
- **던전 폐쇄 warning / unstable / timeout**
- 자동 탐험 경로 ETA와 폐쇄 안전 여유 비교

유저가 입력하지 않아 시뮬레이션이 진행되지 않는 동안에는 기존 GDD와 동일하게 tick도 진행하지 않는다. 즉 현실 wall-clock timeout으로 바꾸는 작업이 아니다.

### 3.3 신규 환경 스키마

신규 Run은 환경에 다음 값을 freeze한다.

```lua
closureClockVersion = 2,
collapseTick = <grade deadline>,
closureWarningTicks = <warning window>,
closureUnstableTicks = <unstable window>,
closureWarning = false,
unstable = false,
```

권장 의미:

- `collapseTick`: Run 시작 `elapsedTicks=0` 기준 absolute deadline tick
- `closureWarningTicks`: deadline까지 남은 tick이 이 값 이하일 때 warning 진입
- `closureUnstableTicks`: deadline까지 남은 tick이 이 값 이하일 때 unstable 진입

공통 계산은 한 helper로 모은다.

```lua
local nowTick = math.max(0, math.floor(run.elapsedTicks or 0))
local deadline = math.max(0, math.floor(run.environment.collapseTick or 0))
local remainingTicks = math.max(0, deadline - nowTick)
```

동일 공식을 서버 domain, AI, projection/UI가 각자 재구현하지 않도록 서버 측 공용 helper를 두는 것이 좋다.

### 3.4 legacy 저장 Run 호환 전략: 손실성 환산 금지

기존 저장 Run은 `collapseTurn`만 갖고 있다. 이 값을 새 `collapseTick`으로 정확히 환산하는 것은 불가능하다. 과거 Run의 `elapsedTicks`에는 기동력 및 10 tick 노드 활동 지연이 이미 반영될 수 있지만, 기존 폐쇄 정책은 그것을 소비 시간으로 보지 않았기 때문이다.

따라서 다음 grandfathering을 권장한다.

```text
closureClockVersion == 2 또는 collapseTick 존재
  -> TICK 모드
그 외 collapseTurn 존재
  -> LEGACY_TURN 모드
```

LEGACY_TURN 모드에서는 해당 저장 Run이 끝날 때까지만 기존 `collapseTurn`, `closureWarningTurns`, `closureUnstableTurns` 의미를 유지한다. 새 catalog 값을 읽어 임의로 환산하지 않는다.

이 전략의 장점:

- 저장 중인 유저가 패치 직후 즉시 TIMEOUT되는 문제를 막는다.
- live catalog 변경이 in-flight Run의 frozen pacing에 섞이지 않는다.
- 재접속/복구 시 동일 Run이 동일 결과를 낸다.
- 신규 Run은 100% tick-clock이므로 migration 부채가 자연 소멸한다.

추후 운영 지표상 legacy Run이 더 이상 존재하지 않을 때 v1 branch를 제거하는 별도 cleanup을 수행한다.

### 3.5 버전 권장

구현 시 버전 식별자를 명시적으로 올린다.

- `RunRuleVersion`: `manual-dungeon-v11-closure-ticks` 권장
- `RunRulesVersion`: `RUNTIME_CONTRACT_2.1.0` 권장
- `AutoSnapshotRuleVersion`: `auto-node-simulation-v5` 권장
- graph schema는 변경하지 않는다.

기존 `auto-node-simulation-v4` frozen snapshot은 legacy turn-clock으로 재생할 수 있어야 한다.

---

## 4. 권장 밸런스

### 4.1 등급별 `collapseTick`

1차 권장값:

| Grade | 현재 `collapseTurn` | 권장 `collapseTick` | Mobility 10: 무지연 행동 상한 | Mobility 12: 무지연 행동 상한 | Mobility 14: 무지연 행동 상한 |
|---|---:|---:|---:|---:|---:|
| LOWER | 180 | **300** | 약 30 | 약 36 | 약 42 |
| MIDDLE | 195 | **330** | 약 33 | 약 40 | 약 47 |
| UPPER | 210 | **360** | 약 36 | 약 44 | 약 51 |
| HIGHEST | 225 | **390** | 약 39 | 약 47 | 약 55 |

계산 전제:

- 시작 action gauge는 현재처럼 READY 상태다.
- 노드 기능 지연, 전투/채광 지연, 혼잡/대기 등은 제외한 이론 상한이다.
- 실제 Run에서는 몬스터/자원 기능 사용 뒤 10 tick 동결이 deadline을 소비하므로 실제 행동 수는 표보다 줄어든다.

이 값이 적합한 이유:

1. 현재 일반적인 20~40 행동 규모에서도 LOWER의 warning/closure를 실제로 볼 수 있다.
2. Mobility 10과 14가 동일 deadline 안에서 다른 행동 횟수를 얻어 기동력의 의미가 살아난다.
3. 등급마다 30 tick씩 여유가 늘어 규칙이 단순하고 telemetry 조정이 쉽다.
4. 사냥/채광 지연이 실제 탐험 시간 비용으로 작동한다.

이 수치는 1차 baseline이며, 출시 후 `elapsedTicks at exit`, `remainingTicks at voluntary escape`, `timeout rate`, mobility band별 action count를 기준으로 재조정한다.

### 4.2 warning / unstable window

권장값:

- `MANUAL_CLOSURE_WARNING_TICKS = 80`
- `MANUAL_CLOSURE_UNSTABLE_TICKS = 40`

무지연 기준으로 warning 80 tick은 대략 다음 행동 기회를 남긴다.

| Mobility | 80 tick | 40 tick |
|---:|---:|---:|
| 10 | 약 8 행동 | 약 4 행동 |
| 12 | 약 9~10 행동 | 약 4~5 행동 |
| 14 | 약 11 행동 | 약 5~6 행동 |

따라서 기존 GDD의 "대략 10행동 전 경고 / 5행동 전 불안정" 의도를 mobility 10~14 범위에서 더 자연스럽게 보존한다.

### 4.3 accelerated closure

현재 manual/auto에 각각 중복된 turn 상수가 있다.

- `MANUAL_COLLAPSE_ACCELERATED_MIN_TURN`
- `MANUAL_COLLAPSE_ACCELERATED_TURN_REDUCTION`
- `COLLAPSE_MIN_TURN`
- `COLLAPSE_ACCELERATION_TURNS`

1차 리팩터링에서는 구조 변경을 최소화해 양쪽을 tick 이름으로 바꾸되 값은 동일 의미로 맞춘다.

권장 초기값:

- `MANUAL_COLLAPSE_ACCELERATED_MIN_TICK = 120`
- `MANUAL_COLLAPSE_ACCELERATED_TICK_REDUCTION = 30`
- `COLLAPSE_MIN_TICK = 120`
- `COLLAPSE_ACCELERATION_TICKS = 30`

30 tick 감소는 현재 등급 간 deadline 간격 하나와 같아 설명하기 쉽다. `120` minimum은 현재 80 tick warning window보다 충분히 크며 비정상 catalog 값에 대한 방어선 역할을 한다.

장기적으로는 이 두 duplicate rule을 exploration domain catalog 하나로 합치는 것이 더 좋지만, 이번 clock migration과 동시에 정책 ownership까지 크게 바꾸면 검증 범위가 불필요하게 넓어진다.

### 4.4 unstable 이동 비용 API

현재 `DungeonExplorationRulesLogic:GetMoveSupplyCost(..., remainingTurns)`가 `UNSTABLE_REMAINING_TURNS_MAX`를 내부에서 다시 판정한다. 이 방식은 frozen window와 live catalog를 섞을 수 있다.

권장 변경:

```lua
GetMoveSupplyCost(table snapshots, string themeId, boolean unstable)
```

호출자는 이미 authoritative `run.environment.unstable`을 넘긴다. 이렇게 하면 이동 비용 계산기가 closure 단위를 알 필요가 없다.

그 후 `UNSTABLE_REMAINING_TURNS_MAX`는 제거하거나 legacy 전용으로 제한한다. 만약 시그니처 변경 범위를 줄이려면 차선책으로 `remainingClosureTicks`를 받고 `UNSTABLE_REMAINING_TICKS_MAX=40`으로 이름/값을 바꿀 수 있으나, boolean 전달이 더 안전하다.

---

## 5. 카탈로그 수정 계획

### 5.1 `RootDesk/MyDesk/Data/Catalogs/ExplorationGradeRuleData.csv`

변경:

```diff
-gradeId,...,portOpenTurn,collapseTurn,...
+gradeId,...,portOpenTurn,collapseTick,...

-LOWER,...,20,180,...
-MIDDLE,...,22,195,...
-UPPER,...,24,210,...
-HIGHEST,...,26,225,...
+LOWER,...,20,300,...
+MIDDLE,...,22,330,...
+UPPER,...,24,360,...
+HIGHEST,...,26,390,...
```

`ExplorationRuleCatalogParseLogic:SupportParseGradeEntries()`의 required integer field와 grade monotonic validation도 `collapseTick`으로 바꾼다.

### 5.2 `RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv`

변경/추가 권장:

```text
MANUAL_CLOSURE_WARNING_TICKS,80,...
MANUAL_CLOSURE_UNSTABLE_TICKS,40,...
MANUAL_COLLAPSE_ACCELERATED_MIN_TICK,120,...
MANUAL_COLLAPSE_ACCELERATED_TICK_REDUCTION,30,...
```

기존 turn 이름은 신규 Run 코드에서 읽지 않는다. legacy Run은 값 자체가 환경에 frozen되어 있어야 하며, 없는 legacy field를 live catalog로 채우는 경우에만 이전 turn 상수의 호환 처리를 명시적으로 둔다.

`UNSTABLE_REMAINING_TURNS_MAX`는 §4.4 선택에 따라 제거 또는 `_TICKS_MAX`로 바꾼다.

### 5.3 `RootDesk/MyDesk/Data/Catalogs/AutoExplorationScalarRuleData.csv`

다음 rename을 권장한다.

```diff
-RISK_CLOSURE_REMAINING_MAX,15,...,Turns threshold for closure risk
+RISK_CLOSURE_REMAINING_TICKS_MAX,40,...,Remaining ticks threshold for closure risk

-COLLAPSE_MIN_TURN,30,...
-COLLAPSE_ACCELERATION_TURNS,15,...
+COLLAPSE_MIN_TICK,120,...
+COLLAPSE_ACCELERATION_TICKS,30,...
```

이미 tick 단위인 다음 항목은 단위를 유지한다.

- `CLOSURE_ESCAPE_FALLBACK_DEFAULT_TICKS`
- `CLOSURE_SAFETY_BUFFER_TICKS`
- `CLOSURE_PENALTY_PER_TICK`
- `FORCED_ESCAPE_BUFFER_TICKS`

이번 의미 전환에서는 이 값들의 숫자를 먼저 유지하고, AI timeout/escape telemetry를 본 뒤 별도 tuning한다.

`AutoExplorationPolicyScalarSchemaSupportLogic`의 required ID 목록도 rename에 맞춘다.

### 5.4 `RootDesk/MyDesk/Data/Catalogs/AutoExplorationBandRuleData.csv`

현재 `CLOSURE_TIME_FACTOR_10` band 15/30은 사실상 remaining turn 구간이다. warning/unstable tick 창에 맞춘다.

권장:

```text
CLOSURE_TIME_FACTOR_10,1,40,25,Critical closure multiplier,true
CLOSURE_TIME_FACTOR_10,2,80,15,Warning closure multiplier,true
CLOSURE_TIME_FACTOR_10,3,2147483647,10,Normal closure multiplier,true
```

`ResolveBand()` 호출 변수도 `remainingClosureTicks`로 바꿔 단위를 이름에 드러낸다.

### 5.5 `RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv`

헤더의 폐쇄 잔여값에만 쓰이는 `ui.manual.038`은 현재 `행동 / Action`이다. 사용처가 `ManualExplorationMapViewPolicyLogic:BuildHeader()` 하나뿐임을 확인했으므로 tick 단위로 바꾼다.

```text
ui.manual.038 -> ko: "틱", en: " ticks"
```

`ui.manual.037`은 현재 행동 횟수 `manual.turn`을 표시하므로 그대로 둔다.

warning popup `ui.manual.167` 권장 문구:

- ko: `던전 폐쇄가 임박했습니다. 남은 폐쇄 틱을 확인하고 즉시 탈출 경로를 확보하세요.`
- en: `Dungeon closure is imminent. Check the remaining closure ticks and secure an escape route now.`

`ui.manual.166`은 이미 "제한 시간이 도래"라는 시간 중립 표현이므로 유지 가능하다.

---

## 6. 서버 Domain 수정 계획

### 6.1 `Exploration/Catalog/ExplorationRuleCatalogParseLogic.mlua`

대상:

- `SupportParseGradeEntries()`

수정:

```diff
-local gradeIntegerFields = { "portOpenTurn", "collapseTurn", ... }
+local gradeIntegerFields = { "portOpenTurn", "collapseTick", ... }
```

등급 증가 검증도 `current.collapseTick > previousGrade.collapseTick`으로 변경한다.

catalog parser의 `any` 파라미터는 `UserDataSet` 표면을 받는 기존 계약이므로 이번 작업에서 별도 타입 마이그레이션을 시도하지 않는다.

### 6.2 `Exploration/Domain/DungeonExplorationRulesLogic.mlua`

대상:

- `GetCollapseTurn()`
- `GetMoveSupplyCost()`

신규 API:

```lua
@ExecSpace("ServerOnly")
method integer GetCollapseTick(string grade)
    return _ExplorationRuleCatalogLogic:GetGrade(grade).collapseTick
end
```

`GetCollapseTurn()`은 신규 코드에서 제거한다. legacy save는 catalog가 아니라 저장된 `environment.collapseTurn`을 사용한다.

이동 비용은 권장안대로 unstable boolean을 받는다.

```lua
method integer GetMoveSupplyCost(table snapshots, string themeId, boolean unstable)
    local terrainBase = self:GetTerrainSupplyBase(themeId)
    if unstable then
        terrainBase = _ExplorationRuleCatalogLogic:GetInteger("UNSTABLE_MOVE_SUPPLY_BASE")
    end
    ...
end
```

### 6.3 `Exploration/Domain/ManualExplorationRunDomainLogic.mlua`

대상:

- `BuildInitialEnvironmentState()`
- `ConfigureDungeonSession()`
- `PrepareActionGauge()`
- 관련 log 문구

신규 Run 초기 환경:

```lua
closureClockVersion = 2,
collapseTick = _DungeonExplorationRulesLogic:GetCollapseTick("LOWER"),
closureWarningTicks = _ExplorationRuleCatalogLogic:GetInteger("MANUAL_CLOSURE_WARNING_TICKS"),
closureUnstableTicks = _ExplorationRuleCatalogLogic:GetInteger("MANUAL_CLOSURE_UNSTABLE_TICKS"),
```

`ConfigureDungeonSession()`에서는 grade 값과 weekly mutation 적용 결과를 **Run에 한 번 freeze**한다.

```lua
run.environment.collapseTick = _DungeonExplorationRulesLogic:GetCollapseTick(run.dungeonGrade)
if run.environment.weeklyMutation.closureAccelerated == true then
    run.environment.collapseTick = math.max(
        _ExplorationRuleCatalogLogic:GetInteger("MANUAL_COLLAPSE_ACCELERATED_MIN_TICK"),
        run.environment.collapseTick
            - _ExplorationRuleCatalogLogic:GetInteger("MANUAL_COLLAPSE_ACCELERATED_TICK_REDUCTION"))
end
```

#### `PrepareActionGauge()` 계약 변경

현재 `void` 대신 timeout을 표현할 수 있는 결과를 반환하도록 바꾸는 것이 가장 명시적이다.

예:

```lua
method table PrepareActionGauge(table runIn, table actingPartyIn)
    ...
    while (...) and guard < guardMax do
        guard += 1
        run.elapsedTicks += 1

        _ManualExplorationEnvironmentDomainLogic:UpdateClosureClock(run)
        if run.state == "TIMEOUT" then
            return { ok = false, code = "DUNGEON_TIMEOUT", ready = false }
        end

        -- active/frozen party gauge charge
        ...
    end
    return { ok = actingParty.actionGauge >= gaugeReady, code = "OK", ready = true }
end
```

핵심 보장:

- `elapsedTicks == collapseTick`이 되는 순간 TIMEOUT을 적용한다.
- 그 뒤 요청된 command의 gauge 차감, `commandIndex += 1`, `run.turn += 1`, action execute를 하지 않는다.
- timeout 직전 마지막 유효 행동은 `elapsedTicks < collapseTick`에서만 시작할 수 있다.

### 6.4 `Exploration/Domain/ManualExplorationEnvironmentDomainLogic.mlua`

대상:

- `UpdateEnvironment()`
- `SupportApplyEnvironmentCollapse()`
- 신규 `UpdateClosureClock()` / `SupportApplyDungeonClosureTimeout()`

권장 분리:

```lua
method integer GetRemainingClosureTicks(table run)
    return math.max(0,
        math.floor(run.environment.collapseTick or 0)
        - math.floor(run.elapsedTicks or 0))
end

method void UpdateClosureClock(table run)
    if legacy mode then
        -- grandfathered turn rules
        return self:UpdateLegacyClosureClock(run)
    end

    local remainingTicks = self:GetRemainingClosureTicks(run)
    local warningTicks = run.environment.closureWarningTicks or 0
    local unstableTicks = run.environment.closureUnstableTicks or 0

    if remainingTicks <= warningTicks then
        run.environment.closureWarning = true
    end
    run.environment.unstable = remainingTicks <= unstableTicks

    if (run.elapsedTicks or 0) >= (run.environment.collapseTick or 0) then
        self:SupportApplyDungeonClosureTimeout(run)
    end
end
```

`SupportApplyDungeonClosureTimeout()`에는 현재 TIMEOUT/forced route/boss contribution forfeiture 로직을 그대로 이동한다.

`SupportApplyEnvironmentCollapse()`는 저확률 공간 붕괴만 담당하게 만든다.

`UpdateEnvironment()`는 다음 식으로 단순화한다.

```text
ExpireRivalIntel
UpdateClosureClock
UpdateEarthquake
UpdateFog
AdvanceBossSession
Expire traces
Hidden boss environment
Sudden dungeon collapse event
```

threshold 로그는 매 tick이 아니라 상태 전이 시 한 번만 남긴다.

권장 positive logs:

```text
DE-MANUAL CLOSURE_WARNING tick=<now> remaining=<n> deadline=<collapseTick>
DE-MANUAL CLOSURE_UNSTABLE tick=<now> remaining=<n> deadline=<collapseTick>
DE-MANUAL DUNGEON_CLOSED tick=<now> deadline=<collapseTick> turn=<turn>
DE-MANUAL CLOSURE_GAUGE_CUTOFF party=<id> tick=<now>
```

### 6.5 `Exploration/Domain/ManualExplorationCommandDomainLogic.mlua`

대상:

- `SupportApplyCommandCore()`
- `ApplyMovePartyCommand()`

`PrepareActionGauge()` 직후 결과/`run.state`를 확인한다.

```lua
local prepared = _ManualExplorationRunDomainLogic:PrepareActionGauge(run, party)
if prepared.ok ~= true and run.state == "TIMEOUT" then
    run.stopReason = "SETTLEMENT"
    return { ok = true, code = "OK", run = run, stopReason = "SETTLEMENT" }
end
```

이 경로에서는 **행동을 소비하지 않는다.**

이동 비용은 `remainingTurns` 계산을 제거한다.

```diff
-local remainingTurns = math.max(0, ...)
-local moveCost = GetMoveSupplyCost(..., remainingTurns)
+local moveCost = GetMoveSupplyCost(..., run.environment.unstable == true)
```

### 6.6 `Exploration/Domain/ManualExplorationRunEnvironmentSchemaSupportLogic.mlua`

대상:

- `SupportEnsureRunEnvironmentCoreSchema()`
- `SupportEnsureClosurePacingSchema()`

신규 함수 구조 권장:

```text
SupportEnsureClosureClockSchema(run)
  if version==2/collapseTick exists:
      normalize tick fields only
  elseif collapseTurn exists:
      mark LEGACY_TURN; preserve frozen turn fields
  else:
      new/invalid pre-config run이면 grade tick 값으로 v2 initialize
```

절대 하지 말아야 할 것:

```text
legacy remainingTurn * 임의의 ticksPerAction
live catalog collapseTick을 old run에 덮어쓰기
elapsedTicks를 0으로 리셋
```

legacy short `collapseTurn < 100`의 10/5 보정은 legacy branch 안에서만 보존한다.

### 6.7 `Exploration/Domain/ManualExplorationSimulationDomainLogic.mlua`

대상:

- `AdvanceUntilStop()`의 `run.turn >= collapseTurn`
- `SelectNextActingParty()` tick fast-forward
- `SelectNextRivalParty()` tick fast-forward

`AdvanceUntilStop()`의 직접 turn timeout 검사는 제거하고 `run.state == "TIMEOUT"`만 신뢰한다.

스케줄러가 자체적으로 `elapsedTicks += 1` 하는 두 메서드에서도 매 tick `UpdateClosureClock(run)`을 호출하고 TIMEOUT이면 즉시 `nil`/terminal 결과로 빠져야 한다. 그렇지 않으면 NPC/auto 스케줄러가 deadline을 넘긴 뒤 다음 actor를 반환할 수 있다.

---

## 7. Frozen snapshot / 자동 탐험 수정 계획

### 7.1 `Exploration/State/PendingJobSupportLogic.mlua`

대상:

- `SupportBuildAutoFrozenSnapshot()`
- auto dispatch의 `frozenCollapseTurn` 계산

신규 snapshot은:

```lua
environmentSnapshot = {
    schemaVersion = 2,
    closureClockVersion = 2,
    collapseTick = frozenCollapseTick,
    closureWarningTicks = 80,
    closureUnstableTicks = 40,
    ...
}
```

`frozenCollapseTick`에는 weekly accelerated closure를 dispatch 시점에 적용하여 이후 live catalog 변경이 replay 결과를 바꾸지 않게 한다.

메서드 파라미터도 `frozenCollapseTurn` -> `frozenCollapseTick`으로 바꾼다.

### 7.2 `Exploration/Domain/ExplorationFrozenLayoutSupportLogic.mlua`

대상:

- `BuildFrozenInitialEnvironment()`
- `ApplyFrozenDispatchMetadata()`

새 snapshot:

- `collapseTick`을 복사
- `closureClockVersion=2`
- warning/unstable tick window 복사

구 snapshot:

- `collapseTurn`만 있으면 `closureClockVersion=1`
- 해당 값 그대로 보존
- auto policy의 새 tick catalog를 사용해 과거 snapshot을 재계산하지 않는다.

이렇게 해야 frozen snapshot이 진짜 frozen 의미를 유지한다.

### 7.3 `Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua`

대상:

- `SimulateWithRoster()`에서 만드는 compatibility frozen snapshot
- `SimulateFrozenSnapshotStep()`
- main simulation loop

새 compatibility snapshot도 `collapseTick`을 기록한다.

`SelectNextActingParty()`가 closure 때문에 actor를 반환하지 못한 경우 단순 `NO_ACTING_PARTY`가 아니라 `run.state == "TIMEOUT"`을 먼저 확인하고 정상 settlement terminal로 해석한다.

### 7.4 `Exploration/Auto/Domain/AutoExplorationPathfindingLogic.mlua`

가장 중요한 rename:

```diff
-method integer GetRemainingTurns(table run)
-    return max(0, collapseTurn - turn)
+method integer GetRemainingClosureTicks(table run)
+    return max(0, collapseTick - elapsedTicks)
```

legacy Run이 auto pathfinding에 들어갈 수 있는 경로가 있다면 helper 내부에서 closure clock version을 분기한다. 신규 auto simulation은 항상 tick mode여야 한다.

다음 변수/파라미터도 이름을 일괄 변경한다.

- `remainingTurns` -> `remainingClosureTicks`
- `GetClosureTimeFactor10(integer remainingTurns)` -> `...remainingClosureTicks`

그 결과 다음 연산은 모두 같은 단위가 된다.

```text
remainingClosureTicks
path.etaTicks
escapeTicks
safetyBufferTicks
forcedEscapeBufferTicks
```

### 7.5 `Exploration/Auto/Policy/AutoExplorationDecisionLogic.mlua`

대상:

- `GetClosurePenalty()`
- `GetForcedSurvivalTarget()`
- closure risk/escape 조건

모든 `_AutoExplorationPathfindingLogic:GetRemainingTurns(run)` 호출을 `GetRemainingClosureTicks(run)`로 변경한다.

이 파일은 이미 경로 처리/escape 처리 값을 ticks로 산출하므로 알고리즘 자체를 바꿀 필요 없이 unit contract를 바로잡는 것이 핵심이다.

---

## 8. 상태 Projection / Client / UI 수정 계획

### 8.1 `Exploration/State/PlayerRunStateComponent.mlua`

`ProjectClientEnvironment()` 신규 projection:

```lua
closureClockVersion = source.closureClockVersion or 1,
collapseTick = source.collapseTick or 0,
closureWarningTicks = source.closureWarningTicks or 0,
closureUnstableTicks = source.closureUnstableTicks or 0,
closureWarning = source.closureWarning == true,
unstable = source.unstable == true,
```

legacy compatibility 기간에는 `collapseTurn`도 v1 Run에만 projection한다.

`BuildManualStateDelta()`는 이미 `elapsedTicks`를 보내므로 유지한다. 필요하면 UI가 delta만으로 closure display를 갱신해야 하는 경로가 있는지 확인 후 `remainingClosureTicks`를 추가하되, authoritative 원본은 `elapsedTicks + collapseTick`이다.

### 8.2 `Exploration/Presentation/ManualExplorationProjectionPolicyLogic.mlua`

현재 이미 `turn`과 `elapsedTicks`를 모두 client manual DTO에 포함한다. 구조 변경은 최소화하고 새 `ProjectClientEnvironment()` field가 누락되지 않는지 fixture로 고정한다.

### 8.3 `Exploration/Presentation/ManualExplorationMapViewPolicyLogic.mlua`

`BuildHeader()`:

```diff
-local remainingTurns = max(0, environment.collapseTurn - manual.turn)
+local remainingClosureTicks = max(0, environment.collapseTick - manual.elapsedTicks)
```

신규 tick Run 표시 예:

```text
... · 행동 17 · 폐쇄 경고 63틱 · ...
```

즉 `manual.turn`은 "현재 몇 번째 행동인가"를 보여주고, 폐쇄 잔여 시간은 별도의 tick 단위로 보여준다.

legacy v1 Run에 대해서만 기존 `remainingTurns + 행동` 표시를 유지한다.

포트 개방은 여전히 `portOpenTurn - manual.turn`이므로 `행동 후` 표기를 유지한다. 폐쇄 tick 전환이 포트 개방 규칙까지 바꾸는 것으로 번지지 않게 한다.

### 8.4 `Exploration/UI/ManualExplorationMapGraphPresenterLogic.mlua`

`SupportPresentClosureWarningPopup()`:

```diff
-local remainingTurns = ...collapseTurn - turn
+local remainingTicks = ...collapseTick - elapsedTicks
```

log:

```text
DE-MANUAL CLOSURE_WARNING_POPUP remainingTicks=<n> collapseTick=<n> runId=<id>
```

기존 one-shot 규칙(`ClosureWarningPopupShown`, runId reset)은 유지한다.

popup 본문은 `ui.manual.167` 새 문구를 사용한다. 숫자를 popup에 직접 포함하려면 현재 `PresentationCopyCatalogLogic:Text()`가 단순 text lookup만 제공하므로 문자열 조합을 하거나 별도 format API를 도입해야 한다. 이번 작업에서는 헤더가 정확한 숫자를 제공하고 popup은 행동 유도 문구로 두는 최소 변경안을 권장한다.

### 8.5 `Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua`

replay fallback environment의 `collapseTurn=0`을 신규 tick schema로 갱신한다.

```lua
closureClockVersion = 2,
collapseTick = 0,
closureWarningTicks = 0,
closureUnstableTicks = 0,
```

legacy replay payload를 읽는 경우에는 기존 `collapseTurn`을 보존하는 분기가 있어야 한다.

### 8.6 `Exploration/State/PlayerRunStateSupportLogic.mlua`

진단 log의 `collapseTurn`을 신규 Run에서는 `collapseTick`/`elapsedTicks`로 바꾼다. legacy Run 로그는 clock version을 같이 남겨 디버깅 시 단위를 구분한다.

---

## 9. 추가 영향 파일

미션의 명시 목록 외에도 현재 `collapseTurn` 직접 사용이 확인된 파일은 아래와 같다. 구현 시 grep 결과가 0 또는 의도된 legacy branch만 남는지 확인한다.

- `Exploration/Domain/ManualExplorationCommandDomainLogic.mlua`
- `Exploration/Domain/ManualExplorationSimulationDomainLogic.mlua`
- `Exploration/Domain/ExplorationFrozenLayoutSupportLogic.mlua`
- `Exploration/State/PendingJobSupportLogic.mlua`
- `Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua`
- `Exploration/State/PlayerRunStateSupportLogic.mlua`
- `Testing/TestingFixtureRunnerLogic.mlua`

또한 `AutoExplorationBandRuleData.csv`, `AutoExplorationScalarRuleData.csv`, `AutoExplorationPolicyScalarSchemaSupportLogic.mlua`도 단위 정합성 때문에 함께 수정해야 한다.

최종 구현 후 검색 기준:

```text
collapseTurn
closureWarningTurns
closureUnstableTurns
GetRemainingTurns
COLLAPSE_MIN_TURN
COLLAPSE_ACCELERATION_TURNS
RISK_CLOSURE_REMAINING_MAX
UNSTABLE_REMAINING_TURNS_MAX
```

각 검색 결과는 **legacy compatibility branch 또는 unrelated turn mechanic만** 남아야 한다.

---

## 10. GDD 수정 계획

대상: `Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md`

### 10.1 §6.7 던전 폐쇄 시스템

기존 "제한 턴" 정의를 dungeon-global elapsed tick으로 교체한다.

권장 서술:

```text
던전 폐쇄는 현실 시간이나 유저 행동 횟수가 아니라 던전 전역 경과 틱(elapsedTicks)으로 계산한다.
행동 게이지 충전과 몬스터/자원 노드 기능 사용 후 행동 지연 동안에도 elapsedTicks가 흐르므로 그 시간은 폐쇄 제한에 포함된다.
유저 입력이 없어 탐험 시뮬레이션 자체가 정지한 동안에는 elapsedTicks도 정지한다.
```

등급 표 추가:

| 등급 | 폐쇄 tick |
|---|---:|
| 하급 | 300 |
| 중급 | 330 |
| 상급 | 360 |
| 최상급 | 390 |

폐쇄 단계 표:

| 시점 | 상태 | 효과 |
|---|---|---|
| `collapseTick - 80` | 던전 폐쇄 경고 | 카운트다운/탈출 권장 |
| `collapseTick - 40` | 던전 불안정화 | 이동 보급 소모 증가 |
| `elapsedTicks >= collapseTick` | 던전 폐쇄 | 남은 팀 전원 강제 리타이어 |

기존 "10턴 전/5턴 전" 문장은 "80틱 전/40틱 전"으로 바꾼다.

### 10.2 §6.11 기동력 시스템

다음 규칙을 명시적으로 추가한다.

```text
던전 폐쇄 시계도 동일한 elapsedTicks를 사용한다.
게이지를 채우는 도중 elapsedTicks가 collapseTick에 도달하면 그 행동권은 생성/소비되지 않으며 즉시 폐쇄 정산으로 전환한다.
몬스터/자원 기능 사용 후 10틱 게이지 동결도 폐쇄 시간을 소비한다.
```

이 설명이 있어야 mobility가 높은 파티가 같은 폐쇄 시간 안에서 더 많은 행동을 할 수 있다는 설계 의도가 분명해진다.

### 10.3 같은 문서의 파생 표현 정리

§6.7/§6.11만 고치고 끝내지 않는다. 현재 문서에는 다음 표현도 남아 있다.

- `폐쇄 카운트다운`을 "남은 턴"으로 설명하는 전략 문구
- UI 항목 `현재 턴 / 던전 폐쇄 남은 턴`
- 요약 다이어그램의 `제한 턴 -10 / -5 / 제한 턴`

이들은 각각:

- `현재 행동 / 던전 폐쇄 남은 틱`
- `폐쇄 80틱 전 / 40틱 전 / 폐쇄 tick`

으로 정리한다.

단, 흔적 지속 시간, 포트 개방, 동맹 행동 횟수처럼 **의도적으로 행동/turn 기반인 규칙**은 이번 작업에서 일괄 tick 변환하지 않는다.

---

## 11. 단계별 구현 순서

### Phase 1 — Catalog/API contract

1. `ExplorationGradeRuleData.csv`: `collapseTick` 및 300/330/360/390 반영
2. `ExplorationNumericRuleData.csv`: warning/unstable/accelerated tick 상수 반영
3. auto scalar/band catalog의 closure 단위 rename/threshold 반영
4. `ExplorationRuleCatalogParseLogic`와 auto catalog required schema 갱신
5. `DungeonExplorationRulesLogic:GetCollapseTick()` 추가 및 신규 호출 전환

**완료 조건:** 신규 catalog load가 성공하고 grade monotonic validation이 tick 필드를 검증한다.

### Phase 2 — Run schema/freeze

1. `BuildInitialEnvironmentState()` tick clock v2
2. `ConfigureDungeonSession()`에서 deadline/window freeze
3. `SupportEnsureClosureClockSchema()`로 v2/legacy v1 분리
4. run/auto snapshot version bump
5. PendingJob/frozen snapshot v5에 collapseTick freeze

**완료 조건:** live catalog를 바꿔도 이미 생성된 신규 Run/snapshot deadline이 바뀌지 않는다.

### Phase 3 — Runtime closure enforcement

1. `UpdateClosureClock()` 추가
2. `SupportApplyDungeonClosureTimeout()` 분리
3. `PrepareActionGauge()`를 timeout-aware contract로 변경
4. `SupportApplyCommandCore()`에서 deadline 도달 시 action 실행 전 settlement
5. `SelectNextActingParty()` / `SelectNextRivalParty()` fast-forward 중 closure check
6. direct `run.turn >= collapseTurn` 제거
7. 이동 비용을 authoritative unstable state 기반으로 변경

**완료 조건:** `elapsedTicks == collapseTick`에서 단 한 행동도 추가 실행되지 않는다.

### Phase 4 — Auto AI unit cleanup

1. `GetRemainingTurns()` -> `GetRemainingClosureTicks()`
2. 모든 `remainingTurns` closure 변수 -> tick 이름
3. closure path factor / risk threshold tick 데이터 적용
4. decision penalty/forced escape가 etaTicks와 동일 단위로 계산되는지 fixture 고정

**완료 조건:** 자동 탐험 closure 관련 수식에서 turn 값과 tick 값이 혼합되지 않는다.

### Phase 5 — Projection/UI/i18n

1. `ProjectClientEnvironment()` tick fields
2. header `remainingClosureTicks`
3. warning popup log/copy tick 단위
4. `ui.manual.038`, `ui.manual.167` 갱신
5. replay fallback과 진단 로그 갱신

**완료 조건:** 신규 Run 화면에 "행동 N"과 "폐쇄 M틱"이 서로 다른 단위로 명확히 표시된다.

### Phase 6 — GDD/문서

1. §6.7 tick deadline 재작성
2. §6.11 closure clock 경계 규칙 추가
3. 동일 문서의 stale closure-turn 표현 전수 정리
4. 버전/스키마 변경 사항을 관련 운영/아키텍처 문서에 필요 시 반영

---

## 12. 테스트 계획

### 12.1 Domain fixture 추가

`RootDesk/MyDesk/Data/Catalogs/DomainFixtureData.csv` + `Testing/TestingFixtureRunnerLogic.mlua`에 최소 다음 fixture를 추가한다.

#### F1. 신규 Run freeze

- LOWER 생성
- `collapseTick == 300`
- warning 80 / unstable 40
- `closureClockVersion == 2`

#### F2. warning exact boundary

- `elapsedTicks = collapseTick - 81` -> warning false
- 1 tick 진행 -> remaining 80 -> warning true
- 이후 false로 되돌아가지 않음

#### F3. unstable exact boundary

- remaining 41 -> unstable false
- remaining 40 -> unstable true

#### F4. timeout exact boundary

- `elapsedTicks = collapseTick - 1` -> ACTIVE
- 1 tick 진행 -> `elapsedTicks == collapseTick`
- run TIMEOUT
- ACTIVE party -> FORCED_ROUTED
- retained reward/injury cause/boss contribution forfeiture 기존 계약 유지

#### F5. gauge fast-forward cutoff

예:

```text
elapsedTicks=295
collapseTick=300
party mobility=10
actionGauge=50
```

5 tick 후 closure에 도달하므로:

- 요청 행동이 실행되지 않음
- `run.turn` 증가 없음
- `commandIndex` 증가 없음
- action gauge 100 소비 없음
- stopReason settlement

#### F6. node activity delay consumes deadline

- `gaugeFrozenUntilTick`이 collapseTick을 넘어가도록 설정
- frozen party가 행동권을 얻기 전에 TIMEOUT
- 다른 party gauge는 deadline 전까지 정상 증가

#### F7. mobility differentiation

동일 300 tick deadline에서 무지연 synthetic run:

- mobility10 행동 수 < mobility14 행동 수
- timeout tick은 둘 다 동일

#### F8. auto closure ETA unit

- remaining closure ticks와 `etaTicks + escapeTicks + bufferTicks` 경계값을 구성
- 동일 값에서 forced escape가 정확히 발동
- `GetClosurePenalty()`가 tick 초과량에 비례

#### F9. weekly accelerated closure freeze

- LOWER 300 -> accelerated 270
- min clamp 적용
- snapshot 생성 후 catalog 변경에도 frozen 270 유지

#### F10. legacy manual save

- `collapseTurn`만 가진 v1 환경 hydrate
- `closureClockVersion=1`로 처리
- 기존 remaining turn semantics 유지
- 새 live `collapseTick`을 강제로 주입하지 않음

#### F11. legacy auto frozen snapshot

- `auto-node-simulation-v4`, `environmentSnapshot.collapseTurn` 입력
- deterministic replay 성공
- v5 snapshot은 `collapseTick`만 사용

#### F12. projection contract

- v2: client environment에 `collapseTick`, tick windows, flags 존재
- v1: legacy field가 필요한 기간에만 projection
- `elapsedTicks`와 함께 header 계산 가능

### 12.2 수동 탐험 런타임 시뮬레이션

Maker play에서 다음 시나리오를 검증한다.

1. Mobility 10 파티와 더 높은 mobility 파티로 같은 grade Run을 각각 실행
2. 헤더의 `행동 N`과 `폐쇄 M틱`이 독립적으로 변하는지 확인
3. 일반 이동으로 warning 진입
4. 몬스터 기능 실행 후 10 tick 동결이 remaining closure ticks를 실제로 줄이는지 확인
5. 자원 기능 종료 후 10 tick 동결도 동일 확인
6. warning popup이 Run당 정확히 한 번 표시되는지 확인
7. unstable 진입 후 이동 보급 비용이 증가하는지 확인
8. deadline tick에 도달할 때 입력한 다음 행동이 실행되지 않고 바로 정산되는지 확인
9. 재접속 후 frozen `collapseTick`과 remaining ticks가 유지되는지 확인

### 12.3 자동 탐험 시뮬레이션

1. SAFE 성향에서 warning/forced escape 시점 확인
2. path `etaTicks`가 remaining closure ticks보다 긴 후보가 penalty/forced gate를 받는지 확인
3. accelerated closure weekly mutation에서 snapshot과 실제 simulation deadline 일치
4. auto shared round에서 scheduler가 closure를 넘겨 actor를 반환하지 않는지 확인
5. v4 legacy snapshot과 v5 tick snapshot 모두 claim/replay 가능

### 12.4 Maker 최종 검증 루프

실제 `.mlua` 구현을 적용하는 세션에서는 최종 완료 전 다음 순서를 지킨다.

1. `stop`
2. `clear_logs`
3. `refresh`
4. build logs — Error 0
5. `play`
6. runtime logs 수집
7. 위 `CLOSURE_WARNING`, `CLOSURE_UNSTABLE`, `DUNGEON_CLOSED`, `CLOSURE_GAUGE_CUTOFF` positive log가 기대 순서/값으로 실제 발생했는지 확인
8. `stop`

"에러가 없음"만으로 PASS하지 않고 의도한 branch가 실행되었다는 positive evidence를 남긴다.

---

## 13. 회귀 방지 체크리스트

- [ ] 신규 Run에서 `collapseTurn`을 생성하지 않는다.
- [ ] 신규 auto snapshot v5에서 `collapseTurn`을 생성하지 않는다.
- [ ] legacy v1/v4 데이터만 `collapseTurn` branch를 탄다.
- [ ] `run.turn`은 포트 개방 및 의도된 action-count 규칙에 계속 사용된다.
- [ ] `run.elapsedTicks`가 closure deadline의 유일한 신규 권위 시계다.
- [ ] gauge fill 중 deadline에 닿으면 행동을 실행하지 않는다.
- [ ] monster/resource 10 tick delay가 closure remaining ticks를 소비한다.
- [ ] `etaTicks`와 비교되는 값은 모두 ticks다.
- [ ] warning 80 / unstable 40 boundary가 exact inclusive(`<=`)다.
- [ ] timeout은 `elapsedTicks >= collapseTick`이다.
- [ ] `collapseActive` 저확률 공간 붕괴는 closure timeout과 독립적으로 유지된다.
- [ ] unstable 이동 비용은 frozen authoritative state를 사용한다.
- [ ] UI에서 현재 행동 수와 남은 폐쇄 ticks의 단위가 명확히 다르다.
- [ ] popup은 polling 때문에 반복 표시되지 않는다.
- [ ] 기존 save/snapshot에 손실성 turn->tick 환산을 하지 않는다.
- [ ] 신규/legacy snapshot replay 결과가 각각 deterministic하다.
- [ ] GDD의 stale `폐쇄 남은 턴`, `제한 턴 -10/-5` 표현이 남지 않는다.

---

## 14. 구현 완료 판정 기준

다음 조건을 모두 만족해야 tick 전환을 완료로 판정한다.

1. **서버 권위:** 신규 Run의 폐쇄 warning/unstable/timeout이 오직 `elapsedTicks`와 frozen tick deadline으로 결정된다.
2. **행동 경계:** deadline을 채우는 gauge fast-forward 뒤에는 행동이 실행되지 않는다.
3. **기동력 효과:** 같은 deadline에서 mobility가 높은 파티가 실제로 더 많은 행동 기회를 얻는다.
4. **행동 지연 비용:** 사냥/채광 10 tick 동결이 폐쇄 시간을 소비한다.
5. **AI 정합성:** closure ETA/risk/escape 수식이 전부 tick 단위다.
6. **UI 정합성:** 화면은 `행동 N`과 `폐쇄 M틱`을 분리해 보여주고 warning popup 문구도 tick clock을 전제로 한다.
7. **호환성:** 구 저장 Run/auto snapshot은 기존 turn-clock 의미를 유지한 채 끝까지 재생되고, 신규 데이터와 섞이지 않는다.
8. **문서 정합성:** GDD §6.7과 §6.11 및 파생 closure 표현이 실제 구현과 일치한다.
9. **검증:** domain fixture + manual runtime + auto simulation + Maker positive logs가 모두 PASS한다.

이 순서로 구현하면 이번 작업은 단순한 `collapseTurn` rename이 아니라, 이미 `elapsedTicks`로 통합된 던전 시간 모델에 폐쇄 규칙을 정식으로 편입하면서 저장 호환성과 자동 AI 단위 정합성까지 함께 보장하는 리팩터링이 된다.
