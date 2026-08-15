# Champions League Architecture & Rule Revamp — Implementation Plan (2026-08-15)

[PLAN_DECISION]

- 이번 미션은 `Docs/mission_plan_champions_revamp_0815.md`가 요구한 **구현 계획 작성**으로 수행한다. 이 문서 외의 `.mlua`, `.csv`, `.ui` 파일은 이번 계획 미션에서 수정하지 않는다.
- 정확한 작업공간은 `C:\DungeonExplorers`이며, 이 계획은 현재 checkout의 실제 코드/CSV/감사 도구를 기준으로 작성했다.
- 현재 작업 트리에는 사용자 미커밋 변경이 이미 존재한다. 특히 다음 변경은 구현 시 반드시 보존해야 한다.
  - `ChampionsMatchDomainLogic.mlua`: owner POV replay scrubber를 `ChampionsSimulationDomainLogic`으로 이동한 변경 및 battle replay scrub 추가.
  - `ChampionsSimulationDomainLogic.mlua`: championship raw replay / POV scrub 관련 변경.
  - `TestingFixtureRunnerLogic.mlua`: `RunChampionsReplayFixture()`와 `RunChampions6PlayerBenchmark()` 추가.
  - `ChampionsRuleData.csv`, `ChampionsSchedulePhaseData.csv`: 7일 UTC week 정렬을 위한 현재 미커밋 조정.
  - 탐험 도메인 관련 별도 미커밋 변경은 이 미션과 무관하므로 건드리지 않는다.
- 현재 static baseline은 `node tools/msw/audit_localization.cjs`, `node tools/msw/audit_phase10_data.cjs`, `git diff --check` 모두 통과한다. 구현 후에도 이 상태를 유지해야 한다.
- 새 구조는 “전역 1~1000위 보상”을 제거하고, **각 6인 매치의 그룹 placement + 참가자가 실제로 도달/진출 확정한 stage**만으로 entitlement를 결정한다.
- `ROUND_COUNT=3`은 한 매치 안에서 수행하는 내부 championship simulation round 수로 유지한다. 별도의 stage 참가 제한은 `PRELIM_MATCH_LIMIT=3`, `MAIN_MATCH_LIMIT=3`, `FINALS_MATCH_LIMIT=1`로 분리한다.
- Finals의 “1 match”는 **등록 계정당 최대 1회**로 정의한다. 모든 매치는 기존처럼 6인이고, 대규모 리그에서는 여러 6인 Finals match가 동시에 존재할 수 있다. 이 해석은 현재 queue 기반 6인 매치 구조와 “예선/메인 최대 3회, 파이널 최대 1회” 계약을 일관되게 유지한다.

[CURRENT_ARCHITECTURE_FINDINGS]

1. 현재 schedule은 `W<n>` UTC week index와 7일 `EVENT_DURATION_MS`에 결합되어 있다. 12일 event를 그대로 적용하면 7일마다 새 season이 생성되어 5일씩 겹치므로 단순 duration 상수 변경은 불가하다.
2. 현재 `ChampionsSchedulePhaseData.csv`는 `START / REGISTRATION_END / PRELIM_END / FINALS_END / SETTLEMENT / END` 6개 phase만 있고 Main stage가 없다.
3. 현재 `ChampionsLeagueCatalogLogic:LoadSchedulePhases()`는 offsetBp가 strictly increasing이어야 한다. 따라서 Finals 종료와 settlement 시작을 같은 시각으로 두는 alias row는 현재 validator와 충돌한다.
4. 12일을 10,000 basis points만으로 나누면 5/12, 7/12, 10/12 지점이 정수 BP가 아니므로, exact 5d/2d/2d/1d/2d timestamp를 BP만으로 생성하면 수십 초의 오차가 생긴다.
5. 현재 보상은 `ChampionsRewardTierData.csv`의 `leagueId + absolute rank range(1..MAX_REWARD_RANK)`로 결정되고, `ChampionsMatchDomainLogic:ReconcileLeagueSettlement()`가 전체 registration을 정렬해 전역 rank를 만든다.
6. `ChampionsBracketDomainLogic.mlua`에는 과거 double-elimination bracket/placement score 코드가 남아 있고 `BRACKET_SEED_COUNT` 같은 현재 catalog에 없는 rule을 참조한다. `ChampionsLeagueCatalogSupportLogic:BuildBracketMatches()`도 같은 legacy graph를 읽지만 현재 primary catalog의 `LoadBracketMatches()`는 빈 phase map을 반환한다. 새 설계에서 이 dead bracket graph를 되살리면 안 된다.
7. 현재 registration은 `prelimMatchesPlayed`, `prelimBestRank`, `qualified`, `finalsPlayed`만 가지고 있어 Main stage를 표현할 수 없다.
8. 현재 reward grant는 모든 reward tier에 `CHAMPIONS_<league>_<rewardTier>` title을 생성한다. 새 요구사항은 **Final 1위만 Championship Title**이므로 entitlement 계약을 변경해야 한다.
9. 현재 `season.matches`는 RESOLVED match도 aggregate에 남긴다. stage attempt 수가 늘어나는 revamp에서 resolved match history를 계속 보존하면 shared season payload가 불필요하게 커진다. 결과 scalar만 registration에 남기고 resolved match aggregate는 정리하는 방향이 필요하다.
10. `HeadquartersUILogic`는 이미 `ChampionsBody`와 기존 queue/submit 버튼을 사용하며, 별도 `.ui` 레이아웃 추가 없이 새로운 stage/progress copy를 표시할 수 있다.

[TARGET_TOURNAMENT_CONTRACT]

### 1. Event cadence and exact schedule

새 championship event는 12일 고정 cycle로 전환한다.

```text
Day 0   00:00  START
Day 5   00:00  REGISTRATION_END / PRELIMINARY start
Day 7   00:00  PRELIM_END / MAIN_TOURNAMENT start
Day 9   00:00  MAIN_END / FINALS start
Day 10  00:00  FINALS_END / RESULTS_READY + settlement/reward start
Day 12  00:00  END / COMPLETE
```

- 새 event identity는 `C<n>`를 사용한다.
- `eventIndex = floor(nowUtcMs / EVENT_DURATION_MS)`.
- `eventId = "C" .. tostring(eventIndex)`.
- `startsAtUtcMs = eventIndex * EVENT_DURATION_MS`.
- `BuildWeek()` / `weekId`는 championship current path에서 `BuildEvent()` / `eventId`로 교체한다. Alliance 등 다른 주간 시스템의 `W<n>`은 변경하지 않는다.
- mutation/terrain은 event 하나에 고정한다. 기존 `GetWeeklyConditions` 명칭은 `GetEventConditions`로 전환하고, 필요 시 façade compatibility alias만 한 release 유지한다.

정확한 timestamp source는 milliseconds이고, BP는 사람이 확인하기 위한 보조 projection으로 둔다.

| phaseId | fieldName | offsetMs | offsetBp |
|---|---|---:|---:|
| START | startsAtUtcMs | 0 | 0 |
| REGISTRATION_END | registrationEndsAtUtcMs | 432000000 | 4167 |
| PRELIM_END | preliminaryEndsAtUtcMs | 604800000 | 5833 |
| MAIN_END | mainEndsAtUtcMs | 777600000 | 7500 |
| FINALS_END | finalsEndsAtUtcMs | 864000000 | 8333 |
| END | endsAtUtcMs | 1036800000 | 10000 |

- `offsetMs`가 runtime schedule의 authoritative 값이다.
- `offsetBp`는 기존 tooling/운영 가독성을 위해 유지하고 exact ratio의 nearest integer를 사용한다.
- `settlementStartsAtUtcMs`가 필요하면 `finalsEndsAtUtcMs`에서 파생한다. 별도 `SETTLEMENT` CSV row를 두지 않는다. 이렇게 하면 phase offset이 strict monotonic인 현재 validator 계약을 유지하면서 Finals 종료 즉시 2일 settlement window가 시작된다.
- `RESULTS_READY`는 `[finalsEndsAtUtcMs, endsAtUtcMs)` 전체 2일 동안 유지한다. `COMPLETE`는 `nowUtcMs >= endsAtUtcMs`에서만 된다.

### 2. Stage attempt and qualification rules

모든 qualification은 **sticky**이다. 한 번 진출 조건을 만족하면 이후 동일 stage의 다른 match 결과가 나빠도 취소하지 않는다.

```text
PRELIMINARY
- registration당 최대 3 matches
- 각 match는 6 players
- placement <= 3을 한 번이라도 달성하면 qualifiedMain = true

MAIN_TOURNAMENT
- qualifiedMain == true인 registration만 입장
- registration당 최대 3 matches
- 각 match는 6 players
- placement <= 2를 한 번이라도 달성하면 qualifiedFinals = true

FINALS
- qualifiedFinals == true인 registration만 입장
- registration당 최대 1 match
- 각 match는 6 players
- 해당 1 match의 placement 1..6이 최종 placement
```

- production queue는 실제 6명이 모여야 시작한다. 현재 fairness contract의 `realUserTeamsOnly=true`, `npcFallback=false`를 유지한다.
- Maker-only에서는 기존 `MAKER_FILL_ENABLED`를 유지해 6인 fixture/play validation을 빠르게 수행한다.
- stage 종료 시 partial queue에 남아 매치를 못 한 진출자는 아래 guaranteed reward 규칙으로 보호한다.

### 3. Reward resolution — no global rank

보상은 registration별로 독립 계산한다. 전역 registration sort와 `MAX_REWARD_RANK=1000`을 사용하지 않는다.

```text
if finalsMatchesPlayed > 0:
    use FINALS + finalPlacement
elseif qualifiedFinals == true:
    use FINALS + synthetic placement 6
elseif mainMatchesPlayed > 0 or qualifiedMain == true:
    use MAIN_TOURNAMENT + synthetic placement 6
elseif prelimMatchesPlayed > 0:
    use PRELIMINARY + synthetic placement 6
else:
    NO_REWARD
```

이 resolver로 다음 요구가 자동 보장된다.

- Main 진출 확정 후 Main 0회 플레이 → `TIER_MAIN_PARTICIPATION`.
- Finals 진출 확정 후 Finals 0회 플레이 → Finals placement 6으로 해석 → `TIER_FINAL_TOP6`.
- Finals 플레이 시 actual placement 1..6 사용.
- 단순 등록만 하고 Prelim을 0회 플레이한 계정은 보상 없음. 요구사항의 no-play 보장은 **진출 확정 후 다음 stage를 못 한 경우**에만 적용한다.

[DATA_AND_CATALOG_MIGRATION]

### 1. `RootDesk/MyDesk/Data/Catalogs/ChampionsSchedulePhaseData.csv`

Header를 다음으로 변경한다.

```text
sortOrder,phaseId,fieldName,offsetMs,offsetBp,operatorNote,enabled
```

위 [TARGET_TOURNAMENT_CONTRACT] 표의 6행을 exact 값으로 작성한다. 기존 `SETTLEMENT` row는 제거하고 `MAIN_END` row를 추가한다. 총 row count는 6을 유지한다.

### 2. `RootDesk/MyDesk/Data/Catalogs/ChampionsRuleData.csv`

유지/변경/삭제 계약:

- `PRELIM_MATCH_LIMIT = 3` 유지.
- `FINALS_MATCH_LIMIT = 1` 유지, note를 “파이널 계정당 최대 경기 수”로 수정.
- `QUALIFY_RANK_MAX` → `PRELIM_QUALIFY_RANK_MAX = 3` rename.
- `MAIN_MATCH_LIMIT = 3` 추가.
- `MAIN_QUALIFY_RANK_MAX = 2` 추가.
- `EVENT_DURATION_MS = 1036800000` (12d).
- `ROSTER_DURATION_MS` → `REGISTRATION_DURATION_MS = 432000000` rename.
- `PRELIM_DURATION_MS = 172800000` (2d).
- `MAIN_DURATION_MS = 172800000` (2d) 추가.
- `FINALS_DURATION_MS = 86400000` (1d).
- `SETTLEMENT_DURATION_MS = 172800000` (2d) 추가.
- `MAX_REWARD_RANK` 삭제.
- global absolute leaderboard를 current player contract에서 제거하므로 `RANKING_LIMIT_MAX`도 삭제한다.
- `ROUND_COUNT = 3`, `MATCH_PLAYER_COUNT = 6`, roster/fairness/combat/scoring rules는 유지한다.

예상 active rule row count는 `28 - 2 + 4 = 30`이다. Catalog loader가 exact required rule set을 다시 검증하도록 동기화한다.

필수 duration invariant:

```text
REGISTRATION_DURATION_MS
+ PRELIM_DURATION_MS
+ MAIN_DURATION_MS
+ FINALS_DURATION_MS
+ SETTLEMENT_DURATION_MS
== EVENT_DURATION_MS
```

또한 schedule CSV의 `offsetMs`가 위 duration cumulative sum과 정확히 일치하는지 catalog와 static audit 양쪽에서 검증한다.

### 3. `RootDesk/MyDesk/Data/Catalogs/ChampionsRewardTierData.csv`

현재 absolute rank schema를 stage/group placement schema로 교체한다.

```text
sortOrder,leagueId,stageId,minPlacement,maxPlacement,rewardTier,operatorNote,enabled
```

각 league(`TRACK_A`, `TRACK_B`)에 동일한 6개 mapping을 둔다.

| stageId | minPlacement | maxPlacement | rewardTier |
|---|---:|---:|---|
| PRELIMINARY | 1 | 6 | TIER_PRELIM_PARTICIPATION |
| MAIN_TOURNAMENT | 1 | 6 | TIER_MAIN_PARTICIPATION |
| FINALS | 1 | 1 | TIER_FINAL_1ST |
| FINALS | 2 | 2 | TIER_FINAL_2ND |
| FINALS | 3 | 3 | TIER_FINAL_3RD |
| FINALS | 4 | 6 | TIER_FINAL_TOP6 |

총 12 rows.

Catalog validation:

- `leagueId`는 enabled league여야 한다.
- `stageId`는 `PRELIMINARY | MAIN_TOURNAMENT | FINALS`만 허용한다.
- placement는 `1..MATCH_PLAYER_COUNT` 범위.
- league+stage 안에서 range overlap 금지.
- 각 stage가 1..6을 빈틈없이 cover해야 한다.
- reward tier는 빈 문자열 불가.
- `GetRewardTier(league, stageId, placement)`만 public query로 남기고 rank 기반 overload는 current path에서 제거한다.

### 4. Transitive required data: `ChampionsRewardData.csv`

미션에 명시된 CSV 목록에는 없지만 새 reward tier ID를 실제 wallet grant로 만들려면 반드시 함께 변경해야 한다.

권장 local baseline은 기존 경제값을 최대한 보존하면서 reward hierarchy가 역전되지 않게 한다.

```text
TIER_PRELIM_PARTICIPATION: expedition_token 30
TIER_MAIN_PARTICIPATION: expedition_token 60
TIER_FINAL_TOP6: expedition_token 90
TIER_FINAL_3RD: expedition_token 90 + appearance_token 1
TIER_FINAL_2ND: expedition_token 140 + appearance_token 1
TIER_FINAL_1ST: expedition_token 200 + appearance_token 2
```

이 mapping은 기존 `PARTICIPATION / BRONZE / SILVER / GOLD / PLATINUM` 값을 보존하고, Finals 4~6은 SILVER의 token 수만 사용해 3위(SILVER)가 appearance entitlement 때문에 명확히 상위가 되게 한다. 기존 `GOLD_EQUIVALENT`은 새 current path에서 제거한다.

- clean local data의 row count는 9.
- durable release migration에서는 아직 claim되지 않은 마지막 legacy `W<n>` season을 보호해야 하므로 legacy reward tier rows를 claim compatibility window 동안 추가로 유지할 수 있다. legacy season claim이 모두 끝난 후 9-row current set으로 축소한다.

### 5. `LocaleData.csv` / `ContentLocaleKeys.csv`

기존 오해 가능 copy 수정:

- `ui.headquarters.081`: 특정 “본선” 의미 대신 generic “경기 진행 / Match in progress”로 변경.
- `ui.headquarters.085`: “결과 정산 / Results & settlement”.
- `ui.headquarters.096`: “대회 조건 / Tournament conditions”로 변경. 새 event는 12일이므로 “주간 조건” 표현을 제거한다.

추가 semantic locale keys:

```text
champions.stage.main_tournament
champions.stage.finals
champions.stage.results_ready
champions.status.qualified_main
champions.status.qualified_finals
champions.status.prelim_matches
champions.status.main_matches
champions.status.final_placement
champions.status.guaranteed_reward
champions.reward.tier.prelim_participation
champions.reward.tier.main_participation
champions.reward.tier.final_top6
champions.reward.tier.final_3rd
champions.reward.tier.final_2nd
champions.reward.tier.final_1st
champions.reward.title.champion
```

- ko/en 값을 모두 작성한다.
- 현재 baseline `LocaleData=1979`, `ContentLocaleKeys=1979`이므로 위 16개 key를 추가하면 목표 count는 1995이다.
- `LocaleData.csv` 변경 후 `node tools/msw/builders/generate_phase10_locale_visual_data.cjs --publish`로 `ContentLocaleKeys.csv`를 canonical하게 재생성한다. raw ContentLocaleKeys 수동 누락을 허용하지 않는다.

### 6. `DataSetManifestData.csv`

transitive manifest 변경:

- `ChampionsRuleData`: minimum 30, 설명을 registration/prelim/main/finals/settlement 규칙으로 변경.
- `ChampionsSchedulePhaseData`: minimum 6 유지, Main/Finals/results window 설명으로 변경.
- `ChampionsRewardTierData`: key columns를 `leagueId,stageId,minPlacement`, minimum 12로 변경.
- `ChampionsRewardData`: clean-current minimum 9로 변경.
- `ChampionsPlacementData`, `ChampionsBracketMatchData`는 current v6 tournament path에서 더 이상 authority가 아님을 명시하고 한 release 동안 `COMPATIBILITY`로 유지한다. 마지막 legacy W season claim/inspection window가 끝나면 별도 cleanup mission에서 제거한다.

[AUTHORITATIVE_STATE_SCHEMA_V6]

새 championship aggregate는 schemaVersion 6으로 올린다.

```text
season = {
  schemaVersion = 6,
  formatVersion = 2,
  seasonId = "C<n>",
  schedule = { schemaVersion = 6, ... },
  conditions = { ... },
  registrations = { schemaVersion = 6, [registrationId] = ... },
  matches = { schemaVersion = 6, ...active matches only... },
  queues = { schemaVersion = 6, ... },
  leagueStates = { schemaVersion = 6, ... },
  appliedOps = ...,
  state = "REGISTRATION"
}
```

Registration stage progress:

```text
registration = {
  schemaVersion = 6,
  ...existing frozen roster fields...,

  prelimMatchesPlayed = 0,
  prelimBestPlacement = 0,
  qualifiedMain = false,

  mainMatchesPlayed = 0,
  mainBestPlacement = 0,
  qualifiedFinals = false,

  finalsMatchesPlayed = 0,
  finalPlacement = 0,

  settledStageId = "",
  settledPlacement = 0,
  settledRewardTier = ""
}
```

- `0`은 “아직 placement 없음” sentinel이다.
- `prelimScore/finalsScore` 같은 전역 정렬용 score persistence는 entitlement authority에서 제거한다. match score는 match 내부 placement를 결정한 뒤 장기 reward state에 필요하지 않다.
- `qualifiedMain`, `qualifiedFinals`는 sticky server-owned booleans다.
- `highestReachedStage`를 별도 저장하지 않는다. 위 booleans/played count에서 pure resolver로 파생해 중복 authority를 만들지 않는다.
- `season.rankings`와 `season.brackets`는 v6 current aggregate에서 제거한다. 필요 시 legacy v5 reader 안에서만 처리한다.
- RESOLVED match는 registration scalar가 저장되고 replay archive가 외부 저장된 뒤 `season.matches[matchId]`에서 제거한다. active aggregate에는 진행 중 match만 남긴다.

League state:

```text
REGISTRATION
-> PRELIMINARY
-> MAIN_TOURNAMENT
-> FINALS
-> RESULTS_READY
-> COMPLETE
```

`completedStages`는 `PRELIMINARY`, `MAIN_TOURNAMENT`, `FINALS`, `SETTLED`를 명시적으로 기록한다.

[FILE_BY_FILE_IMPLEMENTATION_PLAN]

### `Champions/Catalog/ChampionsLeagueCatalogLogic.mlua`

1. `BuildRuleSpecs()`를 새 30-rule 계약으로 갱신.
2. duration invariant에 Main+Settlement 포함.
3. `LoadSchedulePhases()`가 `offsetMs`를 parse/validate하도록 변경.
4. required phase를 `START, REGISTRATION_END, PRELIM_END, MAIN_END, FINALS_END, END`로 변경.
5. schedule `offsetMs` cumulative 값이 rule durations와 정확히 일치하는지 fail-fast validation 추가.
6. `LoadRewardTiers()`를 league+stage+placement range validator로 전환.
7. `GetRewardTier(leagueId, stageId, placement)` signature로 변경.
8. current v6 path에서 `PlacementsByKey`, `BracketMatchesByPhase`, `LoadPlacements`, `LoadBracketMatches` dependency를 제거한다. legacy support file은 compatibility window 동안만 유지.
9. dead `PRELIMINARY_MIN_RUNS/MAX_RUNS`, `MATCH_MIN_RUNS/MAX_RUNS`, `BRACKET_SEED_COUNT` 계열 호출을 새 rule에 추가해 살리지 말고 legacy bracket API 제거 쪽으로 정리한다.

### `Champions/Catalog/ChampionsLeagueCatalogSupportLogic.mlua`

- `BuildBracketMatches()`는 v6 current path에서 호출 금지.
- legacy W season inspection이 필요한 동안만 compatibility helper로 남기고, 새 catalog readiness에 영향을 주지 않게 한다.

### `Champions/Policy/ChampionsLeaguePolicyLogic.mlua`

1. `BuildWeek(nowUtcMs)` → `BuildEvent(nowUtcMs)`.
2. `C<n>` 12-day event index를 사용.
3. `BuildSchedule(eventId)`는 `offsetMs`로 exact timestamp 생성.
4. `GetWeeklyConditions` → `GetEventConditions`; seed는 eventId 전체 문자열의 stable hash를 사용.
5. `GetRewardTier(league, stageId, placement)`로 변경.
6. old bracket `GetPreliminaryRuns/GetMatchRuns/GetBracketMatches/GetPlacement` public policy를 current path에서 제거.
7. `GetFairnessRules()`에는 `prelimMatchLimit=3`, `mainMatchLimit=3`, `finalsMatchLimit=1`, qualification rank thresholds를 client-safe scalar로 노출할 수 있다.

### `Champions/Domain/ChampionsRegistrationDomainLogic.mlua`

1. `BuildRegistration()` schemaVersion 6.
2. 위 stage progress fields 초기화.
3. old `qualified`/`prelimBestRank`/`finalsPlayed` naming 제거.
4. frozen 9-member roster, paidPower=0, allianceBuff=0 계약은 그대로 유지.
5. `GetLeagueEntrants`는 필요 시 stage eligibility predicate를 받도록 helper를 추가하되, source registration map을 복제해 authoritative mutation을 우회하지 않게 한다.

### `Champions/Domain/ChampionsSeasonDomainLogic.mlua`

1. `CreateSeasonState`, `NewLeagueState`, repair/migration을 v6로 전환.
2. phase clock을 다음으로 변경.
   - `< registrationEnds`: REGISTRATION
   - `< preliminaryEnds`: PRELIMINARY
   - `< mainEnds`: MAIN_TOURNAMENT
   - `< finalsEnds`: FINALS
   - `< ends`: RESULTS_READY
   - else COMPLETE
3. FINALS→RESULTS_READY 첫 전환에서 `ReconcileLeagueSettlement`를 정확히 한 번 실행.
4. RESULTS_READY 2일 동안 reward claim 허용, END 이후 COMPLETE에서도 duplicate-safe claim 허용.
5. `BuildClientView()`에 player registration progress를 다음처럼 노출.

```text
prelimMatchesPlayed / prelimMatchLimit / prelimBestPlacement / qualifiedMain
mainMatchesPlayed / mainMatchLimit / mainBestPlacement / qualifiedFinals
finalsMatchesPlayed / finalsMatchLimit / finalPlacement
previewRewardTier
settledRewardTier
```

6. old `ranking` payload는 제거. 보상과 무관한 leaderboard가 필요하면 별도 후속 기능으로 분리한다.

### `Champions/Domain/ChampionsBracketDomainLogic.mlua`

이 파일은 old double-elimination graph owner 역할을 종료하고 **stage placement/entitlement policy**로 축소한다.

권장 public responsibilities:

```text
RecordStagePlacement(registration, stageId, placement)
ResolvePreviewReward(registration, league)
ResolveSettledReward(registration, league)
BuildClientStageSummary(registration)
```

- Prelim placement <=3 → `qualifiedMain=true`.
- Main placement <=2 → `qualifiedFinals=true`.
- Finals placement 1..6 → `finalPlacement` 기록.
- best placement는 `0` sentinel을 처리하며 작은 숫자가 더 좋다.
- old `SeedBracket`, `ResolveBracketStage`, `ResolveLowerFinal`, `ResolveGrandFinal`, placement bonus, global `GetLeagueRanking` reward authority는 제거.

### `Champions/Domain/ChampionsMatchDomainLogic.mlua`

1. `JoinQueue()` allowed phases를 `PRELIMINARY`, `MAIN_TOURNAMENT`, `FINALS`로 변경.
2. eligibility:

```text
PRELIMINARY: prelimMatchesPlayed < 3
MAIN_TOURNAMENT: qualifiedMain && mainMatchesPlayed < 3
FINALS: qualifiedFinals && finalsMatchesPlayed < 1
```

3. queue key는 `league:stageId` 유지.
4. `CreateMatch()` schemaVersion 6, phase는 위 canonical stage ID만 허용.
5. 기존 6-player shared simulation / replay raw-preservation / POV scrub logic은 그대로 보존.
6. `FinishMatch()`는 기존 deterministic `totalScore desc -> ownerToken asc` ordering을 유지해 각 6인 group placement를 1..6으로 부여.
7. human registration만 `RecordStagePlacement()` 호출. Maker fill은 entitlement를 만들지 않는다.
8. match 종료 후 `ReconcileLeagueSettlement`를 매번 전체 league sort하는 현재 코드를 제거한다. settlement는 Finals window 종료 시 한 번, 또는 preview query는 pure resolver로 계산한다.
9. resolved match는 필요한 result scalar/replay bundle 저장 후 active aggregate에서 제거.
10. `BuildOwnerMatchView()`에 stage별 played/limit/qualified status와 `previewRewardTier`를 포함한다.
11. 현재 미커밋 replay privacy 변경은 절대 되돌리지 않는다.

### `Champions/ChampionsLeagueLogic.mlua`

- façade API를 event/stage 계약에 맞게 동기화.
- `BuildWeek`, global ranking, bracket graph wrappers는 current path에서 제거/legacy alias화.
- caller가 Catalog/Domain을 직접 우회하지 않도록 새 `BuildEvent`, `GetRewardTier(stage, placement)`, client stage summary를 façade로 제공한다.

### `Season/Domain/SeasonRewardDomainLogic.mlua`

`GrantChampionsRewardState` signature를 global rank 중심에서 stage outcome 중심으로 변경한다.

```text
GrantChampionsRewardState(
  data,
  seasonId,
  league,
  stageId,
  placement,
  rewardTier,
  ownerOperationId,
  nowUtcMs)
```

Claim row:

```text
{
  league,
  stageId,
  placement,
  rewardTier,
  titleId,
  operationId,
  claimedAtUtcMs
}
```

Title rule:

```text
if rewardTier == "TIER_FINAL_1ST":
    titleId = "CHAMPIONS_" .. league .. "_CHAMPION"
    champions.titles[titleId] = true
else:
    titleId = ""
```

- non-champion tier에 title을 자동 생성하지 않는다.
- 기존 legacy claim/title은 삭제하거나 회수하지 않는다.
- idempotency key는 `seasonId` 기준으로 그대로 유지해 동일 event 중복 지급을 막는다.

### Transitive: `Season/SeasonPassEntitlementLogic.mlua`, `Season/Domain/EntitlementStateDomainLogic.mlua`

- façade signature를 새 stage/placement grant에 맞춘다.
- champions claim schema는 신규 row부터 stageId/placement를 사용한다. 기존 `rank`가 있는 legacy claim은 read-only history로 허용한다.
- 이미 부여된 legacy title을 migration에서 revoke하지 않는다.

### `Endgame/EndgameApplicationLogic.mlua`

1. 모든 championship `BuildWeek()` 호출을 `BuildEvent()`로 변경.
2. CAS storage key는 `season:C<n>` 사용.
3. previous reward fallback은 `C<n-1>`을 조회.
4. `result.week` → `result.event`로 client DTO rename; 필요한 compatibility alias는 한 release만 허용.
5. `RANKING_LIMIT_MAX` 기반 ranking fetch 제거.
6. Register/JoinQueue/SubmitRound 모두 동일 eventId resolver를 사용해 event 경계에서 서로 다른 key를 계산하지 않게 한다.

### Transitive: `Endgame/EndgameApplicationSupportLogic.mlua`

- `SupportTryGrantChampionsReward()`가 `season.rankings`를 읽지 않고 registration의 `settledRewardTier/stage/placement`를 읽는다.
- settlement scalar가 비어 있고 결과 window라면 `ReconcileLeagueSettlement()`를 호출한 뒤 재조회.
- reward log도 `rank=` 대신 `stage=`, `placement=`, `tier=`를 기록.

### `Expedition/UI/HeadquartersUILogic.mlua`

raw `.ui` 변경 없음.

`BuildHeadquartersSeasonLines()`를 다음 정보 중심으로 변경한다.

- current event ID / league / canonical state.
- Prelim `played/3`, best placement, Main qualification 여부.
- Main `played/3`, best placement, Finals qualification 여부.
- Finals `played/1`, final placement.
- `previewRewardTier`를 localized display name으로 표시.
- `RESULTS_READY`는 “결과 정산”으로 표시.
- old global ranking row loop를 제거하거나 reward와 무관한 별도 scoreboard임을 명시하지 않는 이상 표시하지 않는다.

### `Expedition/Presentation/HeadquartersChampionsPresenterLogic.mlua`

미션에 직접 명시되지는 않았지만 `HeadquartersUILogic`가 실제로 위임하는 presenter이므로 함께 변경해야 한다.

- JoinQueue/Submit 상태 copy를 특정 “예선/본선” 문자열이 아닌 current `playerMatch.phase` 기반 localized copy로 표시.
- CaptureSeasonPayload 후 stage progress/qualification/guaranteed reward 상태를 UI에 반영.
- 기존 strategy selector / rival token / roster UI는 유지.

### `Testing/TestingFixtureRunnerLogic.mlua`

현재 미커밋 `RunChampionsReplayFixture`와 `RunChampions6PlayerBenchmark`를 보존하고 별도 `RunChampionsTournamentRevampFixture()`를 추가한다.

필수 fixture cases는 아래 [VERIFICATION_PLAN]에 명시한다.

[SETTLEMENT_ALGORITHM]

`ReconcileLeagueSettlement(season, league)`는 더 이상 candidate를 정렬하지 않는다.

```text
for each registration in stable registrationId order:
    if registration.league == league:
        resolve stage + effective placement using guaranteed-reward rules
        if reward exists:
            registration.settledStageId = stage
            registration.settledPlacement = effectivePlacement
            registration.settledRewardTier = catalog.GetRewardTier(league, stage, effectivePlacement)
        else:
            clear settled reward scalars
```

- stable order는 deterministic logging/signature를 위해서만 사용하고 reward ranking 의미는 없다.
- Finals 1~6 actual placement는 각 6인 match 내부 rank다.
- global registration count가 reward tier를 바꾸지 않는다.

[MIGRATION_AND_CUTOVER]

### Local execution

- local test는 새 `C<n>` season을 fresh create하여 v6 contract만 검증한다.
- legacy local `W<n>` fixture/state를 v6로 억지 변환하지 않는다.

### Durable release

12일 event를 7일 `W<n>`에 in-place 적용하면 overlap이 발생하므로 **active W season의 의미를 v6로 재해석하지 않는다**.

권장 cutover:

1. 마지막 v5 `W<n>` season이 `COMPLETE`이고 settlement/reward materialization이 끝난 경계에서 format v2를 활성화.
2. 신규 registration/match는 `C<n>`만 사용.
3. 마지막 legacy W season의 미수령 보상을 위해 한 compatibility claim window 동안:
   - 저장된 legacy `season.rankings[registrationId].rewardTier`를 그대로 사용.
   - `ChampionsRewardData.csv`의 legacy reward tier wallet rows를 유지.
   - v5 event에 새 stage semantics를 적용하지 않는다.
4. legacy claim window 종료 후 old reward rows, bracket/placement compatibility datasets, W-only championship adapters를 별도 cleanup으로 제거.
5. 기존 `champions.claims`와 `champions.titles` 기록은 보존. 과거 non-champion title도 revoke하지 않는다.

이 방식은 사용자가 이미 획득한 v5 결과를 재계산하지 않으면서 v6에서 global rank dependency를 완전히 끊는다.

[VERIFICATION_PLAN]

### Static/data verification

구현 후 순서:

```text
git diff --check
node tools/msw/builders/generate_phase10_locale_visual_data.cjs --dry-run
node tools/msw/audit_localization.cjs
node tools/msw/audit_phase10_data.cjs
node tools/msw/audit_release.cjs
```

LocaleData를 수정한 실제 implementation에서는 ContentLocaleKeys publication 단계에서:

```text
node tools/msw/builders/generate_phase10_locale_visual_data.cjs --publish
```

을 사용한 뒤 audits를 다시 실행한다.

`audit_phase10_data.cjs`에는 Champions cross-file 검증을 추가한다.

- duration sum = exactly 12 days.
- schedule offsetMs = duration cumulative sum.
- schedule phase IDs exactly 6 expected values.
- Main phase 존재.
- reward tier stage coverage가 league별 1..6 complete/non-overlap.
- 모든 `ChampionsRewardTierData.rewardTier`가 `ChampionsRewardData`에 존재.
- old `MAX_REWARD_RANK`, old rank columns, old `QUALIFY_RANK_MAX` current data에 없음.

### Domain fixture boundaries

1. Schedule exact boundaries:
   - registrationEnd - 1ms / exact / +1ms.
   - preliminaryEnd - 1ms / exact / +1ms.
   - mainEnd - 1ms / exact / +1ms.
   - finalsEnd - 1ms / exact / +1ms.
   - end - 1ms / exact / +1ms.
2. `BuildEvent` consecutive events do not overlap and have no gap.
3. Prelim placement 3 → qualifiedMain true.
4. Prelim placement 4 → not qualified.
5. Prelim qualification remains true after later placement 6.
6. Prelim 4th match request → `CHAMPIONS_PRELIM_LIMIT`.
7. Main queue without qualifiedMain → `CHAMPIONS_NOT_QUALIFIED_MAIN`.
8. Main placement 2 → qualifiedFinals true.
9. Main placement 3 → not qualifiedFinals.
10. Main qualification remains true after later lower result.
11. Main 4th match request → `CHAMPIONS_MAIN_LIMIT`.
12. Finals queue without qualifiedFinals → `CHAMPIONS_NOT_QUALIFIED_FINALS`.
13. Finals second match request → `CHAMPIONS_FINALS_LIMIT`.
14. Finals actual placements 1,2,3,4,5,6 map to expected tiers.
15. qualifiedMain + mainMatchesPlayed=0 → `TIER_MAIN_PARTICIPATION`.
16. qualifiedFinals + finalsMatchesPlayed=0 → `TIER_FINAL_TOP6` with settledPlacement=6.
17. registered but prelimMatchesPlayed=0 → no reward.
18. global entrant count changes do not alter reward tier for same registration state.
19. Final 1st claim grants `CHAMPIONS_<league>_CHAMPION` title exactly once.
20. Final 2nd/3rd/top6/Main/Prelim claims grant no title.
21. duplicate reward operation remains idempotent.
22. six-player score tie uses stable ownerToken tie-break and produces deterministic placement.
23. resolved matches are removed from active `season.matches` while registration results remain.
24. existing `RunChampionsReplayFixture()` still passes with no POV leak regression.
25. existing `RunChampions6PlayerBenchmark()` still runs; condition seed input must use new event ID (`C1` instead of `W1`).

### Localization verification

- `LocaleData`와 generated `ContentLocaleKeys`가 모두 1995 rows가 되는지 확인.
- ko/en empty value 0.
- executable `.mlua` Hangul 0.
- `HeadquartersUILogic` locale change 시 새 stage/reward text가 즉시 refresh되는지 확인.

### Maker final verification — implementation host

이번 계획 미션에서는 Maker runtime을 실행했다고 주장하지 않는다. 실제 구현 완료 후 Maker에서 다음 순서로 확인한다.

```text
Refresh
-> Build
-> Error 0
-> Play
-> TestingFixtureRunner championship revamp fixtures pass
-> 6-player Preliminary match: rank 3 qualifies, rank 4 does not
-> Main match: rank 2 qualifies Finals, rank 3 does not
-> qualified Main no-play reward preview 확인
-> qualified Finals no-play reward preview = Finals 6th 확인
-> one Finals match placement 1..6 projection 확인
-> champion only title grant 확인
-> Headquarters stage/progress/guaranteed reward copy 확인
-> existing championship replay P02/P06 POV scrub 확인
-> Stop
```

필수 정상 로그 예:

```text
DE-CHAMPIONS EVENT_ADVANCE ...
DE-CHAMPIONS MATCH_START ... phase=PRELIMINARY|MAIN_TOURNAMENT|FINALS players=6
DE-CHAMPIONS MATCH_FINISH ... placement=...
DE-CHAMPIONS QUALIFIED_MAIN ...
DE-CHAMPIONS QUALIFIED_FINALS ...
DE-CHAMPIONS SETTLEMENT ... stage=... placement=... tier=...
DE-CHAMPIONS REWARD ... stage=... placement=... tier=... title=...
```

[RISKS_AND_GUARDS]

1. **12-day/7-day identity collision:** `W<n>`을 유지한 채 duration만 12일로 바꾸면 event overlap이 필연적이다. `C<n>` event identity 전환이 P0이다.
2. **BP precision:** exact day cutoff를 `offsetBp`만으로 계산하지 않는다. `offsetMs` authoritative contract가 P0이다.
3. **Legacy reward loss:** `ChampionsRewardData` old tier rows를 너무 일찍 지우면 마지막 W season의 미수령 보상이 깨질 수 있다. compatibility claim window 후 제거한다.
4. **Title over-grant:** 현재 모든 tier가 title을 얻는다. `TIER_FINAL_1ST` 단일 조건으로 제한하는 fixture가 반드시 필요하다.
5. **Qualification regression:** qualified flag는 sticky여야 한다. later bad placement가 false로 되돌리지 않는 fixture를 둔다.
6. **Match history payload growth:** stage attempt 증가와 함께 resolved match를 aggregate에 계속 쌓지 않는다.
7. **Dirty worktree collision:** 현재 Champions Match/Simulation/Rule/Schedule/Testing 파일에 사용자 미커밋 변경이 존재한다. 구현 시 file overwrite가 아니라 surgical edit를 사용하고 replay/benchmark changes를 보존한다.
8. **Dead bracket resurrection:** `BRACKET_SEED_COUNT`, `ChampionsBracketMatchData`, placement bonus를 새 rule로 다시 살리지 않는다. 새 형식은 queue-based 6-player stage placement가 authority다.
9. **UI terminology:** “본선” 한 단어가 Main/Finals를 동시에 뜻하지 않게 canonical `MAIN_TOURNAMENT` / `FINALS` copy를 분리한다.
10. **Reward hierarchy:** legacy `GOLD_EQUIVALENT`을 Finals 4~6에 그대로 매핑하면 현재 SILVER 3위보다 보상이 커지는 역전이 생긴다. 위 9-row reward proposal 또는 명시적으로 더 나은 경제값을 사용한다.

[IMPLEMENTATION_ORDER]

충돌/rollback을 최소화하기 위한 실제 구현 순서:

1. Data schema: Rule + Schedule + RewardTier + RewardData + manifest.
2. Catalog validation/API.
3. Policy event/schedule/reward resolver.
4. Registration v6 state.
5. Season v6 transitions/client DTO.
6. BracketDomain을 stage placement/entitlement policy로 축소.
7. Match queue/finish/cleanup/settlement integration.
8. ChampionsLeague façade.
9. Reward entitlement + title rule.
10. Endgame event identity/CAS/reward claim.
11. Headquarters presenter/UI text rendering.
12. LocaleData + canonical ContentLocaleKeys publish.
13. TestingFixtureRunner revamp fixture 추가; 기존 replay/benchmark 보존.
14. static audits.
15. Maker Refresh/Build/Play verification.
16. legacy W compatibility cleanup은 별도 release gate 후 수행.

[ARCHITECTURE_QUALITY_CHECK]

- schedule authority는 CSV `offsetMs` + rule durations 한 곳에 있고 runtime hardcode가 없다.
- 12-day event identity가 schedule duration과 같은 denominator를 사용해 gap/overlap이 없다.
- qualification은 registration authoritative state 한 곳에만 존재한다.
- reward는 global registration sorting이 아니라 `(league, stageId, placement)` catalog lookup으로 결정된다.
- guaranteed reward는 별도 예외 보상 코드를 중복 구현하지 않고 synthetic placement 6을 같은 catalog resolver에 넣어 처리한다.
- Main/Finals UI, server queue, settlement가 동일 canonical stage IDs를 사용한다.
- champion title은 wallet tier와 분리된 명시적 entitlement condition이다.
- old bracket graph/placement bonus를 새 구조에 억지로 연결하지 않는다.
- resolved match payload를 compact하게 정리하고 replay privacy fix를 유지한다.
- `.ui` raw file은 수정하지 않는다.
- current static audit baseline을 보존한다.

[CONFIDENCE]

계획 신뢰도는 높음이다. 미션에 명시된 모든 CSV/logic/UI/verification 대상을 실제 current workspace에서 확인했고, 추가로 실제 reward wallet loader, entitlement claim 경로, Endgame CAS/event identity, Headquarters presenter, dataset manifest, localization generator/audits, 현재 미커밋 replay fixture까지 연결해 변경 경계를 정의했다.

남은 product-level 해석은 “Finals 1 match”를 global 단일 match가 아니라 **registration당 1회 6-player match**로 고정한 점이다. 이는 현재 queue/limit 구조와 요구사항의 Prelim/Main/Finals match-limit 표현을 가장 일관되게 만족하며, 전역 참가자 수와 무관한 stage/group-placement reward 모델을 가능하게 한다.

이번 미션에서는 계획 문서만 생성했으며 실제 tournament source/data implementation이나 Maker runtime 실행은 수행하지 않았다.

TASK_OUTCOME: EXECUTED