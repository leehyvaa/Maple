# 강화 보스 / 빛나는 꽃 채집 이벤트 구현 계획

> 상태: 구현 전 계획서
> 범위: 수동/자동 던전 탐험의 일반 보스 강화, 이벤트 노드 채집 이벤트, 테마 재료 아이템, 결산/보상, 알림/표시, 데이터 생성·검증
> 기준 미션: `mission_plan_enhanced_boss.md`

---

## 0. 이 문서의 표기 규칙

- **[관찰]**: 현재 저장소의 문서·코드·CSV에서 직접 확인한 사실.
- **[판단]**: 관찰 사실을 연결해 도출한 설계 판단.
- **[제안]**: 구현 시 적용할 구체적인 변경안.
- **[결정]**: 이 계획에서 구현 기준으로 고정하는 선택.
- **[검증]**: 구현 후 통과해야 할 확인 항목.

이 문서는 코드와 CSV를 실제 변경하지 않는다. 구현자가 파일 단위로 바로 작업에 착수할 수 있도록 현재 구조, 상태 전이, 데이터 행, 수식, 검증 순서를 확정하는 것이 목적이다.

---

## 1. 목표와 완료 조건

### 1.1 기능 목표

1. 이벤트 노드에서 테마별 `빛나는 꽃` 이벤트가 무작위로 등장한다.
2. 플레이어에게 `빛나는 꽃이 보입니다. 채집할까요?`를 표시하고 **예 / 아니오**를 선택하게 한다.
3. **아니오**는 아무 효과도 주지 않으며 이벤트를 소비하지 않는다.
4. **예**가 성공적으로 처리되면:
   - 그 선택을 실행한 소대가 해당 던전 테마의 희귀 채집 재료 1개를 획득한다.
   - 아직 살아 있는 일반 보스가 `STANDARD -> EMPOWERED`로 한 번만 전환된다.
   - 일반 보스의 최대 HP와 현재 HP, 물리/마법 공격 기준치가 강화 사양을 사용한다.
   - 전 소대가 `어디선가 분노한 울음소리가 들립니다.` 월드 알림을 한 번 본다.
5. 강화 보스 처치 시 기존 일반 보스 처치 플래그와 함께 `empoweredBossDefeated=true`가 기록된다.
6. 결산에서 Appendix 12의 `bossExpEmpowered`가 적용되고, Appendix 14의 강화 보스 보상 보정이 적용된다.
7. 외형/몬스터 ID/보스 노드는 바뀌지 않는다.
8. 20개 현재 던전이 모두 자기 테마의 이벤트/재료로 커버된다.

### 1.2 완료 조건

- 기존 일반 보스, 히든 보스, 이벤트, 정산 동작이 회귀하지 않는다.
- 보스가 이미 피해를 받은 뒤 강화되어도 피해 진행률이 보존된다.
- 같은 Run에서 강화 보상/재료를 중복 획득할 수 없다.
- 진행 중인 공유 보스 세션과 강화 전환이 경합해도 부분 적용되지 않는다.
- 이벤트/재료/로케일/연산의 FK와 생성 산출물이 canonical audit를 통과한다.
- 수동과 자동 탐험 모두 동일한 보스 티어 판정 함수를 사용한다.

---

## 2. 현재 저장소에서 확인한 사실

### 2.1 GDD의 강화 보스 정의

**[관찰]** `Docs/GDD_Appendices/12_Progression_Economy_Master_Data.md`는 보스 티어를 `standard / empowered / hidden`으로 구분하며 등급별 보스 경험치를 다음과 같이 정의한다.

| grade | standard | empowered | hidden |
|---|---:|---:|---:|
| LOW | 180 | 260 | 420 |
| MID | 350 | 500 | 800 |
| HIGH | 650 | 950 | 1500 |
| TOP | 1100 | 1600 | 2400 |

**[관찰]** 현재 `RootDesk/MyDesk/Data/Catalogs/SettlementProgressionGradeData.csv`의 `bossExpStandard / bossExpEmpowered / bossExpHidden` 값은 위 표와 일치한다.

**[관찰]** `Docs/GDD_Appendices/14_Monster_Event_Master_Data.md`의 현재 강화 보스 전투/보상 표는:

- HP ×1.35
- 공격 ×1.15
- 물리/마법 피해 감소 +5%p
- 회피 +2%p
- 패턴 쿨다운 ×0.95
- 자원 보상 ×1.25
- 스킬석/장비 확률 +15%p

로 적혀 있다.

**[관찰]** 이번 미션은 강화 보스의 **HP와 공격력을 모두 ×1.5**로 요구한다.

**[결정]** 이번 미션을 최신 사양 변경으로 취급한다. Appendix 14의 강화 티어에서 HP/공격/마법 배율을 1.50으로 갱신한다. 명시적으로 폐기하라는 요구가 없으므로 피해 감소 +5%p, 회피 +2%p, 쿨다운 ×0.95, 자원 ×1.25, 드롭 +15%p는 유지한다.

### 2.2 던전/테마 구조

**[관찰]** 현재 던전은 4개 등급 × 5개 테마의 20개다.

- FOREST: `DUN_LOW_FOREST`, `DUN_MID_FOREST`, `DUN_UP_FOREST`, `DUN_TOP_FOREST`
- LAVA: `DUN_LOW_LAVA`, `DUN_MID_LAVA`, `DUN_UP_LAVA`, `DUN_TOP_LAVA`
- SNOW: `DUN_LOW_SNOW`, `DUN_MID_SNOW`, `DUN_UP_SNOW`, `DUN_TOP_SNOW`
- RUINS: `DUN_LOW_RUINS`, `DUN_MID_RUINS`, `DUN_UP_RUINS`, `DUN_TOP_RUINS`
- UNDERWATER: `DUN_LOW_UNDERWATER`, `DUN_MID_UNDERWATER`, `DUN_UP_UNDERWATER`, `DUN_TOP_UNDERWATER`

**[관찰]** 원본 `master/events.json`에서는 테마명이 `forest / volcano / ruins / glacier / underwater`이고, `generate_content_datasets.cjs`가 이를 런타임 `FOREST / LAVA / RUINS / SNOW / UNDERWATER`로 매핑한다.

**[결정]** 재료와 이벤트는 **등급별 20종으로 복제하지 않고 테마별 5종**을 만든다. 현재 일반 테마 이벤트가 모든 등급에서 같은 이벤트 ID를 재사용하는 구조와 동일하게 한다. 각 20개 던전의 `EventPoolData`가 해당 테마 이벤트를 참조하므로 “모든 던전” 요구를 충족한다.

### 2.3 현재 이벤트 데이터의 권위와 드리프트

**[관찰]** `RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md`는 `EventEffectData.csv`를 선택지 효과의 작성 권위로 정의하고, `EventChoiceData.csv`의 네 JSON 효과 열은 `build_event_effect_data.cjs` 생성 산출물로 정의한다.

**[관찰]** 동시에 `tools/msw/builders/generate_content_datasets.cjs`는 `master/events.json`에서 `EventData`, `EventChoiceData`, `EventPoolData`를 생성한다.

**[관찰]** 현재 live CSV에는 `evt_treasure_key_cache`와 `GRANT_TREASURE_KEY`가 존재하지만 현재 `master/events.json` 및 `generate_content_datasets.cjs`의 supportedEventOperations에는 이 내용이 완전히 동기화되어 있지 않다. 즉 전체 콘텐츠 생성기를 무심코 다시 실행하면 live 데이터와 충돌할 위험이 있다.

**[결정]** 기능 구현 첫 단계에서 이 생성 경로의 드리프트를 먼저 정리한다. 새 이벤트를 live CSV에만 손으로 추가하지 않는다.

- `master/events.json`: 이벤트/선택지의 구조적 원본을 추가.
- `generate_content_datasets.cjs`: 새 canonical op 인식 및 신규 이벤트 구조를 생성할 수 있게 수정.
- `EventEffectData.csv`: 실제 효과 행의 작성 권위.
- `build_event_effect_data.cjs --publish`: 선택지 JSON을 최종 재생성.
- `audit_canonical_dungeon_content.cjs`: 최종 live CSV 기준으로 검증.

`evt_treasure_key_cache` 드리프트는 동일 PR에서 최소한 생성 시 삭제되지 않도록 정합성을 회복한다. 기능과 무관한 밸런스 변경은 하지 않는다.

### 2.4 현재 이벤트 UI는 실제 다중 선택 UI가 아니다

**[관찰]** `DungeonEventLogic.SelectEvent`와 `CreateActivity`는 선택된 이벤트의 `choices[1]`만 activity에 넣는다.

**[관찰]** `ManualExplorationUILogic.StartEventPresentation`은 `EventContinueButton` 하나만 보여주고, `CompleteEventPresentation`은 항상 `EVENT_CHOICE / INVESTIGATE`를 전송한다.

**[관찰]** 서버 `ManualExplorationActivityDomainLogic.ResolveEventActivity`는 `INVESTIGATE`, `ACTIVATE_TRIGGER`, `AUTO`를 조사 처리하고 그 외 문자열은 “pass” 경로로 처리한다.

**[판단]** 새 꽃 이벤트 하나를 위해 전체 이벤트 선택 모델을 다중 선택 아키텍처로 바꾸는 것은 범위와 회귀 위험이 크다.

**[결정]** 새 꽃 이벤트는 기존 서버 계약을 유지한다.

- 데이터의 첫 선택지 1개 = `gather` = YES 효과.
- UI의 YES 버튼 = 기존 `EVENT_CHOICE / INVESTIGATE`.
- UI의 NO 버튼 = `EVENT_CHOICE / PASS`.
- NO는 `DungeonEventLogic.ResolveActivity(..., investigate=false)`의 기존 무효과 경로를 사용한다.
- 꽃 이벤트에서만 두 버튼을 보여주고, 나머지 기존 이벤트는 현재 `Continue` UX를 유지한다.

이 방식은 서버 command protocol을 늘리지 않고 미션의 예/아니오 UX를 구현한다.

### 2.5 현재 보스 HP 영속화

**[관찰]** `ManualExplorationRunDomainLogic.BuildInitialEnvironmentState`는 일반 보스에 `bossHp`와 `bossMaxHp`를 저장한다. 초기값은 `MANUAL_BOSS_INITIAL_HP=600`이다.

**[관찰]** `ManualExplorationBossDomainLogic.ApplyPersistentBossHpToEncounter`는 저장된 절대 HP를 전투 스펙에 직접 덮어쓰지 않고 저장된 `bossHp / bossMaxHp` 비율을 새 encounter의 `spec.maxHp`에 재매핑한다.

**[관찰]** 따라서 보스 catalog 스펙과 dungeon-wide persistent HP proxy는 서로 다른 책임을 가진다.

### 2.6 현재 결산에는 강화 경험치 hook가 이미 있다

**[관찰]** `SettlementLogic.ComputeCargoExperience`는:

1. `hiddenBossDefeated == true`면 HIDDEN,
2. 아니면 `empoweredBossDefeated == true`면 EMPOWERED,
3. 아니면 STANDARD

를 선택하고 `SettlementProgressionGradeData.bossExpEmpowered`를 사용한다.

**[관찰]** 탐험 도메인에는 현재 `empoweredBossDefeated`를 세팅하는 코드가 없다.

**[판단]** 새 경험치 계산기를 만들 필요가 없다. 탐험 상태를 정확히 기록하면 기존 정산 훅이 작동한다.

### 2.7 현재 월드 알림은 미완성 상태다

**[관찰]** 히든 보스 봉인 이벤트는 `DungeonEventLogic.CreateActivity`에서 모든 소대에:

- `pendingWorldNotificationLocaleKey`
- `pendingWorldNotificationTurn`

을 기록한다.

**[관찰]** 저장소 전체 검색 결과 이 값을 클라이언트로 투영하거나 소비하는 로직은 없다.

**[판단]** 꽃 이벤트만 별도 하드코딩 팝업을 만들지 말고, 기존에 의도된 world notification 경로를 완성해 히든 보스 봉인 알림도 함께 정상화하는 것이 낮은 중복의 해법이다.

---

## 3. 핵심 상태 모델

### 3.1 일반 보스 티어 필드

`run.manual.environment`에 아래 상태를 추가한다.

```text
bossTier: "STANDARD" | "EMPOWERED"
empoweredBossDefeated: boolean
bossEmpoweredTurn?: integer
bossEmpoweredTick?: integer
bossEmpoweredByPartyId?: string
bossEmpowermentEventId?: string
bossEmpowermentOperationKey?: string
```

**[결정]** `bossTier`를 canonical 판정 필드로 사용한다. `bossEmpowered` 같은 두 번째 boolean은 새로 만들지 않는다. `bossTier == "EMPOWERED"`가 강화 여부의 단일 권위다.

`empoweredBossDefeated`는 결산 호환을 위해 별도 terminal fact로 유지한다.

### 3.2 신규 Run 초기값

`ManualExplorationRunDomainLogic.BuildInitialEnvironmentState`에:

```text
bossTier = "STANDARD"
empoweredBossDefeated = false
```

를 추가한다.

### 3.3 기존/진행 중 Run hydration

`ManualExplorationRunEnvironmentSchemaSupportLogic.SupportEnsureRunEnvironmentCoreSchema`에서:

- `bossTier == nil`이면:
  - `empoweredBossDefeated == true`인 비정상 legacy payload는 `EMPOWERED`로 보존.
  - 그 외는 `STANDARD`.
- 허용값이 아니면 fail-safe로 `STANDARD`로 조용히 덮지 말고 recovery/error log를 남긴다.
- `empoweredBossDefeated == nil`이면 `false`.
- `bossDefeated == true && bossTier == "EMPOWERED"`인데 `empoweredBossDefeated == false`인 새 코드 이후 payload는 불변식 위반 로그 대상으로 둔다.

### 3.4 Frozen dispatch/snapshot

`ExplorationFrozenLayoutSupportLogic`의 environment snapshot 생성/적용 지점에 다음을 복사한다.

```text
bossTier
empoweredBossDefeated
bossEmpoweredTurn
bossEmpoweredTick
bossEmpoweredByPartyId
bossEmpowermentEventId
bossEmpowermentOperationKey
```

**[검증]** async dispatch → 복구 → 수동 탐험 진입 후에도 강화 티어와 HP 비율이 유지되어야 한다.

---

## 4. 강화 전환 상태 머신

### 4.1 허용 전이

```text
STANDARD + alive + bossSession != ENGAGED
    --(꽃 이벤트 YES 성공)--> EMPOWERED

EMPOWERED + defeated
    --> bossDefeated=true
    --> empoweredBossDefeated=true
```

금지 전이:

- `EMPOWERED -> EMPOWERED` 재강화
- `DEFEATED -> EMPOWERED`
- `HIDDEN` 보스를 강화 대상으로 삼기
- 공유 보스 session이 `ENGAGED`인 중간에 이미 생성된 전투 스펙을 뒤집기

### 4.2 왜 ENGAGED 중 강화 금지인가

**[관찰]** 공유 보스 세션의 각 참가자는 별도 전투 encounter를 이미 만들어 해결할 수 있다.

**[판단]** 세션이 ENGAGED인 상태에서 전역 보스 티어만 바꾸면 이미 만들어진 STANDARD encounter와 이후 만들어지는 EMPOWERED encounter가 같은 세션에 섞일 수 있다.

**[결정]** 이벤트 후보 선정 때와 YES 적용 직전에 모두 `bossSession.status ~= "ENGAGED"`를 확인한다. 두 단계 검증으로 선택 후 다른 소대가 보스를 먼저 engage하는 race를 막는다.

Race가 발생하면 YES 처리는 `EVENT_STALE_BOSS_STATE`로 실패하며 재료/강화/알림 어느 것도 적용하지 않는다. 이벤트를 소비한 것으로 기록하지 않는다.

---

## 5. 피해를 받은 보스의 HP 1.5배 전환 규칙

### 5.1 공식

강화 직전:

```text
oldMax = max(1, environment.bossMaxHp)
oldHp  = clamp(environment.bossHp, 0, oldMax)
```

보스가 살아 있으면:

```text
remainingBp = floor(oldHp * 10000 / oldMax)
newMax = max(1, round_half_up(oldMax * 15000 / 10000))
newHp = max(1, round_half_up(newMax * remainingBp / 10000))
```

또는 같은 라운딩 정책 하에서 `oldHp * 1.5`와 동치에 가깝게 유지한다.

예:

- 미피해: `600/600 -> 900/900`
- 절반 피해: `300/600 -> 450/900`
- 1 HP: `1/600 -> 최소 1/900`

**[결정]** 절대 잃은 HP를 보존하지 않고 **남은 HP 비율을 보존**한다. 강화가 이미 가한 피해를 되돌리거나 보스의 체력 퍼센트를 임의로 회복시키지 않는다.

### 5.2 구현 위치

`ManualExplorationBossDomainLogic`에 server-only method를 추가한다.

권장 이름:

```text
CanEmpowerMainBoss(run)
EmpowerMainBoss(run, partyId, eventId, operationKey)
```

`EmpowerMainBoss`가 단독으로 다음을 원자적 도메인 전이로 처리한다.

1. run/environment 존재 검증.
2. `bossDefeated != true`.
3. `bossTier == "STANDARD"`.
4. `bossSession.status != "ENGAGED"`.
5. old HP/max 정규화.
6. new HP/max 계산.
7. `bossTier="EMPOWERED"` 기록.
8. provenance 필드 기록.
9. `{ok=true, duplicate=false, oldHp, oldMaxHp, newHp, newMaxHp}` 반환.

같은 `operationKey` 재시도는 duplicate 성공으로 처리하고 다시 배율을 곱하지 않는다.

---

## 6. 실제 전투 스펙 1.5배 적용

### 6.1 위치

**[관찰]** `DungeonCombatCatalogLogic.BuildDungeonCombatEncounter`는 Run 상태를 알지 못하고 표준 몬스터 스펙만 만든다.

**[결정]** Run-dependent 강화는 Combat catalog가 아니라 Exploration tier adapter가 담당한다.

`DungeonExplorationRulesLogic`의 기존 `ApplyHiddenBossTier` 옆에:

```text
ApplyEmpoweredBossTier(encounter)
```

를 추가한다.

### 6.2 강화 수치 DataSet

`ExplorationNumericRuleData.csv`에 다음 named rules를 추가하고 `ExplorationRuleCatalogLoaderSupportLogic` required IDs에 등록한다.

| ruleId | value | 의미 |
|---|---:|---|
| `EMPOWERED_BOSS_HP_BP` | 15000 | HP ×1.5 |
| `EMPOWERED_BOSS_ATTACK_BP` | 15000 | physical attack ×1.5 |
| `EMPOWERED_BOSS_MAGIC_BP` | 15000 | magic attack ×1.5 |
| `EMPOWERED_BOSS_PHYSICAL_REDUCTION_BONUS_BP` | 500 | +5%p 유지 |
| `EMPOWERED_BOSS_MAGIC_REDUCTION_BONUS_BP` | 500 | +5%p 유지 |
| `EMPOWERED_BOSS_DODGE_BONUS_BP` | 200 | +2%p 유지 |
| `EMPOWERED_BOSS_PATTERN_COOLDOWN_BP` | 9500 | ×0.95 유지 |
| `MANUAL_EMPOWERED_BOSS_RESOURCE_REWARD_BP` | 12500 | 자원 ×1.25 |
| `MANUAL_EMPOWERED_BOSS_SKILL_STONE_BONUS_BP` | 1500 | +15%p |
| `MANUAL_EMPOWERED_BOSS_EQUIPMENT_BONUS_BP` | 1500 | +15%p, clamp 100% |

필요 시 기존 hidden rule의 min/max/설명 규칙과 동일한 범위를 사용한다.

### 6.3 `ApplyEmpoweredBossTier` 내용

각 `encounter.monsters` 중 `isBoss == true`인 spec에만:

- `maxHp = round(maxHp * HP_BP / 10000)`
- `hp = maxHp`
- `attack = round(attack * ATTACK_BP / 10000)`
- `magic = round(magic * MAGIC_BP / 10000)`
- 물리/마법 reduction에 각 bonus 추가 후 기존 cap 적용
- dodge bonus 추가 후 cap 적용
- cooldown 배율 적용

그리고 encounter metadata에:

```text
bossTier = "EMPOWERED"
```

를 넣는다.

**[결정]** `monsterId`, `displayName`, `visual`, sprite/animation key는 변경하지 않는다. “외형은 동일” 요구를 보장한다.

### 6.4 Manual encounter 빌드 순서

`PlayerRunStateSupportLogic.SupportBuildManualCombatEncounter`:

```text
1. BuildDungeonCombatEncounter
2. if HIDDEN_BOSS -> ApplyHiddenBossTier
3. else if BOSS && environment.bossTier == EMPOWERED -> ApplyEmpoweredBossTier
4. BOSS/HIDDEN -> ApplyPersistentBossHpToEncounter
5. weekly mutation attack/magic modifier
```

핵심은 **tier의 maxHP를 먼저 만든 후 persistent HP 비율을 주입**하는 것이다.

### 6.5 Auto encounter 빌드 순서

`AutoExplorationCombatLogic`도 같은 helper/순서를 사용하도록 맞춘다.

가능하면 두 호출부에 조건을 복제하지 말고 `DungeonExplorationRulesLogic.ApplyRunBossTier(encounter, environment, encounterKind)` 같은 얇은 공통 함수로 묶는다.

### 6.6 주간 변이와의 곱 순서

**[결정]** 강화 배율과 주간 몬스터 공격 변이는 곱셈 합성한다.

예: 주간 공격 ×1.2라면 강화 보스 최종 공격은 `base ×1.5 ×1.2`다.

---

## 7. 보스 처치/기여도/결산 연결

### 7.1 main boss terminal fact

`ManualExplorationBossDomainLogic.FinalizeSharedBossSession`의 승리 분기에서:

```text
run.environment.bossHp = 0
run.environment.bossDefeated = true
run.environment.centralGateOpen = true
run.environment.empoweredBossDefeated = (run.environment.bossTier == "EMPOWERED")
```

각 참가자에게 `lastBossTier`를 `STANDARD` 또는 `EMPOWERED`로 기록한다. hidden은 기존 `HIDDEN`을 유지한다.

### 7.2 경험치

**[관찰]** `SettlementLogic.ComputeCargoExperience`의 EMPOWERED 분기는 이미 존재한다.

**[제안]** 기존 계산식을 수정하지 않는다. 탐험 terminal fact와 regression test만 추가한다.

검증 기대값:

- LOW: 260
- MID: 500
- HIGH: 950
- TOP: 1600

단 실제 지급은 기존 기여도 `BOSS_EXP_RATE_BANDS`를 그대로 적용한다.

### 7.3 보스 자원 ×1.25

`ManualExplorationBossDomainLogic.SupportDistributeBossSessionRewards`에서 boss-specific `resourceScore` 증가분에만 tier multiplier를 적용한다.

```text
bossResourceBp = bossTier == EMPOWERED ? 12500 : 10000
rawBossScore = existing contribution formula
awardedBossScore = floor(rawBossScore * bossResourceBp / 10000)
```

**[결정]** 소대가 이미 탐험에서 획득한 전체 자원을 마지막에 1.25배 하지 않는다. 강화 보스가 만든 보상 성분에만 곱한다.

`SupportDistributeSharedBossItemPool`도 `BuildSharedBossResourceBundle()`의 보스 전용 mana bundle 수량에 같은 1.25를 적용한 뒤 기존 largest-remainder 분배를 수행한다.

### 7.4 스킬석 +15%p

`ManualProgressionCargoSupportLogic.ResolveAuthoredMonsterDropChanceBp`의 boss source 경로에서 source tier를 확인한다.

권장 수식:

```text
baseChance = entry.chanceBp
if source.bossTier == "EMPOWERED":
    baseChance = min(10000, baseChance + 1500)
contributionAdjusted = floor(baseChance * contributionRateBp / 10000)
final = floor(contributionAdjusted * sourceRewardBp / 10000)
```

이를 위해 boss battle의 `pendingBattle` 또는 `monsterDropSources`에 `bossTier`를 snapshot으로 저장한다. 결산 시 live environment를 다시 읽어 과거 drop source의 의미가 바뀌지 않게 한다.

### 7.5 장비 +15%p

**[관찰]** 현재 grade data의 boss equipment chance가 이미 10000인 행들이 있어 +15%p는 clamp 시 실질 변화가 없을 수 있다. 수동 carried-item 경로는 eligible boss reward materialization에서 장비를 사실상 보장하는 흐름도 있다.

**[결정]** 구현은 사양 수식 자체는 넣되 10000 clamp를 지킨다. 현재 100% 행에서 “추가 장비 15%”로 해석해 별도 2번째 장비를 지급하지 않는다.

legacy/settlement chance 경로에는:

```text
bossEquipmentChance = min(10000, resolvedBossChance + empoweredBonusBp)
```

를 적용하고, carried-item v1의 이미 보장된 장비 경로는 기존 1개를 유지한다.

---

## 8. 희귀 채집 재료의 저장/정산 모델

### 8.1 일반 자원으로 위장하지 않는다

**[관찰]** `recoveredResources`는 mana stone/ore/rare_resource/expedition_token 등 고정 자원 계약이고 `SettlementLogic.BuildRecoveredWallet`도 고정 필드를 사용한다.

**[관찰]** `ManualProgressionCargoSupportLogic.BuildRecoveredItemKey`는 현재 `EQUIPMENT`와 `SKILL_STONE`만 canonical item key로 허용한다.

**[결정]** 꽃 재료를 `RESOURCE_FLAT`로 임시 저장하지 않는다. 아이템 identity와 UI icon을 가진 carried item으로 모델링한다.

### 8.2 신규 item kind

```text
kind = "GATHERING_MATERIAL"
```

`ManualProgressionCargoSupportLogic.BuildRecoveredItemKey`에:

```text
GATHERING_MATERIAL:<templateId>
```

키를 추가한다.

`AddRecoveredItem`, transfer/plunder validation, `ValidateSummaryV4Contract`, `BuildSettlementItems`가 이 kind를 허용하도록 확장한다.

이벤트에서는 quantity=1만 지급하지만 저장 계약은 양의 정수 수량을 허용한다.

### 8.3 결산 inventory

`SettlementRewardSupportLogic.SupportGrantInventoryData`는 EQUIPMENT/SKILL_STONE 외 kind를 generic inventory item으로 이미 저장할 수 있다.

**[제안]** `GATHERING_MATERIAL`은 generic inventory item branch를 사용하되, templateId를 `GrowthItemCatalogData`의 exact ID와 일치시키고 quantity를 보존한다.

별도의 소비/제작 사용처는 이번 미션 범위 밖이다.

### 8.4 탐험 중 보상 UI

`RewardSummaryUILogic`에 `GATHERING_MATERIAL` 처리를 추가한다.

- 이름: `_GrowthItemCatalogLogic:ItemName(snapshot, templateId)`
- 아이콘: `_GrowthItemCatalogLogic:ItemIconRuid(snapshot, templateId)`
- 설명이 필요한 후속 UI는 `ItemDescription` 사용

`PlayerRunStateComponent.ProjectClientCargo`는 recoveredItems row를 이미 projection하므로 kind 허용 후 그대로 전달 가능하다.

---

## 9. 테마 재료 5종

**[결정]** ID는 등급과 무관한 테마 identity로 고정한다.

| runtime theme | source theme | itemId | ko 이름 | en 이름 |
|---|---|---|---|---|
| FOREST | forest | `luminous_bloom_forest` | 정령 이슬꽃 | Spirit Dewbloom |
| LAVA | volcano | `luminous_bloom_lava` | 잿불꽃 | Emberbloom |
| SNOW | glacier | `luminous_bloom_snow` | 빙정꽃 | Frostcrystal Bloom |
| RUINS | ruins | `luminous_bloom_ruins` | 룬빛꽃 | Runeglow Bloom |
| UNDERWATER | underwater | `luminous_bloom_underwater` | 심해 산호꽃 | Abyssal Coral Bloom |

`GrowthItemCatalogData.csv`에 exact rows를 추가한다.

```text
matchMode=EXACT
kind=GATHERING_MATERIAL
titleKey=ui.growthitem.<itemId>.name
descriptionKey=ui.growthitem.<itemId>.desc
enabled=true
```

### 9.1 아이콘 RUID

**[관찰]** `GrowthItemCatalogLogic`은 `iconImageRuid`가 32자리 lowercase hex RUID인지 검증한다.

**[결정]** 계획서에서 임의 RUID를 만들지 않는다. 실제 구현 시 `msw-search` resource search를 통해 테마별 적합한 꽃/재료 아이콘을 찾고 반환된 root RUID를 사용한다.

- 결과가 없다면 기존 프로젝트 내 승인된 generic material icon을 **검색으로 확인한 뒤** 재사용한다.
- 검색 없이 숫자/hex를 추측하지 않는다.

---

## 10. 신규 이벤트 5종

| theme | eventId | itemId |
|---|---|---|
| FOREST | `evt_luminous_bloom_forest` | `luminous_bloom_forest` |
| LAVA | `evt_luminous_bloom_lava` | `luminous_bloom_lava` |
| SNOW | `evt_luminous_bloom_snow` | `luminous_bloom_snow` |
| RUINS | `evt_luminous_bloom_ruins` | `luminous_bloom_ruins` |
| UNDERWATER | `evt_luminous_bloom_underwater` | `luminous_bloom_underwater` |

### 10.1 EventData 공통 값

```text
poolKind=THEME
weight=6
hiddenBossTriggerId=""
notificationLocaleKey=""
```

**[결정]** `nature=NEUTRAL`을 사용한다. 강화 이벤트 등장률이 luck 기반 GOOD-event 가중치에 의해 흔들리지 않게 한다.

**[결정]** weight=6을 초기 밸런스 값으로 사용한다. 현재 테마 이벤트 weight 20, A/B 봉인 3+3 구조에서 강력한 Run-wide 효과가 기존 일반 테마 이벤트보다 드물게 등장하게 한다. 출시 밸런스 조정은 데이터 값만 변경한다.

### 10.2 Choice

각 이벤트에 첫 선택지 1개를 생성한다.

```text
actionId=gather
displayName=채집한다
sortOrder=1
nature=NEUTRAL
stat=""
basis=""
aggregation=NONE
difficulty=NONE
majorFailEnabled=false
cost=[]
failure=[]
majorFailure=[]
```

NO는 별도 EventChoice row가 아니라 기존 `PASS` command 경로다.

### 10.3 prompt

현재 event presentation body는 generic 문구이고, EventData에는 별도 prompt key가 없다.

**[결정]** `EventData`에 optional `promptLocaleKey` 열을 추가한다.

- 기존 이벤트: 빈 문자열 → 현재 generic body 유지.
- 꽃 이벤트: `event.empowered_boss.prompt`.

관련 변경:

- `generate_content_datasets.cjs` EventData schema/row
- `DungeonContentRepositoryLoaderLogic` load/validation
- event definition DTO
- `DungeonEventLogic.CreateActivity`
- `PlayerRunStateComponent.ProjectClientPendingActivity`
- `ManualExplorationActivityPresenterLogic.BuildEventView`

꽃 이벤트 body는 정확히 로케일 문구를 표시한다.

```text
ko: 빛나는 꽃이 보입니다. 채집할까요?
en: A luminous flower is here. Gather it?
```

---

## 11. canonical 이벤트 연산

### 11.1 신규 op

**[결정]** 이 이벤트의 핵심 상태 전이는 하나의 canonical op로 묶는다.

```text
EMPOWER_BOSS
```

필수 payload:

```json
{
  "op": "EMPOWER_BOSS",
  "item_id": "luminous_bloom_forest",
  "quantity": 1,
  "notification_locale_key": "event.empowered_boss.roar"
}
```

테마별로 `item_id`만 달라진다.

**이유:** 보스 강화와 재료 지급을 서로 다른 op로 두면 현재 `ApplyCanonicalOperations`가 rollback을 제공하지 않으므로 두 op 사이에서 실패할 때 부분 적용 가능성이 생긴다. “꽃 채집”은 제품 관점에서도 `재료 지급 + 보스 강화 + 알림 발행`이 하나의 원자적 도메인 사건이다.

### 11.2 EventEffectData 행

각 `evt_luminous_bloom_<theme>__gather`에 SUCCESS 행 1개를 추가한다.

예시(실제 seq는 현재 파일의 최대 seq 다음 연속 정수 사용):

```text
choiceId=evt_luminous_bloom_forest__gather
phase=SUCCESS
seq=<next>
parentSeq=""
weight=""
op=EMPOWER_BOSS
extraJson={"item_id":"luminous_bloom_forest","quantity":1,"notification_locale_key":"event.empowered_boss.roar"}
```

다른 네 테마도 item_id만 교체한다.

### 11.3 op schema 반영 파일

반드시 동시에 변경한다.

1. `tools/msw/builders/lib/event_effect_ops.cjs`
   - `EMPOWER_BOSS` 등록.
   - `extraJson`의 `item_id`, `quantity`, `notification_locale_key` 필수 검증 추가.
2. `tools/msw/builders/generate_content_datasets.cjs`
   - `supportedEventOperations`에 `EMPOWER_BOSS` 추가.
3. `RootDesk/MyDesk/Exploration/Catalog/DungeonContentRepositoryParseLogic.mlua`
   - `ValidateCanonicalOperations.supported`에 추가.
4. `RootDesk/MyDesk/Exploration/Domain/DungeonEventLogic.mlua`
   - runtime handler 추가.
5. `tools/msw/audit_canonical_dungeon_content.cjs`
   - item FK / locale FK / quantity=1 이상 / event theme와 item theme 일치 검증.
6. `Docs/GDD_Appendices/14_Monster_Event_Master_Data.md`
   - canonical op 표에 추가.

### 11.4 런타임 원자 처리

`DungeonEventLogic.SupportApplyCanonicalPartyEffectOp`에 `EMPOWER_BOSS` 분기를 추가하되 실제 상태 전이는 boss domain helper를 호출한다.

권장 순서:

1. `operation.item_id`, `quantity`, notification key 검증.
2. GrowthItem exact catalog에서 item 존재/활성 확인.
3. `ManualProgressionCargoSupportLogic`의 pure validation으로 carried item 저장 가능 여부 확인.
4. `ManualExplorationBossDomainLogic.CanEmpowerMainBoss` 재검증.
5. deterministic `operationKey = "empower-boss:" .. run.runId` 생성.
6. `EmpowerMainBoss(...)` 적용.
7. `AddRecoveredItem(..., dropKey=operationKey .. ":item")` 적용.
8. world notification sequence 발행.
9. result에 `bossEmpowered=true`, `grantedItemId`, `quantity` 기록.

중복 retry에서는:

- HP/max를 다시 ×1.5 하지 않는다.
- `AddRecoveredItem`의 dropKey로 아이템을 다시 더하지 않는다.
- notification sequence를 다시 증가시키지 않는다.

---

## 12. 이벤트 등장 조건 / one-shot 규칙

### 12.1 요구되는 선택 조건

꽃 이벤트는 아래 모두 참일 때만 candidate가 될 수 있다.

```text
environment.bossDefeated != true
environment.bossTier == "STANDARD"
environment.bossSession.status != "ENGAGED"
```

NO를 누른 뒤에는 위 상태가 그대로이므로 다음 cooldown 이후 다시 나올 수 있다.

YES 성공 후에는 `bossTier=EMPOWERED`가 되어 Run 전체에서 자동으로 pool 후보에서 제외된다.

### 12.2 하드코딩 event ID 목록을 피하는 방법

**[결정]** event ID prefix 검사로 특수 처리하지 않는다.

repository load 단계에서 이벤트의 모든 choice canonical ops를 확인해:

```text
containsEmpowerBossOp = true/false
```

derived metadata를 event definition에 만든다.

`DungeonEventLogic.SelectEvent`는 이 metadata를 사용해 후보를 걸러낸다. 이렇게 하면 이후 다른 테마/이벤트가 같은 op를 사용해도 자동으로 같은 one-shot gate를 따른다.

### 12.3 fallback pool에도 동일 gate 적용

현재 `SelectEvent`는 최초 pool에 후보가 없으면 반대 pool을 다시 순회한다. 신규 filter는 **첫 순회와 fallback 순회 모두** 동일 helper를 호출해야 한다.

권장 helper:

```text
IsEventCandidateEligible(run, eventDefinition)
```

현재 hidden seal / earthquake 조건도 이 helper로 단계적으로 합치면 두 loop의 조건 복제 회귀를 줄일 수 있다. 단 이 PR에서 큰 리팩터링은 하지 말고 동작 동일성을 유지한다.

---

## 13. 월드 알림 완성

### 13.1 데이터

로케일 key:

```text
event.empowered_boss.roar
```

```text
ko: 어디선가 분노한 울음소리가 들립니다.
en: An enraged roar echoes from somewhere in the dungeon.
```

### 13.2 서버 상태

기존 per-party pending 필드를 확장한다.

```text
pendingWorldNotificationLocaleKey
pendingWorldNotificationTurn
pendingWorldNotificationSequence
```

Run 환경 또는 run-level counter:

```text
worldNotificationSequence
```

`EMPOWER_BOSS` 성공 시 한 번 증가시키고 모든 소대에 같은 sequence/key/turn을 기록한다.

기존 hidden seal notification도 같은 helper를 사용하도록 이동한다.

권장 helper:

```text
ManualExplorationActivityDomainLogic.BroadcastWorldNotification(run, localeKey)
```

또는 별도 presentation-safe domain helper를 둔다.

### 13.3 클라이언트 projection

`PlayerRunStateComponent.ProjectClientPlayerParty`에:

```text
worldNotification = {
  sequence,
  localeKey,
  turn
}
```

를 추가한다.

클라이언트는 마지막 표시 sequence를 transient state로 기억하고 더 큰 sequence만 한 번 표시한다. 서버 필드를 “표시했다”는 이유로 클라이언트가 직접 지우지 않는다.

### 13.4 UI 표시

`ManualExplorationUILogic` request/poll 결과 적용 지점에서 sequence 변화를 감지해 공용 event/world notification popup 또는 toast를 표시한다.

현재 별도 consumer가 없으므로 구현 시 다음 원칙을 지킨다.

- Korean 문자열을 `.mlua`에 하드코딩하지 않는다.
- `_PresentationCopyCatalogLogic:Text(localeKey)`로 resolve한다.
- 이벤트 선택 popup과 독립적으로 표시한다.
- 재접속/새 projection에서 같은 sequence를 반복 표시하지 않도록 client transient last-seen sequence를 둔다.
- 동일 run에서 새로운 hidden seal notification이 오면 더 큰 sequence로 정상 표시한다.

---

## 14. 꽃 이벤트 예/아니오 UI

### 14.1 기존 이벤트 회귀 방지

`ManualExplorationUILogic.StartEventPresentation`에서:

- `activity.containsEmpowerBossOp == true` 또는 명시적인 projection flag `requiresBinaryDecision == true`이면:
  - 기존 Continue button 숨김.
  - 새 YES/NO 두 버튼 표시.
- 그 외 이벤트:
  - 기존 Continue button 그대로 사용.

**[결정]** client가 event ID 문자열로 판정하지 않는다. 서버가 `requiresBinaryDecision`을 projection한다.

### 14.2 버튼 명령

YES:

```text
SendCommand("EVENT_CHOICE", "INVESTIGATE")
```

NO:

```text
SendCommand("EVENT_CHOICE", "PASS")
```

서버 command API는 새로 만들지 않는다.

### 14.3 버튼 로케일

권장 key:

```text
ui.manual.event.yes = 예 / Yes
ui.manual.event.no = 아니오 / No
```

또는 기존 공용 Yes/No key가 catalog에 이미 있으면 그 key를 재사용한다. 실제 구현 시 locale catalog 검색으로 기존 key 존재 여부를 먼저 확인한다.

### 14.4 Maker UI 변경

현재 `ManualExplorationUI`의 EventRoot에는 `EventContinueButton` 하나만 bind되어 있다. Maker에서 EventRoot에 기존 버튼 스타일을 복제해 YES/NO sibling을 배치하고 `ManualExplorationUILogic`에 component property를 연결한다.

새 UI resource를 직접 코드 문자열로 생성하지 않는다.

---

## 15. 이벤트/재료 데이터 작성 상세

### 15.1 `master/events.json`

5개 theme event를 추가한다.

구조 예:

```json
{
  "id": "evt_luminous_bloom_forest",
  "name": "빛나는 꽃",
  "pool": "FOREST",
  "weight": 6,
  "prompt_locale_key": "event.empowered_boss.prompt",
  "choices": [
    {
      "id": "gather",
      "nature": "NEUTRAL",
      "check": null,
      "cost": [],
      "success": [
        {
          "op": "EMPOWER_BOSS",
          "item_id": "luminous_bloom_forest",
          "quantity": 1,
          "notification_locale_key": "event.empowered_boss.roar"
        }
      ],
      "failure": []
    }
  ]
}
```

LAVA/RUINS/GLACIER/UNDERWATER 원본 pool 이름을 정확히 사용한다. 런타임 theme 매핑은 generator가 담당한다.

### 15.2 `generate_content_datasets.cjs`

- `choiceLabelKo.gather = "채집한다"`.
- event row에 `promptLocaleKey` projection.
- `EMPOWER_BOSS`를 supported op에 추가.
- 원본에 있는 `prompt_locale_key`를 CSV key로 옮긴다.
- live `evt_treasure_key_cache` 손실 위험도 같은 작업에서 정합화한다.

### 15.3 `EventData.csv`

생성 후 5행 추가가 확인되어야 한다.

예:

```text
evt_luminous_bloom_forest,빛나는 꽃,THEME,FOREST,6,event.evt_luminous_bloom_forest,,,event.empowered_boss.prompt
```

실제 열 순서는 schema 변경 후 generator와 loader가 동일하게 사용한다.

### 15.4 `EventPoolData.csv`

generator의 theme filter로 별도 수동 20행을 쓰지 않는다. 5개 테마 이벤트가 각 등급 던전 pool에 자동 포함되어 결과적으로 20개의 새 pool reference가 생겨야 한다.

**[검증]** 아래 각 그룹에 해당 이벤트가 정확히 한 번 있어야 한다.

- 4 FOREST pools → `evt_luminous_bloom_forest`
- 4 LAVA pools → `evt_luminous_bloom_lava`
- 4 SNOW pools → `evt_luminous_bloom_snow`
- 4 RUINS pools → `evt_luminous_bloom_ruins`
- 4 UNDERWATER pools → `evt_luminous_bloom_underwater`

### 15.5 `EventChoiceData.csv`

5개 gather choice가 생성되어야 한다.

예:

```text
choiceId=evt_luminous_bloom_forest__gather
actionId=gather
nature=NEUTRAL
aggregation=NONE
difficulty=NONE
localeKey=event.choice.evt_luminous_bloom_forest.gather
```

네 effect JSON 열은 직접 손으로 수정하지 않는다.

### 15.6 `EventEffectData.csv`

5개 SUCCESS/EMPOWER_BOSS 행을 추가한다. `seq`는 파일 전역 unique + 양의 연속 정수 정책을 유지한다.

### 15.7 `GrowthItemCatalogData.csv`

fallback 행은 항상 마지막이어야 하므로 신규 exact 5행을 fallback 직전에 넣고 `sortOrder`를 다시 연속 정렬한다.

### 15.8 inventory catalog

`InventoryStackableData.csv`는 현재 progression stackables를 정의하지만 settlement generic item branch와 동일 모델은 아니다.

**[결정]** 이번 재료는 “스택형 계정 화폐”가 아니라 generic inventory carried item으로 정산하므로 `InventoryStackableData.csv`에 억지로 등록하지 않는다. 향후 제작 시스템이 stackable wallet 계약을 요구하면 별도 migration으로 옮긴다.

---

## 16. 로케일 키 상세

### 16.1 `LocaleAdventureData.csv`

추가:

```text
event.evt_luminous_bloom_forest
  ko=빛나는 꽃
  en=Luminous Bloom

event.evt_luminous_bloom_lava
  ko=빛나는 꽃
  en=Luminous Bloom

event.evt_luminous_bloom_snow
  ko=빛나는 꽃
  en=Luminous Bloom

event.evt_luminous_bloom_ruins
  ko=빛나는 꽃
  en=Luminous Bloom

event.evt_luminous_bloom_underwater
  ko=빛나는 꽃
  en=Luminous Bloom

event.choice.evt_luminous_bloom_<theme>.gather
  ko=채집한다
  en=Gather

event.empowered_boss.prompt
  ko=빛나는 꽃이 보입니다. 채집할까요?
  en=A luminous flower is here. Gather it?

event.empowered_boss.roar
  ko=어디선가 분노한 울음소리가 들립니다.
  en=An enraged roar echoes from somewhere in the dungeon.
```

### 16.2 `LocaleCharacterData.csv`

**[관찰]** 기존 `GrowthItemCatalogData.titleKey/descriptionKey`의 `ui.growthitem.*` 문구는 `LocaleCharacterData.csv`가 소유한다.

따라서 미션에 예시로 적힌 LocaleAdventure만 수정하면 아이템 이름/설명이 누락된다. 아래 키를 `LocaleCharacterData.csv`에도 추가해야 한다.

각 itemId에:

```text
ui.growthitem.<itemId>.name
ui.growthitem.<itemId>.desc
```

설명 제안:

- FOREST: `숲의 정령 기운이 응축된 희귀 채집 재료입니다.`
- LAVA: `화산의 열기를 머금은 희귀 채집 재료입니다.`
- SNOW: `빙하의 냉기가 결정화된 희귀 채집 재료입니다.`
- RUINS: `고대 룬의 마력이 스며든 희귀 채집 재료입니다.`
- UNDERWATER: `심해의 마력이 자란 희귀 채집 재료입니다.`

영문도 같은 의미로 작성한다.

### 16.3 `ContentLocaleKeys.csv`

모든 신규 locale key를 등록해 orphan/missing 검사를 통과시킨다.

`generate_content_datasets.cjs`는 locale catalog와 ContentLocaleKeys의 양방향 일치를 검사하므로 두 쪽을 항상 같은 변경으로 묶는다.

---

## 17. loader / repository 변경

### 17.1 `DungeonContentRepositoryLoaderLogic.mlua`

EventData load 시 신규 optional `promptLocaleKey`를 읽는다.

검증:

- 빈 값 허용.
- 비어 있지 않으면 locale contract에 존재해야 함은 build/audit에서 보장.
- 기존 hidden seal의 `notificationLocaleKey` 계약을 깨지 않는다.

Event definition에:

```text
promptLocaleKey
containsEmpowerBossOp
```

를 저장한다.

### 17.2 `DungeonContentRepositoryParseLogic.mlua`

`ValidateCanonicalOperations` supported set에 `EMPOWER_BOSS=true` 추가.

추가 검증은 가능하면 단순 op-name 확인을 넘어서:

- `item_id` 비어 있지 않음
- `quantity` 양의 정수
- `notification_locale_key` 비어 있지 않음

까지 수행한다.

---

## 18. 정확한 코드 파일 / method 변경 목록

### 18.1 보스 상태와 전투

`RootDesk/MyDesk/Exploration/Domain/ManualExplorationRunDomainLogic.mlua`
- `BuildInitialEnvironmentState`: `bossTier`, `empoweredBossDefeated` 초기화.

`RootDesk/MyDesk/Exploration/Domain/ManualExplorationRunEnvironmentSchemaSupportLogic.mlua`
- `SupportEnsureRunEnvironmentCoreSchema`: 신규 상태 backfill/불변식.

`RootDesk/MyDesk/Exploration/Domain/ExplorationFrozenLayoutSupportLogic.mlua`
- environment snapshot 생성/적용 시 강화 상태 복사.

`RootDesk/MyDesk/Exploration/Domain/ManualExplorationBossDomainLogic.mlua`
- `CanEmpowerMainBoss` 신규.
- `EmpowerMainBoss` 신규.
- `FinalizeSharedBossSession`: `empoweredBossDefeated` terminal fact.
- `SupportDistributeBossSessionRewards`: 자원 1.25.
- `SupportDistributeSharedBossItemPool`: 보스 자원 bundle 1.25.
- 참가자의 `lastBossTier` 기록.

`RootDesk/MyDesk/Exploration/Domain/DungeonExplorationRulesLogic.mlua`
- `ApplyEmpoweredBossTier` 신규.
- 가능하면 `ApplyRunBossTier` 공통 adapter 신규.

`RootDesk/MyDesk/Exploration/State/PlayerRunStateSupportLogic.mlua`
- `SupportBuildManualCombatEncounter`: BOSS 강화 tier 적용 후 persistent HP 주입.

`RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationCombatLogic.mlua`
- 자동 탐험에도 동일 tier adapter 적용.

### 18.2 이벤트

`RootDesk/MyDesk/Exploration/Domain/DungeonEventLogic.mlua`
- candidate eligibility helper.
- `EMPOWER_BOSS` canonical op 처리.
- event derived metadata 기반 one-shot suppression.
- event activity에 `promptLocaleKey`, `requiresBinaryDecision` 추가.

`RootDesk/MyDesk/Exploration/Domain/ManualExplorationActivityDomainLogic.mlua`
- world notification broadcast helper 또는 호출 경계.
- PASS는 기존 no-op semantics 유지.

`RootDesk/MyDesk/Exploration/Catalog/DungeonContentRepositoryLoaderLogic.mlua`
- prompt/derived metadata load.

`RootDesk/MyDesk/Exploration/Catalog/DungeonContentRepositoryParseLogic.mlua`
- canonical op validator.

### 18.3 carried item / reward

`RootDesk/MyDesk/Exploration/Domain/ManualProgressionCargoSupportLogic.mlua`
- `BuildRecoveredItemKey`에 GATHERING_MATERIAL.
- recovered item validation/summary/transfer에 kind 허용.
- boss authored skill stone chance에 source `bossTier` bonus 적용.

`RootDesk/MyDesk/Settlement/SettlementRewardSupportLogic.mlua`
- `RecordDefeatedMonsterDrops`: bossTier snapshot.
- boss equipment chance path에 empowered +15%p clamp.
- generic gathering material settlement가 기존 branch로 정상 진입하는지 guard 추가.

`RootDesk/MyDesk/Settlement/SettlementLogic.mlua`
- 경험치 코드는 원칙적으로 수정 없음.
- regression test를 위한 tier 관찰 지점만 필요하면 최소 로그/테스트 hook 사용.

### 18.4 client projection/UI

`RootDesk/MyDesk/Exploration/State/PlayerRunStateComponent.mlua`
- `ProjectClientPendingActivity`: prompt/binary flag projection.
- `ProjectClientPlayerParty`: world notification projection.
- `ProjectClientEnvironment`: `bossHealth.tier="EMPOWERED"|"STANDARD"`를 추가해 UI가 필요 시 배지/디버그 표시 가능. 절대 HP는 계속 숨긴다.

`RootDesk/MyDesk/Exploration/Presentation/ManualExplorationActivityPresenterLogic.mlua`
- promptLocaleKey가 있으면 generic body 대신 localized prompt 사용.
- binary decision label DTO 지원.

`RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua`
- 꽃 이벤트에서 YES/NO 버튼.
- world notification sequence 소비/표시.
- 기존 Continue 이벤트 회귀 없음.

`RootDesk/MyDesk/Exploration/UI/RewardSummaryUILogic.mlua`
- `GATHERING_MATERIAL` 이름/아이콘 표시.

Maker entity:
- `/ui/ManualExplorationUI/.../EventRoot`에 YES/NO 버튼 두 개 배치/바인딩.
- 기존 EventContinueButton은 다른 이벤트용으로 유지.

### 18.5 데이터/도구/문서

- `master/events.json`
- `tools/msw/builders/generate_content_datasets.cjs`
- `tools/msw/builders/lib/event_effect_ops.cjs`
- `tools/msw/builders/build_event_effect_data.cjs` (EMPOWER_BOSS extra payload 검증 필요 시)
- `tools/msw/audit_canonical_dungeon_content.cjs`
- `RootDesk/MyDesk/Data/Catalogs/EventData.csv`
- `RootDesk/MyDesk/Data/Catalogs/EventChoiceData.csv` (생성)
- `RootDesk/MyDesk/Data/Catalogs/EventEffectData.csv`
- `RootDesk/MyDesk/Data/Catalogs/EventPoolData.csv` (생성)
- `RootDesk/MyDesk/Data/Catalogs/GrowthItemCatalogData.csv`
- `RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv`
- `RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv`
- `RootDesk/MyDesk/Data/Catalogs/LocaleCharacterData.csv`
- `RootDesk/MyDesk/Data/Catalogs/ContentLocaleKeys.csv`
- `Docs/GDD_Appendices/14_Monster_Event_Master_Data.md`
- 필요 시 `RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md`에 신규 op/item 작성 규칙 추가.

---

## 19. 구현 순서

### Phase A — 생성 권위/검증 경로 정합화

1. 현재 `master/events.json` ↔ live Event CSV drift를 확인한다.
2. `evt_treasure_key_cache/GRANT_TREASURE_KEY`가 생성기로 사라지지 않게 기존 드리프트를 정리한다.
3. canonical op schema에 `EMPOWER_BOSS`를 추가한다.
4. audit에 required extra payload, item FK, locale FK 검증을 추가한다.
5. 아직 feature CSV를 넣지 않은 상태에서 기존 콘텐츠 audit가 동일하게 통과하는지 확인한다.

### Phase B — 보스 상태/전투

1. environment schema에 bossTier/terminal fact 추가.
2. hydration/frozen snapshot 처리.
3. `EmpowerMainBoss` 및 HP 비율 전환.
4. numeric rule 9종 추가.
5. `ApplyEmpoweredBossTier`.
6. manual/auto encounter builder 연결.
7. shared boss 승리 terminal fact.

### Phase C — 보상/아이템

1. `GATHERING_MATERIAL` recovered item kind 확장.
2. event atomic op가 item을 idempotent하게 추가하도록 연결.
3. reward summary UI / settlement generic item 확인.
4. empowered resource ×1.25.
5. skill-stone +15%p.
6. equipment +15%p clamp 경로.
7. existing `ComputeCargoExperience` empowered hook regression test.

### Phase D — 이벤트 데이터

1. GrowthItemCatalog 5종 + locale + icon RUID.
2. `master/events.json` 5개 이벤트.
3. 구조적 CSV 생성.
4. `EventEffectData` 5개 EMPOWER_BOSS 행.
5. `build_event_effect_data --publish`.
6. 20개 dungeon pool coverage 확인.

### Phase E — UI/알림

1. promptLocaleKey pipeline.
2. requiresBinaryDecision projection.
3. Maker YES/NO 버튼.
4. world notification sequence pipeline.
5. hidden seal 알림도 같은 경로로 smoke test.

### Phase F — 문서/감사

1. Appendix 14 강화 수치와 op 목록 갱신.
2. data edit guide에 신규 op payload와 재료 item kind 기록.
3. 모든 build/audit/test 실행.

---

## 20. 검증 명령

구현 후 최소:

```text
node tools/msw/builders/generate_content_datasets.cjs
```

먼저 dry-run으로 구조적 drift를 확인한다. 의도한 변경만 있을 때 publish 모드를 사용한다.

```text
node tools/msw/builders/build_event_effect_data.cjs
node tools/msw/builders/build_event_effect_data.cjs --publish
node tools/msw/audit_canonical_dungeon_content.cjs
node tools/msw/audit_phase10_data.cjs
node tools/msw/combat_regression.cjs
node tools/msw/audit_release.cjs
```

프로젝트에 해당 개별 테스트 runner가 있으면 보스/settlement/event regression을 그 runner에 추가하고 release audit 전에 실행한다.

**주의:** `EventChoiceData.csv` JSON effect 열은 hand-edit하지 않는다.

---

## 21. 필수 정적 테스트 케이스

### 21.1 상태 전환

1. 신규 Run → bossTier STANDARD, empoweredBossDefeated false.
2. legacy Run hydration → STANDARD backfill.
3. YES → exactly once EMPOWERED.
4. 같은 operationKey 재시도 → duplicate, HP/item/notification 불변.
5. 이미 EMPOWERED에서 신규 다른 이벤트 재시도 → candidate 자체가 나오지 않음.
6. bossDefeated 후 → candidate 없음.
7. bossSession ENGAGED 중 → candidate 없음 / stale activity 적용은 원자 실패.

### 21.2 HP 수학

1. 600/600 → 900/900.
2. 300/600 → 450/900.
3. 150/600 → 225/900.
4. 1/600 → 최소 1/900.
5. 강화 후 전투 실패 → persistent HP 감소, 재도전에도 900 max 기준 퍼센트 유지.
6. save/hydrate 후 동일 수치.

### 21.3 encounter stats

각 grade/theme의 대표 BOSS에 대해:

- STANDARD maxHp/attack/magic baseline.
- EMPOWERED는 각각 정확히 1.5배(정의된 rounding).
- reduction +500bp, dodge +200bp, cooldown ×0.95.
- weekly mutation과 곱셈 합성.
- monsterId/visual identity 동일.
- HIDDEN_BOSS 수치/identity 변화 없음.

### 21.4 이벤트 YES/NO

- 꽃 이벤트 prompt 정확한 locale.
- YES: 재료 1 + 강화 + 알림.
- NO: 재료 0, bossTier STANDARD, 알림 없음.
- NO 후 cooldown 뒤 이벤트 재등장 가능.
- YES 후 어떤 이벤트 노드에서도 꽃 이벤트 재등장 불가.
- 다른 일반 이벤트는 기존 Continue UX 그대로.

### 21.5 20개 던전 coverage

각 dungeonId에 대해 event pool에 정확히 자기 theme event가 포함되어야 하고 다른 theme 꽃 이벤트는 없어야 한다.

### 21.6 재료

- 5개 itemId exact lookup 성공.
- title/description locale resolve.
- icon RUID valid.
- event 후 reward summary에 이름/아이콘/수량 1.
- settlement 후 inventory에 같은 templateId/kind/quantity.
- abandon/retention 정책은 현재 carried-item 규칙을 그대로 따른다.

### 21.7 결산

각 grade에서 empoweredBossDefeated=true일 때:

- boss XP base가 260/500/950/1600.
- 기여도 band가 기존대로 곱해짐.
- standard boss에서는 기존 XP 값 유지.
- hidden 우선순위가 empowered보다 높게 유지.
- boss resource component ×1.25.
- empowered boss skill-stone base chance에 +1500bp 후 contribution band 적용.
- equipment chance 100% cap 초과 없음.

### 21.8 알림

- YES 성공 시 전 소대에 동일 sequence.
- 각 client는 sequence당 한 번만 표시.
- 재접속 projection이 같은 sequence를 무한 반복시키지 않음.
- hidden seal notification도 완성된 shared path로 표시.

---

## 22. Maker 런타임 확인 체크리스트

MCP Maker 런타임이 연결된 구현 세션에서만 아래를 런타임 사실로 주장한다.

1. `get_project_summary`로 open context 확인.
2. `refresh`.
3. `get_last_error`.
4. 빌드.
5. `get_last_error` 재확인.
6. Play 시작.
7. LOW FOREST 등 대표 dungeon 진입.
8. seed/테스트 hook으로 꽃 이벤트를 재현.
9. NO 선택 → 상태 변화 없음 확인.
10. YES 선택 → 재료 popup + world roar 확인.
11. 보스 HUD percent가 전환 후 같은 퍼센트인지 확인.
12. 보스 전투에서 실제 강화 피해/내구 확인.
13. 패배 후 재도전하여 HP 비재생 확인.
14. 처치 후 settlement에서 empowered XP/보상 확인.
15. Play 종료 후 error/log 확인.

현재 계획 작성 세션에는 Maker runtime tool이 없으므로 위 항목을 “이미 검증됨”으로 기록하지 않는다.

---

## 23. 로그/관측 포인트

구현 시 debug 가능성을 위해 서버 로그를 최소한 추가한다.

권장:

```text
DE-BOSS EMPOWERED run=<runId> party=<partyId> oldHp=<x> oldMax=<x> newHp=<x> newMax=<x>
DE-EVENT EMPOWER_BOSS_APPLIED event=<eventId> item=<itemId> party=<partyId>
DE-EVENT EMPOWER_BOSS_DUPLICATE run=<runId>
DE-EVENT EMPOWER_BOSS_STALE reason=<...>
DE-EVENT WORLD_NOTIFICATION seq=<n> key=<localeKey>
DE-SETTLEMENT EMPOWERED_BOSS tier=EMPOWERED contributionBp=<n>
```

PII나 클라이언트 제공 raw text는 로그하지 않는다.

---

## 24. 문서 수정 사항

### 24.1 Appendix 14

강화 보스 표를 다음처럼 갱신한다.

```text
HP ×1.50
공격 ×1.50
마법 ×1.50
물리/마법 피해 감소 +5%p
회피 +2%p
패턴 쿨다운 ×0.95
자원 ×1.25
스킬석/장비 확률 +15%p
```

canonical op 목록에 `EMPOWER_BOSS`와 payload contract를 추가한다.

현재 문서의 이벤트/풀 row 수가 live CSV와 이미 어긋난 흔적이 있으므로 숫자를 수동 상수로 다시 쓰기 전에 generator 결과를 기준으로 재계산한다.

### 24.2 Appendix 12

보스 경험치 표는 현재 값이 맞으므로 숫자 수정 없음. `empoweredBossDefeated`가 해당 티어 선택의 Run fact라는 구현 주석만 필요하면 추가한다.

---

## 25. 비범위

다음은 이번 구현에 포함하지 않는다.

- 강화 보스 전용 외형/스프라이트/이펙트.
- 신규 보스 패턴 제작.
- 재료를 사용하는 제작/상점/퀘스트 시스템.
- 모든 기존 이벤트를 완전한 다중-choice UI로 리팩터링.
- 히든 보스 강화.
- 보스가 ENGAGED인 전투를 실시간으로 mid-combat 재스케일하는 기능.
- 기존 이벤트/보스의 unrelated 밸런스 재조정.

---

## 26. 구현자가 놓치면 안 되는 위험 요약

1. **GDD 충돌**: 현재 문서 1.35/1.15와 미션 1.5/1.5를 동시에 유지하면 안 된다. 이번 미션 값으로 명시적으로 갱신한다.
2. **HP 이중 배율**: `bossMaxHp` proxy와 encounter `spec.maxHp`를 둘 다 무작정 다시 곱해 2.25배가 되지 않게 한다. proxy는 상태 전환 때 한 번, encounter는 매 build 때 tier 기준으로 한 번 적용하고 persistent helper는 “비율”만 주입한다.
3. **공유 세션 race**: ENGAGED 중 tier 전환 금지 + apply 직전 재검증.
4. **중복 재료**: op retry key와 recovered item dropKey를 함께 사용한다.
5. **부분 적용**: item + boss + notification을 EMPOWER_BOSS 하나의 도메인 사건으로 처리한다.
6. **이벤트 재등장**: YES 후 candidate filter가 반드시 양쪽 pool loop에 적용되어야 한다.
7. **NO 오동작**: NO는 PASS이며 eventHistory만 pass 기록, 상태 효과는 없어야 한다.
8. **정산만 구현하고 전투 플래그 미기록**: `empoweredBossDefeated`가 실제 승리 시 세팅되지 않으면 기존 XP hook는 영원히 실행되지 않는다.
9. **아이템을 recoveredResources에 넣는 오류**: 고정 wallet resource contract와 섞지 않는다.
10. **로케일 소유권**: event 문구는 LocaleAdventure, GrowthItem 문구는 기존 관례대로 LocaleCharacter.
11. **RUID 추측 금지**: resource search 결과만 사용한다.
12. **generator overwrite**: EventChoice JSON을 수동으로 고쳐도 builder가 덮어쓴다.
13. **master/live drift**: 신규 행을 넣기 전에 현재 treasure-key drift를 생성 경로에서 정리한다.
14. **장비 +15%p 오해**: 현재 100% chance를 115% 또는 “추가 15% 장비 1개”로 만들지 않는다. 10000 cap이다.

---

## 27. 최종 acceptance 시나리오

### 시나리오 A — 미피해 보스 강화

1. LOW FOREST run 시작, boss 100%.
2. `evt_luminous_bloom_forest` 등장.
3. YES.
4. 소대에 `luminous_bloom_forest x1`.
5. 모든 소대에 roar 알림.
6. boss persistent proxy 600/600 → 900/900.
7. BOSS encounter는 같은 monsterId, 강화 stats.
8. 처치 → `bossDefeated=true`, `empoweredBossDefeated=true`.
9. LOW empowered boss XP base 260.

### 시나리오 B — 50% 피해 후 강화

1. standard boss 600/600에서 한 차례 전투 후 300/600.
2. boss session 종료, boss 살아 있음.
3. 다른 소대가 꽃 이벤트 YES.
4. proxy 450/900.
5. HUD는 강화 전후 50% 유지.
6. 다음 encounter maxHP는 1.5× catalog boss, currentHP는 그 50%.

### 시나리오 C — NO

1. 꽃 이벤트 등장.
2. NO.
3. 재료 0, notification 0, bossTier STANDARD.
4. event cooldown 후 같은 꽃 이벤트가 다시 등장할 수 있음.

### 시나리오 D — 동시성

1. 소대 A가 꽃 prompt를 열어 둠.
2. 소대 B가 보스 세션 ENGAGED.
3. A가 YES.
4. `EVENT_STALE_BOSS_STATE`, 재료/강화/알림 0.
5. HP/encounter는 기존 STANDARD 규칙 그대로.

### 시나리오 E — 중복 요청

1. YES 요청이 persistence retry로 같은 operation key로 2회 처리됨.
2. boss maxHP 900 한 번만.
3. material quantity 1.
4. notification sequence 한 번만 증가.

### 시나리오 F — 모든 테마

각 테마 대표 dungeon에서:

- 올바른 꽃 eventId.
- 올바른 itemId.
- 공통 prompt/roar.
- 동일한 강화 보스 규칙.

---

## 28. 최종 구현 판단

**[결정]** 이 기능의 핵심은 “특수 이벤트가 보스 전투 데이터를 직접 바꾸는 것”이 아니라, **Run의 일반 보스 티어를 영속 상태로 전환하고 모든 encounter/settlement가 그 상태를 읽게 하는 것**이다.

따라서 구현의 단일 권위는 다음과 같다.

```text
Event YES
  -> canonical EMPOWER_BOSS
  -> ManualExplorationBossDomainLogic.EmpowerMainBoss
  -> environment.bossTier = EMPOWERED
  -> persistent HP ratio-preserving rescale
  -> carried gathering material x1
  -> world notification sequence

Later BOSS encounter
  -> standard catalog encounter
  -> ApplyEmpoweredBossTier
  -> ApplyPersistentBossHpToEncounter
  -> combat

Boss win
  -> empoweredBossDefeated = true
  -> empowered resource/drop rules
  -> existing SettlementLogic bossExpEmpowered
```

이 구조를 지키면 외형은 그대로 유지하면서 전투 난이도, 누적 HP, 이벤트 보상, 결산 경험치가 서로 다른 도메인에서 같은 `bossTier` 사실을 공유한다.
