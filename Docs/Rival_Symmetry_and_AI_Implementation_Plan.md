# 라이벌 패배 규칙 대칭화·NPC 전투 프록시·수동 탐험 목적 지향 AI 구현 계획

> 작성 목적: `mission_plan_rival_symmetry_and_ai.md`의 구현 전 설계를 현재 working tree 근거로 확정한다.  
> 본 문서는 **구현 계획서**이며, 이 미션에서는 `.mlua`/데이터/GDD 구현 변경을 수행하지 않는다.  
> 기준 workspace: `C:\DungeonExplorers`  
> 근거 기준: 2026-08-19 현재 checkout의 **working tree**. 조사 시작 전부터 다수 파일이 수정/미추적 상태였으므로 HEAD가 아니라 현재 파일 내용을 사실 기준으로 삼는다.

---

## 0. 조사 경계와 입력 정정

### 0.1 적용 프로젝트 규칙과 플랫폼 사전 조건

관찰된 사실:

- 루트 `AGENTS.md`를 먼저 읽고, 프로젝트가 요구하는 MSW Foundation, Scripting, Combat 지침을 적용했다.
- `Environment/config`의 현재 `CoreVersion`은 `26.7.0.0`이다.
- `map/map01.map`을 공식 `MapBuilder`로 읽은 결과 `TileMapMode=0 (MapleTile)`이다.
- 이번 변경은 추상 던전 그래프/서버 로직 변경이며 `.map`/엔티티 이동 컴포넌트 자체를 수정하는 계획은 아니다.
- 프로젝트의 `any` 파라미터 변경 규칙(`Docs/Operations/Any_Parameter_Migration.md`)은 소스 분석 전에 확인했다. 이번 계획은 기존 `any` 파라미터를 임의로 바꾸지 않는다.

### 0.2 미션에 적힌 파일 경로 1건 정정

관찰된 사실:

- 미션은 `RootDesk/MyDesk/Exploration/Auto/Policy/RivalEncounterPolicyLogic.mlua`를 가리키지만 해당 경로에는 파일이 없다.
- 현재 실제 파일은 `RootDesk/MyDesk/Exploration/Policy/RivalEncounterPolicyLogic.mlua`이다.
- 본 계획은 실제 파일을 근거로 작성한다. 다른 workspace나 유사 프로젝트는 사용하지 않았다.

### 0.3 현재 working tree 보호 원칙

관찰된 사실:

- 조사 시작 시 `git status --short`에 이미 다수의 수정 파일과 미추적 파일이 존재했다.
- 특히 `ExplorationCombatDefeatDomainLogic.mlua`, `ManualExplorationEnvironmentDomainLogic.mlua`, `ManualExplorationPartyDomainLogic.mlua`, `ManualExplorationRunDomainLogic.mlua`, `ManualExplorationSimulationDomainLogic.mlua`, `ExplorationNumericRuleData.csv` 등 이번 미션과 인접한 파일도 기존 dirty 상태였다.

결정:

- 실제 구현 단계에서도 기존 변경을 되돌리거나 덮어쓰는 방식으로 작업하지 않는다.
- 변경은 함수 단위 최소 diff로 적용하고, 구현 전후 `git diff -- <target>`로 이 미션이 만든 변경만 분리해 검토한다.

---

## 1. 현재 구현에서 직접 확인된 사실

아래 표는 **관찰된 사실**만 요약한다.

| 영역 | 현재 구현 | 직접 확인한 위치 | 결과 |
|---|---|---|---|
| 플레이어 일반 전투 패배 | v2 부상 계획, HP floor, pushback, 기존 부상 시 강제 패주 | `ExplorationCombatDefeatDomainLogic` | 일반 패배 후 계속 탐험 가능 |
| HP floor | `MANUAL_COMBAT_LOSS_HP_FLOOR_BP=3000` | `ExplorationNumericRuleData.csv` | 최대 HP의 30% floor |
| 패배 부상 기준 | 패배 직전 `LIGHT/HEAVY`가 하나라도 있으면 routed, 이번 패배에서 새로 `LIGHT`가 된 대원은 같은 패배의 routed 판정에 포함하지 않음 | `BuildPlayerRegularCombatInjuryPlan` | 미션 요구와 일치 |
| 플레이어 pushback | `ChooseEncounterRetreatNode` → `AfterPartyRelocated` | defeat/encounter/party domain | 위치·visited·trace·intel 동기화 |
| 플레이어 패배 전역 stop | pushback은 `COMBAT_DEFEAT_PUSHBACK`, routed는 `SETTLEMENT`를 `run.stopReason`에 기록 | `CommitPlayerRegularCombatDefeatPlan` | 플레이어 UI/스케줄러 전역 신호 |
| 수동 플레이어 승리 시 라이벌 | 약탈 후 `rivalParty.state = "DEFEATED"` | `PlayerRunStateSupportLogic:SupportApplyRivalReplayOutcome` | 부상/30%/pushback 우회 |
| 자동 탐험 라이벌 패배 | 일반 모드에서 `rivalParty.state = "DEFEATED"`; 일부 shared-round만 플레이어 패배 API 호출 | `AutoExplorationEncounterLogic:SupportApplyAutoRivalBattleOutcome` | 일반 라이벌 비대칭 |
| 자동 탐험 비플레이어 actor 패배 | supply/HP delta만 적용하고 ACTIVE 유지 | 같은 함수 | 플레이어 규칙과 또 다른 비대칭 |
| 수동 NPC↔NPC 충돌 | 협력/중립 후 전투 분기에서 이미 `PartyPower + 결정론적 점수 롤` 사용 | `ManualExplorationEncounterDomainLogic:ResolveNpcSquadCollision` | “간이 전투” 기반은 이미 존재 |
| 수동 NPC 전투 패자 | 즉시 `loser.state = "DEFEATED"` | 같은 함수 | 대칭화 필요 |
| 수동 NPC 몬스터 패배 | off-screen 결과 후 `npc.state = "DEFEATED"` | `ManualExplorationSimulationDomainLogic:SupportResolveNpcStopReason` | 일반 전투 대칭화 시 함께 닫아야 할 잔여 비대칭 |
| 수동 NPC 이동 | `ChooseNpcNextNode`가 열린 인접 노드를 정렬한 뒤 seed/party/commandIndex로 하나를 선택 | `ManualExplorationEnvironmentDomainLogic` | 목적함수 없음 |
| 자동 목적 AI | `TickStrategyPlan`이 ForcedSurvival → party overlay → incidental farming → main strategy → frontier → WAIT 순으로 결정 | `AutoExplorationDecisionLogic` | 재사용 가능한 정식 의사결정 커널 존재 |
| 자동 경로 | 법적으로 획득한 정보만 사용하고 weighted Dijkstra 수행 | `AutoExplorationPathfindingLogic` | 수동 NPC가 재사용해야 할 경로 경계 |
| 수동 NPC 전략 상태 | rival `strategyPlan`을 정규화하고 `EnsureAutoStrategyState` 호출 | 현재 `ManualExplorationRunDomainLogic` | 새 블랙보드 스키마를 별도로 만들 필요가 낮음 |
| 수동 NPC command 경계 | `SupportAdvanceNpcPartyStep`가 선택 결과를 `ManualExplorationCommandDomainLogic:ApplyCommand`로 적용 | simulation/command domain | 이동/게이지/보급/붕괴/조우 불변식 재사용 가능 |
| 최근 패배 DTO | `run.lastCombatDefeat`는 플레이어용 `ProjectClientCombatDefeat`/결과 리포트가 읽음 | `ManualExplorationProjectionPolicyLogic`, `DungeonResultReportLogic` | NPC가 덮어쓰면 안 됨 |
| 영구 부상 ledger | `run.resolvedCombatInjuries`는 정산 시 `run.memberIds`에 속한 실제 플레이어 캐릭터만 적용 | `SettlementRewardSupportLogic` | NPC run-copy 부상과 계정 영구 부상을 분리해야 함 |
| 라이벌 HUD | `BuildRivalHudPercentOnly`는 HP%만 투영하고 injury는 공개하지 않음 | `ManualExplorationProjectionPolicyLogic` | 대칭화 때문에 숨은 부상 정보를 무조건 공개하면 안 됨 |

### 1.1 현재 GDD와 코드 사이의 핵심 충돌

관찰된 사실:

`Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md`는 일반 파티 조우 패배에 대해 다음 의미를 이미 명시한다.

- 약탈을 battle key별 정확히 한 번 먼저 적용.
- 모든 대원의 현재 HP를 최대 HP의 30% 이상으로 복구.
- 기존 후퇴 목적지 선택 규칙으로 pushback.
- 패배 직전 기존 LIGHT/HEAVY가 있으면 강제 은퇴.
- 이번 패배에서 처음 LIGHT가 된 대원은 같은 패배의 은퇴 조건에 포함하지 않음.

하지만 같은 문단이 이 규칙을 `run.playerPartyId`에만 적용한다고 제한한다. 현재 코드의 `COMBAT_DEFEAT_PLAYER_ONLY`와 일치하는 제한이다.

또한 `06_Auto_Exploration_AI.md`와 `10_Dungeon_Exploration_Details.md`는 자동 탐험 전투가 전부 동일 headless combat 엔진을 사용하며 축약 승률/전투력 공식으로 승패를 정하지 않는다고 적고 있다. **NPC↔NPC 전투 프록시를 도입하려면 이 문서 계약에 명시적 예외를 추가해야 한다.**

---

## 2. 목표 상태와 구현 불변식

이 절의 항목은 **설계 결정**이다.

### 2.1 일반 전투 패배의 파티 대칭 불변식

새 정책이 활성화된 Run에서 `RIVAL` 및 일반 `MONSTER` 패배는 플레이어/라이벌/NPC에 대해 동일한 **파티 로컬 gameplay transition**을 사용한다.

1. 전투/프록시 결과와 약탈을 먼저 확정한다.
2. 패배 직전 `snapshots[*].injurySeverity`에서 기존 `LIGHT`/`HEAVY` 수를 계산한다.
3. 대원 HP를 최소 30%로 맞춘다.
4. 기존 부상이 없던 `NONE` 대원만 결정론적으로 새 `LIGHT` 판정을 한다.
5. **기존 부상 0명**:
   - `ChooseEncounterRetreatNode`로 목적지를 선택한다.
   - `AfterPartyRelocated`를 통해 밀려난다.
   - `ACTIVE`를 유지한다.
   - 이번 패배에서 새 LIGHT가 생겨도 즉시 routed하지 않는다.
6. **기존 부상 1명 이상**:
   - `FORCED_ROUTED`를 정식 terminal state로 사용한다.
   - retained reward/boss contribution forfeiture 등 기존 플레이어 강제 패주 부수효과를 동일 적용한다.
7. 일반 NPC 패배 때문에 던전 전체 `run.stopReason`을 `SETTLEMENT` 또는 `COMBAT_DEFEAT_PUSHBACK`으로 바꾸지 않는다.

`DEFEATED`는 보스/히든보스/특수 세션 등 기존 별도 의미와 legacy save 호환을 위해 남겨두되, **새 일반 라이벌/일반 몬스터 패배의 정식 terminal 결과는 `FORCED_ROUTED`**로 통일한다.

### 2.2 플레이어 전역 결과와 NPC 파티 로컬 결과 분리

같은 gameplay transition을 쓰되 publication scope는 분리한다.

- 모든 파티:
  - HP/member snapshot injury
  - node/state/deferred-node fields
  - `party.lastCombatDefeat`
  - `decisionTrace`의 party-scoped 행
  - battle-key idempotency outcome
- **플레이어 파티만**:
  - `run.lastCombatDefeat`
  - 플레이어 UI를 멈추는 `run.stopReason`
  - 계정 영구 부상 정산용 `run.resolvedCombatInjuries`
- NPC/비동기 사본:
  - 위 전역/계정 필드를 갱신하지 않는다.
  - run 내부 `snapshots[*].injurySeverity`만 변경한다.

이 분리는 “공정한 gameplay 규칙”과 “플레이어 입력/정산 소유권”을 같은 문제로 섞지 않기 위한 핵심 경계다.

### 2.3 비동기 유저 라이벌 사본 불변식

- `sourceKind=USER_SNAPSHOT` 라이벌도 현재 Run 안에서는 부상/HP/pushback을 실제로 겪는다.
- 그 변경은 **해당 Run의 사본**에만 남는다.
- 상대 계정의 원본 캐릭터 persistence를 갱신하는 경로를 추가하지 않는다.
- `resolvedCombatInjuries`에 NPC row를 넣어 우연한 cross-account persistence 가능성을 만들지 않는다.

### 2.4 NPC↔NPC 프록시 전투 범위

프록시는 **양쪽 모두 비플레이어인 일반 rival encounter**에만 적용한다.

계속 full headless combat을 쓰는 경우:

- 플레이어가 어느 한쪽인 파티 조우.
- championship/shared-round 등 `TreatAsPlayerParty` 의미가 있는 특수 라운드.
- 플레이어에게 replay를 제공해야 하는 라이벌 전투.
- 일반 몬스터, 보스, 히든보스, 차원 보스 등 별도 전투 도메인. 단, “화면 밖 NPC의 일반 몬스터 패배 후처리”는 패배 transition만 공용화한다.

프록시의 목적은 NPC끼리 충돌할 때 full combat 비용을 제거하는 것이며, 플레이어가 참여한 실제 전투 fidelity를 낮추는 것이 아니다.

### 2.5 수동 NPC AI 불변식

- 새 canonical `strategyPlan`이 있는 NPC: `TickStrategyPlan`을 그대로 호출한다.
- plan이 없는 legacy/SAFE/FAST NPC: 기존 `ChooseNextNode(run, party, party.directive)`의 점수형 fallback을 사용한다.
- 더 오래된 Run 버전은 현재 `ChooseNpcNextNode` deterministic-neighbor 동작으로 완주한다.
- 결정 결과는 직접 nodeId를 쓰지 않고 **반드시 `ManualExplorationCommandDomainLogic:ApplyCommand`**로 적용한다.
- `MOVE_PARTY`가 deferred node state를 정리하는 기존 경계를 재사용한다.
- NPC가 노드 기능을 포기하고 이동해야 할 때 별도의 무비용 `SKIP_NODE`를 먼저 호출하지 않는다. **다음 유효 행동권에 바로 `MOVE_PARTY`를 선택**하는 것이 “기능을 건너뛰고 이동”의 정식 AI 표현이다.
- `NODE_FUNCTION_CHOICE`처럼 플레이어 입력용 command를 NPC AI가 생성하지 않는다.

---

## 3. 패배/부상 처리 대칭화 아키텍처

### 3.1 `ExplorationCombatDefeatDomainLogic`의 권위 경계 재구성

#### 관찰

현재 `BuildPlayerRegularCombatDefeatPlan`은 초기에 `TreatAsPlayerParty`를 검사하고 아니면 `COMBAT_DEFEAT_PLAYER_ONLY`를 반환한다. 그 뒤 v2 plan/commit의 대부분은 이미 특정 플레이어 UI가 아니라 파티 상태를 조작하는 일반 로직이다.

또한 `ApplyPlayerRegularCombatInjuryV2`와 `CommitPlayerRegularCombatDefeatPlan`에 유사한 v2 commit 로직이 중복돼 있다.

#### 결정

다음 구조로 정리한다. 이름은 구현 시 기존 call-site 영향을 최소화하도록 조정할 수 있으나, 역할 분리는 고정한다.

```text
BuildRegularCombatDefeatPlan(run, party, battleKey, defeatKind, injuryCause, plunderSummary)
    - player-only gate 없음
    - valid defeat kind/cause 검증
    - duplicate key 검증
    - HP floor plan
    - pre-existing injury 판정
    - new LIGHT deterministic rolls
    - pushback destination
    - immutable plan 반환

CommitRegularCombatDefeatPlan(run, party, built)
    - party-local HP / injury / location / state mutation
    - party.lastCombatDefeat
    - decisionTrace
    - player persistence/global publication은 하지 않음
    - processedCombatDefeatKeys publication은 모든 필수 side effect 뒤 마지막에 수행

ApplyRegularCombatDefeat(...)
    - generic build + commit

ApplyPlayerRegularCombatDefeat(...)
    - compatibility/player facade
    - generic gameplay result 재사용
    - run.lastCombatDefeat, run.stopReason, resolvedCombatInjuries를 player scope로 추가 publication
```

중요: `COMBAT_DEFEAT_PLAYER_ONLY` 제약은 **generic build/apply 경계에서 제거**한다. 기존 public/player facade 자체는 플레이어 호출 검증을 유지해도 된다. 즉 “게임 규칙 공용화”와 “플레이어 API misuse 방지”를 구분한다.

### 3.2 v1/v2 저장 호환

관찰:

- 현재 `ExplorationCombatDefeatDomainLogic`는 legacy `player-combat-defeat-v1`과 `player-combat-injury-v2`를 모두 지원한다.
- 현재 새 Run version은 `manual-dungeon-v12-collapse-expansion`, auto snapshot rule은 `auto-node-simulation-v5`이다.

결정:

- 기존 v1/v2 저장 Run의 이미 정의된 플레이어 패배 의미를 재해석하지 않는다.
- 새 rival symmetry는 **새 RunRuleVersion/AutoSnapshotRuleVersion부터 활성화**한다.
- 제안 버전 문자열:
  - `RunRuleVersion = "manual-dungeon-v13-rival-symmetry-ai"`
  - `AutoSnapshotRuleVersion = "auto-node-simulation-v6"`
- 정확한 문자열은 구현 시 프로젝트 release naming과 맞출 수 있지만, 이전 버전과 구분되는 freeze boundary 자체는 필수다.
- 이전 수동 Run은 기존 `ChooseNpcNextNode`/기존 NPC defeat 의미로 완주한다.
- 이미 파견된 v5 자동 작업은 v5 규칙으로 재현된다.
- 새 v6 snapshot부터 NPC proxy와 공용 NPC defeat를 사용한다.

`player-combat-injury-v2`의 플레이어 DTO/정산 계약을 굳이 이름만 바꾸지 않는다. 정책 algorithm rename은 `ProjectClientCombatDefeat`와 `SettlementRewardSupportLogic`까지 불필요한 schema 파급을 만들기 때문이다. 이번 변경의 호환 게이트는 run/snapshot rule version이 소유한다.

### 3.3 HP floor와 NPC proxy의 특별 주의점

관찰:

- 현재 v2 floor는 `max(currentHp, 30%)` 성격이다.
- full headless 패배에서는 전멸한 패자의 member HP가 0에 가깝게 확정된 뒤 floor가 적용되므로 결과가 30%가 된다.
- NPC proxy는 full combat을 돌리지 않으므로 단순히 현재 HP에 floor만 적용하면 패배 전 HP가 70%였던 NPC가 70% 그대로 남는 문제가 생긴다.

결정:

- **NPC proxy 패자에게는 synthetic defeated HP result를 먼저 만든 뒤 30% floor를 적용**한다.
- raw table 값을 직접 찌르기보다 `ExplorationPartyHpDomainLogic`의 검증된 member-HP plan/commit 경계를 재사용한다.
- 결과적으로 proxy 패자는 전 대원이 정확히 floor 이상(실질적으로 30%)에서 재개한다.
- 기존 full combat 결과를 가진 플레이어/라이벌 전투는 실제 잔여 HP result를 먼저 적용한 뒤 기존 floor semantics를 유지한다.

### 3.4 routed branch

공용 commit의 routed 판정은 **패배 전에 이미 있던** injury만 본다.

```text
preExisting = any(snapshot.injurySeverity in {LIGHT, HEAVY}) before this defeat
newLight = rolls only for NONE members
routed = preExisting
```

- `routed=false`: 새 LIGHT를 반영하고 `ACTIVE + pushback`.
- `routed=true`: 새 LIGHT roll 결과 유무와 무관하게 `FORCED_ROUTED`.
- HP floor commit은 현재 플레이어 v2와 동일하게 state branch 전에 끝낸다.
- `ForfeitBossContributionOnExit`과 retained reward는 기존 플레이어 강제 패주 규칙을 그대로 사용한다.

### 3.5 run.stopReason 오염 방지

관찰:

- `ManualExplorationSimulationDomainLogic:SupportResolveNpcStopReason`은 이미 NPC terminal을 전역 `SETTLEMENT`로 승격하지 않는 선례가 있다.
- `ManualExplorationPartyDomainLogic:ApplyExhaustionIfNeeded`도 NPC force-rout는 party-local이고 플레이어만 전역 settlement를 설정한다.

결정:

- generic defeat outcome에는 `partyStopReason = "COMBAT_DEFEAT_PUSHBACK" | "SETTLEMENT"` 의미를 남길 수 있다.
- NPC caller가 반환하는 scheduler/global stop은 `NONE`으로 정규화한다.
- 플레이어 facade만 `partyStopReason`을 `run.stopReason`으로 승격한다.

### 3.6 `run.lastCombatDefeat`와 영구 부상 ledger

결정:

- `party.lastCombatDefeat`: 모든 패배 당사자에게 기록.
- `run.lastCombatDefeat`: 플레이어 패배에만 기록.
- `run.resolvedCombatInjuries`: 플레이어 새 LIGHT에만 기록.
- NPC의 새 LIGHT는 `party.snapshots[*].injurySeverity`에만 기록.

이렇게 해야 현재 player-only DTO와 settlement persistence가 그대로 안전하다.

---

## 4. 플레이어↔라이벌 call-site 변경

### 4.1 수동 탐험: `PlayerRunStateSupportLogic:SupportApplyRivalReplayOutcome`

#### 현재

- replay HP 적용.
- plunder plan/apply.
- 플레이어 승리면 `rivalParty.state="DEFEATED"`.
- 플레이어 패배면 공용 플레이어 defeat API.

#### 변경

플레이어 승리 branch를 다음 순서로 바꾼다.

1. 현재 replay의 양측 HP 결과가 모두 정확히 run party state에 적용되는지 검증한다. 현재 함수는 player HP 적용이 명시적이므로 rival HP 반영 경계도 동일 transaction 안에서 확인/정리한다.
2. 기존 battle key를 그대로 사용한다.
3. 기존 plunder plan/apply를 **먼저** 끝낸다.
4. `ApplyRegularCombatDefeat(transactionRun.manual, rivalParty, battleKey, "RIVAL", "RIVAL_DEFEAT", plunderSummary)` 호출.
5. 결과가 routed가 아니면 rival은 pushback 후 ACTIVE.
6. routed면 rival은 FORCED_ROUTED.
7. 플레이어 win resource 보상은 기존처럼 한 번만 지급.
8. player replay presentation은 기존 `RIVAL_REPLAY` 순서를 유지.
9. NPC local defeat 때문에 `manual.stopReason`을 플레이어 패배처럼 덮지 않는다.

### 4.2 약탈 exactly-once 계약

관찰:

- 현재 player/rival path는 `EnsureRivalPlunderBattleKey`, `GetRivalPlunderOutcome`, `ValidateRivalPlunderRetry`, `ApplyRivalPlunderPlan`을 통해 retry-safe plunder를 갖는다.

결정:

- **약탈 소유권은 기존 caller에 둔다.** defeat domain이 cargo를 다시 계산/이전하지 않는다.
- defeat plan은 `plunderSummary`를 감사/리포트용 immutable data로만 보관한다.
- 동일 battle key retry 시:
  - plunder는 duplicate 결과 재사용.
  - defeat는 `processedCombatDefeatKeys` 재사용.
  - resource reward도 duplicate path에서 중복 지급되지 않게 기존 transaction/idempotency 경계를 유지.

### 4.3 자동 탐험: `AutoExplorationEncounterLogic:SupportApplyAutoRivalBattleOutcome`

변경:

- `playerWon`이라는 변수명/의미가 실제로 “actorWon”인 경로는 구현 시 명확히 정리한다.
- defender가 일반 rival이면 직접 `DEFEATED` 하지 않고 generic defeat를 호출한다.
- actor가 비플레이어이고 패배한 현재 supply/HP-delta 전용 branch도 generic defeat로 교체한다.
- 단, player-involved full replay path는 기존 headless battle 결과/약탈을 보존한다.
- championship/shared-round 특수 identity는 기존 gameplay 의미를 유지하고 새 일반 NPC proxy 대상에서 제외한다.

---

## 5. NPC↔NPC 전투 프록시 설계

### 5.1 현재 수동 충돌 로직을 “대체”가 아니라 “정규화”

관찰:

`ResolveNpcSquadCollision`은 이미:

- deterministic cooperation roll,
- neutral split,
- combat branch의 `PartyPower + score roll`,
- 승자 resource reward

를 갖는다.

문제는 combat score가 `entrant`/`other` 역할별 turn weight를 써서 **진입 순서와 actor 역할에 따라 결과가 달라질 수 있는 구조**이고, 패자를 즉시 `DEFEATED`로 만든다는 점이다.

### 5.2 순서 독립 battle key

제안:

```text
lowId  = min(partyA.partyId, partyB.partyId)
highId = max(partyA.partyId, partyB.partyId)

battleKey =
  "npc-rival-proxy:v1:"
  + turn
  + ":" + elapsedTicks
  + ":" + nodeId
  + ":" + lowId
  + ":" + highId
  + ":" + stable collision sequence / command indexes
```

필수 불변식:

- A가 entrant인 호출과 B가 entrant인 호출이 같은 실제 충돌을 가리키면 같은 canonical key를 만든다.
- 동시에 다른 충돌이 발생했을 때 key가 충돌하지 않도록 turn/node/party pair 외에 현재 프로젝트의 안정 sequence(`commandIndex` 등)를 포함한다.
- battle key는 defeat/plunder/proxy log의 공통 idempotency key로 쓴다.

### 5.3 점수식

현재 `MANUAL_NPC_SCORE_ROLL_RANGE`를 유지해 밸런스 변화 폭을 최소화한다.

```text
powerA = PartyPower(A)
powerB = PartyPower(B)

rollA = HashDeterministic(run.seed, battleKey + ":ROLL:" + A.partyId) % scoreRange
rollB = HashDeterministic(run.seed, battleKey + ":ROLL:" + B.partyId) % scoreRange

scoreA = powerA + rollA
scoreB = powerB + rollB
```

- 동일 score는 entrant 우선이 아니라 canonical party ID 또는 별도 deterministic tie hash로 해결한다.
- 로그에는 `battleKey, powerA/B, rollA/B, scoreA/B, winnerPartyId, loserPartyId`를 남긴다.
- 이 방식은 “강한 쪽이 기본적으로 유리하지만 seed 변동성이 존재”하는 현재 의도를 유지한다.

### 5.4 proxy 결과의 HP/부상

프록시는 full combat event를 생성하지 않는다.

- 승자:
  - 현재 manual NPC collision과 동일하게 HP는 추가 손실시키지 않는다.
  - 기존 resource reward를 1회 지급한다.
- 패자:
  - synthetic defeated member HP → 30% floor.
  - generic regular defeat 적용.
  - 기존 injury 없음: new LIGHT roll + pushback + ACTIVE.
  - 기존 injury 있음: FORCED_ROUTED.

**명시적 fidelity tradeoff:** 자동 NPC↔NPC가 기존 full headless에서 받던 세부 피해량/스킬 로그/승자 HP attrition은 proxy 도입 후 없어질 수 있다. 이번 미션은 승패 비용 최적화와 패배 규칙 대칭화가 목적이므로 임의의 새 “승자 피해 공식”을 추가하지 않는다. 필요하면 별도 밸런스 미션으로 정의한다.

### 5.5 수동 `ResolveNpcSquadCollision`

- cooperation/neutral split 로직은 그대로 먼저 실행한다.
- combat branch만 canonical proxy helper로 교체한다.
- `loser.state="DEFEATED"` 직접 쓰기 제거.
- loser generic defeat 호출.
- loser pushback은 `AfterPartyRelocated`를 통해 수행.
- loser가 ACTIVE로 밀려났다면 winner는 충돌 노드 점유를 유지.
- loser가 routed면 scheduler actor selection에서 자연스럽게 제외.

### 5.6 자동 탐험 `ResolveAutoEncounter`

`pendingEncounter` 양측을 확인한 뒤:

```text
if both parties are non-player AND not shared/championship special round then
    preserve encounter action policy (ATTACK/COOPERATE/RETREAT)
    if battle actually selected:
        ResolveNpcRivalProxy(...)
else
    existing SupportResolveAutoRivalReplay / HeadlessCombat
end
```

즉, AI의 “싸울지/협력할지/후퇴할지” 판단은 그대로 두고 **전투가 성립한 이후의 승패 엔진만** NPC↔NPC에 한해 교체한다.

자동 path에서 기존 rival plunder가 적용되던 경우에는 proxy 승패 확정 후에도 기존 `SupportApplyAutoRivalPlunder`를 같은 battle key로 먼저 실행한 뒤 defeat transition을 적용한다. 수동 NPC collision에 현재 존재하지 않는 별도 cargo transfer는 이번 미션에서 새로 만들지 않는다.

---

## 6. 수동 탐험 라이벌 목적 지향 AI

### 6.1 통합 지점

가장 안전한 통합 지점은 `ManualExplorationSimulationDomainLogic:SupportAdvanceNpcPartyStep`이다.

현재 구조의 장점:

- scheduler가 ACTIVE actor를 정한다.
- boss/deferred node function/cooldown을 먼저 처리한다.
- 마지막에 command를 `ManualExplorationCommandDomainLogic:ApplyCommand`에 전달한다.

따라서 **command 선택기만 교체**하고 command 실행 경계는 유지한다.

### 6.2 새 선택 순서

새 Run 버전에서의 권장 순서:

```text
1. npc.bossEngaged == true
   -> RESOLVE_BOSS_TICK

2. deferred node function이 있고 현재 ready
   -> 기존 즉시 USE_NODE 경계를 유지하되,
      canonical strategyPlan의 경우 아래 AI가 노드를 떠날 수 있어야 하는 상태인지 구분

3. deferred node function이 BUSY / cooldown이고 강제 survival이 아닌 경우
   -> 기존 WAIT 또는 AI가 MOVE를 허용하는 정책 경계 확인

4. canonical strategyPlan 존재
   -> AutoExplorationDecisionLogic:TickStrategyPlan(run, npc)

5. canonical plan 없음
   -> AutoExplorationDecisionLogic:ChooseNextNode(run, npc, npc.directive)

6. command/argument normalize
   -> ManualExplorationCommandDomainLogic:ApplyCommand(...)

7. 기존 SupportResolveNpcStopReason 처리
```

구현 시 2~3의 정확한 우선순위는 자동 simulator의 `SimulateFrozenSnapshotStep`과 맞춘다. 목표는 “이미 시작한 필수 노드 처리”를 유실하지 않으면서, **전투 후 보류된 node function은 다음 AI 판단에서 기능 수행과 이탈을 실제 전략에 따라 선택**할 수 있게 하는 것이다.

### 6.3 `TickStrategyPlan`을 그대로 재사용해야 하는 이유

관찰된 기능:

- `GetForcedSurvivalTarget`: heavy injury/closure/supply 등 강제 생존.
- `BtPartyListOverlays`: HUNT/AVOID/COOPERATE.
- `BtIncidentalFarming`: 현재 노드의 기능 사용 가치.
- `BtMainStrategy`: BOSS/MONSTER_HUNT/TREASURE/TREASURE_HUNTER/BALANCE/PARTY_HUNT.
- `BtExploreFrontier`: 미발견 영역 탐색.
- `BtMoveToward`/`BtMoveAway`: Dijkstra 경로의 한 step command 생성.
- `BuildLegalIntelView`: 실제로 발견/감지한 정보만 사용.
- `FinishBtTick`: command/argument 정규화 및 진단 로그.

새 수동 전용 목표 점수기를 복제하면 자동/수동 AI가 다시 갈라진다. 따라서 **의사결정 커널은 하나**여야 한다.

### 6.4 legacy directive fallback

관찰:

- canonical plan ID는 `BOSS`, `MONSTER_HUNT`, `TREASURE`, `TREASURE_HUNTER`, `BALANCE`, `PARTY_HUNT`.
- 기존 rival directive rotation에는 `FAST`, `TREASURE`, `SAFE`, `BOSS`가 존재한다.
- `TickStrategyPlan`은 plan이 없으면 `ChooseNextNode`로 fallback한다.

결정:

- canonical plan을 강제로 새로 만들어 저장하지 않는다.
- 이미 plan이 있으면 BT.
- plan이 없으면 현재 directive 기반 `ChooseNextNode`.
- 이 방식으로 SAFE/FAST 및 과거 스냅샷을 보존한다.

### 6.5 노드 기능을 “건너뛰는” 방법

미션의 `SKIP_NODE` 요구를 command semantics와 맞춰 해석한다.

관찰:

- `ApplyMovePartyCommand`는 이동 시 deferred node state를 정리하고, 보급/trace/붕괴/조우/도착 처리를 모두 수행한다.
- strategy BT의 incidental farming은 기능을 사용할 가치가 없으면 다음 전략 단계로 fall-through해 `MOVE_PARTY`를 선택할 수 있다.

결정:

- NPC AI가 노드 기능을 포기할 때는 **같은 행동권의 정식 선택으로 `MOVE_PARTY`**를 내보낸다.
- `SKIP_NODE`를 먼저 호출하고 같은 gauge에서 추가 MOVE를 허용하는 식의 두 단계 처리는 금지한다.
- `SKIP_NODE`는 protocol/프레젠테이션이 꼭 요구하는 별도 수동 사용자 흐름에만 남긴다.

### 6.6 수동/자동 decision parity 로그

새 수동 NPC AI도 최소 다음을 operator trace에 남긴다.

- partyId
- strategy/directive
- selected command/argument
- reason
- forced survival 여부
- top candidates가 있는 경우 상위 후보
- search counts/route diagnostics는 기존 `TickStrategyPlan` 로그를 재사용

동일 run snapshot + seed + command history에서 같은 NPC decision이 나와야 한다.

---

## 7. 노드 전투의 남은 NPC `DEFEATED` 제거

미션의 직접 예시는 player↔rival과 NPC↔NPC지만, “일반 전투 패배를 완전히 대칭화”하려면 현재 화면 밖 NPC 몬스터 패배의 direct `DEFEATED`도 남겨두면 안 된다.

### 7.1 `ManualExplorationNodeDomainLogic:ResolveNodeBattle`

- 일반 `MONSTER` 패배이고 party가 비플레이어일 때 generic defeat를 호출할 수 있도록 battle key를 전달/사용한다.
- BOSS/HIDDEN_BOSS/DIMENSIONAL_BOSS는 기존 특수 domain을 유지한다.
- node claim release, action-gauge freeze, pending battle cleanup은 기존 순서를 유지한다.

### 7.2 `ManualExplorationSimulationDomainLogic:SupportResolveNpcStopReason`

- `ResolveNodeBattle` 결과가 이미 shared defeat를 적용했다면 `npc.state="DEFEATED"` 후속 직접 대입을 제거한다.
- NPC가 pushback ACTIVE이면 전역 stop을 `NONE`으로 만들고 시뮬레이션 계속.
- NPC가 FORCED_ROUTED이면 actor-local terminal로 처리하고 다른 파티 시뮬레이션 계속.

이 절은 **일반 몬스터 패배**에만 적용하며 보스/히든보스 terminal semantics를 광범위하게 바꾸지 않는다.

---

## 8. 데이터·저장·프레젠테이션 영향

### 8.1 `run.parties[partyId].snapshots[*].injurySeverity`

- 새 NPC LIGHT는 run copy에 즉시 저장.
- 이후 `PartyPower`, legal intel, 추적 상세 정보, 후속 defeat 판정이 같은 snapshot을 읽는다.
- 기존 `nil` severity는 현재 코드처럼 `NONE`으로 해석.
- source user 계정에는 반영하지 않음.

### 8.2 `party.lastCombatDefeat`

모든 파티에 동일 outcome envelope를 기록한다.

최소 필드:

- battleKey
- defeatKind / injuryCause
- defeatNodeId / destinationNodeId
- pushbackBlocked
- hpFloorBp
- preExistingInjuryCount
- newLightCount
- routed
- plunder summary

NPC 디버깅/리플레이가 필요한 경우 party-scoped 기록을 사용하고 player DTO용 `run.lastCombatDefeat`를 재사용하지 않는다.

### 8.3 `lastNodeId`, `visited`, `discoveredNodeTypes`, trace/intel

직접 field mutation 대신 `AfterPartyRelocated`를 사용한다.

이유:

- `nodeId` 갱신.
- visited 갱신.
- 이동 trace.
- arrival trace intel.
- proximity intel refresh.

현재 플레이어 pushback과 동일한 경계를 쓰는 것이 대칭성 자체다.

### 8.4 라이벌 HUD/정보 노출

관찰:

- rival HUD는 현재 percent-only이며 injury를 직접 공개하지 않는다.
- GDD는 높은 단계의 합법적 흔적 정보에서 상대 부상 일부를 알 수 있도록 설계돼 있다.

결정:

- 대칭화만을 이유로 `BuildRivalHudPercentOnly`에 injury를 추가하지 않는다.
- pushback 후 상대 마커는 기존 legal-intel visibility 규칙을 따른다.
- 상대가 시야/합법 intel 밖으로 밀려났다면 클라이언트에 숨은 destination을 새로 노출하지 않는다.
- 부상 아이콘 추가가 필요하면 별도 legal-intel DTO를 통해서만 노출한다.

### 8.5 밀려남 연출

현재 조사 범위에서는 “라이벌 pushback 전용 애니메이션 이벤트”가 명시적으로 확인되지 않았다. 따라서 다음은 **검증 항목**이다.

1. 서버 state delta에서 같은 rival party의 `nodeId` 변경이 기존 marker 이동 연출을 자동 발생시키는지 확인.
2. 자동으로 안 되면 기존 presentation event stream에 partyId + fromNodeId + legally-visible toNodeId를 담는 pushback event를 추가.
3. 안개 밖 목적지는 실제 nodeId를 공개하지 않고 marker disappear/last-known 상태로 표현.

---

## 9. 변경 파일 계획

### 9.1 핵심 구현 파일

| 파일 | 함수/영역 | 변경 계획 |
|---|---|---|
| `RootDesk/MyDesk/Exploration/Domain/ExplorationCombatDefeatDomainLogic.mlua` | `BuildPlayerRegularCombatInjuryPlan`, `BuildPlayerRegularCombatDefeatPlan`, `CommitPlayerRegularCombatDefeatPlan`, `ApplyPlayerRegularCombatDefeat` | party-generic build/commit core 추출, player-only gate를 generic core에서 제거, player global/persistence publication 분리, v1/legacy 보호, 중복 v2 commit 경로 정리 |
| `RootDesk/MyDesk/Exploration/State/PlayerRunStateSupportLogic.mlua` | `SupportApplyRivalReplayOutcome` | player win 시 rival direct `DEFEATED` 제거, plunder 이후 generic defeat 적용 |
| `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationEncounterLogic.mlua` | `ResolveAutoEncounter`, `SupportResolveAutoRivalReplay`, `SupportApplyAutoRivalBattleOutcome` | NPC↔NPC proxy 분기, player-involved headless 유지, 모든 일반 패자 generic defeat 적용 |
| `RootDesk/MyDesk/Exploration/Domain/ManualExplorationEncounterDomainLogic.mlua` | `ResolveNpcSquadCollision` | canonical pair battle key, 순서 독립 PartyPower+seed roll, direct `DEFEATED` 제거, generic defeat 호출 |
| `RootDesk/MyDesk/Exploration/Domain/ManualExplorationSimulationDomainLogic.mlua` | `SupportAdvanceNpcPartyStep`, `SupportResolveNpcStopReason` | 새 Run에서 goal-driven command 선택, legacy random-neighbor version gate, NPC monster loss direct `DEFEATED` 제거 |
| `RootDesk/MyDesk/Exploration/Domain/ManualExplorationNodeDomainLogic.mlua` | `ResolveNodeBattle` | 일반 NPC MONSTER loss를 generic defeat transition에 연결, boss 계열 제외 |
| `RootDesk/MyDesk/Exploration/Domain/ManualExplorationEnvironmentDomainLogic.mlua` | `ChooseNpcNextNode` | 새 Run의 주 선택기에서 제거; legacy Run deterministic fallback으로 유지 |

### 9.2 재사용 중심/변경 최소 파일

| 파일 | 계획 |
|---|---|
| `RootDesk/MyDesk/Exploration/Auto/Policy/AutoExplorationDecisionLogic.mlua` | `TickStrategyPlan`/`ChooseNextNode` 재사용. manual 호출에 필요한 작은 adapter/로그 정리 외에는 전략 로직 복제 금지 |
| `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationPathfindingLogic.mlua` | weighted Dijkstra/법적 정보 경계 그대로 재사용; 별도 수동 pathfinder 추가 금지 |
| `RootDesk/MyDesk/Exploration/Policy/RivalEncounterPolicyLogic.mlua` | 현재 실제 경로. 조우 행동 판단 재사용; NPC proxy는 ATTACK이 확정된 이후만 적용 |
| `RootDesk/MyDesk/Exploration/Domain/ManualExplorationCommandDomainLogic.mlua` | 기존 command validation/transaction/gauge/`ApplyMovePartyCommand` 재사용. 필요 없는 새 command 추가 금지 |
| `RootDesk/MyDesk/Exploration/Domain/ManualExplorationPartyDomainLogic.mlua` | `AfterPartyRelocated` 재사용. 직접 node/intel 중복 구현 금지 |

### 9.3 호환/문서/검증 지원 파일

| 파일 | 변경 계획 |
|---|---|
| `RootDesk/MyDesk/Exploration/ExplorationRunVersionLogic.mlua` | 새 manual RunRuleVersion / AutoSnapshotRuleVersion freeze boundary |
| `Docs/GDD_Appendices/06_Auto_Exploration_AI.md` | “모든 전투 full headless” 문구를 “player-involved/monster/boss는 full headless, off-screen NPC↔NPC rival은 deterministic PartyPower proxy”로 정정 |
| `Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md` | `run.playerPartyId` 전용 일반 패배 제한 제거, NPC copy-only injury와 proxy 예외 명시 |
| `tools/msw/combat_defeat_regression.cjs` | generic defeat/player publication 분리, NPC symmetry, duplicate key, 30% floor 회귀 확장 |
| 필요 시 신규 `tools/msw/rival_symmetry_ai_regression.cjs` | NPC proxy 순서 독립성/goal AI dispatch/legacy gate를 정적·결정론적으로 검증 |

---

## 10. 단계별 구현 순서

### Phase 1 — 버전/호환 경계부터 고정

1. 새 RunRuleVersion/AutoSnapshotRuleVersion 결정.
2. “새 버전만 rival symmetry/proxy/manual goal AI” helper를 한 곳에서 정의.
3. 기존 v12/v5 run/snapshot이 새 behavior를 타지 않는 fixture 작성.

완료 기준:

- 구현 도중 old run 결과를 우연히 바꾸는 분기가 없다.

### Phase 2 — defeat domain을 party-generic으로 분리

1. generic plan builder 추출.
2. player-only validation을 player facade로 이동.
3. generic party-state commit 추출.
4. run-global/player persistence publication 분리.
5. existing `ApplyPlayerRegularCombatInjuryV2` 중복 경로를 generic core로 delegate하거나 제거 가능한 internal dead path로 정리.
6. existing player regression 100% 유지.

완료 기준:

- 기존 플레이어 패배 regression 결과가 byte/semantic 수준으로 동일.
- NPC generic 호출이 `COMBAT_DEFEAT_PLAYER_ONLY`를 받지 않음.
- NPC generic 호출이 `run.lastCombatDefeat`/`run.stopReason`/`resolvedCombatInjuries`를 오염시키지 않음.

### Phase 3 — player↔rival 대칭화

1. 수동 player-win rival branch 교체.
2. 자동 rival outcome 양 방향 교체.
3. plunder exactly-once retry 검증.
4. rival pushback 후 node/intel/trace 검증.

완료 기준:

- healthy rival 첫 패배는 ACTIVE.
- pre-injured rival 패배는 FORCED_ROUTED.
- player의 UI stop semantics는 기존과 동일.

### Phase 4 — NPC↔NPC proxy 정규화

1. canonical battle key helper.
2. pair-order independent roll helper.
3. synthetic loser HP normalization.
4. manual collision 연결.
5. auto encounter의 “both non-player” branch 연결.
6. shared/championship/player-involved 제외 검증.

완료 기준:

- A→B와 B→A scheduling order로 동일 collision winner가 바뀌지 않음.
- 같은 snapshot+seed는 항상 동일 winner.
- player-involved battle에서 HeadlessCombat 호출이 그대로 유지.

### Phase 5 — 수동 NPC goal AI

1. `SupportAdvanceNpcPartyStep`에 versioned decision dispatcher 추가.
2. canonical plan → `TickStrategyPlan`.
3. no-plan → `ChooseNextNode`.
4. old run → `ChooseNpcNextNode`.
5. command는 `ApplyCommand`에만 전달.
6. deferred node function/arrival window를 자동 simulator와 동일 의미로 정리.
7. AI가 기능을 포기할 때 direct MOVE가 가능한지 fixture 확인.

완료 기준:

- BOSS/TREASURE_HUNTER/MONSTER_HUNT/PARTY_HUNT/BALANCE가 서로 다른 실제 목표를 선택.
- low HP/closure/supply forced survival이 strategy보다 우선.
- 미발견 chest/boss/hidden rival 위치를 읽지 않음.

### Phase 6 — 일반 NPC 몬스터 패배 잔여 비대칭 제거

1. off-screen regular MONSTER loss를 generic defeat에 연결.
2. `SupportResolveNpcStopReason`의 direct `DEFEATED` 제거.
3. boss/hidden/dimensional paths unchanged 검증.

### Phase 7 — 문서와 회귀 스크립트 동기화

1. GDD 06 proxy exception.
2. GDD 10 party-wide regular defeat + copy-only injury.
3. regression scripts 업데이트.
4. final diff/static/runtime verification.

---

## 11. 검증 체크리스트

### 11.1 현재 baseline

조사 시점에서 다음이 통과했다.

```text
node tools/msw/combat_defeat_regression.cjs
=> COMBAT_DEFEAT_REGRESSION_PASS
```

구현 후에도 이 regression의 기존 player assertions는 모두 유지돼야 한다.

### 11.2 defeat domain 단위 시나리오

- [ ] HP 0 / injury NONE 3명 → floor 3000 이상, deterministic LIGHT rolls, routed=false.
- [ ] 기존 LIGHT 1명 → routed=true, FORCED_ROUTED.
- [ ] 기존 HEAVY 1명 → routed=true, FORCED_ROUTED.
- [ ] 이번 패배에서 처음 LIGHT가 생김 → 같은 패배에서는 ACTIVE pushback.
- [ ] 다음 다른 battle key 패배 → 기존 LIGHT 때문에 routed.
- [ ] 동일 battle key 재호출 → HP/injury/trace/plunder/resource 중복 없음.
- [ ] 열린 lastNodeId 존재 → 그 노드로 pushback.
- [ ] lastNodeId 불가 → 정렬된 열린 인접 fallback.
- [ ] 인접 노드 없음 → 현재 node 유지 + `pushbackBlocked=true`.
- [ ] NPC defeat → `party.lastCombatDefeat`는 생기지만 `run.lastCombatDefeat`는 플레이어의 기존 값 유지.
- [ ] NPC new LIGHT → `resolvedCombatInjuries`에 계정 적용용 row를 생성하지 않음.
- [ ] player defeat → 기존 `resolvedCombatInjuries`/DTO/settlement 동작 유지.

### 11.3 수동 player↔rival

- [ ] player 승리 + rival 기존 injury 없음 → plunder 1회, rival 30% floor, optional new LIGHT, pushback, ACTIVE.
- [ ] player 승리 + rival 기존 LIGHT → plunder 1회 후 FORCED_ROUTED.
- [ ] player 승리 + rival 기존 HEAVY → 동일.
- [ ] replay retry → plunder/defeat/resource reward exactly once.
- [ ] player 패배 기존 behavior 완전 회귀.
- [ ] rival pushback destination이 안개 밖이면 hidden nodeId를 UI에 새로 노출하지 않음.
- [ ] winner가 남은 node function을 다음 규칙대로 처리.

### 11.4 수동 NPC↔NPC

- [ ] cooperation roll branch unchanged.
- [ ] neutral split branch unchanged.
- [ ] combat branch same seed/snapshot deterministic.
- [ ] pair caller order 반전해도 canonical battle result 동일.
- [ ] stronger PartyPower가 통계적으로 유리하되 seed roll이 기존 scoreRange 안에서만 영향.
- [ ] healthy loser → synthetic defeat HP → 30% → LIGHT roll → pushback ACTIVE.
- [ ] pre-injured loser → FORCED_ROUTED.
- [ ] winner resource reward 1회.
- [ ] loser pushback 후 winner node occupancy 유지.
- [ ] NPC terminal 때문에 player run이 `SETTLEMENT`로 멈추지 않음.

### 11.5 자동 NPC↔NPC

- [ ] both non-player encounter가 ATTACK을 선택했을 때 HeadlessCombat을 호출하지 않음.
- [ ] COOPERATE/RETREAT 선택은 기존 encounter policy 그대로.
- [ ] player가 어느 한쪽이면 HeadlessCombat 호출 유지.
- [ ] championship/shared-round 특수 path는 기존 full fidelity 유지.
- [ ] auto plunder가 있던 path는 proxy에서도 same battle key로 exactly once.
- [ ] v5 frozen job은 old behavior, v6 job은 new proxy.
- [ ] 동일 frozen input + seed 재시도 결과 identical.

### 11.6 수동 goal AI

- [ ] canonical BOSS → 발견한 boss를 향해 weighted Dijkstra step.
- [ ] TREASURE_HUNTER + key + discovered chest → chest 방향.
- [ ] TREASURE_HUNTER + chest 미발견 → frontier exploration, hidden chest 위치 leak 없음.
- [ ] MONSTER_HUNT → legal discovered monster objective 우선.
- [ ] PARTY_HUNT → legal rival intel이 있을 때만 hunt.
- [ ] BALANCE → score matrix 기반 선택.
- [ ] pre-existing/heavy injury + known exit → ForcedSurvival가 strategy보다 우선.
- [ ] closure 임박 → escape route 우선.
- [ ] supply exhaustion gate → forbidden action 생성 안 함.
- [ ] deferred node function이 전략상 가치 있으면 USE_NODE.
- [ ] 전투 후 node function을 포기해야 하면 추가 free `SKIP_NODE` 없이 MOVE_PARTY.
- [ ] command validation 실패 시 run을 부분 mutation하지 않음.
- [ ] old version Run은 기존 `ChooseNpcNextNode` 결과를 유지.
- [ ] same run snapshot/seed/history → same command.

### 11.7 presentation/정보 보안

- [ ] rival HUD percent-only 계약 유지.
- [ ] NPC injury가 플레이어에게 무조건 노출되지 않음.
- [ ] 합법적 trace/proximity intel만 rival destination/marker 근거로 사용.
- [ ] pushback marker 이동/소멸이 server state와 일치.
- [ ] `run.lastCombatDefeat` player DTO가 NPC 패배로 바뀌지 않음.

### 11.8 정적/도구 검증

구현 후 최소:

```text
node tools/msw/combat_defeat_regression.cjs
node tools/msw/combat_regression.cjs
```

추가 regression이 만들어지면:

```text
node tools/msw/rival_symmetry_ai_regression.cjs
```

그리고:

- [ ] 변경 `.mlua`에 `mLua` 문법/타입 검증.
- [ ] 새 `any` parameter/unsafe member access 없음.
- [ ] `git diff --check`.
- [ ] 변경 파일 diff에서 기존 working-tree 변경을 덮어쓰지 않았는지 확인.
- [ ] 가능하면 Maker/서버 시뮬레이션에서 위 수동·자동 fixture 실행.

---

## 12. GDD 수정안의 핵심 문구

### 12.1 `06_Auto_Exploration_AI.md`

현재 “실제 승패는 항상 동일 서버 전투 엔진” 절대 문구를 다음 의미로 좁힌다.

- 플레이어가 참여하는 라이벌 전투, 몬스터, 보스/히든보스는 동일 headless combat engine.
- **화면 밖 NPC↔NPC 일반 라이벌 전투만** `PartyPower + deterministic seeded roll` proxy로 즉시 판정.
- proxy 패자에게도 일반 패배 injury/30%/pushback/forced-rout 규칙은 동일.
- proxy는 탐험 AI의 정찰 정보 공개 수준과 무관한 서버 내부 판정이며 클라이언트에 상대 정확 power를 새로 공개하지 않음.

### 12.2 `10_Dungeon_Exploration_Details.md`

현재 일반 패배 설명의 `run.playerPartyId에만 적용` 제한을 제거하고 다음을 명시한다.

- 규칙은 Run 안의 모든 일반 탐험 파티에 적용.
- 비동기 유저 라이벌은 사본이므로 Run 내부 injury만 변하고 원 계정에는 영향 없음.
- player-only settlement/presentation stop은 별도 ownership 규칙.
- NPC↔NPC off-screen combat은 full combat 대신 deterministic proxy를 사용할 수 있음.
- 일반 boss/hidden boss 예외는 기존 계약 유지.

---

## 13. 위험 요소와 대응

### 위험 A — NPC defeat가 플레이어 UI를 멈춤

원인: generic commit이 현재 `run.stopReason`을 그대로 설정.  
대응: party-local commit과 player global publication 분리.

### 위험 B — NPC injury가 계정 정산에 섞임

원인: 모든 new LIGHT를 `resolvedCombatInjuries`에 기록.  
대응: 이 ledger는 player facade만 기록. NPC는 run snapshot만 변경.

### 위험 C — proxy 패자가 30%보다 높은 HP로 남음

원인: headless 없이 floor만 적용.  
대응: proxy loser synthetic defeated HP 결과를 먼저 만든 뒤 floor.

### 위험 D — entrant 순서가 NPC 승패를 바꿈

원인: 현재 entrant/other 전용 turn weight.  
대응: canonical pair key + partyId별 hash roll.

### 위험 E — 수동 AI가 hidden topology/hidden target을 읽음

원인: auto decision을 일부만 복제하거나 raw graph를 직접 탐색.  
대응: `TickStrategyPlan` + `AutoExplorationPathfindingLogic`의 legal intel 경계를 그대로 호출.

### 위험 F — SKIP_NODE + MOVE로 free action

원인: “기능 건너뛰기”를 두 command로 구현.  
대응: 전략이 떠나기로 결정하면 한 행동권의 `MOVE_PARTY`만 실행.

### 위험 G — 이미 파견된 자동 작업 결과 변경

원인: snapshot version gate 없이 proxy/AI를 즉시 적용.  
대응: AutoSnapshotRuleVersion bump, old snapshot old behavior.

### 위험 H — 기존 dirty 파일 덮어쓰기

원인: 대규모 rewrite.  
대응: 함수 단위 `edit`, 변경 전후 targeted diff, 기존 사용자 변경 보존.

---

## 14. 구현 완료 승인 기준

다음이 모두 만족돼야 이 미션의 실제 구현을 완료로 판정한다.

1. 새 Run에서 일반 player/rival/NPC 패배가 동일한 pre-existing injury → 30% floor → new LIGHT → pushback/forced-rout 규칙을 사용한다.
2. healthy rival이 플레이어에게 한 번 졌다는 이유만으로 즉시 `DEFEATED` 되지 않는다.
3. NPC↔NPC 일반 전투는 player-involved headless combat을 건드리지 않고 deterministic power proxy를 사용한다.
4. proxy 결과가 entrant 순서에 의존하지 않는다.
5. NPC 패배가 `run.lastCombatDefeat`, player `run.stopReason`, 계정 `resolvedCombatInjuries`를 오염시키지 않는다.
6. 수동 rival movement가 canonical strategy에서는 `TickStrategyPlan`, legacy directive에서는 `ChooseNextNode`, old run에서는 `ChooseNpcNextNode`로 명확히 버전 분기된다.
7. 모든 새 수동 NPC command가 기존 `ApplyCommand` 경계를 통과한다.
8. legal-intel/fog-of-war 제약을 깨지 않는다.
9. 기존 player combat defeat regression이 계속 통과한다.
10. GDD 06/10이 NPC proxy 예외와 party-wide defeat semantics를 코드와 같은 의미로 설명한다.
11. 이미 진행 중인 legacy manual Run과 이미 파견된 auto snapshot은 기존 결정론으로 완주한다.

---

## 15. 최종 설계 결정 요약

- **패배 규칙:** gameplay transition은 party-generic, UI/정산 publication만 player-scoped.
- **일반 terminal state:** 새 일반 패배의 pre-injured NPC는 `FORCED_ROUTED`; legacy/특수 `DEFEATED` 의미는 보존.
- **약탈:** caller-owned, defeat 전에 exactly once, defeat domain은 summary만 보관.
- **NPC proxy:** `PartyPower + canonical seeded roll`, player-involved battle에는 적용하지 않음.
- **proxy HP:** loser를 synthetic defeated HP로 정규화한 뒤 30% floor; winner 추가 HP 손실 공식은 이번 범위에서 만들지 않음.
- **수동 AI:** 자동 의사결정/경로 커널 재사용, command execution은 기존 수동 command domain 재사용.
- **기능 포기:** 별도 free `SKIP_NODE`가 아니라 전략적 `MOVE_PARTY`.
- **정보 보안:** injury symmetry가 rival hidden info disclosure를 의미하지 않음.
- **호환:** 새 run/snapshot version에서만 behavior 전환, 과거 run/job은 그대로 완주.
