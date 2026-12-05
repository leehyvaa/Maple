# 부록 08. 밸런스 상수 모음

> 관련 본문: `2.3 전투력 점수`, `4. 캐릭터 시스템`, `5. 육성`, `6. 던전 탐험 시스템`, `6.10 전투 시스템`

이 문서는 코드/설정 테이블에서 관리해야 하는 주요 상수 목록입니다. 실제 구현에서는 하드코딩보다 `balance_constants` 또는 서버 설정 파일로 관리하는 것을 권장합니다.

## 캐릭터/성장

| 키 | 값 | 설명 |
|----|----|------|
| `MAX_POTENTIAL` | 100 | 최대 잠재력 |
| `BASE_STAT_MIN` | 1 | 기본 스탯 최소값 |
| `BASE_STAT_MAX` | 25 | 기본 스탯 최종 상한 |
| `GENERATED_SINGLE_STAT_MAX` | 13 | 캐릭터 생성 시 단일 기본 스탯 상한 |
| `LEVEL_MAX` | 50 | 캐릭터 최대 레벨 (`LevelGrowthData` 최고 행). 승급 차수별 상한은 `PromotionProgressionData.levelCap` 10/20/30/40/50 |
| `PROMOTION_MAX` | 4 | 최대 승급 횟수 (1차~4차). 승급 1회당 레벨 상한 +10, 스킬 슬롯 +1 |
| `MAX_SKILL_SLOTS` | 5 | 최대 스킬 슬롯 수 (0차 1칸 → 4차 5칸) |
| `MAX_EQUIPPED_ACTIVE` | 3 | 최대 액티브 스킬 장착 가능 개수 = `activeAllowed` 슬롯 수 (1·3·5번) |
| `MAX_EQUIPPED_TOP` | 1 | 최대 궁극 스킬 장착 가능 개수 = `topAllowed` 슬롯 수 (5번) |
| `UNIQUE_SKILL_INITIAL_LEVEL` | 1 | 생성 시 고유 스킬 레벨 |
| `UNIQUE_SKILL_MAX_LEVEL` | 5 | 기존 호환 이름. 일반 고유스킬 최고 차수는 5차이며 표시 점수는 `SkillPowerScoreData`의 `UNIQUE_LEVEL` 행을 사용 (4차 승급 완료 시 5차 획득) |
| `INHERITED_SKILL_MAX_LEVEL` | 4 | 전승 스킬 최대 레벨. `SkillPowerScoreData`의 `INHERITED_LEVEL` 행 수 = `SkillGradeEconomyData`의 `retirementLegacyLevel` 최댓값(전설 4) |
| `INHERITED_SKILL_UNIQUE_LEVEL_DELTA` | -1 | 고유 스킬 전승 시 레벨 감소량 |
| `INHERITED_SKILL_REINHERIT_LEVEL_DELTA` | -1 | 전승 스킬 재전승 시 레벨 감소량 |
| `LEVELUP_STAT_GAIN` | 2 | 레벨업 시 기본 스탯 총 상승량 |
| `SECOND_STAT_SINGLE_PROB_CAP` | 45% | 두 번째 스탯 최종 단일 확률 상한 |

## 스킬 슬롯 해금과 슬롯 성격

`SkillSlotUnlockData`가 단독 소유합니다. 위 `MAX_EQUIPPED_ACTIVE` / `MAX_EQUIPPED_TOP`는 이 표의 `activeAllowed` / `topAllowed` 개수와 일치해야 하며, 불일치하면 카탈로그 로드가 `DE-DATA SKILL_GROWTH_RULE_INVALID`로 실패합니다.

| `minPromotion` | `slotCount` (= 슬롯 번호) | `activeAllowed` | `topAllowed` | 성격 |
|---:|---:|:---:|:---:|------|
| 0 | 1 | true | false | 액티브/패시브 겸용 |
| 1 | 2 | false | false | 패시브 전용 |
| 2 | 3 | true | false | 액티브/패시브 겸용 |
| 3 | 4 | false | false | 패시브 전용 |
| 4 | 5 | true | true | 공용 슬롯: 궁극(`ULTIMATE` 등급, 액티브/패시브 무관)은 여기만 허용, 추가 보유 고유·전승·일반~전설 액티브/패시브도 장착 |

## 두 번째 스탯 가중치

| 키 | 값 |
|----|---:|
| `GROWTH_MAIN_WEIGHT` | 2.0 |
| `GROWTH_SUB_WEIGHT` | 1.5 |
| `GROWTH_OTHER_WEIGHT` | 1.0 |

## 교관

| 키 | 값 |
|----|---:|
| `COACH_BONUS_STAT_NORMAL_RATE` | 10% |
| `COACH_BONUS_STAT_SKILLED_RATE` | 20% |
| `COACH_BONUS_STAT_MASTER_RATE` | 30% |
| `COACH_BONUS_STAT_LEGEND_RATE` | 40% |
| `COACH_BONUS_STAT_GAIN` | +1 |
| `inheritedBaseBp` 일반 교관 | 5.63% |
| `inheritedBaseBp` 숙련 교관 | 7.88% |
| `inheritedBaseBp` 명장 교관 | 11.25% |
| `inheritedBaseBp` 전설 교관 | 15.01% |
| `INHERITED_LEVEL2_FACTOR_BP` (Lv3 영웅 보정) | ×0.6667 |
| `INHERITED_LEVEL3_PLUS_FACTOR_BP` (Lv4 전설 보정) | ×0.3333 |
| `INHERITED_LEVEL2_THRESHOLD` / `INHERITED_LEVEL3_PLUS_THRESHOLD` | 3 / 4 |

## 스카우트 영입

| 키 | 값 |
|----|----|
| `SCOUT_BUILDING_MAX_LEVEL` | 10 |
| `SCOUT_SLOT_MAX` | 3 |
| `SCOUT_PREFERENCE_UNLOCK_LEVEL` | 7 |
| `SCOUT_ABILITY_MIN` | 34 |

슬롯·스카우트 시간·잠재력 구간 가중치·성장방침 선호는 레벨마다 다르며 `LifecycleFacilityData.csv`
(`scoutSlots`·`scoutDurationMs`·`weightLow/Mid/High/Rare`(합 1000)·`preferenceBoost`)가 소유합니다.

| 건물 레벨 | 슬롯 | 스카우트 시간 | 60~69 | 70~79 | 80~84 | 85~90 | 성장방침 선호(기본 100에 더하는 상대 가중치) |
|-----------|-----:|------|------:|------:|------:|------:|------:|
| Lv1 | 1 | 6시간 | 55.0% | 37.0% | 5.5% | 2.5% | — |
| Lv2 | 1 | 5시간 40분 | 53.1% | 38.1% | 6.1% | 2.7% | — |
| Lv3 | 1 | 5시간 20분 | 51.2% | 39.2% | 6.6% | 3.0% | — |
| Lv4 | 2 | 5시간 | 49.3% | 40.3% | 7.2% | 3.2% | — |
| Lv5 | 2 | 4시간 50분 | 47.5% | 41.4% | 7.7% | 3.4% | — |
| Lv6 | 2 | 4시간 40분 | 45.5% | 42.6% | 8.3% | 3.6% | — |
| Lv7 | 3 | 4시간 30분 | 43.7% | 43.7% | 8.8% | 3.8% | +20 |
| Lv8 | 3 | 4시간 20분 | 41.8% | 44.8% | 9.4% | 4.0% | +25 |
| Lv9 | 3 | 4시간 10분 | 39.9% | 45.9% | 9.9% | 4.3% | +30 |
| Lv10 | 3 | 4시간 | 38.0% | 47.0% | 10.5% | 4.5% | +35 |
## 스킬/장비

| 키 | 값 |
|----|---:|
| `SLOT_SKILL_MAX` | 5 |
| `ACTIVE_SKILL_MAX` | 3 |
| `TOP_GRADE_SLOT_SKILL_MAX` | 1 |
| `EQUIPMENT_SLOT_COUNT` | 3 |
| `EQUIPMENT_LEVEL_MAX` | 10 |
| `FINAL_DAMAGE_REDUCTION_CAP` | 80% |
| `MAGIC_ENGRAVING_PER_EQUIPMENT` | 3 |
| `EQUIPMENT_SOCKET_COUNT` | 3 |
| 최대 HP | `HP_BASE` 120 + VIT×15 + STR×3 (`CombatFormulaLogic.ComputeMaxHp`, 아래 전투 표) |
| `PRACTICAL_STAT_CAP` | 80 |
| `ENGRAVING_TIER_COUNT` | 9 |
| `ELEMENT_TYPES` | 화염/얼음/바람/땅 |
| `WEAPON_ELEMENT_DEFAULT` | 무속성 |
| `WEAPON_ELEMENT_RATIO_NORMAL` | 30% |
| `WEAPON_ELEMENT_RATIO_SPECIALIZED` | 50% |
| `ELEMENT_SPECIALIZED_SKILL_RATIO` | 50% |
| `MONSTER_ELEMENT_ATTACK_RATIO_DEFAULT` | 0% |
| `MONSTER_ELEMENT_ATTACK_RATIO_THEME` | 50% |
| `ELEMENT_DEFENSE_NEUTRAL_MULTIPLIER` | 1.0 |
| `ELEMENT_DEFENSE_RESIST_MULTIPLIER` | 0.5 |
| `ELEMENT_DEFENSE_WEAK_MULTIPLIER` | 2.0 |
| `ELEMENT_DEFENSE_IMMUNE_FIXED_DAMAGE` | 1 |
| `ELEMENT_RESIST_EQUIPMENT_CAP` | 없음 |
| `ELEMENT_RESIST_FINAL_CAP` | 90% |
| `ELEMENT_RESIST_ALL_EQUIPMENT_ALLOWED` | false |
| `ELEMENT_RESIST_SINGLE_LV1_3` | +8~15% |
| `ELEMENT_RESIST_SINGLE_LV4_6` | +15~25% |
| `ELEMENT_RESIST_SINGLE_LV7_9` | +25~40% |
| `ELEMENT_RESIST_SINGLE_LV10` | +40~50% |
| `ELEMENT_RESIST_VALUE_POLICY` | 물리/마법 피해 감소보다 높은 수치, 속성 피해 부분에만 적용 |
| `ACCESSORY_ELEMENT_RESIST_ROLE` | 소량 저항/특화 |
| `MASTERY_MAX_LEVEL` | 10 |
| `MASTERY_STONE_EXP` | 100 |
| `MASTERY_RUN_SLOT_EXP` | 40 (탐험 정산 1회당 슬롯마다, 분할 없음, 경험치 보존율 적용) |
| `MASTERY_SWAP_REFUND_BP` | 5000 (50%) |
| `숙련도 Lv1→Lv10 총비용` | 6,110 exp (숙련의 돌로는 올림해 62개) |
| `숙련도 Lv7 도달 탐험 횟수` | 정상 탈출 약 48회 (Lv1→Lv7 1,910 exp ÷ 40) |
| `숙련도 Lv10 powerBp / sensitiveBp` | 13600 (+36%) / 10900 (+9%) |
| 숙련의 돌 원정대 토큰 상점가 | 원정대 토큰 300 / 1개 (`SUPPLY_MASTERY_STONE`) |
| 숙련의 돌 캐시 상점가 | 차원 결정 3 / 10개 (`CASH_MASTERY_STONE`) |
| 혼돈 마법각인 주문서 캐시 상점가 | 차원 결정 2 / 1개 (`CASH_ENGRAVING_CHAOS`) |
| 마법각인 정제석 캐시 상점가 | 차원 결정 1 / 1개 (`CASH_ENGRAVING_REFINE`) |
| `ENGRAVING_INHERIT_GOLD_COST` | 10,000 메소 / 장비 1회 계승 (2026-10-22 영혼석 도입으로 계승 종료, 값만 보존) |
| 빈 영혼석 제작 (`SoulStoneRecipeData`) | 색마다 50,000 메소 + 하급 광석 30 + 상급 광석 20 + 희귀 자원 5 |
| `SOUL_STONE_CAPACITY` / `SOUL_STONE_CRAFT_MAX_QUANTITY` | 계정당 영혼석 60개 / 1회 제작 최대 5개 |
| `CASH_STARTER_WEAPON` | 유료 차원결정 60개(임시·확정 대기) / Lv.7 무기 1개 선택, 차원결정 지급 없음, 계정당 평생 1회, 현재 판매 중지·목록 숨김 |
| `ENGRAVING_REFINE_GOLD_COST` | 10,000메소 (정제석 기본 재설정 비용) |
| `ENGRAVING_PROTECTED_REFINE_GOLD_COST` | 총 50,000메소 (정제석 보호 재설정 비용, 기본 비용 포함) |

숙련도 4개 키는 `SkillSystemRuleData`, 레벨별 곡선(`requiredExp`/`powerBp`/`sensitiveBp`)은
`SkillMasteryRuleData`가 소유합니다 — [부록 13 §1.2.1](13_Skill_Equipment_Master_Data.md#121-슬롯-스킬-숙련도-lv110) 참조.
상점가는 `ShopProductData`가 소유합니다. 관측된 환산비(원정대 토큰 60 = 차원 결정 1)에 캐시 묶음
20% 할인을 적용한 값이고, 두 행 모두 `grantKind=ITEM`·`grantItemId=mastery_stone`입니다.

## 전투

| 키 | 값 |
|----|---:|
| `HP_BASE` | 120 (`CombatFormulaData`) |
| `SNAPSHOT_HP_VIT_MULTIPLIER` | 15 (`CombatRuntimeRuleData`) |
| `SNAPSHOT_HP_STR_MULTIPLIER` | 3 (`CombatRuntimeRuleData`) |
| `ATTACK_PER_MAIN_STAT` | 3 |
| `HEAL_PER_INT` | 3 |
| `RANDOM_DAMAGE_MIN` | 0.9 |
| `RANDOM_DAMAGE_MAX` | 1.1 |
| `CRITICAL_DAMAGE_MULTIPLIER` | 1.50 |
| `AGI_EVASION_PER_POINT` | 0.4% |
| `AGI_EVASION_CAP` | 15% |
| `FINAL_EVASION_CAP` | 30% |
| `DEFAULT_AMBUSH_BONUS` | +15% |
| `FOREST_AMBUSH_BONUS` | +30% |
| `TACTICAL_AMBUSH_HP_HEAL_BP` | 500 bp (5%) |
| `TACTICAL_AMBUSH_SENSE_FLAT` | 감지 +10 (현재 노드 한정·중첩 불가, 2026-10-25부터 다른 탐험대와의 비교에만) |
| `TACTICAL_RECON_SENSE_FLAT` | 위험 해골 판정 감지 +10 (정찰한 노드에 있는 동안, 2026-10-25) |
| `TACTICAL_GEAR_SLOT_COUNT` | 3 (전술장비 휴대 칸, 종류 중복 불가, 2026-10-22) |
| `TACTICAL_GEAR_STACK_MAX` / `TACTICAL_GEAR_CRAFT_MAX_QUANTITY` | 보유 99 / 1회 제작 10 |
| `TACTICAL_TRAP_DAMAGE_FLOOR_BP` / `TACTICAL_TRAP_AGI_REDUCTION_BP_PER_POINT` / `TACTICAL_TRAP_HP_FLOOR_BP` | 함정 피해 하한 20% / 평균 민첩 1당 −0.75% / 대원 HP 하한 1% |
| `TACTICAL_AUTO_HEAL_AVG_HP_BP` / `TACTICAL_AUTO_FORECAST_WINDOW_TICKS` | 자동 힐: 생존 평균 HP 40% 이하 + 최근 60틱 피해 속도로 패배 예상 |
| `TACTICAL_AUTO_SMOKE_DEAD_MEMBERS` / `TACTICAL_AUTO_SMOKE_ENEMY_HP_BP` | 자동 연막: 2명 이상 쓰러짐 + 적 HP 25% 이상 |
| `TACTICAL_AUTO_SCOUT_AVG_HP_BP` / `TACTICAL_AUTO_TRAP_MIN_LINKS` | 자동 정찰: 던전 안 평균 HP 50% 이하 / 자동 함정: 연결 3개 이상 갈림길 |
| 전술장비 등급 효과 (`TacticalGearData`) | 힐 30/40/50%, 연막 직전 노드/무료 이동 1/2회, 정찰 반경 2/2+함정/3, 함정 30/40/50% |
| `REMOVE_TRACE` | (2026-10-25 폐지) 흔적 지우며 이동으로 대체: 그 이동의 흔적을 남기지 않음 |
| `TRACE_BASE_TICKS` | 30틱 |
| `TRACE_MIN_TICKS` | 20틱 (테마 보정 전) |
| `EXHAUSTED_TRACE_BONUS_TICKS` | +10틱 |
| `TRACE_RECENT_TICKS` | 20틱 이하 선명, 21틱 이상 흐릿 |
| `TRACE_LEGACY_TURN_TICKS` | 기존 행동·테마·스킬 선언 1단위 = 10틱 |
| `WATCH_MAGIC_DAMAGE_REDUCTION` | 5% |
| `STATUS_EFFECT_TYPES` | 기절/마나봉인/약화/취약/둔화 |
| `STATUS_DEFENSE_MODE` | 지속시간 감소 |
| `STATUS_DURATION_REDUCTION_CAP` | 80% |
| `WEAKEN_DEFAULT` | 주는 피해 -15% |
| `VULNERABLE_DEFAULT` | 받는 피해 +15% |
| `SLOW_DEFAULT` | 이동속도·평타속도 -20% |
| `STUN_DEFAULT` | 1.0초 |
| `MANA_SEAL_DEFAULT` | 3.0초 |
| `SHIELD_CAP` | 대상 최대 HP의 40% |
| 배치 전투 공간 | 56칸 육각 보드; 미장착 1칸 + 장비 `rangeBonusCells` |
| `COMBAT_FIXED_STEP_HZ` | 20 Hz |
| `COMBAT_FIXED_STEP_SEC` | 0.05초 |
| `COMBAT_BASE_MOVE_SPEED` | 2.5 unit/sec |
| `COMBAT_ALLY_ANCHOR_X` | 2.0 |
| `COMBAT_ENEMY_ANCHOR_X` | 16.0 |
| `BASIC_ATTACK_WINDUP_SEC` | 0.25초 |
| `ACTIVE_SKILL_DEFAULT_CAST_SEC` | 0.35초 |
| `ACTIVE_SKILL_DEFAULT_RECOVERY_SEC` | 0.20초 |
| `PHYSICAL_PROJECTILE_SPEED` | 12.0 unit/sec |
| `MAGIC_PROJECTILE_SPEED` | 10.0 unit/sec |
| `NORMAL_COMBAT_TIMEOUT_SEC` | 90초 |
| `BOSS_COMBAT_TIMEOUT_SEC` | 180초 |
| `SAME_LEVEL_WEAPON_DPS_VARIANCE_MAX` | 15% |

## 보스전

| 키 | 값 |
|----|---:|
| `BOSS_COMBAT_TICKS` | 10 |
| `BOSS_MAX_PARTIES` | 3 |
| `BOSS_DAMAGE_CONTRIBUTION_WEIGHT` | 40% |
| `BOSS_TANK_CONTRIBUTION_WEIGHT` | 30% |
| `BOSS_HEAL_CONTRIBUTION_WEIGHT` | 30% |
| `BOSS_REWARD_MIN_CONTRIBUTION` | 10% |
| `BOSS_FAIL_RESOURCE_KEEP_RATE` | 30% |
| `BOSS_ZERO_CATEGORY_POLICY` | 합계 0 카테고리 제거 후 비례 재분배 |

## 던전/소대

| 키 | 값 |
|----|---:|
| `PARTY_SIZE_BASIC` | 3 |
| `DUNGEON_TOTAL_TEAMS_BY_GRAPH` | 13노드 4 / 18노드 6 / 21노드 8 |
| `DUNGEON_ENEMY_TEAMS_BY_GRAPH` | 3 / 5 / 7 |
| `ASYNC_USER_TEAM_MAX` | 경쟁 자리 중 최대 4 |
| `GENERATED_TEAM_FILL` | 총 경쟁 자리 - 사용 가능한 공개 사용자 snapshot 수 |
| `NORMAL_NODE_OVERFLOW_SUPPLY_COST` | 5 |
| `RETREAT_SUCCESS_EXTRA_SUPPLY_COST` | 5 |

| 던전 등급 | 권장 소대 전투력 | 기본 폐쇄 틱 | 자동 탐험 현실 시간 대기 |
|-----------|-----------------:|---------------:|----------------------:|
| 하급 | 1,500~2,600 | 300틱 | 없음 |
| 중급 | 2,600~4,300 | 330틱 | 없음 |
| 상급 | 4,300~6,200 | 360틱 | 없음 |
| 최상급 | 6,200~8,500 | 390틱 | 없음 |

## 탐험 스탯 판정

### 이벤트 노드 선택지

| 키 | 값 |
|----|---:|
| `EVENT_CHECK_BASE_BP` | 2000 (최소 20%) |
| `EVENT_CHECK_RECOMMENDED_BP` | 7000 (권장 스탯에서 70%) |
| `EVENT_CHECK_SOFT_CAP_BP` | 8000 (80%부터 증가폭 감소) |
| `EVENT_CHECK_CEILING_BP` | 9500 (도달하지 않는 점근 상한; 최대 표시 94.99%) |

던전 등급·선택지 난이도·테마를 반영한 권장치에 대한 스탯 비율로 계산합니다. 아래 공통 판정은 함정·장애물·자동 미니게임에 계속 적용합니다.

### 공통 판정

| 키 | 값 |
|----|---:|
| `EXPLORATION_CHECK_BASE_SUCCESS` | 60% |
| `EXPLORATION_CHECK_STAT_DIFF_RATE` | 스탯 차이 1당 4%p |
| `EXPLORATION_CHECK_MIN_SUCCESS` | 10% |
| `EXPLORATION_CHECK_MAX_SUCCESS` | 95% |
| `EXPLORATION_MAJOR_FAIL_NORMAL_ROLL` | 100 |
| `EXPLORATION_MAJOR_FAIL_SPECIAL_ROLL_MIN` | 98 |
| `EXPLORATION_MAJOR_FAIL_REQUIRES_FAILURE` | true |
| `RUINS_REQUIRED_STAT_RATE_MOD` | +15% |
| `REQUIRED_STAT_LOW_DUNGEON` | 10 |
| `REQUIRED_STAT_MID_DUNGEON` | 15 |
| `REQUIRED_STAT_HIGH_DUNGEON` | 20 |
| `REQUIRED_STAT_TOP_DUNGEON` | 25 |
| `NODE_DIFFICULTY_EASY_MOD` | -2 |
| `NODE_DIFFICULTY_NORMAL_MOD` | 0 |
| `NODE_DIFFICULTY_HARD_MOD` | +3 |
| `NODE_DIFFICULTY_SPECIAL_MOD` | +5 |

### 기동력

| 키 | 값 |
|----|---:|
| `ACTION_GAUGE_THRESHOLD` | 100 |
| `MOBILITY_AVERAGE_DIVISOR` | 3 |
| `MOBILITY_BASE_MIN` | 8 |
| `MOBILITY_BASE_MAX` | 20 |
| `MOBILITY_AGILITY_STEP` | 평균 민첩 5당 +2 |
| `MOBILITY_FINAL_MIN` | 1 |
| `MOBILITY_FINAL_MAX` | 25 |

### 행동 지연 (Action Delay)

| 키 | 값 |
|----|---:|
| `MANUAL_MONSTER_ACTION_DELAY_TICKS` | 10틱 (사냥 후 획득/정비 지연) |
| `MANUAL_RESOURCE_ACTION_DELAY_TICKS` | 10틱 (채집/채광 후 정비 지연) |
| `MANUAL_RIVAL_COMBAT_ACTION_DELAY_TICKS` | 10틱 (승자 전열 정비/약탈 수습 지연) |
| 이벤트 노드 행동 지연 (데이터 키 없음) | 0틱 (`ManualExplorationPartyDomainLogic.GetNodeFunctionActionDelayTicks`가 몬스터·채집·라이벌 외에는 0을 반환. 이벤트 행동 비용은 별도 키 `MANUAL_EVENT_ACTION_GAUGE_UNIT`=100) |

### 운/보상

| 키 | 값 |
|----|---:|
| `PARTY_LUCK_BASELINE` | 3 |
| `LUCK_BONUS_PER_POINT` | 0.75% |
| `LUCK_BONUS_MAX` | 75% |
| `LUCK_MAX_ADDED_RATE_PP` | 15%p |
| `EXTRA_RESOURCE_RATE_PER_LUCK` | 0.5% |
| `EXTRA_RESOURCE_RATE_MAX` | 50% |
| `LUCK_APPLICATIONS_PER_REWARD_FLOW` | 1회 |

### 감각/미니게임

| 키 | 값 |
|----|---:|
| `MINIGAME_SENSE_NORMALIZE_DIVISOR` | 3 |
| `MINIGAME_SENSE_MOD_PER_STAT` | 2%p |
| `MINIGAME_SENSE_MOD_MIN` | -20%p |
| `MINIGAME_SENSE_MOD_MAX` | +20%p |
| `TRAP_DETECTION_ROLLS_PER_PARTY_TARGET` | 1회 |

### 힘/채광

| 키 | 값 |
|----|---:|
| `MINING_EFFICIENCY_PER_STAT_DIFF` | 3% |
| `MINING_EFFICIENCY_MIN` | 70% |
| `MINING_EFFICIENCY_MAX` | 150% |

### 체력/부상

| 키 | 값 |
|----|---:|
| `INJURY_RESIST_VITALITY_BASELINE` | 10 |
| `INJURY_RESIST_PER_VITALITY` | 2% |
| `INJURY_RESIST_FROM_VITALITY_MAX` | 40% |
| `INJURY_RESIST_FINAL_MAX` | 60% |
| `INJURY_RATE_TRAP_MAJOR_FAIL` | 15% |
| `INJURY_RATE_PARTY_COMBAT_DEFEAT` | 50% |
| `INJURY_RATE_EMERGENCY_ESCAPE` | 30% |
| `INJURY_RATE_SUPPLY_RETIRE` | 40% |
| `INJURY_RATE_BOSS_FAIL` | 50% |
| `INJURY_RATE_TIMEOUT` | 50% |
| `SUPPLY_DEPLETION_2_INJURY_RATE_MOD` | +10%p |

### 부상 심각도

| 원인 | 경상 | 중상 |
|------|-----:|-----:|
| 함정/미니게임 큰 실패 | 90% | 10% |
| 일반 몬스터·라이벌 패배 | 70% | 30% |
| 비상 탈출 | 100% | 0% |
| 보급 고갈 | 100% | 0% |
| 보스·히든·차원 보스 패배 | 30% | 70% |
| 던전 폐쇄 | 40% | 60% |

신규 v3 전투 패배에서 정상 대원의 무저항 최종 분포는 일반 몬스터·라이벌 패배가 경상 35%·중상 15%·무부상 50%, 보스·히든·차원 보스 패배가 경상 15%·중상 35%·무부상 50%다. 위 심각도 표는 부상 발생 조건부 비율이다. VIT·LUK·장비 저항으로 전체 부상 확률을 줄이며 경상 대원의 확정 중상에는 저항을 적용하지 않는다. 기존 v1/v2 세션은 저장된 규칙을 유지한다. 경상은 던전 밖으로 나오는 정산에서 자연 회복한다.

## 수동·자동 탐험 에너지 / 행동 단위 자동 탐험

소유: `PlayerResourceRuleData.csv` · `ResourceEconomyCatalogLogic`

| 키 | 값 |
|----|---:|
| `ENERGY_MAX` | 100 (자연회복 상한; 레벨업 지급분은 초과 보유 가능) |
| `ENERGY_RECHARGE_INTERVAL_MS` | 360000 (6분당 +1) |
| `ENERGY_COST_PER_EXPEDITION` | 10 (STANDARD 수동·자동 시작 시 소비) |
| `PRACTICE_RUN_PERSISTENT_REWARD_RATE` | 0% (PRACTICE는 에너지 미소비) |

- STANDARD 자동 탐험 시작 시 에너지 10을 소비하고 `RUNNING` 작업을 시작한다. 서버가 일반 행동과 전투 결과를 메모리(Ephemeral RAM)에 반영한 뒤 클라이언트에 표시하며 진행 자체는 저장하지 않는다. 미확인 전투가 있으면 재생 확인을 기다린다. 탐험이 끝나면 전투 확인 후 계정 보상을 정산하고(영속화는 10분 주기·퇴장 저장) 탐험 선택(`OPEN_DUNGEON_EXPEDITION`)으로 복귀한다. 예약 완료 시각이나 오프라인 누적 진행은 없다. 수동 전환은 같은 탐험을 저장해 인계하므로 에너지를 다시 소비하지 않으며, 신규 live 작업은 자동 취소 환불을 허용하지 않는다.

## 보급품

| 키 | 값 |
|----|---:|
| `SUPPLY_START` | 100 |
| `SUPPLY_MAX` | 100 |
| `MOVE_COST_NORMAL` | 10 |
| `REST_NODE_SUPPLY_GAIN` | 40 |
| `SUPPLY_DEPLETION_RETIRE_COUNT` | 4 |
| `SUPPLY_RETIRE_RESOURCE_KEEP_RATE` | 30% |
| `MANUAL_ESCAPE_RETAINED_REWARD_BP` | 10000 (경험치·선택된 10종류 전량) |
| `MANUAL_BAG_SLOT_LIMIT` | 12칸 (`ExplorationNumericRuleData`, 2026-10-22 이후 시작한 탐험의 탐험가방 최대 종류 수. 넘치면 노드 전리품) |
| `ABANDON_RUN_RESOURCE_KEEP_RATE` | 0% |
| `SUPPLY_DEPLETION_1_COMBAT_MOD` | -10% |
| `SUPPLY_DEPLETION_2_COMBAT_MOD` | -20% |
| `SUPPLY_DEPLETION_3_COMBAT_MOD` | -30% |
| `MANUAL_TACTICAL_ACTION_SUPPLY_COST` | 4 (매복하기·정찰하기 1회, 흔적 지우며 이동 1회의 추가분. 2026-10-25 `WAIT` 폐지) |
| `HEALING_POTION_CARRY_MAX` | 5 (수동 탐험 출발 시 힐링 포션 등급마다 반입 상한, 2026-10-24) |
| `RIVAL_HEALING_POTION_COUNT` | 2 (AI 라이벌이 비리그 탐험 시작 때 받는 던전 등급 힐링 포션 수, 2026-10-24) |
| `MANUAL_RIVAL_WIN_SUPPLY_GAIN` | 50 (다른 탐험대에 승리, 최대 보급에서 멈춤, 2026-10-20부터 시작한 탐험) |
| `MANUAL_RIVAL_LOSS_SUPPLY_LOSS` | 20 (다른 탐험대에 패배, 0에서 멈춤, 2026-10-20부터 시작한 탐험) |

## 지형 보급품 소모

| 키 | 값 |
|----|---:|
| `MOVE_COST_SAFE` | 8 |
| `MOVE_COST_NORMAL_NODE` | 10 |
| `MOVE_COST_ROUGH` | 12 |
| `MOVE_COST_CANYON` | 13 |
| `MOVE_COST_GLACIER` | 12 |
| `MOVE_COST_DESERT` | 14 |
| `MOVE_COST_CLOSURE_UNSTABLE` | 15 |

## 체력 기반 보급품 보정

| 조건 | 보정률 |
|------|-------:|
| 평균 체력 1~14 | 100% |
| 평균 체력 15~19 | 90% |
| 평균 체력 20~24 | 80% |
| 평균 체력 25 이상 | 70% |

## 탈출/폐쇄/차원 침략

차원 침략 수치는 ExplorationNumericRuleData가 소유합니다: INVASION_CHANCE_BP=0(출시 검증 전 비활성, 설계값 500=탐험당 5%), INVASION_TRIGGER_TICK_RANGE=20, INVASION_EROSION_INTERVAL_TICKS=40, INVASION_MONSTER_STAT_BP=15000, INVASION_ELITE_CHANCE_BP=2000, INVASION_FRAGMENT_EXCHANGE_COST=100. 자연 확산은 40틱마다 인접 노드 1칸이며 보스가 밟은 곳은 즉시 침식됩니다. 침략 시작 시 일반 보스는 처치 보상 없이 사라지고 중앙 탈출 포트가 열립니다. 휴식 포트 개방 시각은 360/420/480/540틱을 유지합니다. MonsterDropData는 침략 몬스터 5%·파편 3/5/10/15개, 보스 차원 결정 1개 확정을 소유합니다. 보스 처치 후에도 침식은 지속됩니다.

| 키 | 값 |
|----|---:|
| `REST_PORT_OPEN_TICK_LOW` | 180 |
| `REST_PORT_OPEN_TICK_MID` | 210 |
| `REST_PORT_OPEN_TICK_HIGH` | 240 |
| `REST_PORT_OPEN_TICK_TOP` | 270 |
| `MANUAL_ESCAPE_RETAINED_REWARD_BP` | 10000 (경험치·선택된 10종류 전량) |
| `TIMEOUT_RESOURCE_KEEP_RATE` | 30% |
| `SUPPLY_RETIRE_RESOURCE_KEEP_RATE` | 30% |
| `CLOSURE_WARNING_TICKS_BEFORE` | 80 |
| `CLOSURE_UNSTABLE_TICKS_BEFORE` | 40 |
| `CLOSURE_UNSTABLE_SUPPLY_INCREASE` | +50% |

## 차원 침략자 및 몬스터 팩 밸런스

| 키 | 값 | 설명 |
|----|---:|------|
| `DUNGEON_NORMAL_MONSTER_COUNT_MIN` | 3 | 평상시 일반 몬스터 노드 최소 등장 개체 수 |
| `DUNGEON_NORMAL_MONSTER_COUNT_MAX` | 4 | 평상시 일반 몬스터 노드 최대 등장 개체 수 (단일 종 팩) |
| `DUNGEON_ELITE_MINION_COUNT_MIN` | 0 | 평상시 정예 노드 최소 일반 부하 수 (2026-09-28 부하 폐지) |
| `DUNGEON_ELITE_MINION_COUNT_MAX` | 0 | 평상시 정예 노드 최대 일반 부하 수 |
| `DUNGEON_ELITE_COUNT_MIN` | 2 | 정예 노드 최소 정예 수 (2026-09-28 정예 2마리 고정) |
| `DUNGEON_ELITE_COUNT_MAX` | 2 | 정예 노드 최대 정예 수 |
| `DUNGEON_ELITE_ENTRY_DAMAGE_DONE_BP` | 5000 | 침략 정예의 주는 피해 ×0.5. 평상시 정예는 던전별 JSON을 사용 |
| `DUNGEON_ELITE_ENTRY_DAMAGE_TAKEN_BP` | 15000 | 침략 정예의 받는 피해 ×1.5. 평상시 정예는 10000(중립) |
| `DUNGEON_ELITE_ENTRY_DAMAGE_DONE_BP_JSON` | 던전별 BP | 평상시 정예 2기 상대 평균 HP 손실 65% 목표. 1..50000, 10000이 중립이며 미등록 던전도 중립 |
| `DUNGEON_ELITE_DEBUFF_BP_JSON` | `{}` | 이전 HP·공격·마법 약화 키는 호환용 빈 행만 유지하며 생성 경로에서 사용하지 않음 |
| `HIDDEN_BOSS_DUNGEON_SCALE_BP_JSON` | 던전별 JSON | 히든 보스 HP·공격·마법 던전별 배율 bp(1~50000). 공용 히든 등급 약화 뒤에 곱함. 실제 스킬을 포함해 HP·공격·마법 ×1.5인 일반 보스와 비교한 남은 HP 비율 차이를 0에 가깝게 맞춤 |
| `DIMENSIONAL_BOSS_DUNGEON_SCALE_BP_JSON` | 던전별 JSON | 차원 보스 던전별 배율 bp(1~50000). 공용 차원 규칙 뒤에 곱함. HP·공격·마법 ×2인 일반 보스와 같은 방식으로 비교 |
| `BOSS_PHASE_TWO_HP_BP` | 5000 | 일반 보스 2페이즈 시작 HP 비율. 런 추가 스킬은 이 이하에서만 사용 |
| `DIMENSIONAL_BOSS_HP_BP` | 25000 | 차원 침략자 HP 배율 (250%) |
| `DIMENSIONAL_BOSS_ATTACK_BP` | 16000 | 차원 침략자 물리 공격력 배율 (160%) |
| `DIMENSIONAL_BOSS_MAGIC_BP` | 16000 | 차원 침략자 마법 공격력 배율 (160%) |
| `DIMENSIONAL_BOSS_DEFENSE_FLAT` | 12 | 차원 침략자 방어력 고정 추가 |
| `DIMENSIONAL_BOSS_RESIST_FLAT` | 12 | 차원 침략자 일반 마법 방어력(`resist`) 고정 추가. 4속성 저항과 별개 |
| `DIMENSIONAL_BOSS_PHYSICAL_REDUCTION_BONUS_BP` | 1200 | 차원 침략자 물리 피해감소 추가 (+12%p) |
| `DIMENSIONAL_BOSS_MAGIC_REDUCTION_BONUS_BP` | 1200 | 차원 침략자 마법 피해감소 추가 (+12%p) |
| `DIMENSIONAL_BOSS_PHYSICAL_PENETRATION_BP` | 1000 | 차원 침략자 물리 관통 (+10%p) |
| `DIMENSIONAL_BOSS_MAGIC_PENETRATION_BP` | 1000 | 차원 침략자 마법 관통 (+10%p) |
| `DIMENSIONAL_BOSS_DODGE_MAX_BP` | 3500 | 차원 침략자 최대 회피 상한 (35%) |
| `DIMENSIONAL_BOSS_DODGE_BONUS_BP` | 500 | 차원 침략자 회피 보너스 (+5%p) |
| `DIMENSIONAL_BOSS_PATTERN_COOLDOWN_BP` | 8000 | 차원 침략자 패턴 쿨다운 배율 (80%) |

## 던전 테마

| 키 | 값 |
|----|----|
| `FOREST_TRACE_DURATION_BONUS` | +10틱 |
| `VOLCANO_HP_DAMAGE_PER_ACTION` | 최대 HP 3% |
| `VOLCANO_REST_RECOVERY_RATE` | 25% |
| `RUINS_MECHANIC_DIFFICULTY_MOD` | +15% |
| `RUINS_FAIL_REWARD_QUALITY_MOD` | -10% |
| `GLACIER_MOBILITY_GAIN_MOD` | -20% |
| `CANYON_POST_COMBAT_SUPPLY_COST` | +5 |
| `CANYON_FIRE_SKILL_MOD` | 0% |
| `CANYON_ELEMENT_SKILL_MOD` | 0% |
## 구현 데이터 버전

| 키 | 값 | 설명 |
|----|----|------|
| `BALANCE_VERSION` | `BALANCE_0.2.0` | 구현 피드백 반영 첫 playable 기준 |
| `MASTER_DATA_SCHEMA_VERSION` | `1.1.0` | 외부 풀 분리 및 런타임 계약 반영 |
| `RUNTIME_CONTRACT_VERSION` | `RUNTIME_CONTRACT_1.0.0` | 부록 17 전투·수동 진행 계약 |

실제 표 데이터는 부록 12~15를 기준으로 하며, 탐험 스냅샷에는 사용한 밸런스·마스터 버전을 저장합니다.

---
## 구현 밸런스 검증 목표와 조정 순서

### 최초 테스트 합격 기준

`BalanceTargetData.csv`는 목표 정의이며 실측 결과가 아니다. `ContentValidatorLogic:ValidateBalanceTargets()`는 행의 범위·중복·필수값만 검사한다. `hardGate=true`도 해당 목표를 실제 달성했다는 의미가 아니다. 아래 확률·성장·경제 목표는 현재 전투·부상·무료 치료 규칙으로 시나리오를 실행해 별도로 검증해야 한다.

2026-09-28 획득 시간 목표 6행(`hardGate=false`, 측정 전 초안): `TOP_LEVEL10_EQUIPMENT_DAYS` 21~35일, `FIRST_LEGENDARY_SKILL_RUNS` 40~90회, `FIRST_ULTIMATE_SKILL_RUNS` 120~250회, `PROMOTION2_DAYS` 5~10일, `PROMOTION3_DAYS` 14~24일, `PROMOTION4_DAYS` 30~50일. 시뮬레이터(`good_player_model.py`)는 보스 전용 승급 정수(`BOSS_ESSENCE_DROP`×`bossEssenceItemsJson`)와 스킬석 테마 배율을 반영한다.

`DAILY_NORMAL_REWARD_RUNS`는 기존 식별자를 유지하되, 의미를 **자연 회복 에너지의 하루 탐험 환산량**으로 정리한다. 86,400,000ms / 360,000ms / 10 = 24회분이며 실제 완료 횟수·일일 제한·평균 유저 행동 목표가 아니다. 자연 회복 상한 도달로 버려지는 회복량, 시작 보유 에너지, 레벨업 지급은 별도 계산한다.

| 항목 | 목표 범위 | 범위 밖일 때 우선 조정 |
| --- | --- | --- |
| 시작 소대 하급 정상 종료율(참고 합계) | 75~85% | 이 값만으로 원인을 판단하거나 수치를 조정하지 않음 |
| 안전 AI 종료 경로 분해 | 정식 포트/비상/중앙 게이트/보스 직접/리타이어 각각 집계 | 이 분해 지표로 몬스터 공격력 → 파밍 위험 → AI 탈출 점수 순 조정 |
| 시작 소대 첫 탐험 후 평균 레벨 | Lv2.5~3.2 | 하급 평균 자원량 또는 Lv1~3 XP |
| 0승급 Lv10 도달 | 하급 보스 포함 9~12회 | 기본 XP 곡선 마지막 3구간 |
| 하급 보스 Lv1 시작 소대 승률 | 10~25% | 보스 HP/패턴. 첫 탐험 보스 강행 방지 |
| 하급 보스 Lv4~5 적정 장비 승률 | 55~70% | 보스 HP와 광역 계수 |
| 안전 탈출 AI 리타이어율 | 5~12% | 강제 생존 임계값/경로 비용 |
| 보스 사냥 AI 보스 도달률 | 45~65% | 보스 점수/근접 기준 |
| 외곽 파밍 AI 보스 진입률 | 5% 이하 | 중심·보스 페널티 |
| 경상 발생률/성공 탐험 | 기존 목표 캐릭터당 3~8%, 현행 재검증 필요 | 던전 내 발생과 정산 후 잔존을 구분. 정산 후 경상 잔존은 0% |
| 중상 발생률/성공 탐험 | 기존 목표 캐릭터당 0.5~2%, 현행 재검증 필요 | v3 패배·경상 악화 규칙과 성공 탐험 표본 조건으로 검증 |
| 7일 주요 재화 순저축률 | 8~20% | 비용보다 먼저 과다 드롭 원인 확인 |
| 수동 탐험 평균 보상 우위 | 자동 대비 5~15% | 미니게임 배율·위험 선택 보상 |
| 같은 레벨 무속성 무기 30초 평타 DPS 편차 | 15% 이하 | 무기 기본 공격력 우선 조정 |
| 자연 회복 기준 정상 보상 공급 | 수동·자동 합계 하루 24회분 | 에너지 240/일, 탐험당 10; 회복 상한 손실 제외 |


### 조정 금지 원칙

레벨업 무작위 몬스터 스킬 습득을 제거하여 `FIRST_GENERAL_SKILL_LEVEL`·`LIFETIME_GENERAL_SKILL_OFFERS`는 현행 합격 기준에서 제외한다(2026-10-13). `BalanceTargetData`의 기존 식별자·과거 범위는 보존하고 `hardGate=false`·`adjustmentPriority=RETIRED_RANDOM_LEVELUP_SKILL`로 퇴역을 표시한다. 전승 확률·스킬석 드롭·승급 고유스킬 목표는 이 변경으로 조정하지 않는다.

- 매칭 전투력을 실제 승률 공식으로 사용하지 않습니다.
- 자동 탐험만 별도 간이 전투식을 만들지 않습니다.
- 경제가 부족하다고 레벨업에 추가 재화 비용을 붙이지 않습니다.
- 궁극 스킬 확률을 올리는 대신 전설 스킬과 장비·교관 조합이 충분히 경쟁력 있게 유지되어야 합니다.
- 손실률이 높을 때 정상 탈출 보너스를 새로 추가하지 말고, AI 판단·맵 경로·보급·몬스터 난이도를 먼저 조정합니다.
- 장비에 모든 속성 저항을 추가하지 않습니다.

### 설정 키 추가 목록

```text
BASE_LEVEL_XP_TABLE
SKILL_STONE_EXP_TABLE
EQUIPMENT_EXP_TABLE
BOSS_EXP_TABLE
GENERAL_SKILL_RATE_BY_TARGET_LEVEL
GENERAL_SKILL_GRADE_RATE_BY_PROMOTION
GENERAL_SKILL_FAIL_STREAK_BONUS
SUPPLY_RETIRE_RESOURCE_KEEP_RATE = 0.30
MANUAL_ESCAPE_RETAINED_REWARD_BP = 10000 -- 경험치 100%, 가방 회수는 위쪽 10종류
ABANDON_RUN_RESOURCE_KEEP_RATE = 0.00
CRITICAL_DAMAGE_MULTIPLIER = 1.50
AI_NODE_BASE_VALUES
AI_DIRECTIVE_NODE_MODIFIERS
AI_PATH_SUPPLY_WEIGHT = 1.2
AI_PATH_TIME_WEIGHT = 1.5
AI_SCORE_TIE_EPSILON = 1.0
BOSS_RECOMMENDED_POWER_BY_GRADE
ENERGY_MAX = 100 (자연 회복 상한; 보유 상한 아님)
ENERGY_RECHARGE_INTERVAL_MS = 360000
ENERGY_COST_PER_EXPEDITION = 10 (수동/자동 STANDARD 공통)
LUCK_MAX_ADDED_RATE_PP = 15
REST_PORT_OPEN_TICK_BY_GRADE
INJURY_SEVERITY_RATE_BY_CAUSE
MONSTER_REPEAT_CLEAR_REWARD_RATE = 0.25
EQUIPMENT_TEMPLATE_POWER_SCORE
TREATMENT_TIME_AND_COST_TABLE
PROMOTION_COST_TABLE
ENGRAVING_SCROLL_TABLE
DAILY_ECONOMY_TARGETS
```

## 기존 평지 전투 데이터 소스 (배치 공간에는 미사용)

현재 배치 공간은 `CombatGridGeometryLogic`의 56칸 좌표와 `PlacementCombatGridLogic`의 이동·무기별 사거리(미장착 1칸 + `rangeBonusCells`)를 사용합니다. 아래 x축 스폰·reach·이동 보간·후퇴 키는 호환 데이터로 남아 있으나 새 전투의 위치나 사거리를 결정하지 않습니다. 피해·스킬·HP·효과·cue 예산 관련 수치는 계속 사용합니다. 몬스터의 기본 한 칸 이동 간격은 `AI_DECISION_INTERVAL_MS=500`입니다.

| 데이터 | 주요 키 |
|---|---|
| `CombatSpatialRuleData.csv` (54행 EXACT) | `PARTY_SPAWN_X_1..3`, `RIVAL_SPAWN_X_1..3`, `MONSTER_CENTER_X`, `MONSTER_SPAWN_SPACING`, `STANDOFF_GAP_MILLI=4000`, `MOVE_STEP_MAX_TICKS=4`, `FIRST_WINDUP_TICK_MIN_NODE=30`, `FIRST_WINDUP_TICK_MAX_NODE=50`, `FIRST_WINDUP_TICK_MIN_RIVAL=1`, `FIRST_WINDUP_TICK_MAX_RIVAL=10`, `RETREAT_BOX_MARGIN_MILLI=300`, `BODY_WIDTH_MILLI`, `BODY_HEIGHT_MILLI`, `PROJECTILE_SIZE_BP`, `DEFAULT_MAX_TARGETS=6`, `HIT_IFRAME_TICKS`, `KNOCKBACK_MILLI`, `COMBAT_ENTRY_MIN_HP=1` |
| `WeaponReachRuleData.csv` | `weaponType`, `reachMilli`, `colliderHeightMilli`, `spriteSwingWidthPx`, `attackClass` |
| `EquipmentCatalogData.csv` | 선택적 `reachMilliOverride` |

`spriteSwingWidthPx = reachMilli / 1000 * WEAPON_PX_PER_WORLD_UNIT`이며 1px 초과 편차는
`tools/msw/weapon_reach_alignment.cjs`가 릴리스 게이트에서 실패시킨다.

`MAX_CUES=1024`는 저장 상한이며 정상 전투의 목표치가 아니다. 대표 회귀 시나리오는 60%
(`614`) 이하, `droppedCues=0`, `damageCueCount=damageEventCount`를 동시에 만족해야 한다.
`droppedCues > 0`은 밸런스 허용 오차가 아니라 릴리스 차단 결함으로 취급한다.

상한에 다가가면 `CUE_CRITICAL_RESERVE=256` 구간부터 **연출 전용 cue만** 강등된다
(`MOVE_TO` / `CHASE_TARGET` / `DETECT`, 그리고 evidence cue를 켠 경우 그것들).
강등은 `degradedCues`로 따로 집계하며 `budgetOk`를 깨지 않는다. `DAMAGE` / `DEATH` / `END`는
예약 구간을 쓰기 때문에 긴 전투에서도 승패와 HP 결과가 보존된다.

### 11차 제거·신규 키

| 키 | 조치 | 비고 |
|---|---|---|
| `PATROL_TURN_MARGIN` | 제거 | 순찰 완전 삭제 |
| `PATROL_SPEED_PER_TICK` | 제거 | |
| `PATROL_STEP_INTERVAL_TICKS` | 제거 | |
| `DETECTION_RANGE_MILLI` | 제거 | 무대 전역 최근접으로 대체 |
| `STANDOFF_GAP_MILLI` | **신규** 4000 | 라이벌 대치 간격(양측 중심 간 거리) |
| `ARENA_TRAVEL_X` | `ExpeditionPresentationRuleData` | 화면 폭(2280). `ARENA_MIN/MAX_MILLI`에서 좌표 유도 |
| ~~`POSITION_BASE_X`~~ · ~~`POSITION_SCALE_MILLI`~~ · ~~`POSITION_TRAVEL_X`~~ | 연출 규칙에서 제거 | `ARENA_*`로 대체 |
| ~~`MONSTER_FSM_*`~~ · ~~`PARTY_SENTINEL_X`~~ · ~~`MONSTER_PARTY_GAP_X`~~ | 연출 규칙에서 제거 | 순찰·감지 클라 잔재 |
| ~~`MOTION_RESPONSE_RATE`~~ · ~~`COMBAT_INTRO_PARTY_ENTRY_X_*`~~ | 연출 규칙에서 제거 | 등속 이동·SPAWN 단일 좌표 출처로 대체 |

### 12차 무대 경계 이중 소유·도착 시각 동기화

| 항목 | 내용 |
|---|---|
| `ARENA_MIN/MAX_POSITION_MILLI` ↔ `ARENA_MIN/MAX_MILLI` | 판정·연출 CSV가 각각 동일 값(±12000)을 소유한다. `audit_release.cjs`의 `ARENA_BOUNDS_MISMATCH`가 불일치를 릴리스 차단한다. 단일 소유(리플레이 페이로드만 사용)는 비용 대비 이득이 작아 게이트 검사로 확정했다. |
| `MOVE_TO.arriveTick` | 이동 속도의 **1차 소유자**. 클라이언트는 `CombatReplayDirectorLogic.CursorTick`과 남은 tick으로 px/s를 산출한다. |
| `SPAWN.speedMilliPerTick` | **폴백 전용**(v4~v8 아카이브 리플레이). `arriveTick`이 없거나 과거일 때만 사용한다. |
| `FIRST_WINDUP_TICK_*_NODE` | 30~50 (실측 41틱). 몬스터 노드·보스 첫 `WINDUP` 회귀 창. |
| `FIRST_WINDUP_TICK_*_RIVAL` | 1~10 (실측 1틱). 라이벌 조우 첫 `WINDUP` 회귀 창. |

### 10차 신규·변경 키

| 키 | 위치 | 값 | 역할 |
|---|---|---:|---|
| `EMIT_EVIDENCE_CUES` | `CombatRuntimeRuleData.csv` | 0 | 어떤 프리젠터도 소비하지 않는 디버그 cue(`STATE`/`ATTACK_BOX`) 발행 여부. 평소 0, 디싱크 재현 시에만 1. `MISS`/`IFRAME_BLOCK`은 이 플래그와 무관한 예산 제한 결과 표시 cue다. |
| `MOVEMENT_CUE_INTERVAL_TICKS` | `CombatRuntimeRuleData.csv` | 4 | 의미 변경: 주기 스냅샷 간격 → **유닛당 `MOVE_TO` 최소 간격**. 목표 기반 이동 cue의 발행률 상한이다. |

`MOVE_SAMPLE`(전 유닛 좌표 스냅샷)은 v8에서 `MOVE_TO`(유닛 1명의 목표 좌표)로 대체됐다.
계측 기준 cue 총량은 41~50% 줄었고 개별 cue 크기도 테이블에서 스칼라 3개로 줄었다.

### 9차 신규·변경 키

| 키 | 위치 | 값 | 역할 |
|---|---|---:|---|
| `MAX_CUES` | `CombatRuntimeRuleData.csv` | 512 → **1024** | 실제 던전 전투가 512를 넘겨 리플레이가 통째로 거부되던 문제를 해소한 저장 상한. |
| `CUE_CRITICAL_RESERVE` | `CombatRuntimeRuleData.csv` | 256 | 권위 증거(`DAMAGE`/`DEATH`/`END`)에 예약된 cue 슬롯. `MAX_CUES` 미만이어야 한다. |

### 8차 신규·제거 키

| 키 | 위치 | 값 | 역할 |
|---|---|---:|---|
| `MOVE_STEP_MAX_TICKS` | `CombatSpatialRuleData.csv` | 4 | 접근·후퇴 한 스텝에 청구할 수 있는 최대 경과 틱. 스케줄러의 `MOVING` 깨우기 간격과 같은 값을 쓴다. |
| `RETREAT_BOX_MARGIN_MILLI` | `CombatSpatialRuleData.csv` | 300 | 후퇴 뒤에도 대상을 공격 박스 안에 남기기 위한 여유. 상한은 `reach - margin`이다. |
| `COMBAT_ENTRY_MIN_HP` | `CombatSpatialRuleData.csv` | 1 | 전투 진입 시 최소 HP. 파티·라이벌 양쪽이 이 키 하나만 사용한다. |
| ~~`MANUAL_RIVAL_MIN_CURRENT_HP`~~ | ~~`ExplorationNumericRuleData.csv`~~ | — | 8차에서 제거. `COMBAT_ENTRY_MIN_HP`로 수렴했다. |

세 키는 모두 `JUDGEMENT:` note를 가지므로 `audit_release.cjs`의 `presentationSpatialKeys`
허용 목록에 넣지 않고, 실제 mLua 참조로만 사용을 증명한다.

## 던전·리그 라이벌 전투력

`SnapshotMatchRuleData`의 `DUNGEON_LOW_POWER_PERCENT=97`, `DUNGEON_SIMILAR_POWER_PERCENT=107`, `DUNGEON_HIGH_POWER_PERCENT=117`, `DUNGEON_USER_TOLERANCE_BP=200`이 일반 탐험의 권위 값이다. 밴드 구분은 약함·비슷함·강함을 유지한다. 2026-10-11에 이전 88·97·106(비슷함 = 권장 전투력 소대 상대 라이벌 승률 약 50%, 약함 약 18%, 강함 약 78% 기준)에서 라이벌을 약 10% 강하게 올렸다. 정수 퍼센트라 실제 상승폭은 +10.2~10.4%이며, 상향 후 승률은 다시 측정하지 않았다. AI 소대는 기준 소대의 장비·슬롯 스킬 지출 비율을 따르고 획득 가능(`dropEnabled`) 장비만 쓴다. DB 소대는 비슷함·강함 각 1팀만 실제 합계 기준 ±2%에서 사용하며 나머지는 AI다.

리그 AI는 활성 등급별 던전 권장 전투력 평균 100%를 사용한다(현재 하급 2260·중급 3620·상급 4870·최상급 6330). `LeagueTierData.opponentPowerPercent`는 호환 열로 100을 기록하며 생성 배율로 사용하지 않는다. `MEMBER_POWER_VARIANCE_BP`도 기존 카탈로그 호환 값이며 V3 AI 목표에 편차를 주지 않는다. 챔피언스의 기존 매칭 밴드 데이터는 별도 경로에서 유지한다.
