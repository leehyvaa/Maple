# Champions 60-Second AI Fill Matchmaking — Implementation Plan (2026-08-15)

[PLAN_DECISION]

- 이 문서는 `Docs/mission_champions_ai_fill_matchmaking_plan.md`의 **구현 계획 수립 미션** 결과다. 이번 미션에서는 `.mlua`, `.csv`, `.userdataset`, `.ui` 실제 구현을 수정하지 않고 계획 문서만 추가한다.
- 정확한 작업공간은 `C:\DungeonExplorers`이며 현재 checkout의 실제 코드와 데이터 계약을 기준으로 작성했다.
- 현재 챔피언십 revamp는 이미 season schema v6, 3단계 `PRELIMINARY -> MAIN_TOURNAMENT -> FINALS`, group placement 보상, `qualifiedMain`/`qualifiedFinals`, CAS 기반 shared season 저장 구조를 사용한다. 이번 작업은 그 구조를 되돌리지 않고 **매칭 큐 대기/AI fill/전략 기억/절차 생성/AI 정산 격리**만 확장한다.
- 기존 작업 트리에는 챔피언십 및 다른 시스템의 사용자 미커밋 변경이 다수 존재한다. 구현 시 전체 파일 overwrite가 아니라 surgical edit를 사용하고 현재 replay privacy, 3단계 진출/보상, monthly championship 변경을 보존한다.
- `Environment/config`의 실제 `CoreVersion`은 `26.7.0.0`이며 현재 프로젝트 요구 버전과 일치한다.
- 핵심 제품 규칙은 다음으로 고정한다.
  1. 같은 리그/단계 큐에 실제 사용자 6명이 모이면 즉시 6인 매치를 만든다.
  2. 첫 대기자의 `queuedAtUtcMs` 기준 60,000ms가 지났는데 실제 사용자가 6명 미만이면 현재 대기자를 모두 넣고 빈 슬롯을 AI로 채워 6인 매치를 만든다.
  3. AI fill은 먼저 같은 리그/단계 자격을 가진 **다른 실제 등록자의 frozen 9인 roster**를 ghost source로 사용한다.
  4. 한 매치 안에서 동일 실제 `ownerToken`은 human/ghost source를 합쳐 최대 한 번만 사용한다.
  5. ghost donor가 부족하면 현재 리그/단계 등록자 combatant 평균을 기반으로 deterministic procedural 9인 roster를 생성한다.
  6. ghost/procedural AI는 placement 경쟁에는 참가하지만 어떤 실제 registration의 경기 수, 진출 플래그, 보상 entitlement, `settledRewardTier`도 변경하지 않는다.

[CURRENT_ARCHITECTURE_FINDINGS]

1. `ChampionsMatchDomainLogic:JoinQueue()`의 현재 `season.queues[league:phase]` 항목은 plain `ownerToken` string이다.
2. 현재 readiness는 `#queue >= MATCH_PLAYER_COUNT` 또는 Maker의 `MAKER_FILL_ENABLED == 1`이며, Release에서 인원이 부족하면 timeout 없이 계속 대기한다.
3. 현재 Maker `FillMakerPlayers()`는 같은 league registration을 fill source로 쓴 뒤 부족하면 `players[1].registrationId`를 여러 번 복제한다. 따라서 동일 실제 roster가 한 매치에 중복될 수 있다.
4. 현재 fill slot의 `ownerToken`은 `MAKER:<registrationId>` 또는 `MAKER:BOT:<index>`다. 새 ghost가 donor의 실제 `ownerToken`을 그대로 쓰면 `FindActiveMatch(season, ownerToken)`이 donor 본인의 실제 매치로 오인할 수 있으므로 반드시 **AI slot token과 source owner token을 분리**해야 한다.
5. `ResolveRound()`은 `season.registrations[player.registrationId]`에서 roster를 찾는다. procedural AI는 실제 registration에 삽입하면 참가자/보상 authority를 오염시키므로 별도 synthetic source path가 필요하다.
6. `AutoPlanForFill()`은 현재 AI slot 순번으로 5개 canonical strategy를 돌려 쓰고, 같은 매치의 상대 ownerToken으로 hunt/avoid/cooperate target까지 생성한다. 실제 사용자의 최근 제출 전략을 기억하지 않는다.
7. `SubmitRound()`은 current-match `match.plans[ownerToken]`만 저장하고 registration에 최신 strategy를 기록하지 않는다.
8. 현재 strategy plan schema에는 top-level `huntToken`/`avoidToken` 외에 normalized `strategyPlan.huntTokens`, `avoidTokens`, `cooperateTokens`가 있다. top-level 두 필드만 비워서는 이전 매치 상대 token이 nested plan에 남는다.
9. `FinishMatch()`은 모든 6 slot을 score 순으로 ranking하되 `player.isFill ~= true`인 경우에만 `RecordStagePlacement()`를 호출한다. 이 방향은 맞지만, 새 ghost/procedural 계약에서는 `isAi`와 owner/registration 일치까지 함께 검사하는 defense-in-depth가 필요하다.
10. `SimulateSharedChampionshipRound()`도 `isFill ~= true`인 slot에만 replay job을 만든다. 새 AI는 `isFill=true`를 계속 유지하면 기존 human-only replay ownership과 호환된다.
11. `ChampionsRuleData.csv`는 현재 31 rows이고 `DataSetManifestData.csv`도 `ChampionsRuleData` minimum row count를 31로 선언한다.
12. `ChampionsLeagueCatalogLogic:LoadRules()`는 CSV에 임의 key를 추가하는 방식이 아니라 `BuildRuleSpecs()`의 정확한 required key set과 unit/range를 검증한다. 따라서 `MATCH_QUEUE_TIMEOUT_MS`는 CSV와 catalog spec을 반드시 같은 change set에서 추가해야 한다.
13. `GetSeason()`은 `LoadAndAdvanceSeason()`을 통해 season을 load/advance/CAS-save할 수 있지만, 현재 `AdvanceSchedule()`은 queue timeout을 처리하지 않는다.
14. Headquarters Champions 화면은 진입 또는 Refresh 버튼에서 `GetSeason`을 호출한다. 다른 서버 인스턴스의 6번째 참가자가 매치를 만들었거나 timeout이 지났음을 기존 클라이언트가 자동으로 발견하는 push 채널은 현재 없다.
15. 등록 roster combatant는 `maxHp`, `attack`, `magic` 외에도 `power`, `stats`, role/range, skills 등 frozen simulation 계약을 가진다. 특히 `ChampionsSimulationDomainLogic:ComputeFairPower()`는 `combatant.power`를 직접 합산하므로 procedural fallback에서 HP/Attack/Magic만 바꾸고 `power`를 방치하면 실제 난이도가 평균과 달라진다.

[TARGET_STATE_INVARIANTS]

### Queue invariant

```text
queueKey = <league>:<phase>
queue item = {
  schemaVersion = 1,
  ownerToken = <real human public owner token>,
  queuedAtUtcMs = <server UTC elapsed ms>
}
```

- queue에는 human owner만 들어간다. AI는 queue에 넣지 않는다.
- 한 queue 안에서 동일 `ownerToken`은 한 번만 존재한다.
- FIFO authority는 배열 순서이고, timeout authority는 첫 유효 entry의 `queuedAtUtcMs`다.
- `nowUtcMs - oldest.queuedAtUtcMs >= MATCH_QUEUE_TIMEOUT_MS`일 때 timeout fill 가능하다.
- 6명 이상이면 timeout과 무관하게 앞의 6명으로 즉시 match를 만든다.
- 6명 매치 생성 후 1~5명이 남아 있고 그 남은 첫 entry도 이미 timeout이면 같은 CAS mutation 안에서 다음 AI-filled match까지 처리할 수 있다.
- phase가 바뀐 뒤 이전 `league:phase` queue는 매치를 만들지 않고 폐기한다. phase close가 timeout과 같은 순간이면 **schedule phase validity가 우선**한다.

### AI participant invariant

Human player:

```text
{
  ownerToken = <real owner>,
  registrationId = <real registration>,
  isFill = false,
  isAi = false,
  ...match-local score/injury fields...
}
```

Ghost AI player:

```text
{
  ownerToken = "AI:<matchIdentity>:S<slot>",       -- simulator/match-local token
  sourceOwnerToken = <donor real owner>,           -- server-only audit/dedupe source
  registrationId = <donor registrationId>,         -- frozen 9-roster lookup
  isFill = true,
  isAi = true,
  aiSourceKind = "GHOST",
  frozenStrategyId = <sanitized latest strategy or "">,
  frozenStrategyPlan = <sanitized plan or nil>,
  ...match-local score/injury fields...
}
```

Procedural AI player:

```text
{
  ownerToken = "AI:<matchIdentity>:S<slot>",
  sourceOwnerToken = "",
  registrationId = "",
  isFill = true,
  isAi = true,
  aiSourceKind = "PROCEDURAL",
  proceduralProfile = {
    schemaVersion = 1,
    seed = <stable integer>,
    avgMaxHp = <integer>,
    avgAttack = <integer>,
    avgMagic = <integer>,
    avgPower = <integer>,
    templateRegistrationId = <eligible frozen-shape source>
  },
  frozenStrategyId = "",
  frozenStrategyPlan = nil,
  ...match-local score/injury fields...
}
```

중요: procedural 9인 roster 전체를 season aggregate에 복제해 저장하지 않는다. `proceduralProfile`의 frozen averages + deterministic seed + immutable template registration reference만 저장하고 `ResolveRound()`에서 동일 9인 roster를 재생성한다. 이렇게 하면 최대 5 AI x 9 combatant raw copy로 shared season payload가 커지는 것을 막으면서 round 간 동일 synthetic IDs와 동일 stats를 보장한다.

### Human-vs-AI authority invariant

실제 registration을 변경할 수 있는 조건을 한 helper로 중앙화한다.

```text
IsHumanParticipant(player, registration) ==
    player ~= nil
    and player.isFill ~= true
    and player.isAi ~= true
    and registration ~= nil
    and registration.ownerToken == player.ownerToken
```

`RecordStagePlacement`, qualification, match-played counters, settlement materialization과 향후 추가될 participant mutation은 이 조건을 통과한 slot에만 허용한다.

[1. DATA / CSV PLAN]

### `RootDesk/MyDesk/Data/Catalogs/ChampionsRuleData.csv`

현재 31행 뒤에 다음 rule을 추가한다.

```text
32,MATCH_QUEUE_TIMEOUT_MS,60000,MILLISECONDS,6인 미충족 시 AI 채우기를 시작하는 매칭 대기 시간,true
```

- `ROUND_PREP_MS=60000`을 재사용하지 않는다. round 준비 시간과 matchmaking timeout은 별도 운영 파라미터이며 의미가 다르다.
- `MATCH_PLAYER_COUNT=6`은 그대로 authority다.
- `MAKER_FILL_ENABLED`은 이번 기능에서 **즉시 fill bypass 용도로 더 이상 사용하지 않는다**. 기존 fixture 호환을 위해 row 자체는 당장 제거하지 않되, 실제 JoinQueue path는 Maker/Release 모두 `MATCH_QUEUE_TIMEOUT_MS` 계약을 따른다. Maker 테스트는 fake `nowUtcMs`를 +60,000ms 전진해 즉시 검증한다.

### `Champions/Catalog/ChampionsLeagueCatalogLogic.mlua`

`BuildRuleSpecs()`에 정확히 추가:

```text
MATCH_QUEUE_TIMEOUT_MS = {
  unit = "MILLISECONDS",
  minimum = 1000,
  maximum = 600000
}
```

`LoadRules()`의 exact required-set 검증은 그대로 사용한다. 별도 hardcoded 60000을 application/domain에 중복하지 않는다.

### `RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv`

`ChampionsRuleData` row를 다음 방향으로 갱신한다.

- minimum row count: `31 -> 32`
- operator description에 `match queue timeout / AI fill` 포함

`.userdataset` metadata는 column schema가 바뀌지 않으므로 새 파일이나 UUID 변경이 필요 없다.

[2. QUEUE / MATCHMAKING DOMAIN PLAN]

대상: `RootDesk/MyDesk/Champions/Domain/ChampionsMatchDomainLogic.mlua`

### 2.1 Queue compatibility helpers

다음 책임을 작은 helper로 분리한다.

```text
NormalizeQueueEntries(queue, nowUtcMs)
FindOwnerQueueEntry(season, ownerToken)
IsRegistrationEligibleForPhase(registration, league, phase)
PruneInvalidQueueEntries(season, league, phase, nowUtcMs)
```

`NormalizeQueueEntries` rollout rule:

- 새 table entry는 `ownerToken` non-empty, integer-ish `queuedAtUtcMs > 0`일 때 유지한다.
- legacy string entry는 `{ ownerToken = oldString, queuedAtUtcMs = nowUtcMs }`로 변환한다.
- 즉, 배포 직후 이미 기다리던 legacy queue를 `queuedAt=0`으로 해석해 즉시 AI match를 만들지 않는다. 기존 대기자는 rollout 시점부터 최대 60초를 새로 기다리는 안전한 cutover를 택한다.
- duplicate owner entry는 첫 항목만 남긴다.
- registration이 사라졌거나 league/phase eligibility가 깨진 entry는 제거한다.
- 현재 phase와 다른 stale queueKey는 `AdvanceSchedule()`에서 폐기한다.

season aggregate는 이미 v6 revamp 중이므로 **전체 season schemaVersion을 7로 올리지 않는다**. additive registration fields + queue item normalization으로 호환한다.

### 2.2 Phase eligibility helper

`IsRegistrationEligibleForPhase(registration, league, phase)`는 미션 정의를 그대로 authority로 둔다.

```text
common:
  registration exists
  registration.league == league

PRELIMINARY:
  eligible = true

MAIN_TOURNAMENT:
  eligible = registration.qualifiedMain == true

FINALS:
  eligible = registration.qualifiedFinals == true
```

Ghost source eligibility에는 `*MatchesPlayed < limit`를 추가하지 않는다. ghost 참가 자체는 donor의 attempt를 소비하지 않으며 요구사항은 “해당 단계 자격 보유 사용자”다.

Human queue admission은 기존 `JoinQueue()`의 stage match-limit 검사를 그대로 유지한다.

### 2.3 Deterministic queue resolver

`JoinQueue()`를 “enqueue + resolve”로 분리한다.

권장 helper:

```text
TryResolveQueue(season, league, phase, nowUtcMs)
BuildMatchPlayersFromQueue(season, league, phase, humanEntries, nowUtcMs)
ProcessExpiredQueues(season, nowUtcMs)
```

`TryResolveQueue` algorithm:

```text
normalize/prune queue
while queue not empty:
  if #queue >= 6:
      take first 6 humans
      create match immediately
      continue

  oldest = queue[1]
  if nowUtcMs - oldest.queuedAtUtcMs < MATCH_QUEUE_TIMEOUT_MS:
      break

  take every currently waiting human (1..5)
  fill remaining slots with AI
  create 6-slot match
  continue
```

- `JoinQueue()`는 owner entry를 삽입한 뒤 같은 request 안에서 `TryResolveQueue()`를 호출하므로 6번째 human은 즉시 match를 만든다.
- timeout 처리도 같은 CAS season mutation 안에서만 수행한다. `wait(60)`, long-running RPC, stale in-memory server timer에서 shared season을 직접 저장하는 패턴은 금지한다.
- `CreateMatch()` ID는 현재 `league + phase + now + #players`만 사용하면 한 CAS 호출에서 같은 시각에 두 match를 만들 때 collision 가능하다. 새 identity seed에는 최소한 아래가 들어가야 한다.

```text
league
phase
oldestQueuedAtUtcMs
stable ordered human ownerTokens
batchOrdinal (same resolver call inside)
```

그 seed로 `matchId`를 먼저 결정하고, AI `ownerToken = AI:<matchId>:S<slot>`을 생성한다. CAS retry가 같은 season snapshot/`nowUtcMs`를 재실행해도 같은 donor ordering, 같은 matchId, 같은 AI IDs가 나오게 한다.

### 2.4 Automatic timeout progression through existing CAS path

`JoinQueue()`만 timeout을 확인하면 첫 요청 후 아무 입력이 없는 사용자는 영원히 match가 시작되지 않는다. 따라서 server advancement와 client discovery를 함께 연결한다.

#### Server

`ChampionsSeasonDomainLogic:AdvanceSchedule()`의 current phase 계산이 끝난 뒤, active match phase에 대해 `_ChampionsMatchDomainLogic:ProcessExpiredQueues(season, nowUtcMs)`를 호출한다.

- queue mutation/match creation이 있었으면 `AdvanceSchedule()`의 `changed=true`에 반영한다.
- 그러면 `EndgameApplicationLogic:LoadAndAdvanceSeason()`의 기존 CAS가 timeout-generated match를 durable하게 저장한다.
- `RegisterSeason`, `JoinChampionsQueue`, `SubmitChampionsRound`도 기존처럼 schedule advance를 거치므로 stale queue cleanup이 자연스럽게 적용된다.
- phase close 후 old queue는 drop되고 AI match로 부활하지 않는다.

#### Client discovery

현재 Headquarters는 push channel이 없으므로 queue 중인 client가 match 생성 사실을 발견할 수 있도록 low-frequency refresh를 추가한다.

`BuildOwnerMatchView()`에 active match가 없을 때 다음 client-safe scalar를 제공한다.

```text
queued = true|false
queuePhase = "PRELIMINARY" | "MAIN_TOURNAMENT" | "FINALS" | ""
queueWaitingCount = <0..5>
queueWaitRemainingMs = <0..60000 integer>
```

- raw donor/source tokens나 queue 전체 목록은 client에 내리지 않는다.
- timestamp 자체는 Int64 marshaling 위험을 피하기 위해 필요하지 않으면 보내지 않는다.
- `HeadquartersUILogic` / `HeadquartersChampionsPresenterLogic`은 `queued=true` 동안에만 제한된 polling timer를 유지한다. 권장 cadence는 3~5초이며, match active/queue exit/screen close/OnEndPlay에서 즉시 clear한다.
- server state는 6번째 join 시 즉시 match를 생성한다. 기존 대기 client의 화면 반영만 poll cadence만큼 늦을 수 있다.
- 60초 boundary에는 다음 poll의 `GetSeason()`이 `ProcessExpiredQueues()`를 실행하므로 별도 background writer가 필요 없다.
- polling cadence는 balance rule이 아니라 presentation transport 세부이며 `MATCH_QUEUE_TIMEOUT_MS`와 섞지 않는다. 추후 cross-instance push가 생기면 UI polling만 교체 가능하다.

[3. REAL GHOST SAMPLING PLAN]

대상: `ChampionsMatchDomainLogic.mlua`

필수 public-domain helper:

```text
SampleEligibleGhostRegistrations(
  season,
  league,
  phase,
  excludeTokens,
  count,
  selectionSeed
) -> registrations[]
```

미션에 제시된 5개 인자 외에 deterministic selection을 위해 `selectionSeed`를 내부 helper 인자로 추가하거나 match identity seed를 method 내부에서 계산한다. 외부 public API로 노출할 필요는 없다.

### Candidate construction

1. `season.registrations`를 순회한다.
2. `schemaVersion` marker는 건너뛴다.
3. `IsRegistrationEligibleForPhase()`를 통과해야 한다.
4. `registration.ownerToken`이 `excludeTokens`에 있으면 제외한다.
5. `registration.roster`가 정확히 `ROSTER_SIZE=9`가 아니면 제외한다.
6. donor의 온라인 여부를 조회하지 않는다. season에 저장된 frozen registration이 source of truth이므로 offline 사용자도 ghost 가능하다.

### No-duplicate source rule

`excludeTokens`는 최소 다음을 포함한다.

- 이번 match의 모든 human ownerToken
- 이미 선택한 ghost donor의 `sourceOwnerToken`

AI의 synthetic `ownerToken`이 서로 다르다는 이유로 같은 donor를 여러 번 허용하면 안 된다. **중복 판정은 source real owner 기준**으로 한다.

### Deterministic sampling

- candidate를 raw `pairs()` 순서로 뽑지 않는다.
- 각 candidate에 `StableHash(selectionSeed .. ":" .. registration.registrationId)`를 계산하고 `(hash asc, registrationId asc)`로 정렬 후 앞에서 `count`개 선택한다.
- 이 방식은 CAS conflict replay에서 같은 input이면 같은 ghost donor를 다시 선택하고, 단순 registrationId 앞쪽 사용자만 항상 ghost가 되는 편향도 줄인다.

### Ghost player materialization

선택된 donor마다:

- 실제 `registrationId`는 roster lookup reference로 보존한다.
- `ownerToken`은 synthetic AI slot token을 사용한다.
- 실제 donor token은 `sourceOwnerToken`에만 기록한다.
- `isFill=true`, `isAi=true`, `aiSourceKind="GHOST"`.
- donor registration의 최신 remembered strategy를 match 생성 시 **한 번 복제/정규화해 `frozenStrategy*`에 저장**한다. round마다 live registration을 다시 읽어 전략이 바뀌지 않게 한다.
- donor roster는 registration 시점에 이미 frozen이므로 별도 9-row copy를 match에 넣지 않고 `registrationId` reference를 사용한다.

[4. PROCEDURAL 9-ROSTER FALLBACK PLAN]

대상: `ChampionsMatchDomainLogic.mlua` 중심, existing `ChampionsRegistrationDomainLogic`의 combatant normalization contract를 재사용한다.

권장 helpers:

```text
ComputeProceduralAverages(season, league, phase, humanPlayers)
GenerateProceduralRoster(season, league, phase, aiPlayer)
```

### 4.1 Average source pool

평균용 pool 우선순위:

1. 같은 league + current phase eligibility를 가진 모든 real registration의 frozen roster combatants.
2. 위 pool이 비정상적으로 0이면 현재 match human registration combatants.
3. 그래도 0이면 같은 league의 모든 valid registration combatants.
4. timeout match에는 최소 한 명의 registered human이 있으므로 정상 데이터에서는 3까지 내려가기 전에 source를 얻어야 한다. 끝까지 0이면 `CHAMPIONS_AI_AVERAGE_UNAVAILABLE`로 match creation을 중단하고 queue를 보존한다. 잘못된 zero-stat AI를 만들어 진행하지 않는다.

평균 계산 대상:

```text
avgMaxHp = RoundHalfUp(sum(maxHp) / count)
avgAttack = RoundHalfUp(sum(attack) / count)
avgMagic = RoundHalfUp(sum(magic) / count)
avgPower = RoundHalfUp(sum(power) / count)
```

- `maxHp/attack/magic/power`는 최소 1.
- 미션의 명시 authority는 HP/Attack/Magic 평균이다.
- `avgPower`는 추가 product tuning 값이 아니라 기존 simulator의 `ComputeFairPower()` 계약을 만족시키는 **derived compatibility scalar**다. 이를 갱신하지 않으면 표시된 평균 전투 수치와 ranking difficulty가 어긋난다.

### 4.2 Frozen procedural profile

평균은 match 생성 시 한 번 계산해 each procedural AI의 `proceduralProfile`에 저장한다. Main/Finals 동안 qualification pool이 이후 바뀌어도 이미 생성된 match AI stats는 변하지 않는다.

`templateRegistrationId`는 average pool의 deterministic 첫 registration을 사용한다. template은 **combatant 구조(shape), role/range/skill-compatible fields를 만드는 참고용**이고 identity source가 아니다.

### 4.3 `GenerateProceduralRoster`

매 round 동일한 9인 roster를 재생성한다.

1. `ROSTER_SIZE=9`를 catalog에서 읽는다.
2. `templateRegistrationId`의 frozen roster row를 slot별 deterministic rotation으로 structural copy한다.
3. 각 row를 existing `ChampionsRegistrationDomainLogic:NormalizePersistedCombatant()` 계약에 맞는 compact combatant로 정규화한다.
4. identity를 synthetic으로 교체한다.

```text
characterId       = <AI ownerToken>:C<slot>
sourceCharacterId = <AI ownerToken>:C<slot>
```

5. 실제 donor identity를 나타내는 값은 procedural row에 남기지 않는다.
6. 수치 authority를 frozen averages로 덮어쓴다.

```text
maxHp  = avgMaxHp
attack = avgAttack
magic  = avgMagic
power  = avgPower
```

7. `injurySeverity="NONE"`, full-health BP로 시작한다. 이후 championship round에서 발생한 heavy injury는 기존 `player.heavyInjuredIds`에 synthetic sourceCharacterId로만 누적된다.
8. appearance/unique identity 필드는 실제 donor identity를 노출하지 않도록 generic/empty projection으로 정리한다. role/range 및 simulation-compatible non-identity shape만 template에서 사용할 수 있다.
9. 같은 `aiPlayer.ownerToken`, `proceduralProfile.seed`, slot이면 매 호출 동일 roster가 나온다.

이 방식은 “실제 참가자 부족 시 평균 스탯 기반 9인 AI 생성”을 만족하면서 season.registrations에 fake participant를 넣지 않는다.

[5. LAST STRATEGY MEMORY / AI REPLAY PLAN]

대상:

- `ChampionsRegistrationDomainLogic.mlua`
- `ChampionsSeasonDomainLogic.mlua`
- `ChampionsMatchDomainLogic.mlua`

### 5.1 Registration additive fields

새 registration 기본값:

```text
lastStrategyId = ""
lastStrategyPlan = nil
```

`BuildRegistration()`에서 초기화한다.

`RepairSeasonRegistrations()`는 old v6 registration에 additive backfill을 수행한다.

- `lastStrategyId == nil` -> `""`
- plan이 없으면 nil 유지
- plan이 있더라도 canonical strategy와 일치하지 않거나 normalize 실패하면 두 값을 clear
- schemaVersion 6은 유지

### 5.2 SubmitRound write boundary

현재 match에 실제로 적용되는 `match.plans[ownerToken]`은 사용자가 제출한 hunt/avoid/cooperate targeting을 그대로 유지한다. **현재 매치 전략까지 비우면 안 된다.**

`frozenPlan` validation이 끝난 뒤 registration에 저장하는 remembered copy만 별도로 sanitize한다.

```text
remembered.strategyId = frozenPlan.strategyId
remembered.huntTokens = { schemaVersion = 1 }
remembered.avoidTokens = { schemaVersion = 1 }
remembered.cooperateTokens = { schemaVersion = 1 }
```

그리고:

```text
registration.lastStrategyId = frozenPlan.strategyId
registration.lastStrategyPlan = remembered
```

미션은 hunt/avoid를 명시하지만 current schema의 `cooperateTokens`도 다른 매치의 상대 ownerToken 목록이므로 같이 제거한다. 그렇지 않으면 “상대 지정 토큰을 기록에서 제외”한다는 목적을 nested plan이 우회한다.

- top-level `huntToken` / `avoidToken`은 remembered registration에 따로 저장하지 않는다.
- 사용 시에도 sanitization을 한 번 더 적용해 legacy/손상 payload가 ghost로 전파되지 않게 한다.
- idempotency/CAS는 기존 `SubmitChampionsRound` transaction을 그대로 사용한다. command가 최종적으로 CAS commit된 경우에만 remembered strategy도 저장된다.

### 5.3 AutoPlanForFill precedence

`AutoPlanForFill(registration, player, match)` 순서:

1. player가 ghost이고 match creation 시 `frozenStrategyPlan`을 가지고 있으면 이를 defensive sanitize 후 사용.
2. legacy fill path에서 frozen field가 없고 registration의 valid `lastStrategyPlan`이 있으면 sanitize copy 후 사용.
3. remembered plan이 없으면 기존 canonical strategy deterministic rotation을 fallback으로 사용.
4. AI fallback strategy에는 새로운 match의 `huntToken`, `avoidToken`, `cooperateTokens`를 임의로 자동 지정하지 않는다. 모두 empty로 둔다.
5. `strategyId`와 `strategyPlan.strategyId`는 반드시 일치해야 한다.

Member selection은 기존처럼 해당 AI source의 9인 roster 중 heavy-injured synthetic/source IDs를 제외하고 `REGULAR_MEMBER_REQUIRED`명만 고른다.

### Why strategy is frozen at match creation

Ghost donor는 자기 실제 match를 다른 곳에서 진행하며 `lastStrategy*`를 갱신할 수 있다. AI match가 round 1/2/3 사이에 live donor registration을 다시 읽으면 같은 AI가 매 round 다른 전략으로 바뀔 수 있다. 따라서 ghost slot의 remembered strategy는 match creation 시 `frozenStrategy*`로 고정한다.

[6. RESOLVE ROUND SOURCE ADAPTER]

`ResolveRound()`이 실제 registration만 가정하지 않도록 source resolution을 중앙화한다.

권장 helper:

```text
ResolveMatchPlayerRegistration(season, player)
```

동작:

- human: `season.registrations[player.registrationId]`
- ghost AI: 동일 donor registration을 read-only source로 반환
- procedural AI: `GenerateProceduralRoster()` 결과로 transient registration-like table을 반환

procedural transient registration 예:

```text
{
  schemaVersion = 1,
  registrationId = "PROC:<AI token>",
  ownerToken = <AI token>,
  league = match.league,
  roster = <generated 9 rows>,
  rosterSize = 9,
  lastStrategyId = "",
  lastStrategyPlan = nil
}
```

- 이 table은 `season.registrations`에 절대 삽입하지 않는다.
- `BuildPartyFromPlan()`은 이 registration-like source를 동일하게 소비할 수 있다.
- ghost donor registration도 read-only로 취급한다. `player.heavyInjuredIds`, `bossAttackBp`, `roundScores`는 match player에만 남기고 donor registration roster에 쓰지 않는다.

[7. SETTLEMENT / REWARD ISOLATION PLAN]

대상:

- `ChampionsMatchDomainLogic:FinishMatch()`
- `ChampionsBracketDomainLogic` 호출 경계
- `ChampionsSeasonDomainLogic:ReconcileLeagueSettlement()`은 semantic 확인만 하고 AI row를 새로 만들지 않는다.

### 7.1 Placement

- 6개 human+AI slot 전체를 기존 deterministic `totalScore desc -> ownerToken asc`로 정렬한다.
- AI도 placement 1..6을 차지할 수 있다. 즉 AI는 실제 경쟁 상대이고 human placement에 영향을 준다.

### 7.2 Human mutation guard

`FinishMatch()`에서 actual registration mutation은 `IsHumanParticipant()`를 통과한 slot에만 실행한다.

```text
registration = season.registrations[player.registrationId]
if IsHumanParticipant(player, registration):
    RecordStagePlacement(registration, match.phase, placement)
```

Ghost AI는 donor `registrationId`를 가지고 있어도 이 guard에서 차단된다.

### 7.3 Explicitly forbidden AI side effects

AI slot 때문에 다음 값이 변하면 실패다.

- donor `prelimMatchesPlayed`
- donor `prelimBestPlacement`
- donor `qualifiedMain`
- donor `mainMatchesPlayed`
- donor `mainBestPlacement`
- donor `qualifiedFinals`
- donor `finalsMatchesPlayed`
- donor `finalPlacement`
- donor `settledStageId`
- donor `settledPlacement`
- donor `settledRewardTier`
- donor remembered strategy
- donor roster injury state

`ReconcileLeagueSettlement()`는 실제 `season.registrations`만 순회하므로 ghost/procedural AI 자체에 entitlement row가 생기지 않는다. 핵심은 ghost가 `FinishMatch()`를 통해 donor stage scalar를 오염시키지 않는 것이다.

### 7.4 Replay ownership

`SimulateSharedChampionshipRound()`의 existing `isFill ~= true` replay job guard를 유지하고 새 AI는 모두 `isFill=true`로 생성한다.

- human은 자기 POV replay를 받는다.
- ghost/procedural AI는 별도 claimable job/reward를 받지 않는다.

[FILE-BY-FILE IMPLEMENTATION PLAN]

### `RootDesk/MyDesk/Data/Catalogs/ChampionsRuleData.csv`

- row 32 `MATCH_QUEUE_TIMEOUT_MS=60000` 추가.
- `MAKER_FILL_ENABLED` note는 legacy fixture compatibility로 명확히 하고 live immediate-fill 의미를 제거한다.

### `RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv`

- ChampionsRuleData minimum `31 -> 32`.
- 설명에 matchmaking timeout 포함.

### `RootDesk/MyDesk/Champions/Catalog/ChampionsLeagueCatalogLogic.mlua`

- `BuildRuleSpecs()`에 timeout key/unit/range 추가.
- 기존 exact required rule validation 유지.

### `RootDesk/MyDesk/Champions/Domain/ChampionsRegistrationDomainLogic.mlua`

- `BuildRegistration()`에 `lastStrategyId`, `lastStrategyPlan` 초기 상태 추가.
- roster freeze schema 자체는 변경하지 않는다.
- procedural combatant가 필요할 때 기존 `NormalizePersistedCombatant()`를 재사용할 수 있도록 호출 계약을 보존한다.

### `RootDesk/MyDesk/Champions/Domain/ChampionsSeasonDomainLogic.mlua`

- `RepairSeasonRegistrations()`에 remembered strategy additive migration/validation 추가.
- `RepairSeasonBracketsAndLeagueStates()`는 queue table 전체를 schema mismatch로 무조건 날리지 말고 entry normalization이 가능하도록 current v6 container를 유지한다.
- `AdvanceSchedule()`에서 phase transition을 먼저 확정한 뒤 stale queue cleanup + `ProcessExpiredQueues()`를 호출.
- queue resolver가 match를 생성/queue를 변경하면 `changed=true`로 propagation해 `LoadAndAdvanceSeason()` CAS 저장이 실행되게 한다.
- season schemaVersion 6 유지.

### `RootDesk/MyDesk/Champions/Domain/ChampionsMatchDomainLogic.mlua`

핵심 변경 파일.

1. legacy `FillMakerPlayers()`를 새 generic AI fill pipeline으로 대체하거나 compatibility wrapper로 축소.
2. queue normalization/find/prune helpers 추가.
3. phase eligibility helper 추가.
4. `SampleEligibleGhostRegistrations()` 추가.
5. deterministic ghost sorting/dedupe 추가.
6. average calculation + `GenerateProceduralRoster()` 추가.
7. AI slot schema(`isFill/isAi/aiSourceKind/sourceOwnerToken/frozenStrategy*/proceduralProfile`) 적용.
8. `JoinQueue()`를 table entry + immediate-six + timeout-resolver contract로 전환.
9. `ProcessExpiredQueues()` 추가.
10. `CreateMatch()` identity seed를 multi-match/CAS-retry safe하게 변경.
11. `AutoPlanForFill()` remembered strategy first + target-free fallback으로 변경.
12. `SubmitRound()`에서 sanitized `lastStrategy*` update 추가.
13. `ResolveRound()`에서 human/ghost/procedural registration source adapter 사용.
14. `FinishMatch()`에 defense-in-depth human mutation guard 적용.
15. `BuildOwnerMatchView()`에 queued/wait state projection 추가.
16. `BuildRivalTokens()`는 match-local AI synthetic token을 상대 token으로 노출할 수 있으나 `sourceOwnerToken`은 절대 client에 노출하지 않는다.

### `RootDesk/MyDesk/Endgame/EndgameApplicationLogic.mlua`

- CAS retry structure는 유지한다.
- `LoadAndAdvanceSeason()`이 queue timeout-induced `changed=true`를 정상 CAS-save하는지 보장한다.
- `JoinChampionsQueue()`는 6번째 human join이 만든 match를 같은 response에서 client view로 반환한다.
- CAS conflict retry 시 domain resolver가 deterministic해야 하며, retry마다 새로운 random donor/AI id가 생기면 안 된다.
- 별도 60초 `wait()` 또는 background storage writer는 추가하지 않는다.

### `RootDesk/MyDesk/Expedition/Presentation/HeadquartersChampionsPresenterLogic.mlua`

- `CaptureSeasonPayload()`에서 `playerMatch.queued`를 읽어 queue polling lifecycle을 facade에 반영.
- queued 상태에서는 Join 버튼 중복 submit을 막는다.
- active match가 나타나면 polling 종료 후 기존 strategy/rival/replay 흐름으로 이동.

### `RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua`

- queue wait state 동안만 low-frequency `GetSeason` refresh를 예약.
- screen을 떠나거나 active match/phase close/OnEndPlay가 되면 timer clear.
- timer ID는 declared property 또는 `_T`로 관리하고 lifecycle cleanup을 누락하지 않는다.
- 새 `.ui` entity는 필요 없다. 기존 Champions body/refresh/button을 재사용한다.

### `RootDesk/MyDesk/Expedition/UI/HeadquartersLifecycleSupportLogic.mlua`

- polling timer cleanup을 이 lifecycle owner에 두는 편이 책임상 더 명확하면 `SupportOnEndPlay()`에서 반드시 clear한다.
- 기존 ButtonClickEvent disconnect 목록을 보존한다.

### `RootDesk/MyDesk/Testing/TestingFixtureRunnerLogic.mlua`

- 현재 Champions revamp fixture/replay fixture/6-player benchmark를 보존하고 AI fill 전용 fixture를 추가한다.

[QUEUE CUTOVER / MIGRATION]

### Existing v6 registrations

additive migration만 수행한다.

```text
lastStrategyId missing -> ""
lastStrategyPlan missing -> nil
```

기존 qualification/reward fields는 변경하지 않는다.

### Existing queue strings

live season에 남아 있는:

```text
queues[key] = { "ownerA", "ownerB" }
```

를 queue touch 시:

```text
queues[key] = {
  { schemaVersion=1, ownerToken="ownerA", queuedAtUtcMs=nowUtcMs },
  { schemaVersion=1, ownerToken="ownerB", queuedAtUtcMs=nowUtcMs }
}
```

로 바꾼다.

- migration 직후 즉시 AI match를 강제로 만들지 않는다.
- old wait duration을 정확히 알 수 없으므로 rollout부터 60초를 새로 계산한다.
- queue는 transient이므로 이 1회 reset 성격은 보상/진출 state migration보다 안전하다.

### Maker behavior

- 기존 Maker immediate fill은 target 제품 규칙과 다르므로 live domain에서 제거한다.
- fixture는 `nowUtcMs`를 timeout 이상 증가시켜 60초 기다림 없이 deterministic하게 테스트한다.

[DETAILED VERIFICATION MATRIX]

### A. Catalog/data

1. `ChampionsRuleData` 32 rows, `MATCH_QUEUE_TIMEOUT_MS=60000`, unit `MILLISECONDS`.
2. `BuildRuleSpecs()`에 key가 없으면 catalog가 fail하는 negative test.
3. wrong unit / <1000 / >600000 fail.
4. `DataSetManifestData` minimum 32와 actual row count 일치.

### B. Queue timing

5. 1 human at `t=0`, `t=59999`: queued, match 없음.
6. 같은 상태 `t=60000`: 1 human + 5 AI, exactly 6-player match.
7. 5 humans at timeout: 5 human + 1 AI.
8. 6번째 human이 `t<60000`에 join: AI 0, 즉시 match.
9. 7 human: first six match, seventh queue 유지.
10. 11 human with oldest timeout: first six human match, 남은 five가 timeout 조건이면 second match에 AI 1 fill 가능.
11. duplicate JoinQueue: queue entry 중복 없음, original `queuedAtUtcMs` 보존. duplicate click이 timeout clock을 리셋하면 실패.
12. legacy string queue normalization: rollout `now`로 timestamp 생성, 즉시 timeout 처리하지 않음.
13. phase transition 후 old queue는 drop, old-phase match 생성 없음.

### C. Ghost source eligibility/dedupe

14. Preliminary: same-league registered donor 선택 가능.
15. Main: `qualifiedMain=false` donor 제외.
16. Finals: `qualifiedFinals=false` donor 제외.
17. 다른 league donor 제외.
18. 현재 human owner는 ghost donor에서 제외.
19. 같은 donor owner가 ghost 2칸에 중복되지 않음.
20. donor가 online entity로 존재하지 않아도 frozen registration만으로 선택 가능.
21. deterministic seed가 같으면 candidate order/selected donors가 동일.

### D. Last strategy memory

22. valid human SubmitRound 후 `registration.lastStrategyId` 저장.
23. remembered `lastStrategyPlan.strategyId` 일치.
24. remembered `huntTokens` empty.
25. remembered `avoidTokens` empty.
26. remembered `cooperateTokens` empty.
27. current match `match.plans[human]`의 사용자가 이번 round에 제출한 hunt/avoid/cooperate 값은 그대로 유지됨.
28. ghost match creation에서 latest remembered strategy를 `frozenStrategy*`에 copy.
29. donor가 나중에 lastStrategy를 바꿔도 이미 생성된 ghost match round 2/3 strategy는 변경되지 않음.
30. remembered strategy가 없으면 canonical deterministic fallback.

### E. Procedural generation

31. eligible source combatants의 maxHp/attack/magic 평균 rounding이 기대값과 일치.
32. `avgPower`가 expected mean으로 계산되고 generated combatant power에 반영.
33. generated roster count exactly 9.
34. synthetic `sourceCharacterId` 9개 모두 unique.
35. 실제 donor `sourceCharacterId`/owner identity가 procedural roster에 남지 않음.
36. 같은 profile/AI token으로 재생성하면 9 roster signature 동일.
37. real ghost donor 부족분만 procedural로 채워 최종 6 slots 완성.
38. 1 human + 0 available donor -> procedural 5 slot 생성 성공.

### F. Round simulation / persistence

39. human + ghost + procedural mixed 6 slots가 `ResolveRound()`/shared simulation을 정상 통과.
40. AI score/placement가 human placement에 반영됨.
41. AI에는 replay job 없음; human job 수는 human slot 수와 일치.
42. ghost heavy injury는 `player.heavyInjuredIds`에만 남고 donor registration roster/state 불변.
43. CAS retry 전후 같은 input에서 matchId, AI IDs, ghost donors, procedural profiles 동일.
44. one CAS conflict 후 retry가 duplicate match를 만들지 않음.

### G. Settlement isolation

ghost donor의 full registration snapshot을 before/after 비교한다.

45. prelimMatchesPlayed unchanged.
46. qualifiedMain unchanged.
47. mainMatchesPlayed unchanged.
48. qualifiedFinals unchanged.
49. finalsMatchesPlayed unchanged.
50. settledStageId unchanged.
51. settledPlacement unchanged.
52. settledRewardTier unchanged.
53. actual human만 `RecordStagePlacement()` 호출되고 stage qualification은 기존 revamp 규칙대로 작동.
54. procedural AI는 `season.registrations`에 key를 생성하지 않음.

### H. Client discovery/lifecycle

55. Join response `queued=true`면 Join button disabled/polling active.
56. 다른 참가자의 6번째 join으로 match가 먼저 생성되면 다음 poll에서 active match 발견.
57. timeout 후 next poll `GetSeason()`이 CAS로 AI-filled match를 생성/반환.
58. match active 후 polling timer 0/cleared.
59. Champions screen exit 후 polling 없음.
60. `OnEndPlay()` 후 timer/event leak 0.

[STATIC / MAKER VERIFICATION PLAN]

실제 implementation 완료 후 MSW scripting workflow를 따른다.

1. `.mlua`/CSV surgical edits.
2. LSP diagnose error-severity 0.
3. Maker Refresh.
4. build logs 먼저 확인.
5. conversion 의심 시 normal logs 확인.
6. fixture 실행.
7. play-mode positive evidence 수집.
8. stop 후 edit mode 복귀.

Static checks:

```text
git diff --check
node tools/msw/audit_phase10_data.cjs
node tools/msw/audit_release.cjs
node tools/msw/audit_localization.cjs
```

이번 feature는 locale key 추가가 필수는 아니지만 UI copy를 추가하는 구현을 선택한다면 localization generator/audit 계약을 함께 따른다.

Maker positive scenarios:

```text
Scenario 1: 6-human synthetic fixture
- t < timeout
- sixth join
- MATCH_START players=6 human=6 ai=0

Scenario 2: 1-human timeout
- enqueue
- t=59999 no match
- t=60000 resolve
- MATCH_START players=6 human=1 ai=5
- source donors unique
- shortages procedural fill

Scenario 3: 5-human timeout
- MATCH_START players=6 human=5 ai=1

Scenario 4: strategy ghost
- donor submits canonical plan with hunt/avoid/cooperate
- registration remembers strategy without rival tokens
- later AI ghost uses same strategyId/behavior flags but zero old rival tokens

Scenario 5: settlement isolation
- ghost donor registration before snapshot
- AI match complete
- donor stage/reward fields byte-equivalent after
```

권장 positive log markers:

```text
DE-CHAMPIONS QUEUE_JOIN league=... phase=... waiting=... timeoutMs=60000
DE-CHAMPIONS QUEUE_TIMEOUT league=... phase=... waitedMs=...
DE-CHAMPIONS AI_FILL match=... human=... ghost=... procedural=...
DE-CHAMPIONS AI_STRATEGY source=GHOST remembered=true targetTokens=0
DE-CHAMPIONS PROCEDURAL_ROSTER match=... slot=... members=9 avgHp=... avgAttack=... avgMagic=...
DE-CHAMPIONS MATCH_FINISH id=... human=... ai=...
DE-CHAMPIONS AI_SETTLEMENT_GUARD match=... aiMutations=0
```

source real owner token은 운영 log에 불필요하게 노출하지 않는다. donor debugging이 필요하면 registrationId/hash 수준으로 제한한다.

[IMPLEMENTATION ORDER]

충돌과 rollback 위험을 최소화하는 순서:

1. `ChampionsRuleData.csv` + `DataSetManifestData.csv` + catalog spec.
2. registration additive `lastStrategy*` fields + repair.
3. MatchDomain queue entry normalization/phase eligibility.
4. deterministic queue resolver + safe match identity.
5. real ghost sampler + AI slot schema.
6. procedural averages/profile/9-roster generator.
7. `ResolveRound()` source adapter.
8. `SubmitRound()` remembered strategy sanitization.
9. `AutoPlanForFill()` remembered strategy precedence.
10. `FinishMatch()` human-only mutation guard.
11. SeasonDomain `ProcessExpiredQueues()` integration + stale queue cleanup.
12. Endgame CAS path regression.
13. Owner match queued projection.
14. Headquarters queued polling lifecycle.
15. TestingFixtureRunner AI-fill fixture.
16. static audits.
17. Maker Refresh -> Build -> Play verification -> Stop.

[RISKS_AND_GUARDS]

1. **Donor ownerToken collision:** ghost가 real ownerToken을 match owner로 쓰면 donor 본인이 `FindActiveMatch`에 걸린다. synthetic AI ownerToken + sourceOwnerToken 분리가 P0다.
2. **False no-duplicate compliance:** synthetic AI token만 unique해도 같은 real donor roster를 두 번 쓰면 요구 위반이다. dedupe는 source real owner 기준이다.
3. **Current plan damage:** SubmitRound에서 hunt/avoid를 무조건 blank하면 human의 현재 round 전략이 바뀐다. sanitization은 registration remembered copy에만 적용한다.
4. **Nested target leakage:** `strategyPlan.huntTokens/avoidTokens/cooperateTokens`를 비우지 않으면 top-level blank만으로는 이전 상대가 ghost 전략에 남는다.
5. **Procedural power mismatch:** HP/Attack/Magic 평균만 쓰고 `power`를 donor 값으로 두면 simulator `ComputeFairPower()`가 평균 난이도를 반영하지 않는다. avgPower derived scalar가 필요하다.
6. **Fake registration pollution:** procedural AI를 `season.registrations`에 넣으면 entrant count/reward reconciliation이 오염된다. transient registration-like source만 사용한다.
7. **Payload growth:** procedural 9-roster를 매 AI slot마다 persist하지 않는다. compact profile + deterministic regeneration으로 제한한다.
8. **CAS nondeterminism:** `pairs()` 순서나 random donor 선택은 retry마다 다른 match를 만들 수 있다. stable hash + stable sort가 필요하다.
9. **Match ID collision:** 한 advancement에서 여러 match를 만들 수 있으므로 current `now + playerCount` identity는 부족하다. queue batch identity를 seed에 포함한다.
10. **Timeout never fires:** JoinQueue에만 timeout check를 두면 재요청 없는 사용자는 진행되지 않는다. `AdvanceSchedule` lazy resolver + queued client refresh가 필요하다.
11. **Polling cost:** 1초 storage poll은 shared storage read 비용/부하를 키운다. queued 상태에서만 3~5초 cadence를 사용하고 즉시 cleanup한다.
12. **Phase boundary race:** timeout보다 schedule state validation이 우선이다. 닫힌 phase의 queue로 뒤늦은 match를 만들지 않는다.
13. **AI reward leak:** `isFill` 하나에만 장기적으로 의존하지 말고 `isAi` + owner-registration equality까지 human mutation guard에 포함한다.
14. **Maker semantics drift:** Maker immediate fill bypass를 유지하면 60초 계약이 테스트에서 검증되지 않는다. fake time advance로 같은 domain path를 검증한다.

[DEFINITION_OF_DONE]

구현 완료 판단은 아래가 모두 참일 때만 한다.

- 6 human은 60초 전에도 즉시 6인 match.
- 1~5 human은 첫 queue timestamp 기준 60초 전에는 match 없음, 60초 이후 exactly 6 slots.
- ghost donor는 same league/phase eligible real registration이며 same room source owner 중복 0.
- donor 부족 시 procedural 9-roster가 평균 HP/Attack/Magic(+derived power)로 deterministic 생성.
- `SubmitRound()` latest remembered strategy는 opponent-specific tokens 0.
- AI는 remembered strategy를 우선 사용하되 match 생성 후 frozen.
- human current plan의 현재-match target tokens는 손상되지 않음.
- ghost/procedural AI가 actual registration progression/reward/settledRewardTier에 mutation 0.
- CAS retry 후 duplicate/alternate match 생성 0.
- queued UI lifecycle timer leak 0.
- static audit clean, Maker build Error 0, runtime Error/Warning 0, positive logs 확보.

[CONFIDENCE]

계획 신뢰도는 높음이다. 미션이 지정한 다섯 영역뿐 아니라 실제 current code에서 그 변경이 연결되는 strict rule catalog, DataSet manifest, season CAS advancement, client queue discovery, replay human-only guard, combatant power contract까지 확인했다.

이번 미션에서는 계획 문서만 생성했으며 실제 matchmaking/domain/data implementation과 Maker runtime 실행은 수행하지 않았다.

TASK_OUTCOME: EXECUTED
