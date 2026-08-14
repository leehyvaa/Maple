# 자동 탐험 전략 Behaviour Tree 구현 계획

> 상태: 구현 계획 (아직 GDD 부록 06을 대체하지 않음)
> 작성: 2026-08-14 GPT 계획 모드 재작성
> 원본 수확: Oracle run 20260814T032102Z-ef826318926c
> 입력: Docs/Auto_Exploration_Strategy_BT_Plan.md(이전안) + Docs/Auto_Exploration_Strategy_BT_Plan_Review.md(로컬 리뷰, 비구속)
> 관련 현행 계약: [부록 06. 자동 탐험 AI 의사결정표](GDD_Appendices/06_Auto_Exploration_AI.md)

이 문서는 탐험대 큰 전략 5개와 세부전략 4개를, 안개·정찰 정보만으로 동작하는 BT-shaped 서버 AI로 옮기기 위한 **재작성 계획**이다. 현재 라이브 점수표 AI는 부록 06이 정본이며, 이 계획이 구현·검증된 뒤에만 부록을 갱신한다.

---

# 자동 탐험 전략 Behaviour Tree 재설계 구현 계획

## 0. 계획의 결론

이 계획은 **D. 기존 서버 그래프 시뮬레이터 내부의 BT-shaped mLua 정책**을 채택한다.

여기서 Behaviour Tree는 엔진 `.behaviourtree` 리소스를 월드 Entity에 장착한다는 뜻이 아니라, 기존 `SimulateFrozenSnapshotStep()` 안에서 실행되는 **결정론적 제어 흐름 계약**을 뜻한다. `Selector / Sequence / Condition / Action`, `SUCCESS / FAILURE / RUNNING` 의미를 명시하고, 장기 실행 상태는 엔진 BT 노드 인스턴스가 아니라 직렬화 가능한 `party.autoStrategyState`에 저장한다.

이 선택은 현재 저장소 구조와 가장 잘 맞는다.

* `Environment/NativeScripts/Component/AIComponent.d.mlua`의 `AIComponent`는 Entity에 AI를 부여하는 `@Component`이며, `CreateLeafNode()` callback은 프레임 `deltaTime`을 받는다.
* `Environment/NativeScripts/Misc/BTNode.d.mlua`의 `BTNode:Behave(float deltaTime)` 역시 프레임 시간 계약이다.
* `CreateLeafNode/CreateNode/SetRootNode`는 코드에서 트리를 조립할 수 있게 하지만 여전히 `AIComponent` 소유 구조다. 로드된 `.behaviourtree` Root를 순수 server `@Logic`에서 Entity 없이 한 번씩 tick하는 API는 확인되지 않았다.
* `RootDesk/MyDesk`에는 `.behaviourtree` 파일이 없고 `.behaviourDocs/bt-spec.md`도 없다. `CreateLeafNode`, `SetRootNode`, `BehaviourTreeId`, 직접 `:Behave()`를 호출하는 프로젝트 코드도 검색되지 않았다.
* 실제 자동탐험의 authoritative loop는 `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua::SimulateFrozenSnapshotStep()`이며, 파티 하나를 골라 결정 → `ManualExplorationCommandDomainLogic:ApplyCommandForAutoSimulation()` → 결과 해석 순서로 움직인다.
* `Ref/example-behaviourtree-package`의 `MoveTo`, `Chase` 구현은 `Entity`, `Transform`, `MovementComponent`를 움직이는 월드 샘플이므로 그래프 파티에 그대로 적용할 수 없다. 반대로 `Selector`, `Sequence`, `BlackboardCondition`, `Loop`, `Cooldown`, `Wait`, `SUCCESS/FAILURE/RUNNING` 패턴은 적극 재사용할 수 있다.

따라서 다음 가족들은 선택하지 않는다.

| 가족                                             | 판단     | 이유                                                                                                            |
| ---------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------- |
| A. 현 score matrix 재튜닝                          | 탈락     | 몬스터/자원 순환로, 재빌드, 숨기→재접근처럼 여러 tick에 걸친 상태 기계를 표현할 수 없다.                                                        |
| B. native `.behaviourtree` + MoveTo/Chase      | 탈락     | 샘플이 월드 Entity 이동용이며 서버의 discrete graph command 모델과 다르다.                                                       |
| C. custom `@BTNode` + `.behaviourtree` 수동 tick | 탈락     | Entity/AIComponent/deltaTime 없는 server `@Logic` 수동 tick 경로를 라이브 API에서 증명하지 못했다.                               |
| **D. BT-shaped mLua in existing simulator**    | **채택** | 현재 command kernel, frozen snapshot, replay, championship shared simulation을 그대로 보존하면서 BT 구조와 지속 상태를 추가할 수 있다. |
| E. engine BT + graph helper 혼합                 | 탈락     | B/C의 Entity·frame 계약을 유지하면서 graph helper까지 이중으로 관리하게 된다.                                                      |

`CreateLeafNode/SetRootNode`는 향후 월드 NPC용 BT 실험에는 쓸 수 있지만 **자동탐험 그래프 시뮬레이터의 대안으로는 채택하지 않는다.**

---

## 1. 이전 계획과 로컬 리뷰에서 바뀐 점

| #  | 결정         | 라이브 근거와 새 계획                                                                                                                                                                                                                                                 |
| -- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1  | **채택**     | Family D를 유지한다. `AIComponent.d.mlua`, `BTNode.d.mlua`의 Entity/frame-delta 계약과 프로젝트 내 수동 tick 사용 부재를 근거로 native BT 비채택 근거를 강화한다. `CreateLeafNode/SetRootNode`도 core 대안으로는 기각한다.                                                                               |
| 2  | **채택**     | BT를 `SUCCESS/FAILURE/RUNNING` 제어 흐름으로 정의한다. 상태는 `party.autoStrategyState`; 한 strategy tick은 최대 한 command만 방출하고 node-visit guard를 둔다.                                                                                                                         |
| 3  | **수정**     | 리뷰의 새 Phase -1 최적화 패치를 그대로 다시 구현하지 않는다. `AutoExplorationDecisionLogic:CollectTargetCandidates()`는 이미 `GetCurrentRisk` 1회, escape index, own route table, rival route tables를 결정당 캐시한다. 성능 작업은 **Phase 0 불변식 계측 → Phase 1 LegalIntel 교체와 함께 검색량 보존/감축**으로 둔다. |
| 4  | **채택**     | 이전 계획의 약 23초와 리뷰의 약 279초를 모두 acceptance target에서 제거한다. 이 세션에서는 Maker 로그를 실행/관찰하지 않았다. 기존 `DE-AUTO CHOOSE_TIMING`, `STEP_TIMING`, `DE-CHAMPIONS ROUND_SIM_TIMING`은 보존하되 정적 초 단위 목표를 쓰지 않는다.                                                                   |
| 5  | **수정**     | 첫 파동을 약 6 Condition + 8 Action 유형으로 축소한다. 다만 PARTY_HUNT의 숨기/재접근과 boss-vicinity camp는 삭제하지 않고 두 번째 구현 파동에서 명시적 상태/노드로 분리한다.                                                                                                                                   |
| 6  | **채택**     | 추살은 `> 5000bp`, 회피 override는 `>= 7000bp`. UNKNOWN이면 추살/회피 override 모두 금지한다. 같은 상대가 여러 목록에 있으면 `AVOID > COOPERATE > HUNT`; 서로 다른 상대들의 목록 중복은 허용한다.                                                                                                            |
| 7  | **수정 채택**  | `SCOUT_NODE`를 first-class intel action으로 만든다. 단 `ManualExplorationPartyDomainLogic:ScoutNearby()`는 “unvisited node type을 밝히지 않는다”고 명시되어 있으므로 fog node type 공개는 `MOVE_PARTY`로 방문해서 일어난다. `REST`는 REST/PORT, 일반 대기는 `WAIT`, 사냥 전략의 은신 대기는 `WATCH_REST`로 구분한다.  |
| 8  | **채택**     | circuit에 최소 재빌드 간격과 `BUSY / DEPLETED / PUSHED_OUT / BETTER_FOUND / BROKEN` 사유를 둔다. 현재 deferred-node 코드가 BUSY/COOLDOWN에서 계속 `WAIT`할 수 있으므로 bounded wait/rebuild가 필요하다.                                                                                        |
| 9  | **채택**     | 모든 root는 마지막에 `ExploreFrontier`, 그것도 불가능하면 `WAIT`를 반환한다. strategy×overlay 전 조합에 zero-deadlock 검증을 둔다.                                                                                                                                                        |
| 10 | **채택·구체화** | LegalIntelView, legacy ID 보존, ordinary/championship 공통 `strategyPlan`, 예제 BT 패턴 재사용을 유지한다. 단 legacy raw directive와 새 plan은 **plan 존재 여부로 구분**하여 같은 `BOSS`/`TREASURE` 문자열도 조용히 의미를 바꾸지 않는다.                                                                   |

추가로 리뷰의 “현재 runtime graph가 39/49/59” 전제는 라이브 트리 기준으로 기각한다. `DungeonCatalogLoaderLogic`에는 과거의 `ExpandRuntimeGraphVariants()` 구현이 남아 있지만 catalog load에서 호출되지 않는다. `DungeonCatalogLogic:ExpandRuntimeGraphVariants()`는 “Compatibility no-op. Catalog load keeps authored CSV sizes (13/18/21).”라고 명시한다. `DungeonGraphData.csv`와 `DungeonGraphNodeData.csv` 역시 현재 `GRAPH_21_STANDARD = N01~N21`, 즉 21개 노드다.

---

# 2. BT 실행 계약

## 2.1 한 번의 strategy tick

`SimulateFrozenSnapshotStep()`이 acting party를 고른 뒤 새 BT evaluator를 정확히 한 번 호출한다.

BT evaluator 반환 형식은 개념적으로 다음 계약을 따른다.

```text
{
    status = SUCCESS | FAILURE | RUNNING,
    command = MOVE_PARTY | SCOUT_NODE | USE_NODE | SKIP_NODE |
              REST | WATCH_REST | WAIT | ENCOUNTER_CHOICE |
              OPEN_REST_PORTS | EMERGENCY_ESCAPE |
              USE_CENTRAL_GATE | ROUT | RESOLVE_BOSS_TICK | ...,
    argument = "...",
    reason = "...",
    statePatch = {...}
}
```

규칙:

1. Condition은 보통 command 없이 `SUCCESS/FAILURE`.
2. bookkeeping action은 state만 갱신하고 command 없이 `SUCCESS`할 수 있다. 같은 tick의 부모 composite가 계속 진행한다.
3. **command가 하나라도 생성되면 그 tick의 BT traversal은 즉시 종료한다.**
4. 장기 행동이 계속 중이면 action은 command와 함께 `RUNNING`을 반환하고, 진행 상태를 `party.autoStrategyState`에 기록한다.
5. Root까지 command가 없으면 `WAIT` fallback이 반드시 command 하나를 만든다.
6. 한 tick에서 두 command를 실행하지 않는다.
7. `BT_MAX_NODE_VISITS_PER_TICK` catalog rule을 넘으면 `DE-AUTO BT_LOOP_GUARD`를 남기고 `WAIT`로 안전 종료한다.

전투/minigame/event처럼 **한 command가 일으킨 deterministic consequence를 `ResolveAutoStop()`에서 동기적으로 해결하는 것**은 strategy command 2개로 세지 않는다. “1 tick = 1 command”는 전략 선택 계층의 계약이다.

## 2.2 지속 상태

`ManualExplorationRunDomainLogic`가 만드는 각 party에 다음 직렬화 가능 상태를 추가한다.

```text
autoStrategyState = {
    schemaVersion = 1,

    phase = "",
    currentObjectiveNodeId = "",

    circuit = {
        kind = "",                 -- MONSTER | FARMING
        nodeIds = {},
        cursor = 0,
        builtAtTick = 0,
        lastRebuildTick = 0,
        lastRebuildReason = "",
        observedReadyTickByNode = {}
    },

    partyHunt = {
        mode = "EXPLORE",          -- EXPLORE | CHASE | HIDE | REAPPROACH | BOSS_CAMP
        targetToken = "",
        lastKnownNodeId = "",
        lastObservedTick = 0,
        recheckAfterTick = 0,
        lastLegalIntel = nil
    },

    lastScoutTick = 0,
    lastCommand = "",
    lastReason = ""
}
```

여기에는 authority의 최신 비공개 값을 저장하지 않는다. rival state를 저장할 때도 마지막으로 **법적으로 관찰했던 snapshot**만 기록한다.

---

# 3. 공통 Root와 전략별 BT

## 3.1 모든 신규 전략의 공통 Root

```text
Selector Root
├─ Sequence ForcedSurvival
│  ├─ C_ForcedSurvival
│  └─ A_ForcedSurvivalCommand
│
├─ Selector PartyListOverlays
│  ├─ Sequence Avoid
│  │  ├─ C_PartyOverlayMatch(AVOID)
│  │  └─ A_PartyOverlayStep(AVOID)
│  ├─ Sequence Cooperate
│  │  ├─ C_PartyOverlayMatch(COOPERATE)
│  │  └─ A_PartyOverlayStep(COOPERATE)
│  └─ Sequence Hunt
│     ├─ C_PartyOverlayMatch(HUNT)
│     ├─ C_LegalWinGate(HUNT)
│     └─ A_PartyOverlayStep(HUNT)
│
├─ Sequence IncidentalFarmingPolicy
│  ├─ C_IncidentalNodeFunction
│  └─ A_IncidentalNodeFunction
│
├─ MainStrategy(strategyPlan.strategyId)
│
├─ A_ScoutIntel                         -- 필요한 legal trace/scout 정보가 있을 때
├─ A_ExploreFrontier                    -- MOVE_PARTY로 실제 미방문 노드 공개
└─ A_WaitFallback
```

우선순위는 제품 요구 그대로다.

**ForcedSurvival → party-list overlays → aggressive-farming policy → main strategy → exploration/fallback.**

단, 현재 노드가 main strategy의 명시적 objective라면 그 노드의 `USE_NODE`는 incidental farming으로 분류하지 않는다. 예를 들어 MONSTER_HUNT circuit의 목표 몬스터는 `aggressiveFarming=false`여도 사용한다.

---

## 3.2 보스 우선 — `BOSS`

### Phase B0: 정보 없음

```text
Selector BossSeek
├─ A_ScoutIntel             -- trace/rival intel이 의미 있을 때만
└─ A_ExploreFrontier(COARSE_BOSS_BEARING)
```

* 시작점에서 실제 hidden `bossNodeId`로 BFS하지 않는다.
* 모든 파티에게 허용된 것은 **coarse boss bearing**뿐이다.
* coarse bearing은 exact boss node나 shortest path가 아니라 세션의 공개된 대략 방향/중앙 방향을 quantize한 값으로 동결한다.
* 미확인 frontier가 여러 개면 이 bearing에 가까운 visible frontier를 tie-break한다.
* node type은 방문하기 전까지 `UNKNOWN`.

### Phase B1: 보스 발견

`discoveredNodeTypes[nodeId] == "BOSS"`가 된 뒤에만 exact known boss target으로 전환한다.

```text
Selector BossKnown
├─ Sequence BossViable
│  ├─ C_BossKnownAndViable
│  └─ A_BossStep
├─ A_RecoveryOrRest
└─ A_ExploreFrontier
```

known visited topology로 보스까지 이동하고, 보스 세션에 들어가면 기존 `RESOLVE_BOSS_TICK`을 그대로 사용한다.

현재 client projection에는 raw `environment.bossHp`가 공개되지 않는다. 따라서 신규 AI도 그것을 직접 읽지 않는다. BALANCE 등의 “보스가 약해 보임”을 구현하려면 별도 **player-visible boss health band**가 정의되기 전까지 UNKNOWN으로 취급한다.

---

## 3.3 몬스터 사냥 — `MONSTER_HUNT`

### Phase M0: 탐색

```text
Selector MonsterDiscover
├─ Sequence EnoughKnownMonsterNodes
│  ├─ C_CircuitReady(MONSTER) == NEED_BUILD
│  └─ A_CircuitStep(BUILD_MONSTER)
├─ A_ScoutIntel
└─ A_ExploreFrontier
```

circuit 후보는 **이미 방문해 MONSTER/ELITE임을 아는 노드만** 사용한다.

최소 2개 이상의 유효 목표가 있을 때 loop를 구성한다. REST/PORT가 이미 알려져 있고 회복 필요성이 있으면 waypoint로 포함할 수 있다.

### Phase M1: 순환

```text
Loop MonsterCircuit
├─ C_CircuitReady(MONSTER)
└─ A_CircuitStep(MONSTER)
```

`A_CircuitStep`은 매 acting tick마다 최대 한 command를 낸다.

* 다음 목표로 `MOVE_PARTY`
* 목표 도착 + 사용 가능 → `USE_NODE`
* 짧은 known cooldown이고 기다리는 편이 유리 → `WAIT`
* REST/PORT에서 회복 필요 → `REST`
* 정보 갱신이 필요 → `SCOUT_NODE`
* route invalid → circuit state invalidate 후 같은 tick에서 가능한 새 경로/탐색 action으로 계속
* 던전 폐쇄 위험 → ForcedSurvival이 이미 root에서 선점

원격 `run.nodeStates[target]`를 미리 읽어 cooldown을 아는 것은 금지한다. 자기 파티가 사용했거나 현장에 도착해서 관찰한 ready tick만 `observedReadyTickByNode`에 기억한다.

다른 파티가 몰래 같은 노드를 사용한 경우에는 예상이 틀릴 수 있다. 그것이 의도된 정보 비대칭이다. 현장에서 `NODE_FUNCTION_BUSY` 또는 cooldown을 새로 관찰하면 재계획한다.

### circuit rebuild

허용 사유:

* `BUSY`
* `DEPLETED`
* `PUSHED_OUT`
* `BETTER_FOUND`
* `BROKEN`

`CIRCUIT_MIN_REBUILD_TICKS`를 scalar rule로 두어 BUSY/BETTER_FOUND 같은 soft 재계획을 연속으로 반복하지 않는다. `BROKEN`, `PUSHED_OUT`, 영구 `DEPLETED`처럼 현재 circuit 자체가 불가능한 경우는 즉시 invalidate할 수 있지만, 한 strategy tick 안에서 반복 rebuild loop를 돌지는 않는다.

`CIRCUIT_MAX_WAIT_TICKS`보다 오래 기다릴 상황이면 현장 대기를 중단하고 알려진 다른 circuit node 또는 frontier exploration으로 우회한다.

---

## 3.4 자원 우선 — `TREASURE` 신규 plan 의미

구조는 MONSTER_HUNT와 동일하되 `kind=FARMING`.

```text
Selector ResourceDiscover
├─ Sequence EnoughKnownFarmingNodes
│  └─ A_CircuitStep(BUILD_FARMING)
├─ A_ScoutIntel
└─ A_ExploreFrontier

Loop ResourceCircuit
├─ C_CircuitReady(FARMING)
└─ A_CircuitStep(FARMING)
```

* `GetNodeFunctionStatus()`의 global claim/cooldown 계약을 그대로 사용한다.
* depleted/consumed이면 `DEPLETED`.
* rival이 claim 중이면 무한 `WAIT`하지 않는다.
* 휴식/폐쇄/전투로 밀려남은 몬스터 circuit과 같은 규칙을 쓴다.

문자열 `TREASURE`는 legacy directive에도 존재하지만 의미를 몰래 바꾸지 않는다. 아래 ID migration 규칙처럼 **`strategyPlan`이 있으면 새 resource-circuit 의미**, 없으면 저장된 legacy directive의 기존 score semantics로 처리한다.

---

## 3.5 밸런스 — `BALANCE`

### Phase A: 초반

```text
Selector BalanceEarly
├─ A_ScoutIntel
└─ A_ExploreFrontier
```

`BALANCE_EARLY_VISITED_MIN`에 도달할 때까지는 미방문 공개가 중심이다.

### Phase B: 충분히 탐색

```text
Selector BalanceMid
├─ Sequence KnownViableBoss
│  ├─ C_BossKnownAndViable
│  └─ A_BossStep
├─ Sequence LegalWeakRival
│  ├─ C_LegalRivalCandidate
│  ├─ C_LegalWinGate(HUNT)
│  └─ A_PartyOverlayStep(HUNT)
├─ A_BestLegalKnownObjective
├─ A_ScoutIntel
└─ A_ExploreFrontier
```

“좋아 보이는 행동”은 raw graph 전체를 score하지 않고 LegalIntelView 안에서만 평가한다.

보스 health는 실제 `environment.bossHp`를 몰래 쓰지 않는다. 이후 player-visible health band가 추가되면 BALANCE의 `C_BossKnownAndViable`에 그 값을 연결한다.

---

## 3.6 탐험대 사냥 — `PARTY_HUNT`

### Phase H0: 초반 탐색

```text
Selector PartyHuntExplore
├─ A_ScoutIntel
└─ A_ExploreFrontier
```

정확히 보이지 않는 rival의 실제 현재 위치를 검색하지 않는다.

### Phase H1: 약한 상대를 합법적으로 확인

```text
Sequence ChaseWeak
├─ C_LegalRivalCandidate
├─ C_LegalWinGate(HUNT)     -- > 5000
└─ A_PartyOverlayStep(HUNT)
```

* 동일 노드 contact 또는 법적으로 marker가 보이는 위치만 chase target으로 삼는다.
* 접촉 시 `ENCOUNTER_CHOICE ATTACK`.
* 위치 lead가 사라지면 last-known 위치까지만 추적한 뒤 `SCOUT_NODE`; 새 합법 정보가 없으면 explore로 돌아간다.

### Phase H2: 강한 상대

두 번째 구현 파동에서 `A_HideAndReapproach`를 명시적 action으로 분리한다.

```text
Sequence HideStrong
├─ C_KnownRivalButBadFight
└─ A_HideAndReapproach
```

상태 전이:

```text
CHASE
  ↓ 불리한 legal estimate
HIDE
  ↓ recheckAfterTick
REAPPROACH
  ↓ last-known node/frontier로 접근
SCOUT
  ├─ 새 약한 정보 → CHASE
  ├─ 여전히 강함 → HIDE
  └─ 정보 없음 → EXPLORE
```

HIDE의 제자리 은신/회복에는 `WATCH_REST`를 사용한다. 일반 cooldown 대기는 `WAIT`이며 둘을 혼용하지 않는다.

“상대 체력이 떨어졌을 것”이라는 추정은 **시간 경과 heuristic일 뿐**, 보이지 않는 동안 실제 rival HP를 읽지 않는다. `lastLegalIntel`은 관찰 당시 값으로 동결된다.

### Phase H3: 보스 주변 매복

두 번째 구현 파동의 `A_BossVicinityCamp`.

* 보스가 아직 발견되지 않았다면 coarse bearing으로 중앙 frontier를 탐색하는 것만 허용.
* exact boss node가 발견된 뒤에만 known boss vicinity를 camp 대상으로 계산.
* nearby rival도 marker/encounter/합법 trace로 새로 관찰해야만 target이 된다.
* 본인의 boss fight가 불리하면 boss 자체에는 진입하지 않고 `WATCH_REST`, nearby known node 이동, scout를 반복한다.

---

# 4. 세부 전략과 승산 규칙

## 4.1 목록은 단일 token이 아니라 배열

신규 plan:

```text
huntTokens = { ... }
avoidTokens = { ... }
cooperateTokens = { ... }
```

각 배열은 dispatch/submission 때 nil/empty 제거, 중복 제거, stable sort한다.

기존 `RivalEncounterPolicyLogic:MatchesPartyToken()`의 안정적인 identifier matching 개념을 배열에 확장한다. ordinary snapshot에서는 `publicOwnerId/snapshotId`, championship에서는 `ownerToken/teamId`처럼 이미 frozen roster에 들어오는 식별자를 사용할 수 있다.

runtime slot `P02` 같은 일시 ID만 저장하도록 강제하지 않는다.

## 4.2 같은 상대가 여러 목록에 있을 때

평가 순서:

```text
AVOID
  → 강한 승리 override가 없으면 RETREAT/회피
  → >= 7000bp라면 AVOID가 더 이상 강제 행동을 만들지 않음

COOPERATE
  → 같은 상대가 cooperate에도 있으면 협력 시도

HUNT
  → 같은 상대가 hunt에도 있고 >5000bp일 때 공격/추격
```

즉 분류 우선순위는 **AVOID > COOPERATE > HUNT**지만, AVOID의 strong-win override가 성립한 뒤에는 다음 membership을 평가할 수 있다.

서로 다른 상대 A/B에 대한 AVOID/HUNT는 동시에 legal candidate로 존재할 수 있다. Root의 관계 우선순위와 거리/정보 신선도/stable target ID를 tie-break로 쓴다.

## 4.3 승산 추정치도 LegalIntel만 사용

현재 `ManualExplorationEncounterDomainLogic:BuildSquadEncounterIntel()`는 raw server 상태에는 실제 `otherPower`, `powerRatio`를 저장하지만 `PlayerRunStateComponent:ProjectClientEncounter()`는 `exactPowerVisible=true`일 때만 exact power를 클라이언트에 공개한다.

따라서 신규 BT는 raw `pendingEncounter.powerRatio`를 직접 쓰면 안 된다.

`RivalEncounterPolicyLogic`에 legal encounter estimator를 둔다.

* `PRESENCE_ONLY` → `UNKNOWN`
* broad/detailed tier → 공개된 power band의 **경계값**을 사용한 보수적 estimate
* exact tier → 공개 가능한 exact power 사용
* same-node encounter에서 player projection이 공개하는 HP percentage도 사용할 수 있음
* hidden equipment, hidden current HP, unseen movement는 사용하지 않음

새 scalar rules:

```text
STRATEGY_HUNT_WIN_MIN_BP = 5000        -- 비교는 >
STRATEGY_AVOID_OVERRIDE_MIN_BP = 7000  -- 비교는 >=
```

`UNKNOWN`이면:

* hunt 발동 금지
* avoid override 금지
* avoid 대상 자체는 안전 측으로 계속 회피 가능
* cooperate는 승산 gate와 무관

---

# 5. strategy ID와 동결 스키마

## 5.1 신규 canonical strategy IDs

신규 `strategyPlan.schemaVersion == 1`에서 허용:

| 제품 전략  | strategyId     |
| ------ | -------------- |
| 보스 우선  | `BOSS`         |
| 몬스터 사냥 | `MONSTER_HUNT` |
| 자원 우선  | `TREASURE`     |
| 밸런스    | `BALANCE`      |
| 탐험대 사냥 | `PARTY_HUNT`   |

`TREASURE`는 기존 문자열을 재사용하지만 **plan version이 구분자**다.

## 5.2 legacy 계약

`AutoExplorationPolicyCatalogLogic:GetRequiredDirectiveIds()`는 현재 명시적으로 persisted compatibility용 `{SAFE, FAST, TREASURE, BOSS}`를 요구한다.

이 계약을 삭제하거나 의미를 조용히 바꾸지 않는다.

* `strategyPlan.schemaVersion == 1` 존재 → 신규 BT
* `strategyPlan` 없음 + raw `directive` 있음 → legacy score kernel compatibility
* `SAFE`, `FAST`를 `BALANCE`/`BOSS` 등으로 자동 변환하지 않는다.
* legacy raw `TREASURE`, raw `BOSS`도 신규 plan 객체를 생성해 위장하지 않는다.
* 새 dispatch UI/API에서는 `SAFE/FAST`를 신규 5전략 선택지로 노출하지 않는다.
* 기존 job/replay/public snapshot의 raw directive는 계속 읽을 수 있다.

LegalIntel bug fix는 legacy path에도 적용한다. “legacy 호환”은 치트 동작까지 byte-for-byte 보존한다는 뜻이 아니라 **저장 ID와 전략 정체성을 보존**한다는 뜻이다.

## 5.3 unified `strategyPlan`

ordinary auto와 championship이 같은 DTO를 쓴다.

```text
strategyPlan = {
    schemaVersion = 1,
    strategyId = "BOSS" | "MONSTER_HUNT" | "TREASURE" | "BALANCE" | "PARTY_HUNT",

    huntTokens = {},
    avoidTokens = {},
    cooperateTokens = {},

    aggressiveFarming = false
}
```

plan은 dispatch/round submission 시점에 JSON-safe copy로 동결한다. 그 이후 UI 설정을 변경해도 진행 중 run에는 영향을 주지 않는다.

### ordinary auto

현재:

`PendingJobSupportLogic:SupportStartAutoExploration()`
→ `SupportBuildAutoFrozenSnapshot()`
→ `SupportPersistAutoJob()`
→ `ExplorationSettlementApplicationLogic:SupportSimulateAutoSettleJob()`
→ `SimulateWithFrozenSnapshot()`.

이를 다음처럼 확장한다.

* frozen snapshot에 `strategyPlan`
* job에도 요약 `strategyPlan` 또는 frozen snapshot reference
* public rival snapshot에도 해당 파티의 frozen `strategyPlan`
* simulation 시작 시 각 party에 plan stamp
* 기존 `directive`는 legacy/replay compatibility를 위해 남김

### championship

현재 `ChampionsMatchDomainLogic`은 `IsStrategy()`에서 4 IDs만 받고 `huntToken/avoidToken` 하나씩을 `match.plans`에 저장한다.

수정 후:

```text
match.plans[ownerToken] = {
    memberIds = ...,
    strategyPlan = <frozen schema v1>,
    submittedAtUtcMs = ...
}
```

`BuildPartyFromPlan` → entrants → `ChampionsSimulationDomainLogic:BuildChampionsRivalRoster()`까지 plan 전체를 전달한다.

현재 anchor만

```text
rivals.roster.playerHuntToken
rivals.roster.playerAvoidToken
```

으로 별도 주입하는 구조를 신규 plan에서는 사용하지 않는다. 여섯 entrant 각자의 `strategyPlan`이 각 party에 스탬프된다.

`simulateUntilAllPartiesStop = true`와 한 던전에서 6파티를 같이 돌리는 기존 shared-round 구조는 그대로 유지한다.

---

# 6. 최소 BT 노드/파일 인벤토리

## 6.1 첫 구현 파동: Condition 6종

1. `C_ForcedSurvival`
2. `C_PartyOverlayMatch(kind)`
3. `C_LegalWinGate(mode)`
4. `C_IncidentalNodeFunction`
5. `C_BossKnownAndViable`
6. `C_CircuitReady(kind)`

모두 mLua 함수/테이블 node다. 새 `@BTNode`를 만들지 않는다.

## 6.2 첫 구현 파동: Action 8종

1. `A_ForcedSurvivalCommand`
2. `A_ScoutIntel`
3. `A_ExploreFrontier`
4. `A_CircuitStep`
5. `A_BossStep`
6. `A_PartyOverlayStep`
7. `A_IncidentalNodeFunction`
8. `A_WaitFallback`

이 8개로 먼저 BOSS / MONSTER_HUNT / TREASURE / BALANCE와 party-list overlay의 end-to-end 골격을 완성한다.

## 6.3 두 번째 파동

PARTY_HUNT를 단순 “chase score”로 축약하지 않고 다음을 명시적으로 추가한다.

* `C_PartyHuntRecheckDue`
* `A_HideAndReapproach`
* `A_BossVicinityCamp`

필요하면 `A_PartyOverlayStep` 내부에서 임시 구현했던 상태를 이 두 action으로 승격한다.

## 6.4 수정 대상의 중심 파일

### 핵심 결정/BT

* `RootDesk/MyDesk/Exploration/Auto/Policy/AutoExplorationDecisionLogic.mlua`

  * BT composite executor
  * root/strategy builders
  * one-command decision contract
* `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua`

  * `SimulateFrozenSnapshotStep`의 유일한 strategy tick
  * strategyPlan stamping
  * choice.argument 지원
  * auto arrival와 pending encounter를 command 경계로 통합

### legal path/intel

* `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationPathfindingLogic.mlua`
* `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationRouteTableSupportLogic.mlua`

  * 실제 live 위치는 `Domain`; 과거 문서의 `/Util/AutoExplorationRouteTableSupportLogic.mlua` 경로를 따라 새 파일을 만들지 않는다.
* `RootDesk/MyDesk/Exploration/Policy/RivalEncounterPolicyLogic.mlua`

### run/command/node integration

* `RootDesk/MyDesk/Exploration/Domain/ManualExplorationRunDomainLogic.mlua`
* `RootDesk/MyDesk/Exploration/Domain/ManualExplorationCommandDomainLogic.mlua`
* `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationEncounterLogic.mlua`

`ManualExplorationNodeDomainLogic:GetNodeFunctionStatus()`는 authoritative node cooldown/claim 함수로 **유지하고 재사용**한다. 별도 node cooldown simulator를 만들지 않는다.

### freeze/storage

* `RootDesk/MyDesk/Exploration/State/PendingJobSupportLogic.mlua`
* `RootDesk/MyDesk/Exploration/Application/ExplorationSettlementApplicationLogic.mlua`
* `RootDesk/MyDesk/Shared/Storage/AsyncSnapshotLogic.mlua`
* `RootDesk/MyDesk/Champions/Domain/ChampionsMatchDomainLogic.mlua`
* `RootDesk/MyDesk/Champions/Domain/ChampionsSimulationDomainLogic.mlua`

### tuning

* `RootDesk/MyDesk/Data/Catalogs/AutoExplorationScalarRuleData.csv`
* `AutoExplorationPolicyScalarSchemaSupportLogic.mlua`

기존 `AutoDirectiveData.csv`의 closed legacy 4-ID 계약은 유지한다.

---

# 7. 실제 command와의 연결

## MOVE_PARTY

* 미방문 node를 실제로 방문해 type을 밝힘
* boss coarse bearing 이동
* circuit 이동
* rival의 legal last-known 위치 추적
* escape 이동

## SCOUT_NODE

`ManualExplorationPartyDomainLogic:ScoutNearby()`의 현재 의미를 그대로 사용한다.

* 현재 node knowledge 확인
* trace intel 탐색
* rival sensing 보조

**미방문 node type을 원격으로 밝히는 명령으로 사용하지 않는다.**

## USE_NODE / SKIP_NODE

`ManualExplorationNodeDomainLogic:GetNodeFunctionStatus()`가 source of truth다.

특히 자동 모드의 arrival 처리를 바꿔야 한다. 현재 `SimulateFrozenSnapshotStep()`의 `ARRIVAL_WINDOW`는 바로 `HandlePlayerArrivalNode()`를 호출하고, `run.autoMode == true`라서 MONSTER/FARMING을 실질적으로 즉시 실행한다. 또한 `ApplyMovePartyCommand()`의 arrival-window player 처리는 P01 중심이므로 championship 다른 human party와 대칭적이지 않다.

새 방식:

* `run.autoMode == true`인 **모든 자동 파티**는 optional MONSTER/FARMING arrival을 strategy decision 경계로 보낸다.
* championship player-semantics flag는 건드리지 않는다.
* main objective면 `USE_NODE`
* incidental FARMING + aggressiveFarming=true + 안전 → `USE_NODE`
* incidental FARMING + aggressiveFarming=false → `SKIP_NODE`
* incidental MONSTER는 현재 main/overlay가 싸움을 요구하지 않으면 `SKIP_NODE`
* EVENT/BOSS 등 기존 자동 resolution 계약은 별도로 유지하며 첫 변경에서 aggressiveFarming 의미를 억지로 확장하지 않는다.

## WAIT

* 짧은 cooldown
* generic recovery
* 다음 legal observation까지 시간 진행

무한 cooldown 대기는 금지.

## REST

`REST`는 `ManualExplorationCommandDomainLogic` 계약대로 REST/PORT에서만 사용한다.

## WATCH_REST

PARTY_HUNT의 HIDE 상태에 사용한다. 일반 circuit cooldown 용도로 사용하지 않는다.

## ENCOUNTER_CHOICE

현재 pending squad encounter는 `SimulateFrozenSnapshotStep()`에서 `ResolveAutoEncounter()`를 직접 호출해 strategy command를 건너뛴다.

신규 BT에서는 contact overlay가:

```text
ENCOUNTER_CHOICE ATTACK
ENCOUNTER_CHOICE RETREAT
ENCOUNTER_CHOICE COOPERATE
```

중 하나를 방출하도록 바꾼다.

이를 위해 simulation choice의 argument 계산을 `MOVE_PARTY` 전용이 아니라 `choice.argument` 우선으로 바꾼다.

ATTACK 후 발생하는 `RIVAL_REPLAY`는 action을 다시 고르지 않고 기존 `AutoExplorationEncounterLogic:SupportResolveAutoRivalReplay()` 계열로 결과만 해결한다.

COOPERATE의 responder context도 command 적용 직전에 기존 `BuildCooperationResponseContext()`로 준비하고 command가 끝나면 해제한다.

---

# 8. `Ref/example-behaviourtree-package` 재사용 방법

적극 재사용할 것은 **구조와 상태 의미**다.

`ChaseOrPatrol.behaviourtree`:

```text
Selector
├─ Sequence / BlackboardCondition
│  └─ chase action
└─ patrol fallback
```

이 구조를:

```text
Selector
├─ Sequence [legal target condition → chase/overlay action]
└─ exploration fallback
```

으로 대응시킨다.

`Patrol.behaviourtree`의 Sequence와 반복 이동 패턴은 monster/resource circuit에 대응시킨다.

예제 `Loop`, `Cooldown` 패턴은 다음 두 곳에 대응한다.

* circuit의 반복 cursor
* rebuild/scout/reapproach 간격

단 실제 timer는 frame seconds가 아니라 `run.elapsedTicks`/action ticks다.

`BlackboardCondition` 패턴은:

* forced survival
* boss known
* overlay match
* legal win gate
* circuit validity

에 대응한다.

`SUCCESS / FAILURE / RUNNING` 의미도 그대로 가져오되 상태는 engine node가 아니라 `autoStrategyState`에 저장한다.

재사용하지 않는 것:

* `MoveTo`
* `MoveToTarget`
* `MoveToDirection`
* `Chase`

의 `Entity`, `Transform`, `MovementComponent` 조작 코드.

이들의 **의도**만 `MOVE_PARTY` graph action으로 번역한다.

샘플 UUID를 추측하거나 복사하지 않는다. 프로젝트 `RootDesk`에는 현재 `.behaviourtree` 파일도 `.behaviourDocs/bt-spec.md`도 없으므로 신규 engine BT resource를 발명하지 않는다.

---

# 9. LegalIntelView 계약

## 9.1 원칙

BT Condition/Action에는 raw `run`/`party` authority를 blackboard로 넘기지 않는다.

현재 `AutoExplorationSimulationLogic:BuildBlackboard()`는:

* `run.environment.bossHp`
* 전체 `run.frozenNodeLayout`
* `authority = {run, party}`

를 같이 넣는다. 신규 strategy blackboard에서는 이 구조를 사용하지 않는다.

결정 계층 입력:

```text
LegalIntelView = {
    self = {...},
    visibleGraph = {...},
    discoveredNodeTypes = {...},
    currentNodeFunction = {...},
    knownRivals = {...},
    traceIntel = {...},
    bossIntel = {...},
    environment = {...},
    coarseBossBearing = ...
}
```

command 적용 계층만 authoritative run을 갖는다.

## 9.2 기존 player projection과 맞출 부분

라이브 `ManualExplorationProjectionPolicyLogic`는 이미 좋은 disclosure 기준을 제공한다.

* `ProjectClientDiscoveredNodeTypes()` — visited node만 type 공개
* `BuildClientVisibleNodeSet()` — visited + direct neighbors만 visible
* graph projection — visited endpoint를 가진 visible edge만 공개
* `CanProjectRivalMarker()` — same-node 또는 허용된 인접 sense tier
* `ProjectClientTraceIntel()` — tier에 허용된 age/direction만 공개
* `PlayerRunStateComponent:ProjectClientEncounter()` — exactPowerVisible일 때만 exact power
* `BuildRivalHudPercentOnly()` — contact rival HP는 percentage만 공개
* `ProjectClientEnvironment()` — closure/closed-edge/gate 등 visible environment만 공개하고 bossHp는 공개하지 않음

Auto domain이 Presentation layer를 직접 의존하도록 만들지는 않는다. 같은 disclosure 규칙을 domain/policy helper로 구현하고 parity test를 둔다.

## 9.3 현재 실제로 확인된 illegal look-ahead

다음 live helper는 신규 LegalIntel 작업에서 반드시 제거/수정한다.

1. `AutoExplorationDecisionLogic:GetNodeEvaluationKind()`

   * hidden actual boss ID를 특별 취급할 수 있음.
2. `AutoExplorationDecisionLogic:IsOuterZone()`

   * `BuildOuterZoneHopTable()`의 actual boss 기반 거리 사용.
3. `AutoExplorationPathfindingLogic:BuildOuterZoneHopTable()`

   * actual boss node에서 BFS.
4. `AutoExplorationDecisionLogic:GetExpectedRewardScore()`

   * 실제 `CountActivePartiesAtNode()` occupancy 사용.
5. `GetTacticalAdjustment()`

   * `run.partyOrder`와 actual `other.nodeId` 참조.
6. `GetUncertaintyPenalty()`

   * unseen rival의 actual 위치가 candidate와 같은지 검사.
7. `GetCompetitionPenaltyWithRoutes()`

   * 실제 rival 위치에서 계산한 route table 사용.
8. `AutoExplorationRouteTableSupportLogic:BuildRivalRouteTables()`

   * 모든 active rival의 실제 현재 node를 출발점으로 route 생성.
9. `AutoExplorationPathfindingLogic:GetEntryRiskCost()`

   * candidate node에 실제 rival이 있는지, 실제 power가 어떤지 읽음.
10. `GetCurrentRisk()`

    * trace gate 뒤에서도 rival의 **현재 actual node/power**를 사용할 수 있음. stale observation 값이어야 한다.
11. `GetBossProximity()`

    * boss 발견 여부를 확인하기 전에 actual boss route를 계산하고 raw boss state를 포함.
12. `AutoExplorationSimulationLogic:BuildBlackboard()`

    * raw bossHp/full node layout/authority 참조를 decision blackboard에 제공.

LegalIntel 이후 신규 전략 helper의 금지 규칙:

```text
unknown node type → score/route objective가 될 수 없음
unseen rival actual node → 읽지 않음
unseen rival current HP/power → 읽지 않음
undiscovered boss nodeId/path/HP → 읽지 않음
unknown node function cooldown → 읽지 않음
```

## 9.4 coarse boss exception

허용되는 coarse boss 정보는 exact boss ID에서 역산한 hop table이 아니다.

세션 생성 시 모든 파티에 같은 수준의:

```text
coarseBossBearing = N | NE | E | SE | S | SW | W | NW | CENTERWARD
```

같은 coarse 값만 frozen public input으로 제공한다.

이 값은 frontier tie-break에만 사용한다.

보스가 실제로 발견되기 전:

* `GetBossProximity()` exact path 금지
* boss-neighbor camp 금지
* boss shortest-path 금지

---

# 10. 성능 위치와 검색 불변식

새 별도 “Phase -1 optimization implementation”은 만들지 않는다. 이유는 리뷰가 요구한 핵심 최적화가 이미 라이브 코드에 들어왔기 때문이다.

`CollectTargetCandidates()`는 현재:

* `cachedDecisionRisk = GetCurrentRisk()` 1회
* `BuildClosureEscapeIndex()` 1회
* `BuildPartyRouteTable()` 1회
* rival별 route table 1회
* 각 candidate는 이 table을 재사용

한다.

따라서 첫 단계는 **현재 최적화를 다시 작성하는 것**이 아니라 그것이 퇴행하지 않도록 계측하고, LegalIntel에서 all-rival exact routes를 legal-rival routes로 줄이는 것이다.

추가 로그 제안:

```text
DE-AUTO SEARCH_COUNTS
party=P01
ownRouteTables=1
legalRivalRouteTables=N
escapeIndexes=1
perCandidateFullSearch=0
bossHiddenReverseSearch=0
```

완료 불변식:

* normal decision당 own whole-graph route expansion ≤ 1
* escape whole-graph index ≤ 1
* per-candidate Dijkstra/full route search = 0
* rival route expansion은 **정확한 legal 위치를 가진 rival 수 이하**
* boss undiscovered 시 actual boss에서 시작하는 reverse/BFS search = 0

Phase 0에서 계측만 추가하는 patch는 동일 frozen input에 대해 **simulation signature byte-identical**이어야 한다.

Phase 1 LegalIntel부터는 정보 사용 방식 자체가 달라지므로 이전 signature와 같을 필요는 없다. 대신 같은 frozen seed + 같은 legal intel을 두 번 실행하면 동일 signature가 나와야 한다.

Maker가 나중에 실제 `CHOOSE_TIMING/STEP_TIMING/ROUND_SIM_TIMING`을 재측정하기 전까지 초 단위 acceptance target은 두지 않는다.

---

# 11. 구현 단계

## Phase 0 — 현재 계약/성능 불변식 잠금

행동 변경 없이 다음을 먼저 고정한다.

* authored graph 13/18/21 기준 probe
* `ExpandRuntimeGraphVariants()`가 current catalog load에 호출되지 않는다는 assertion/search
* existing route-cache 경로에 `SEARCH_COUNTS`
* strategy tick 전후 signature regression fixture

Done when:

```text
DE-AUTO SEARCH_COUNTS ... perCandidateFullSearch=0
DE-GRAPH_LAYOUT ... source=AUTHORED
```

동일 frozen fixture의 signature가 instrumentation 전후 byte-identical.

`DE-EXPLORATION GRAPH_EXPANDED`를 성공 기준으로 요구하지 않는다. 현재 load path에서는 그 expansion이 실행되지 않는 것이 정상이다.

---

## Phase 1 — LegalIntelView와 legacy scorer 정화

먼저 정보 경계를 고친다. BT를 얹은 뒤 치트를 제거하는 순서로 가지 않는다.

작업:

* `BuildLegalIntelView(run, party)`
* visited/frontier graph projection
* projected rival positions
* legal trace snapshot
* legal current node function
* hidden boss coarse bearing
* boss discovered 이후만 exact target
* raw `BuildBlackboard` decision 사용 제거
* 위 12개 illegal helper를 LegalIntel 입력으로 변경
* all-rival route tables → legally located rival route tables

Done when:

```text
DE-AUTO LEGAL_INTEL party=P01
visited=<n> visible=<n> rivals=<n> bossKnown=false
DE-AUTO SEARCH_COUNTS ... bossHiddenReverseSearch=0
```

검증용 static search/probe에서 신규 decision 경로가 hidden boss ID, unseen `other.nodeId`, unseen raw `other.power`를 직접 참조하지 않는다.

---

## Phase 2 — strategyPlan v1 동결/legacy migration

작업:

* strategyPlan validator
* array normalization
* ordinary frozen snapshot/job/public snapshot
* championship match plan/entrant/rival roster
* party plan stamping
* `party.autoStrategyState`
* legacy raw directive fallback

`AutoDirectiveData.csv`의 4 legacy row와 `GetRequiredDirectiveIds()`는 변경하지 않는다.

Done when:

```text
DE-AUTO STRATEGY_PLAN_FROZEN version=1 strategy=MONSTER_HUNT hunt=2 avoid=1 cooperate=1 farm=true
DE-CHAMPIONS STRATEGY_PLAN_FROZEN owner=<...> strategy=<...>
DE-AUTO LEGACY_DIRECTIVE_FALLBACK directive=SAFE
```

새 plan과 legacy job을 각각 round-trip JSON-safe 저장/복구한다.

---

## Phase 3 — BT executor + 공통 Root

작업:

* Selector/Sequence evaluator
* statuses
* node-visit guard
* statePatch
* one-command short circuit
* ForcedSurvival
* party overlay slots
* incidental node slot
* fallback

`ChooseNextNode()`는 legacy wrapper 역할을 보존할 수 있고, 신규 plan은 `TickStrategyPlan()` 같은 명확한 entry로 분리한다. 새 `@Logic`은 만들지 않고 기존 `AutoExplorationDecisionLogic`가 소유한다.

Done when:

```text
DE-AUTO BT_TICK party=P01 strategy=BOSS status=RUNNING command=MOVE_PARTY visits=<n>
```

한 `BT_TICK` trace에 strategy command가 두 개 이상 기록되는 경우 0건.

guard trigger fixture는 `WAIT`로 종료되고 hang하지 않는다.

---

## Phase 4 — BOSS / MONSTER / TREASURE / BALANCE

BOSS coarse seek → discover → assault.

MONSTER/TREASURE:

* known targets
* circuit build
* serialized cursor
* observed cooldown memory
* REST/WAIT
* rebuild reasons

BALANCE:

* early frontier
* legal weak-rival opportunity
* known boss viability
* legal utility fallback

Done when:

```text
DE-AUTO CIRCUIT_BUILD kind=MONSTER nodes=<...>
DE-AUTO CIRCUIT_STEP ...
DE-AUTO CIRCUIT_REBUILD reason=BUSY|DEPLETED|PUSHED_OUT|BETTER_FOUND|BROKEN
DE-AUTO BOSS_DISCOVERED party=<...> node=<...>
```

미발견 boss fixture에는 exact boss target/path trace가 존재하지 않는다.

---

## Phase 5 — arrival USE/SKIP + 적극적 파밍

현재 auto arrival의 implicit immediate node execution을 전략 경계로 옮긴다.

`run.autoMode == true`인 모든 acting party에 동일하게 적용한다. `run.championshipSharedRound` player semantics를 재도입하지 않는다.

Done when:

같은 frozen fixture에서:

```text
aggressiveFarming=false
→ incidental FARMING arrival
→ DE-AUTO BT_TICK ... command=SKIP_NODE

aggressiveFarming=true
→ same arrival
→ DE-AUTO BT_TICK ... command=USE_NODE
```

ForcedSurvival/party overlay가 켜진 경우에는 farming이 억제된다.

MONSTER_HUNT의 목표 MONSTER, TREASURE의 목표 FARMING은 flag와 무관하게 objective로 사용된다.

---

## Phase 6 — multi-list encounter와 PARTY_HUNT

작업:

* `huntTokens[]`, `avoidTokens[]`, `cooperateTokens[]`
* legal win estimator
* > 5000 / >=7000
* UNKNOWN rules
* same-party conflict order
* `ENCOUNTER_CHOICE` command boundary
* hide/reapproach
* boss vicinity camp

현재 `ResolveAutoEncounter()`가 직접 action까지 정하는 구조를:

1. BT/policy가 legal action 결정
2. `ENCOUNTER_CHOICE` command 적용
3. 기존 encounter domain
4. `RIVAL_REPLAY`일 때 existing headless resolution

으로 분리한다.

Done when:

```text
DE-AUTO PARTY_OVERLAY relation=AVOID ...
DE-AUTO PARTY_OVERLAY relation=COOPERATE ...
DE-AUTO PARTY_OVERLAY relation=HUNT winBp=...
DE-AUTO PARTY_HUNT mode=HIDE|REAPPROACH|BOSS_CAMP
```

로그에 unseen rival의 실제 위치/HP는 포함하지 않는다.

---

## Phase 7 — championship six-party 동일 커널

별도 championship AI를 만들지 않는다.

`SimulateSharedChampionshipRound()`은 현재처럼:

* 하나의 frozen dungeon
* 6 entrant
* `simulateUntilAllPartiesStop=true`
* 같은 `SimulateWithFrozenSnapshot()`
* 같은 `SimulateFrozenSnapshotStep()`

을 사용한다.

달라지는 것은 각 party가 자신의 full `strategyPlan`을 갖는다는 점뿐이다.

Done when:

* 6 party 모두 `BT_TICK`을 같은 evaluator에서 기록
* anchor P01만 USE/SKIP 정책을 갖는 현상 없음
* 각 owner replay의 strategyPlan이 해당 entrant 제출값과 일치
* same seed/entrants/plans → same signature
* replay POV stamping은 전략 결과를 변화시키지 않음

---

## Phase 8 — Maker 검증 및 문서 정리

Maker에서 아래 proof scenarios를 실행한 뒤에만 실제 성능 수치를 문서에 기록한다.

측정 후에도 threshold는 wall-clock 한 숫자보다 search count + regression 추세를 우선한다.

GDD 갱신 시:

* 기존 4 legacy directive 설명은 persisted compatibility 섹션으로 이동
* 신규 5 strategyPlan과 4 overlays를 authoritative auto-strategy 섹션으로 명시
* championship MVP의 “보스/몬스터/자원/밸런스” 문구와 신규 IDs를 일치시킴
* PARTY_HUNT가 일반 auto에도 존재하는 점 명시
* 정보 공개 규칙/대략 boss bearing 명시

---

# 12. Maker proof scenarios

## 12.1 Fog-only / 정보 없음

* 시작 시 visited start 외 type UNKNOWN.
* BOSS/BALANCE/PARTY_HUNT 모두 hidden node type을 target reason에 기록하지 않아야 함.
* node를 실제 방문한 뒤에만 type 기반 전략 전환.

## 12.2 Hidden boss shortest-path 금지

boss 미발견 상태에서:

* actual boss ID를 바꿔도 coarse bearing이 동일한 fixture라면 초기 decision이 변하지 않아야 함.
* `bossHiddenReverseSearch=0`
* exact boss path/edge distance trace가 없어야 함.

boss 발견 뒤에는 known route 사용 허용.

## 12.3 Monster circuit

* legal하게 몬스터 2개 이상 발견
* circuit 구축
* A→B→A 반복
* own observed cooldown에 맞춰 WAIT/다른 목표 이동
* dungeon closure 때 ForcedSurvival이 loop를 끊음

## 12.4 Rival이 circuit cooldown 교란

다른 party가 node를 먼저 사용하되 actor가 사전에 알 수 없게 구성.

actor는 미리 행동을 바꾸면 안 된다.

도착 후 BUSY/COOLDOWN을 관찰한 뒤에만:

* 짧으면 WAIT
* 길면 `BUSY` rebuild 또는 frontier exploration

## 12.5 PUSHED_OUT

circuit 중 rival battle 후 다른 node로 밀려난다.

* stale cursor를 그대로 따라가지 않음
* `PUSHED_OUT`
* 새 legal circuit 또는 explore

## 12.6 Hunt gate

같은 hunt target 접촉:

* legal estimate `5000` → 공격 안 함
* `5001` → 공격 허용
* UNKNOWN → 공격 안 함

## 12.7 Avoid override

avoid target:

* UNKNOWN → 회피
* `6999` → 회피
* `7000` → avoid 강제 해제 가능

같은 상대가 avoid+cooperate+hunt에 있으면 실제 평가 순서가 AVOID→COOPERATE→HUNT인지 확인.

## 12.8 SCOUT

`SCOUT_NODE` 실행 전/후:

* trace intel은 변경 가능
* 미방문 node type은 계속 UNKNOWN

즉 SCOUT를 원격 fog reveal로 잘못 구현하지 않았음을 증명.

## 12.9 적극적 파밍

동일한 incidental FARMING node:

* off → `SKIP_NODE`
* on → `USE_NODE`

ForcedSurvival 또는 active party-list overlay가 있으면 on이어도 farming보다 그것이 우선한다.

## 12.10 PARTY_HUNT hide/reapproach

강한 rival 접촉:

* RETREAT/HIDE
* WATCH_REST
* 실제 unseen rival HP를 변경해도 reapproach timer 전 결정에는 영향 없음
* timer 후 last-known 위치로 접근
* SCOUT/재접촉으로 새 legal intel 확보 후에만 CHASE 결정

## 12.11 Boss camp

boss 미발견 → exact boss neighbor camp 금지.

boss 발견 → known vicinity camp 허용.

## 12.12 Deadlock-zero matrix

5 main strategies × 다음 overlay 상태를 전부 조합:

* none
* hunt
* avoid
* cooperate
* hunt+avoid
* hunt+cooperate
* avoid+cooperate
* all three
* aggressiveFarming on/off

각 case의 한 strategy tick은:

* command 정확히 1개를 반환하거나
* 결국 `WAIT` fallback에 도달

해야 한다.

`RUNNING`인데 command/state progress 둘 다 없는 경우는 실패.

## 12.13 Championship 6-party same kernel

서로 다른 5전략/overlay 조합을 6 entrant에게 배치한다.

* 같은 dungeon
* 같은 step function
* party별 plan 사용
* P02~P06도 arrival USE/SKIP 가능
* 별도 championship decision code 없음

## 12.14 Search-count invariant

13/18/21 authored graph 각각:

```text
perCandidateFullSearch = 0
ownRouteTables <= 1 / decision
escapeIndexes <= 1 / decision
legalRivalRouteTables <= legallyLocatedRivals
bossHiddenReverseSearch = 0 before discovery
```

Maker가 실제 시간을 측정하면 `CHOOSE_TIMING`, `STEP_TIMING`, `ROUND_SIM_TIMING` 추세를 별도 기록한다. 현재 계획에는 관찰하지 않은 23초/279초를 넣지 않는다.

---

# 13. 건드리지 않을 것

* 신규 Pro 상품/권한
* `ROUND_PREP_MS`
* 6000/4000 coefficient 변경
* `run.championshipSharedRound`를 다시 “모든 파티가 player” 의미로 사용하는 변경
* shared championship의 6-party one-run 구조
* raw `.ui` JSON 직접 편집
* `.codeblock` hand edit
* dummy AI Entity 생성
* graph party에 `MovementComponent` 부착
* `Ref/example-behaviourtree-package`의 MoveTo/Chase 월드 이동 코드 복사
* sample UUID 추측
* legacy `SAFE/FAST/TREASURE/BOSS` persisted ID 삭제
* `ManualExplorationNodeDomainLogic`를 복제한 별도 cooldown simulator
* 벽시계 seconds 기반 BT `Wait`
* hidden boss 실제 node에서 시작하는 pre-discovery BFS
* unseen rival 실제 위치/HP/power를 전략 look-ahead에 주입

UI가 후속으로 필요하면 기존 지침대로 `_UIScreenStateLogic:Navigate(...)`와 UIBuilder 경로를 사용한다.

---

# 14. 위험과 대응

## 위험 1 — “보스 상태가 안 좋아 보임”의 현재 공개 데이터 부족

현재 player environment projection은 bossHp를 공개하지 않는다. raw `environment.bossHp`를 BALANCE에 쓰면 다시 치트가 된다.

대응: 첫 구현은 boss known + own viability까지만 사용한다. 제품에서 상대적으로 약해진 boss를 판단하게 하려면 **player-visible coarse boss health band**를 먼저 정의하고 UI/player projection과 AI LegalIntelView 양쪽에 동시에 추가한다.

## 위험 2 — legacy와 신규 `BOSS/TREASURE` 문자열 충돌

문자열만 보면 old/new 의미가 겹친다.

대응: `strategyPlan.schemaVersion` 존재 여부를 절대적인 discriminator로 사용한다. legacy raw directive를 자동 신규 plan으로 변환하지 않는다.

## 위험 3 — arrival 정책 변경의 범위

현재 auto는 node arrival에서 node function을 즉시 실행하는 경로가 많다. 모든 것을 한 번에 choice화하면 EVENT/BOSS 등 다른 게임 계약까지 바꿀 수 있다.

대응: 첫 변경은 사용자가 실제로 요구한 optional MONSTER/FARMING `USE_NODE/SKIP_NODE`에 한정하고, EVENT/BOSS 결과 처리는 기존 resolver를 유지한다.

## 위험 4 — encounter command boundary 리팩터링

현재 auto encounter는 action 선택과 rival replay resolution이 한 함수에 섞여 있다. `ENCOUNTER_CHOICE`로 분리하면 cooperation response와 `RIVAL_REPLAY` 처리가 깨질 수 있다.

대응: action selection과 post-command replay resolution만 분리하고 기존 `ManualExplorationEncounterDomainLogic`, `SupportResolveAutoRivalReplay` 구현 자체는 재사용한다. ATTACK/RETREAT/COOPERATE 각각 regression fixture를 만든다.

## 위험 5 — LegalIntel 정화가 legacy 결과도 바꿈

현재 legacy scorer에 실제 omniscient 읽기가 존재하므로 고치면 과거 seed signature와 달라질 수 있다.

대응: migration 전후 replay schema/version을 명시한다. Phase 0 instrumentation까지만 byte-identical을 요구하고, LegalIntel 이후에는 **동일한 새 버전 입력끼리의 결정론**을 acceptance로 삼는다.

## 위험 6 — circuit thrash 또는 과도한 대기

작은 authored graph와 공유 cooldown 때문에 너무 자주 재빌드하거나 반대로 오래 기다릴 수 있다.

대응: `CIRCUIT_MIN_REBUILD_TICKS`, `CIRCUIT_MAX_WAIT_TICKS`, rebuild reason trace를 data-driven scalar로 두고 Maker에서 조정한다. 벽시계 기반 값은 쓰지 않는다.

## 위험 7 — rival win estimate가 실제 전투 승률로 오해될 수 있음

현재 공개 정보는 tier/band 중심이고 실제 전투 모델 전체를 공개하지 않는다.

대응: 이를 “실제 확률”이라고 가정하지 말고 legal intel에서 도출한 **결정용 보수 추정 bp**로 정의한다. UNKNOWN은 절대로 50/70 gate를 통과시키지 않는다.

## 위험 8 — ordinary/championship identifier 차이

ordinary는 public snapshot ID 계열, championship은 owner/team token 계열을 사용한다.

대응: 배열을 runtime slot ID에 묶지 않고 기존 `MatchesPartyToken()`의 identifier matching 개념을 확장한다. dispatch 시 정규화하고 stable sort하여 같은 frozen roster에서 같은 결과를 보장한다.

## 위험 9 — 실제 성능 수치 미확인

이 작업에서는 Maker play/log를 실행하지 않았으므로 현재 wall-clock baseline을 확정할 수 없다.

대응: 먼저 검색 횟수 불변식과 결정론을 통과시키고, Phase 8 Maker 측정에서 실제 시간을 새로 기록한다. 과거 문서의 23초나 리뷰의 279초를 acceptance 숫자로 재사용하지 않는다.
