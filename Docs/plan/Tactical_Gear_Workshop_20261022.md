# 전술장비 · 제작소 상세 설계안 (2026-10-22)

> 2026-10-24 변경: 이 문서의 "힐링포션"(`HEAL_POTION`)은 **회복 마법진**(`RECOVERY_CIRCLE`)으로 이름이 바뀌었다(효과·`gearId` `tg_heal_potion_*`·저장 칸 그대로, 저장된 `HEAL_POTION` kind도 같은 효과). 새 일반 아이템 "힐링 포션"(`healing_potion_1~3`, kind `HEALING_POTION`, 가방 반입)은 [부록 10 전술장비 사용](../GDD_Appendices/10_Dungeon_Exploration_Details.md)을 따른다. 아래 본문은 설계 당시 기록이다.
>
> 상태: **설계안(미구현)**. 사용자 결정 반영 완료(2026-10-22, §13). 남은 것은 §12 구현 전 확인 항목.
> 근거 코드 경로는 `RootDesk/MyDesk/` 기준 상대 경로. 라인 번호는 2026-10-22 `feature/live4` 기준.

## 0. 요약

- **전술장비(Tactical Gear)**: 원정대장(플레이어)만 쓰는 던전 1회용 소모품. 출발 전 최대 3종(종류 중복 불가)을 골라
  탐험가방 아래 **전술장비 칸 3칸**에 넣고 들어간다. 각 칸은 던전당 1회 사용.
- 1차 종류 4개 × 등급 3개(하급·중급·상급) = 12종.

| 종류 | 사용 시점 | 하급 | 중급 | 상급 |
|---|---|---|---|---|
| 힐링포션 | 전투 중(카드) | 생존 대원 최대 HP 30% 회복 | 40% | 50% |
| 연막탄 | 전투 중(카드) | 현재 HP로 **직전 노드**로 후퇴(패배·부상 없음) | 전투 노드에서 **무료 이동권 1회** — 후퇴할 곳을 직접 선택 | **무료 이동권 2회** — 두 노드까지 이동 |
| 정찰 마법진 | 맵(가방) | 2노드 내 노드 정체·타 탐험대 공개, 다음 행동 시 소멸 | + 범위 내 함정 공개 | 반경 3 |
| 함정키트 | 맵(가방) | 현재 노드 설치, 밟은 타 탐험대 최대 HP 20~30% 피해 | 20~40% | 20~50% |

- 전술장비는 **약탈 대상이 아니고(뺏기지도·뺏지도 않음) 탐험이 끝나면 사용 여부와 무관하게 반드시 소멸**한다.
- 보스전·공유 보스전·히든/차원 보스·라이벌 전투·리그전 등 **모든 전투**에서 사용 가능. 수동 진행은 카드를 직접 누르고,
  자동 탐험·리그 자동 진행은 **자동 사용 규칙**(§4.5)이 대신 쓴다.
- 전술장비는 **제작소 제작으로만** 얻는다(상점 판매·우편 지급 없음).
- **제작소(Workshop)**: 홈 화면 `문의하기` 왼쪽 버튼으로 진입하는 신규 시설. 광석(하급/중급/상급)+메소로 전술장비를 제작.
  광석의 첫 번째 시설 업그레이드 외 소비처가 된다.
- 핵심 구조 변경: 수동 일반 전투를 **"서버 선계산 후 재생" → "서버 시계 진행 + 구간 송출"**로 바꾼다
  (공유 보스전이 이미 쓰는 방식의 일반화). 이것이 데이터 변조·핵 안전성의 근거다(§3).

---

## 1. 현재 구조에서 확인된 사실 (설계 전제)

| 항목 | 현재 사실 | 근거 |
|---|---|---|
| 일반 몬스터·라이벌 전투 | `START_COMBAT` 한 번에 `RunBattle`로 끝까지 계산, HP·부상·약탈·보상 즉시 커밋. 재생 데이터 전체가 클라이언트로 감 | `Exploration/State/PlayerRunStateSupportLogic.mlua:903, 918-945` |
| `ACK_BATTLE_REPLAY` | 연출 해제만. 결과는 이미 커밋됨 | 같은 파일 `:179` |
| 증분 전투 엔진 | `InitializeBattleState` / `AdvanceBattleTo` 존재, 공유 보스만 운영 사용 | `Combat/HeadlessCombatLogic.mlua:167, 313` |
| 공유 보스 진행 | `PlayerRunStateComponent:OnUpdate` 서버 시계 → 50ms당 1틱 → `TakeReplayChunk`로 커서 이후 큐만 RPC 송출, 클라 `streamMode="LIVE"`, `WAITING_FOR_CHUNK`/`RECOVERY_REQUIRED` 처리 | `PlayerRunStateComponent.mlua:1230-1624`, `SharedBossEncounterDomainLogic.mlua:1134`, `Replay/CombatReplayDirectorLogic.mlua:265, 296` |
| 공유 보스 이탈 | `DetachParty(...,"DUNGEON_EXIT")`가 패배 없이 현재 HP 커밋 — 연막탄의 가장 가까운 선례 | `SharedBossEncounterDomainLogic.mlua:1703` |
| 탐험 런 저장 | `EPHEMERAL_RUN_V1` — 진행 중 런은 서버 RAM, DataStorage 쓰기는 출발·정산·포기·퇴장 시점만 | `PlayerRunStateComponent.mlua:104-262` |
| 약탈 | 패자의 `recoveredResources`·`recoveredItems.rows`·`treasureKey`만 대상 (승자 독식) | `Exploration/Policy/ManualExplorationRivalPlunderPolicyLogic.mlua:167-264` |
| 라이벌 | 실시간 유저가 아님. 타 유저 스냅샷 + 생성 소대를 내 런 안의 AI 파티로 시뮬레이션 | `Docs/GameDesignDocument.md:70`, `ManualExplorationRunDomainLogic.mlua:296-375` |
| 행동 카운터 | `manual.turn`은 전 파티 공유 증가. 플레이어 개인 행동 수는 `party.commandIndex` | `ManualExplorationCommandDomainLogic.mlua:451-476` |
| 도착 훅 | 모든 실제 노드 이동은 `ManualExplorationPartyDomainLogic:AfterPartyRelocated` 경유 | `:475-506` |
| 정찰 선례 | 이벤트 op `REVEAL_NODES`(BFS 반경 + 점유 정보), `intel.event{nodeId, expiresTick}` | `Exploration/Domain/DungeonEventLogic.mlua:385-421, 636-641` |
| 리그전 | 일반 수동/자동 탐험 런 + 점수 비교. 별도 전투 없음 → 전술장비 지원은 런 지원으로 자동 포함 | `League/Application/LeagueApplicationLogic.mlua:282` |
| 자동 탐험 | 라이브 오토도 전투는 `RunBattle` 선계산, 클라이언트 요청(`AUTO_STEP`)으로만 진행 | `Exploration/Auto/Domain/AutoExplorationCombatLogic.mlua:282` |
| 광석 | `low_ore`=하급, `high_ore`=**중급**, `rare_resource`=**상급** (ID와 표시명 불일치 주의). 지갑 `Resources.wallet` | `GrowthItemCatalogData.csv:95-97` |
| 소모품 저장 | `Inventory.stackables` (STACKABLE 키는 Inventory schema-2 마이그레이션이 없을 때만 0으로 보충) | `Inventory/PlayerInventorySupportLogic.mlua:1053-1063` |
| 마우스 오버 | `ButtonStateChangeEvent` + `ButtonState.Hover/Normal` 선례 있음 | `Facility/Presentation/ScoutSkillOddsPresenterLogic.mlua:93-95` |
| UI 회전·스케일 | `UITransformComponent.ZRotation`, `UIScale`, `Pivot` 지원 | `Environment/NativeScripts/Component/UITransformComponent.d.mlua:31-86` |

---

## 2. 데이터 모델

### 2.1 카탈로그 (신규 CSV, 서버·클라 공용)

**`TacticalGearData.csv`** — 1행 = 1종(종류×등급). 제작법도 같은 행에 둔다(별도 제작법 표 없음, 2026-10-22 구현).

| 열 | 예 | 설명 |
|---|---|---|
| `sortOrder` | 10 | 제작소·출정 표시 순서 |
| `gearId` | `tg_heal_potion_1` | 인벤토리 stackable 키와 동일. **출시 후 재사용·삭제 금지** |
| `kind` | `HEAL_POTION` / `SMOKE_BOMB` / `SCOUT_CIRCLE` / `TRAP_KIT` | 종류 중복 판정 단위 |
| `tier` | 1~3 | 1=하급, 2=중급, 3=상급 |
| `useContext` | `COMBAT` / `MAP` | 카드 표시 여부(힐·연막=COMBAT, 정찰·함정=MAP; 카탈로그가 검사) |
| `effectBp` | 3000 | 힐: 회복률 / 함정: 최대 피해 |
| `radius` | 2 | 정찰 반경 |
| `durationActions` | 1 | 정찰 공개 유지 행동 수 |
| `moveCredits` | 0 / 1 / 2 | 연막탄 무료 이동권 수 (0 = 직전 노드 자동 후퇴) |
| `revealTraps` | true | 정찰 중급의 함정 공개 |
| `costGold`·`costLowOre`·`costHighOre`·`costRareResource` | 2000·20·0·0 | 1개 제작 비용 |
| `iconImageRuid` | 32자 | 가방·제작소·카드 아이콘 |
| `enabled` | true | 제작 중지 = false (보유분·사용은 유지) |

이름·설명은 `GrowthItemCatalogData`(kind `TACTICAL_GEAR`)의 `ui.growthitem.<gearId>.name/.desc`가 소유한다.

| 등급 | meso | low_ore(하급) | high_ore(중급) | rare_resource(상급) |
|---|---|---|---|---|
| `*_1` (하급) | 2,000 | 20 | 0 | 0 |
| `*_2` (중급) | 5,000 | 30 | 10 | 0 |
| `*_3` (상급) | 12,000 | 0 | 20 | 3 |

> 2026-10-26 변경: 표에 `costLowBloom`·`costMidBloom`·`costHighBloom` 열(마력꽃 `mana_bloom_green`·`mana_bloom_blue`·`mana_bloom_violet`)을 더했다. 회복 마법진·정찰 마법진·힐링 포션은 광석 수량을 같은 등급 꽃으로 옮기고 광석을 0으로 했다(하급 광석→녹색, 중급 광석→푸른, 상급 광석→보랏빛). 예: 회복·정찰 마법진 하급 메소 2,000·녹색 20, 중급 5,000·녹색 30·푸른 10, 상급 12,000·푸른 20·보랏빛 3. 연막탄·함정 키트는 위 광석 표 그대로다.

> 참고: 시설 업그레이드 1→2가 하급 광석 100, 9→10이 하급 1,200·중급 350·상급 50
> (`LifecycleFacilityData.csv`). 한 판 채광 획득량 기준으로 "상급 1개 = 던전 2~3회분 상급 광석"이 되도록 조정 예정.

**`ExplorationNumericRuleData.csv` 추가 상수** (하드코딩 금지 규칙 준수)

| 키 | 제안값 | 의미 |
|---|---|---|
| `TACTICAL_GEAR_SLOT_COUNT` | 3 | 전술장비 칸 수 |
| `TACTICAL_TRAP_DAMAGE_FLOOR_BP` | 2000 | 함정 최소 피해 20% |
| `TACTICAL_TRAP_AGI_REDUCTION_BP_PER_POINT` | 75 | 평균 민첩 1당 피해 감소 |
| `TACTICAL_TRAP_HP_FLOOR_BP` | 100 | 함정으로는 사망하지 않음(최소 1%) |
| `TACTICAL_GEAR_STACK_MAX` | 99 | 종류·등급별 최대 보유 |
| `LIVE_MANUAL_COMBAT_READY_TIMEOUT_MS` | 5000 | 클라 준비 신호 없을 때 서버 시계 자동 시작 |

### 2.2 계정 저장 (DB) — 스키마 버전 변경 없음

- 보유 수량: **`Inventory.stackables[gearId]`** 12개 키 추가. `ResourceLedgerData.csv`에 `store=STACKABLE` 행을 추가하면
  기존 계정은 로그인 시 schema-2 마이그레이션 경로가 **키가 없을 때만 0**으로 채운다(기존 값 덮어쓰기 없음).
- 제작소 레벨·시설 상태는 1차에 **추가하지 않는다** (`facilities` 맵 변경 없음 → PendingJobs/Facility schemaVersion 유지).
- 출발 시 선택 기억(마지막 로드아웃)은 클라이언트 로컬 편의값으로만 둔다(DB 미사용).
- **롤백 경계 확인 필요(§12 V-3)**: 구버전 코드가 모르는 stackable 키를 만났을 때 로드를 거부하는지 확인 전까지
  "업데이트 준비 완료"로 보고하지 않는다.

### 2.3 런 상태 (RAM, `EPHEMERAL_RUN_V1` 안)

플레이어 파티에 **약탈 계획과 분리된 전용 필드**를 둔다.

```lua
party.tacticalGear = {
    schemaVersion = 1,
    slots = {                                  -- 길이 TACTICAL_GEAR_SLOT_COUNT, 빈 칸은 { empty = true }
        { gearId = "tg_heal_potion_2", kind = "HEAL_POTION", tier = 2,
          state = "READY" | "USED", usedTurn = nil, usedBattleId = nil },
        ...
    },
    loadoutOperationId = "<출발 차감 영수증 키>",
}
party.tacticalScoutReveal = nil | {           -- 정찰 마법진 효과 (임시)
    schemaVersion = 1, centerNodeId, radius, tier,
    nodeTypes = { [nodeId] = "MONSTER", ... }, rivalNodes = { [partyId] = nodeId },
    trapNodes = { [nodeId] = true },            -- 중급 이상
    expiresAtCommandIndex = party.commandIndex + durationActions,
}
party.tacticalRetreat = nil | {                -- 중급·상급 연막탄 후퇴 진행 중 (즉시 사용, 다 쓰면 nil)
    schemaVersion = 1, battleNodeId, battleId, gearId, grantedMoves, remainingMoves,
}
run.tacticalTraps = { schemaVersion = 1, [nodeId] = { ownerPartyId, gearId, tier, placedTurn, state = "ARMED" | "TRIGGERED", victimPartyId } }
```

- `EnsureRunPartySchema`(`ManualExplorationRunDomainLogic.mlua:947`)에서 없으면 빈 구조로 보충 → 배포 전 시작된 런은
  "전술장비 없음"으로 그대로 진행.
- 약탈 계획은 위 필드를 읽지 않으므로 **구조적으로 약탈 불가**. 회귀 테스트로 고정(§11 T-6).
- 정산 `BuildRewardCargo`도 읽지 않으므로 **종료 시 자동 소멸**(정산 보상으로 환원되지 않음).
- 클라 투영은 화이트리스트(`PlayerRunStateClientProjectionSupportLogic.mlua:228-303`)에 명시 추가. 필드명에
  `seed`/`snapshot`/`trace` 부분 문자열 금지(`IsPrivateClientField`가 제거함).

---

## 3. 핵심 구조: 수동 전투 "라이브 진행" (안티치트 근거)

### 3.1 왜 바꿔야 하나

현재처럼 결과 전체를 먼저 보내면, 변조 클라이언트는 물론 **정상 클라이언트도 `Skip()`으로 결과를 미리 보고**
연막탄 타이밍을 고를 수 있다. 개입형 아이템이 들어오는 순간 "미래가 클라에 있는 구조"는 유지할 수 없다.

### 3.2 새 흐름 (`LIVE_V1`)

```
[START_COMBAT] ── 서버: InitializeBattleState(seed=run.seed+turn) + 스폰 큐, run.manual.liveBattle 생성
       │           (RunBattle 호출 안 함, HP·보상 미커밋)
       ▼
서버 시계(PlayerRunStateComponent:OnUpdate, 공유 보스와 같은 프레임 시계)
   50ms마다 AdvanceBattleTo(currentTick+1)  ← 서버가 "지금"까지만 계산
       │  커서 이후 큐만 ReceiveLiveBattleChunk RPC (공유 보스 TakeReplayChunk 패턴)
       ▼
클라: CombatReplayDirector streamMode="LIVE" 재생 (이미 구현된 WAITING_FOR_CHUNK/RECOVERY 재사용)
       │
[카드 사용] RequestUseTacticalGear(battleId, slotIndex, clientActionId)
       │   서버가 "다음 미계산 틱(currentTick+1)"에 명령 적용 — 클라는 틱을 지정하지 못함
       ▼
종료(TERMINAL): 승/패/후퇴 → 기존 결과 적용 코드 그대로 호출(HP·부상·약탈·보상) → END 큐 → ACK
```

- **클라이언트가 보내는 것은 "의도(어떤 칸을 쓴다)"뿐**이다. 효과량·대상·적용 틱·성공 여부는 전부 서버가 정한다.
- 서버가 계산한 틱까지만 송출하므로 클라에 미래 정보가 없다(최대 노출 = 네트워크 지연분의 이미 지난 과거).
- 결정성: `seed + 명령 로그[{tick, slotIndex, gearId}]`로 전투 전체가 재현된다. 명령이 없으면 기존
  `RunBattle`과 **틱 단위로 동일한 결과**여야 한다(§11 T-1 동등성 테스트가 배포 조건).
- 저널·재조회(`RequestGetManualReplay`)는 완료 후 누적 큐 + 명령 로그를 기존 재생 레코드로 저장.

### 3.3 일반화 범위

| 전투 | 1차 처리 |
|---|---|
| 수동 몬스터 / 엘리트 / 이벤트 전투 | `LIVE_V1`로 전환 |
| 수동 라이벌 전투 | `LIVE_V1` 전환. `pendingRivalBattle.resolution`에 명령 로그·최종 결과 고정(복구 재사용) |
| 공유 보스(일반/히든/차원) | 이미 라이브. 명령 큐만 추가해 같은 `RequestUseTacticalGear` 처리 |
| 레거시 영속 런(비-ephemeral) | **기존 `RunBattle` 유지, 전술장비 카드 비활성** — 프레임마다 `ReplaceData`가 발생해 DB 크레딧을 쓰므로 |
| 라이브 오토·자동 탐험·리그 자동 진행 | 기존 선계산 유지. 전술장비는 시뮬레이션 안의 자동 사용 규칙(§4.5)으로 사용 — 클라 입력이 없어 미래 노출 문제 없음 |
| AI 파티끼리 전투 | 변경 없음 |

### 3.4 서버 상태

```lua
run.manual.liveBattle = {
    schemaVersion = 1, battleId, kind = "MONSTER" | "RIVAL",
    runtime = <AdvanceBattleTo state>,   -- RAM 전용, 클라 투영 금지
    cursor = 0, ready = false, startedUtcMs,
    commands = { { tick, slotIndex, gearId, clientActionId } },
    receipts = { [clientActionId] = { ok, code, tick } },  -- 재시도 멱등
    playbackSpeed = 1,
}
run.rules.manualCombatPacing = "LIVE_V1"   -- 런 시작 시에만 기록. 없으면 기존 경로(배포 중 진행 런 보호)
```

- 프레임 진행은 `TryAccountOperation("LIVE_BATTLE_FRAME")` 직렬화 안에서만(공유 보스와 동일).
- 서버 프레임당 처리는 1틱 단위라 기존 `RunBattle`의 8ms 타임 슬라이스보다 순간 부하가 작다.
- 배속: 공유 보스의 0.5/1/2배속 RPC를 일반화(서버 시계 배율만 바뀜, 계산 결과 불변).
- **스킵**: "남은 전투를 즉시 계산"으로 바꾼다 — 서버가 `AdvanceBattleTo(maxTicks)`까지 즉시 진행하고, 이후 그 전투에서
  전술장비 사용 불가. 스킵 버튼에 "스킵하면 이 전투에서 전술장비를 쓸 수 없어요" 안내.

### 3.5 연결 끊김·이탈

- 클라 준비 신호가 `LIVE_MANUAL_COMBAT_READY_TIMEOUT_MS` 안에 없으면 서버 시계 자동 시작(클라 없이도 전투는 끝난다).
- 진행 중 클라 정지: 서버는 계속 진행, 끝나면 결과 커밋 → 복귀 시 기존 `RETRY`/복구 경로로 결과 표시.
- `UserLeaveEvent`: 활성 라이브 전투를 즉시 끝까지 계산(명령 추가 없음) → 결과 커밋 → **기존 퇴장 저장 흐름 그대로**.

> **P2 구현 반영 (2026-10-22)**: 상태 필드는 `manual.liveCombat`(설계안의 `liveBattle`), 규칙은 `manual.rules.manualCombatPacing`. 송신은 새 RPC 대신 공유 보스 `ReceiveSharedBossReplay`·준비·배속·`RETRY_SHARED_BOSS`를 그대로 재사용한다(스트림 id `live:<runId>:<turn>:<commandIndex>`). 수동 Run은 접속 종료 시 기존 ephemeral 포기(미정산 보상 0)로 끝나므로 퇴장 시 끝까지 계산하는 처리는 두지 않았다. 수동 전투에 스킵 버튼이 없어 '스킵=즉시 계산'도 아직 없다. `commands`·`receipts`는 P3 `RequestUseTacticalGear`에서 추가한다. Maker 실측: 몬스터 승리(endTick 110, 드롭 1)·라이벌 패배(밀려남·흩뿌림) 모두 START→READY→청크→COMPLETE→END_DROPS→ACK 무오류.
  자체 세션 잠금·lease를 만들지 않는다(MSW 책임 경계 준수).

---

## 4. 전술장비 효과 규칙

### 4.1 힐링포션 (COMBAT)

- 적용 틱에 플레이어 파티 **생존** 유닛 전원: `heal = maxHp × effectBp / 10000`, 기존 회복 규칙과 동일하게
  `injuryHealCapBp`(경상 80%/중상 50%) 상한 적용. 사망 대원은 부활하지 않음.
- HEAL 큐 발생(기존 큐 타입) → 클라는 기존 회복 연출 + 포션 이펙트.
- 전투가 이미 TERMINAL이면 `BATTLE_ALREADY_ENDED`, 칸은 READY 유지.

### 4.2 연막탄 (COMBAT)

- 적용 틱에 `state.terminal = true, winner = "RETREAT"`(신규 결과값) + END 큐(`outcome=RETREAT`).
- 공통 결과 처리:
  - HP: 현재 HP 그대로 `memberHpBp` 커밋. 전투 중 쓰러진 대원은 HP 0 그대로, 부상 없음(회복은 휴식으로).
  - 패배 계획·부상 굴림·`processedCombatDefeatKeys` **미기록**, 약탈 없음(양측).
  - 보상(일반·라이벌 전투): 처치 보상·드롭 **없음**. 노드 기능은 소모되지 않고 쿨타임도 시작되지 않는다.
    다시 들어오면 **새 전투**(몬스터 HP 초기화).
  - 라이벌 전투: 상대도 패배 처리 없이 현재 HP 커밋.
  - 턴 소모 없음(연막 사용 자체는 행동이 아님).

- 등급별 후퇴:

| 등급 | 후퇴 방식 |
|---|---|
| 하급 | 서버가 **직전 노드**로 즉시 이동(`AfterPartyRelocated` 경유). 직전 노드를 알 수 없거나 점유 한도 초과면 하급도 중급처럼 이동권 1회로 대체 |
| 중급 | 전투 노드에 남고 `party.tacticalRetreat.remainingMoves = 1` → 플레이어가 인접 노드 중 후퇴할 곳을 바로 선택 |
| 상급 | 전투 노드에 남고 `remainingMoves = 2` → 노드 두 번을 연속으로 무료 이동 |

- 후퇴 이동권 규칙 (2026-10-22 확정: **즉시 사용**):
  - 이벤트용 `freeMoveCredits`와 섞지 않고 `party.tacticalRetreat.remainingMoves`로 따로 센다(아껴 둘 수 없음).
  - `remainingMoves > 0`인 동안 허용 명령은 **`MOVE_PARTY`·가방 명령·`ABANDON_RUN`뿐**이다. 다른 명령은 `TACTICAL_RETREAT_PENDING`.
  - 후퇴 이동은 행동 게이지를 쓰지 않는다(시간이 흐르지 않아 다른 탐험대도 움직이지 않음). `commandIndex`는 기존대로 증가.
  - 전투 노드와 **중간 경유 노드**에서는 노드 기능·조우가 발동하지 않는다(패배 밀려남 중간 노드와 같은 규칙).
    마지막 후퇴 이동으로 도착한 노드에서만 일반 도착과 동일하게 발동한다.
  - 인접 노드가 전부 점유 한도 초과면 남은 이동권은 소멸하고 현재 노드에서 후퇴를 마친다(노드 기능 미발동).
- 공유 보스: `DetachParty(...,"TACTICAL_RETREAT")` 신규 사유 — 패배 계획 없이 HP 커밋, 보스 HP는 깎인 채 유지.
  **기여도 정산**: 후퇴하는 순간 그때까지의 기여도만큼 보상을 받는다.
  ```
  share      = clamp(이 파티 기여 점수 ÷ 보스 처치 기준 점수, 0, 1)   -- 기준은 기존 ScoreLedger 정의를 따름(§12 V-8)
  지급 자원  = 이 파티가 단독 처치했을 때의 보스 보상 × share (내림)
  드롭 아이템 = 기존 드롭 확률 × share 로 결정적 굴림(HashV1, 키 = battleKey..":retreat")
  ```
  - 정산분은 원장에 `paidScore`로 기록 → 같은 보스에 재참전하면 **새로 쌓은 기여도만** 다시 계산. 보스가 나중에 처치되어
    분배할 때 이미 지급한 몫은 제외(합계가 100%를 넘지 않음).
  - 후퇴 보상은 일반 보상처럼 탐험가방에 들어가므로 이후 약탈 규칙은 그대로 적용된다.
  - 후퇴 이동 방식(하급 직전 노드/중급·상급 이동권)은 일반 전투와 같다.

### 4.3 정찰 마법진 (MAP, 무료 행동)

- 사용 조건: 전투·조우·활동·이벤트 선택 대기 중이 아닐 것(가방 명령과 같은 게이트, `ManualProgressionCargoSupportLogic.mlua:105-109`).
- 효과: 현재 노드 기준 BFS 반경 `radius` 노드의 **실제 노드 종류** + 범위 내 타 탐험대 위치를 `party.tacticalScoutReveal`에 기록.
- **임시 공개**: `eventRevealedNodes`·`discoveredNodeTypes`에 영구 기록하지 않는다. `party.commandIndex`가
  `expiresAtCommandIndex`에 도달하면(=플레이어가 행동 1회) 투영에서 사라진다. 다른 파티 행동(`manual.turn`)으로는 소멸하지 않는다.
- 투영: 서버가 활성 공개분을 `node.scoutRevealed=true` + 실제 타입으로 보낸다. 클라 안개 정책
  (`ManualExplorationMapViewPolicyLogic.NodeFogTier`)에 "정찰 공개 = DIM이지만 `rememberedOnly=false`, 타입 배지 표시" 분기 추가.
  라이벌 마커는 `GetKnownRivalNodeId`에 `intel.tactical` 출처를 추가해 같은 만료 규칙으로 노출.
- 사용 연출: 마법진 확산 → 범위 노드가 밝아짐 → 다음 행동 시 서서히 어두워짐.

### 4.4 함정키트 (MAP, 무료 행동)

- 설치: 현재 노드에 `run.tacticalTraps[nodeId]` ARMED. 금지 노드: START·BOSS·PORT·중앙 관문, 이미 함정 있는 노드.
- 발동: `AfterPartyRelocated`에서 **설치자 아닌 파티가 실제 도착**했을 때 1회 발동 후 TRIGGERED.
  패배 밀려남의 중간 경유 노드에서는 발동하지 않는다(노드 기능이 발동하지 않는 기존 규칙과 일치).
- 피해(파티 전원 최대 HP 비율, bp):
  ```
  maxBp   = tier별 effectBp (3000 / 4000 / 5000)
  reduce  = 평균 agi × TACTICAL_TRAP_AGI_REDUCTION_BP_PER_POINT(75)
  damage  = clamp(maxBp − reduce, TACTICAL_TRAP_DAMAGE_FLOOR_BP(2000), maxBp)
  ```
  예) 상급, 평균 민첩 5 → 46.25%, 민첩 20 → 35%, 민첩 40 이상 → 20%.
  적용은 기존 `ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp`, HP 하한 `TACTICAL_TRAP_HP_FLOOR_BP`.
- 플레이어 피드백: 내 함정 노드에 마커 표시, 발동 시 저널·토스트 "○○ 탐험대가 함정에 걸렸어요"(대상이 보이지 않아도 알림).
- **미니게임 명세(현재 비활성)**: 타 탐험대가 설치한 함정을 플레이어가 밟으면 `TRAP` 단계의 `ARROW_DODGE` 미니게임
  → 점수로 피해 감소. 라이브는 `MANUAL_MINIGAME_AUTO_RESOLVE=1`이므로 서버가 위 민첩 공식으로 직접 판정한다.
  AI 탐험대의 함정 설치 정책은 §10 Phase 4.

### 4.5 자동 사용 규칙 (자동 탐험·라이브 오토·리그 자동 진행)

자동 진행 전투는 지금처럼 서버 선계산(`RunBattle`)을 유지하고, 규칙을 **전투 시뮬레이션 안에서** 판정한다.
`encounter.tacticalAutoRules`로 장착 칸을 넘기고, 엔진은 AI 판단 주기(`AI_DECISION_INTERVAL_MS=500`)마다 조건을 검사한다.
판정·적용 틱이 결정적이므로 재생·재조회·Champions 보관 재생이 그대로 재현된다. 클라 입력이 없어 미래 노출 문제도 없다.

| 장비 | 자동 사용 조건 (상수는 `ExplorationNumericRuleData.csv`) | 비고 |
|---|---|---|
| 힐링포션 | 생존 대원 평균 HP ≤ 40% (`TACTICAL_AUTO_HEAL_AVG_HP_BP=4000`) **그리고 패배 예측** (아래 공식) | 2026-10-22 사용자 확정. 던전당 1회 |
| 연막탄 | 대원 2명 이상 쓰러짐 **그리고** 적 남은 HP 합 ≥ 25% (`TACTICAL_AUTO_SMOKE_ENEMY_HP_BP=2500`) | 이길 전투를 버리지 않도록 적 HP 조건 추가 |
| 연막 후퇴지 (중급·상급) | 인접 노드 선택 우선순위: 점유 없음 → 귀환 항구에 가까운 쪽 → 직전 노드 | 이동권은 즉시 연속 사용 |
| 정찰 마법진 | 던전 안에서 대원 평균 HP ≤ 50% (`TACTICAL_AUTO_SCOUT_AVG_HP_BP=5000`)가 된 뒤 첫 맵 행동 직전 | 2026-10-22 사용자 확정. 공개된 노드 종류를 이번 행동의 이동 선택(위험 회피)에 반영 |
| 함정키트 | 연결 3개 이상(`TACTICAL_AUTO_TRAP_MIN_LINKS=3`)인 갈림길 노드에 처음 도착했을 때 (START·BOSS·PORT·중앙 관문 제외) | |

- **패배 예측**(힐링포션 조건): 최근 `TACTICAL_AUTO_FORECAST_WINDOW_TICKS=60`(3초) 동안의 피해량으로
  `아군 전멸 예상 틱 = 아군 남은 HP 합 ÷ 적이 준 초당 피해`, `적 전멸 예상 틱 = 적 남은 HP 합 ÷ 아군이 준 초당 피해`를 구해
  아군 전멸이 먼저면 "질 것 같음"으로 판정한다(적 피해 0이면 미발동, 아군 피해 0이면 발동 후보). 정수 bp 계산으로 결정적이다.
- 공유 보스 자동 전투(`AutoExplorationCombatLogic:ResolveSharedAutoBoss`)도 같은 규칙을 `AdvanceAuthority` 진행 중에 검사한다.
  연막 후퇴 시 기여도 정산은 §4.2와 동일.
- 리그 자동 진행은 라이브 오토 런이므로 별도 처리 없이 위 규칙이 적용된다.
- 자동 탐험 중 수동 전환(`AUTO_TAKEOVER`)하면 남은 READY 칸은 그대로 수동 사용 가능.

> **P3 구현 반영 (2026-10-22)**
> - 런 상태: `party.tacticalGear = {schemaVersion=1, slots[{gearId,kind,tier,useContext,state=READY|USED,usedTurn,usedCommandIndex,usedBattleId}], loadoutOperationId}`.
>   장비를 안 들고 간 런과 배포 전 런에는 필드가 없다(투영 `tacticalGear=nil`). 정찰은 `party.tacticalScoutReveal`, 함정은 `manual.tacticalTraps[nodeId]`,
>   후퇴 이동권은 `party.tacticalRetreat`, 공유 보스 후퇴 알림은 `party.sharedBossRetreatNotice`.
> - 도메인: `TacticalGearRunDomainLogic`(로드아웃 검증·정찰·함정·투영; 인벤토리 차감·환불은 SUPPORT `TacticalGearLedgerSupportLogic`), `TacticalGearCombatDomainLogic`(라이브·공유 보스 사용, 후퇴 이동권, 기여도 정산),
>   `TacticalGearAutoLogic`(자동 규칙), 엔진 쪽 `Combat/Domain/CombatTacticalAutoRuleLogic`(`encounter.tacticalAutoRules`; 규칙이 없으면 이 클래스를 거치지 않아 기존 결과 불변).
>   설계안의 `HeadlessCombatCommandLogic`·`TacticalGearPolicyLogic`·`TacticalHandPresenterLogic`은 만들지 않았다(명령 적용은 `ApplyToRuntime`, 손패는 `TacticalHandUILogic`).
> - 출발 차감: 수동은 `ManualExplorationApplicationLogic.StartRun`, 자동은 계획 JSON의 `tacticalGearIds` → `PendingJobSupportLogic`에서 원장 `Spend`(영수증
>   `tactical-loadout:<clientActionId>`). Inventory는 장비를 들고 갈 때만 UoW 참가자로 추가된다(빈 로드아웃은 이전과 같은 저장 범위).
> - 공유 보스 연막 정산: 원장 행에 `paidDamage`·`paidShareBp`·`paidTanking`·`paidHealing`을 기록하고 `ScoreLedger`는 `damage − paidDamage`·`tanking − paidTanking`·`healing − paidHealing`으로 분배한다. 지급분은 `encounter.retreatPaidUnits`로
>   남겨 처치 분배 풀에서 뺀다(합계 ≤ 100%). **단순화**: 후퇴 시 지급은 자원(마석·희귀 자원·차원 결정)만이며 드롭 아이템 굴림은 하지 않는다.
> - 자동 연막 후퇴는 이동권을 즉시 전부 쓰며(점유 없음 → 항구 거리 → 직전 노드), 마지막 도착 노드의 기능도 발동하지 않는다(수동과 다른 단순화).
>   자동 후퇴 전투는 처치 보상·드롭 기록·노드 쿨타임 없이 노드 점유만 푼다(`TACTICAL_RETREAT`).
> - 공유 보스 자동 전투의 힐은 파티별 피해 창이 없어 "생존 평균 HP ≤ 40%"만으로 쓴다.
> - 첫 행동 전 취소 환불은 `SupportCancelBeforeFirstAction`에 연결돼 있으나, 이 경로를 부르는 라이브 화면·요청은 현재 없다. 연결할 때는 Inventory도 UoW에 넣어야 한다.
> - 리그 진입 화면(`LeagueEntryUI`)도 소대 분석 카드에 같은 3칸·선택 패널을 둔다(`TacticalLoadoutUILogic` 호스트 `LEAGUE`, 출발 화면과 선택 공유 안 함). `MATCH` 진입은 `rosterJson.tacticalGearIds`(CSV)로 보내 수동 진입이면 런 시작 때, 자동 진행이면 자동 출발(`strategyPlan.tacticalGearIds`) 때 차감한다. 다이아 주력 등록(`REGISTER`)은 런이 없어 칸을 숨긴다. 두 화면 모두 스탯 6줄 간격을 40px로 줄여 장비 칸이 스탯 5·6줄과 겹치지 않게 했다.

---

## 5. 서버 API

| RPC / 명령 | 위치 | 인자 | 비고 |
|---|---|---|---|
| `RequestGetWorkshop` | 신규 `GameRequestBridgeWorkshopLogic` | `requestId` | 보유 수량·제작법·광석 잔액 읽기 |
| `RequestCraftTacticalGear` | 동일 | `requestId, gearId, quantity, operationId` | UoW 1회, 영수증 `workshop-craft:<operationId>` |
| `RequestUseTacticalGear` | `GameRequestBridgeExplorationLogic` | `requestId, battleId, slotIndex, clientActionId` | 전투 중 사용. `expectedVersion` 미사용(프레임 진행으로 버전 경합 방지), 멱등은 `liveBattle.receipts` |
| `USE_TACTICAL_GEAR` | 기존 `RequestManualCommand` 명령 | `slotIndex` | 맵 사용(정찰·함정). 비-턴 명령 목록에 추가 |
| `RequestStartRun` / `RequestStartLeagueMatch` | 기존 | 로드아웃 `gearIds` 추가 | 아래 검증 후 같은 UoW에서 차감 |

**출발 검증(서버)**: 칸 수 ≤ 3, `kind` 중복 없음, `enabled=1`, 보유 ≥ 1, 기능 플래그 ON.
**차감**: 에너지 차감과 같은 UoW, 영수증 `tactical-loadout:<runId>`. 첫 행동 전 취소 시 에너지 환불과 같은 조건으로 전량 환불
(영수증으로 중복 환불 차단). 그 외 종료(정산·포기·강제 퇴각·퇴장)는 환불 없음 = 소멸.

**전투 사용 검증**: 발신자 = 런 소유자, `battleId` = 활성 라이브 전투, 칸 READY, `useContext=COMBAT`, 전투 미종료,
스킵 미사용. 성공 시 칸 `USED` 즉시 기록(같은 전투에서 같은 칸 재사용 불가 → 던전당 1회 보장).

**레이트 리밋 (`RequestRateLimitData.csv`, EXACT 179 → 182)**

| functionName | maxCalls | refill/s |
|---|---|---|
| `RequestGetWorkshop` | 4 | 1 |
| `RequestCraftTacticalGear` | 3 | 0.5 |
| `RequestUseTacticalGear` | 3 | 1 |

`DataSetManifestData.csv`의 EXACT/MINIMUM 수치(레이트 리밋 179→182, `UITransitionRouteData` 49→50, 신규 CSV 2개 등록에 따른
매니페스트 MINIMUM 205→207, `ItemUseData` 필요 시)는 같은 변경에서 함께 올린다.

---

## 6. DB 크레딧·보안 정리

| 시점 | DataStorage 쓰기 | 비고 |
|---|---|---|
| 제작 | 1회/요청 (Inventory + Resources 같은 UoW) | 수량 1~10 일괄 제작으로 요청 수 절감 |
| 출발 | **추가 0회** | 기존 출발 저장(에너지 차감)에 로드아웃 차감을 합침 |
| 던전 안 사용·효과·라이브 전투 프레임 | **0회** | 전부 RAM 런 상태 |
| 정산·포기·퇴장 | 추가 0회 | 전술장비는 환원 대상이 아니라 쓸 내용이 없음 |

- 서버 권위: 효과량·틱·대상·성공 여부 서버 결정. 클라는 칸 번호만 보냄.
- 미래 정보 비노출: 서버 계산 틱까지만 송출(§3.2).
- 중복 사용: 칸 상태 + `clientActionId` 영수증 + 계정 직렬화 큐.
- 연타·스팸: 레이트 리밋 + 계정당 FIFO 큐(`REQUEST_QUEUE_MAX=16`).
- 제작 중복 지급: `operationId` 영수증. 재접속·재시도 시 같은 영수증이면 성공만 반환.
- 위조 로드아웃: 서버가 보유 수량으로 재검증. 클라 표시값은 신뢰하지 않음.

---

## 7. UI — 전투 카드 손패 (`ExpeditionPresentationUI.ui`)

### 7.1 배치

```
┌──────────────────────── 전투 화면 1920×1080 ───────────────────────┐
│  (기존 전투 필드·HP 바·배속/스킵)                                   │
│                                                                    │
│                     ╱‾‾‾‾╲  ╱‾‾‾‾╲                                 │
│                    │ 이미지│ │이미지 │   ← 상단 절반: 아이템 그림    │
│                    │──────│ │──────│                               │
│                    │ 설명 │ │ 설명 │   ← 하단 절반: 이름·등급·효과  │
│                     ╲____╱  ╲____╱    화면 하단 중앙, 아래쪽 1/3이   │
└───────────────────────────────────────── 화면 밖으로 살짝 걸침 ─────┘
```

- `BattlePanel/TacticalHand` (하단 중앙 앵커, 피벗 하단 중앙). 카드 = `TacticalHand/Card{1..3}`.
- 카드 기본 크기 220×308(5:7), 상단 50% 일러스트 + 등급 테두리(하급 동·중급 은·상급 금), 하단 50% 설명 패널.
  - 하단: 이름(굵게) · 등급 칩 · 효과 1~2줄(예: "생존 대원 전원 최대 HP 40% 회복").
- 손패에는 `useContext=COMBAT`이고 READY인 칸만 들어간다(정찰·함정은 맵 전용이라 미표시). 0장이면 손패 숨김.

### 7.2 부채꼴 배치 공식 (n장, i=0..n-1, c = i − (n−1)/2)

| 값 | 공식 | n=2 | n=3 |
|---|---|---|---|
| x | `c × 150` | −75, +75 | −150, 0, +150 |
| y | `−abs(c)² × 14` (가운데가 가장 높음) | −3.5, −3.5 | −14, 0, −14 |
| ZRotation | `−c × 7°` | +3.5°, −3.5° | +7°, 0°, −7° |

- 회전 피벗은 카드 하단 중앙(`Pivot=(0.5,0)`) → 손에 쥔 듯한 부채꼴.
- 기본 상태에서 카드 아래 25%가 화면 밖(설명 일부만 보임) → 오버 시 전체가 올라와 읽힘.

### 7.3 상호작용

| 상태 | 연출 |
|---|---|
| 오버(PC, `ButtonStateChangeEvent` Hover) | 0.12s: y +110, `UIScale` 1.18, ZRotation → 0, 형제 순서 맨 앞, 양옆 카드 ±30 밀림 |
| 오버 해제(Normal) | 0.12s 원위치, 형제 순서 복원 |
| 모바일 | 1탭 = 오버 상태 고정(설명 읽기), 들린 카드 다시 탭 = 사용, 바깥 탭 = 내림 |
| 사용(PC 클릭) | 요청 중 카드 잠금(반투명 + 스피너) → 성공 시 카드가 위로 날아가며 소멸 + 효과 연출 |
| 실패 | 카드 원위치 + 짧은 흔들림 + 사유 토스트(전투 종료됨 등) |
| 비활성 | 전투 인트로·스폰 중, 스킵 후, 결과 연출 중, 레거시 선계산 재생, 저널 재생 → 회색 + "지금은 사용할 수 없어요" |

- 첫 활성화 형제 순서 문제(메모: first-activation draw order) 대비로, 오버 해제·재활성 시 순서를 다음 프레임에 한 번 더 적용.
- 클릭/오버 효과음은 기존 UI SFX 사용.
- 카드 애니메이션은 클라 전용(`ClientOnly`) 프레젠터 `TacticalHandPresenterLogic`(PRESENTATION 역할)에서 Tween 처리.

---

## 8. UI — 탐험가방 전술장비 칸 (`ManualExplorationUI.ui`)

```
┌ 탐험가방 ─────────────────────────┐
│ [■][■][■][■]                      │  ← 기존 격자(약탈·정산 대상)
│ [■][■][■][■]                      │
│ [■][■][■][■]                      │
├ 전술장비 (약탈 불가·탐험 종료 시 소멸) ┤
│ [🧪중][💨하][🔮상]                 │  ← 신규 특수 칸 3칸, 테두리 색으로 일반 칸과 구분
└───────────────────────────────────┘
```

- 아이템 아이콘: 포션 병 / 연막탄 / 마법진 두루마리 / 함정 덫. 등급은 좌상단 칩(하·중·상) + 테두리 색.
- 탭 → 상세 팝업(기존 `ItemDetailPopupUI` 재사용): 효과 설명 + 맵 아이템이면 `사용` 버튼, 전투 아이템이면 "전투 중 카드로 사용".
- 사용된 칸: 아이콘 흑백 + "사용됨" 도장. 드래그·버리기·정렬 대상 아님(기존 가방 명령과 분리).
- 함정 설치 가능 여부는 서버 투영 `canPlaceTrap`으로 버튼 활성/비활성(클라 판정 금지).
- 연막 후퇴(중급·상급) 복귀 화면: 전투 노드 주변 인접 노드를 강조하고 상단 배너 "후퇴할 곳을 고르세요 · 무료 이동 N회".
  남은 후퇴 이동은 배너에 숫자로 표시(서버 투영 `tacticalRetreatMoves`). 이동 외 버튼은 비활성.

---

## 9. UI — 출발 로드아웃 · 제작소

### 9.1 출발 화면 (`ExpeditionDispatchUI.ui` / `LeagueEntryUI.ui`)

- 대원 확정(`MEMBERS`) 단계 하단에 "전술장비" 3칸 줄 추가(새 단계 추가 대신 같은 화면 → 클릭 수 증가 없음).
- 칸 탭 → 보유 목록 팝업(종류별 그룹, 등급별 보유 수). 이미 다른 칸에 같은 종류가 있으면 해당 종류 전체 비활성 + "같은 종류는 1개만".
- 빈 칸 허용. "제작소로 가기" 링크(보유 0일 때).
- 리그전 입장 화면도 같은 컴포넌트 재사용, `rosterJson`에 `tacticalGearIds`(CSV) 포함(요청 문자열 상한 16 KiB 안, 2026-10-22 구현).

### 9.2 홈 진입 버튼

- `HeadquartersUI.ui`의 `ScreenRoot/Window/SupportButton`(문의하기) **왼쪽 같은 줄**, 같은 크기, 간격 12.
  - 빈 자리 여부는 `.ui`를 빌더로 읽어 확정(§12 V-5). 배치는 `tools/msw/builders/lib/home_support_button.cjs` 확장.
- 배선: `HeadquartersLifecycleSupportLogic.mlua:101-118` 버튼 표에 `WorkshopButton = { action = "OPEN_WORKSHOP" }` 추가(기능 플래그 없음 — 운영 플래그 체계가 무거워 도입하지 않기로 함, 2026-10-22).
  레이아웃 이름 목록(`UISafeContentLayoutLogic.mlua:24`, `UIViewportLayoutLogic.mlua:324`)에도 추가.
- 라우트: `OPEN_WORKSHOP` → 화면 키 `WORKSHOP`, 전체 화면 L, 블루스카이 테마, 닫기 정책 L(뒤로+홈).

### 9.3 제작소 화면 (`WorkshopUI.ui`, 신규, 블루스카이 부품 재사용)

```
┌[←][⌂]────────────── 제작소 ────────── [하급광석 1,240][중급 320][상급 41][메소 ...] ┐
│ ┌ 종류 ───────┐ ┌ 상세 ────────────────────────────────────────────────┐ │
│ │ [🧪 힐링포션] │ │  [ 하급 | 중급 | 상급 ]  ← 등급 탭                     │ │
│ │ [💨 연막탄  ] │ │  ┌────────┐  힐링포션 (중급)                         │ │
│ │ [🔮 정찰진  ] │ │  │ 큰 카드 │  전투 중 생존 대원 전원 최대 HP 40% 회복  │ │
│ │ [🪤 함정키트] │ │  │ 미리보기│  보유 3 / 최대 99                         │ │
│ │              │ │  └────────┘                                          │ │
│ │ 각 줄: 아이콘 │ │  필요 재료  [하급광석 30][중급광석 10][메소 5,000]      │ │
│ │ +총 보유 수  │ │  수량  [−] 1 [+] [최대]                                │ │
│ └─────────────┘ │                              [ 제작하기 (primary) ]   │ │
│                  └──────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────┘
```

- 부품: `panel-window`, `panel-content`, `header-blue`, `button-primary`/`secondary`, `slot-empty`/`slot-selected`,
  `icon-back`/`icon-home` (`Docs/Assets/HomeBlueSoftVolumeAssets.json`). 비용 타일은 치료소 `CostTiles` 패턴,
  확인 팝업은 `lib/cost_confirm_panel_ui.cjs` 재사용.
- 재료 부족 타일은 빨간 수치, 제작 버튼 비활성. 제작 성공 → 카드가 슬롯으로 날아가는 짧은 연출 + 보유 수 갱신.
- 미리보기 카드는 전투 손패 카드와 **같은 프리팹**(디자인 일관성, 제작 화면에서 실제 모양 확인).

### 9.4 에셋

- 필요 이미지: 종류 4 × 카드 일러스트 1 + 가방 아이콘 1 = 8장, 등급은 테두리·칩으로 구분(이미지 12장 → 8장).
  + 카드 틀(등급 3색), 제작소 홈 버튼 아이콘 1.
- 먼저 `msw-search`로 기존 리소스 검색, 없으면 생성 후 **그룹 `D3vBO` 리소스 저장소**에 등록. `ASSET_EDIT_HERE.md` 갱신.

---

## 10. 구현 단계

| 단계 | 내용 | 배포 단위 |
|---|---|---|
| **P1 기반** | 카탈로그 CSV 2종·상수, stackable 키, 제작소 서버·UI·홈 버튼, 로케일 6개 언어 | 기능 플래그 OFF로 배포 가능(제작만 열어도 됨) |
| **P2 라이브 전투** | `LIVE_V1` 전투 세션 일반화(몬스터·라이벌), 동등성 테스트, 스킵=즉시 계산, 이탈 처리 | 전술장비 없이도 단독 배포 가능해야 함 |
| **P3 전술장비 사용** | 로드아웃(출발·리그), 가방 특수 칸, 손패 카드 UI, 힐·연막(공유 보스 기여도 정산 포함), 정찰·함정, 자동 사용 규칙 | 별도 플래그 없음(제작 중지는 `TacticalGearData.enabled`) |
| **P4 확장** | AI 탐험대의 전술장비 사용·함정 설치, 함정 화살피하기 미니게임 연결 | 별도 |

역할 등록: 신규 클래스마다 `tools/msw/class_roles.csv`(+ SUPPORT면 `support_contracts.csv`). 예상 신규 클래스:
`TacticalGearCatalogLogic`(CATALOG), `TacticalGearPolicyLogic`(POLICY), `TacticalGearRunDomainLogic`(DOMAIN),
`LiveManualCombatDomainLogic`(DOMAIN), `WorkshopApplicationLogic`(APPLICATION), `GameRequestBridgeWorkshopLogic`(BRIDGE),
`WorkshopUILogic`(UI), `TacticalHandPresenterLogic`(PRESENTATION), `TacticalLoadoutUILogic`(UI).
전투 엔진 쪽 명령 적용은 `Combat/Domain/`에 `HeadlessCombatCommandLogic` 추가(엔진은 탐험 도메인에 의존하지 않음).

---

## 11. 테스트 계획 (`tools/msw/tests/`)

| ID | 내용 |
|---|---|
| T-1 | **동등성**: 명령 없는 `LIVE_V1` 진행 결과(승자·endTick·HP·rngDrawIndex·큐) = `RunBattle` 결과, 대표 인카운터 다수 |
| T-2 | 힐링포션: 생존자만, 부상 상한, 등급별 30/40/50%, 종료 후 사용 거부 + 칸 READY 유지 |
| T-3 | 연막탄: 패배·부상 키 미기록, HP 커밋, 보상 없음, 노드 기능 미소모, 재진입 시 새 전투. 하급 직전 노드 이동(불가 시 이동권 1회 대체), 중급 이동권 1·상급 2, 전투 노드 대기 중 노드 기능 미발동·허용 명령 제한, 무료 이동 시 게이지·시간 미소모 |
| T-3b | 공유 보스 연막: 기여도 비례 지급, `paidScore` 기록, 재참전 시 신규 기여만, 보스 처치 분배에서 기지급분 제외(합계 ≤ 100%) |
| T-3c | 자동 사용 규칙: 힐 40%·연막(2명 쓰러짐+적 HP 25%) 조건 경계값, 결정성(같은 seed → 같은 사용 틱), 장비 없는 자동 전투 결과 불변 |
| T-4 | 멱등·중복: 같은 `clientActionId` 재전송 = 1회 적용, 같은 칸 2회 = 거부, 스킵 후 거부 |
| T-5 | 결정성: 같은 seed + 같은 명령 로그 → 같은 결과(재조회 재생 일치) |
| T-6 | 약탈 불가: 플레이어 패배 약탈 계획에 `tacticalGear` 미포함, 승리 시에도 상대 전술장비 획득 없음 |
| T-7 | 소멸: 정산·포기·강제 퇴각 후 계정 인벤토리 변화 없음, 첫 행동 전 취소만 환불(영수증 1회) |
| T-8 | 로드아웃 검증: 종류 중복·미보유·비활성·4칸 이상 거부 |
| T-9 | 정찰: 반경 공개, `commandIndex` 증가 시 소멸, 다른 파티 `turn` 증가로는 유지, 영구 지식 미오염 |
| T-10 | 함정: 설치 금지 노드, 설치자 미발동, 1회 발동, 민첩 공식 경계값(20%/50%), 밀려남 경유 미발동 |
| T-11 | 제작: 재료 차감·지급 같은 UoW, 영수증 재시도 1회 지급, 부족 시 무변경, 최대 보유 초과 거부 |
| T-12 | 호환: 배포 전 런(필드 없음) 로드 → 보충 후 진행, `manualCombatPacing` 없는 런은 기존 `RunBattle` |
| T-13 | 이탈: 라이브 전투 중 퇴장 → 즉시 계산·결과 커밋·기존 퇴장 저장 1회 |

Maker 런타임 검증: `_UIScreenStateLogic:Navigate("OPEN_WORKSHOP", "")` → `TRANSITION_DONE` 로그 확인, 제작 1회,
출발 로드아웃 → 수동 전투에서 카드 사용 로그(`[VRF]`), 모든 `execute_script` 뒤 `maker_logs` 확인.

---

## 12. 구현 전 확인 항목 (미확인 사실)

| ID | 확인할 것 |
|---|---|
| V-1 | `AdvanceBattleTo`의 유휴 틱 처리(`FindNextRelevantBattleTick`)가 `RunBattle`과 동일한지 → T-1로 증명 |
| V-2 | 공유 보스 프레임 진행이 `version`을 올리는지(올린다면 맵 명령의 `expectedVersion` 경합 대책 필요) |
| V-3 | 구버전 코드가 모르는 `Inventory.stackables` 키를 로드 시 거부하는지(롤백 호환) |
| V-4 | 직전 노드 정보가 파티 상태에 있는지(`previousNodeId` 류). 없으면 이동 기록에서 산출 |
| V-5 | `HeadquartersUI` 문의하기 왼쪽 슬롯이 비어 있는지(빌더 read로 확인) |
| V-6 | `RequestStartLeagueMatch`/`RequestStartRun` 인자 길이 한도와 로드아웃 추가 여유 |
| V-7 | `SimRuleVersion` 갱신 필요 여부 — 명령 로그 포함 재생은 구버전 클라가 재현 못 하므로 갱신 권장, 영향 범위 확인 |
| V-8 | 공유 보스 `ScoreLedger`의 기여 점수 정의(피해만인지, 탱킹·회복 포함인지)와 "단독 처치 보상" 산출 방법 → §4.2 share 공식을 그 정의에 맞춤 |

---

## 13. 확정 결정 (2026-10-22 사용자 결정)

| ID | 항목 | 결정 |
|---|---|---|
| D-1 | 연막탄 등급 | 하급 직전 노드 후퇴 / 중급 무료 이동권 1회(후퇴지 직접 선택) / 상급 무료 이동권 2회. 이동권은 **즉시 사용**, 중간 노드 기능 미발동 (§4.2) |
| D-2 | 정찰 마법진·함정키트 등급 | 제안안 채택 (§0 표) |
| D-3 | 자동 탐험·리그 자동 진행 | 자동 사용 규칙으로 사용 (§4.5) |
| D-4 | 공유 보스 연막 후퇴 보상 | 후퇴 시점 기여도만큼 지급 (§4.2) |
| D-5 | 연막 전 쓰러진 대원 | HP 0 유지, 부상 없음 |
| D-6 | 후퇴한 몬스터 노드 재진입 | 새 전투(몬스터 HP 초기화) |
| D-7 | 제작소 레벨 | 1차 없음 |
| D-8 | 획득 경로 | 제작소 제작 전용(상점·우편 없음) |
| D-9 | 첫 행동 전 취소 시 환불 | 환불(에너지와 동일 규칙) — 설계 기본값, 별도 지시 시 변경 |

---

## 14. 문서 반영 대상 (구현 시 같은 작업에서 갱신)

`Docs/GameDesignDocument.md`(시설·소모품), `GDD_Appendices/10_Dungeon_Exploration_Details.md`(전투·가방·정찰·함정),
`02_DB_Table_Spec.md`(stackable 키), `03_API_List.md`(RPC 3종·명령), `08_Balance_Constants.md`,
`16_UI_Implementation_Spec.md`(손패·가방 칸·제작소·홈 버튼), `Docs/Architecture_Guide.md`(라이브 전투 세션),
`Docs/StateMachine_Matrix.md`(전투 RETREAT 결과, 런 내 전술장비 상태), `Data/Catalogs/DATA_EDIT_HERE.md`, `ASSET_EDIT_HERE.md`,
`Docs/Operations/Runtime_UI_Verification.md`(`OPEN_WORKSHOP` 액션).
