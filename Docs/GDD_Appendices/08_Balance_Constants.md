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
| `LEVEL_MAX` | 10 | 캐릭터 최대 레벨 |
| `PROMOTION_MAX` | 3 | 최대 승급 횟수 |
| `UNIQUE_SKILL_INITIAL_LEVEL` | 1 | 생성 시 고유 스킬 레벨 |
| `UNIQUE_SKILL_MAX_LEVEL` | 4 | 고유 스킬 최대 레벨 |
| `INHERITED_SKILL_MAX_LEVEL` | 3 | 전승 스킬 최대 레벨 |
| `INHERITED_SKILL_UNIQUE_LEVEL_DELTA` | -1 | 고유 스킬 전승 시 레벨 감소량 |
| `INHERITED_SKILL_REINHERIT_LEVEL_DELTA` | -1 | 전승 스킬 재전승 시 레벨 감소량 |
| `LEVELUP_STAT_GAIN` | 2 | 레벨업 시 기본 스탯 총 상승량 |
| `SECOND_STAT_SINGLE_PROB_CAP` | 45% | 두 번째 스탯 최종 단일 확률 상한 |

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
| `INHERITED_SKILL_LV3_NORMAL_RATE` | 2.50% |
| `INHERITED_SKILL_LV3_SKILLED_RATE` | 3.50% |
| `INHERITED_SKILL_LV3_MASTER_RATE` | 5.00% |
| `INHERITED_SKILL_LV3_LEGEND_RATE` | 6.67% |
| `INHERITED_SKILL_RATE_MULTIPLIER_LV1` | 3.0 |
| `INHERITED_SKILL_RATE_MULTIPLIER_LV2` | 2.0 |
| `INHERITED_SKILL_RATE_MULTIPLIER_LV3` | 1.0 |

## 스카우트 영입

| 키 | 값 |
|----|----|
| `SCOUT_BUILDING_MAX_LEVEL` | 10 |
| `SCOUT_SLOT_MAX` | 3 |
| `SCOUT_SLOT_LV1_3` | 1 |
| `SCOUT_SLOT_LV4_6` | 2 |
| `SCOUT_SLOT_LV7_10` | 3 |
| `SCOUT_REQUEST_TIME_LV1_3` | 6시간 |
| `SCOUT_REQUEST_TIME_LV4_6` | 5시간 |
| `SCOUT_REQUEST_TIME_LV7_10` | 4시간 |
| `SCOUT_PREFERENCE_UNLOCK_LEVEL` | 7 |
| `SCOUT_PREFERENCE_WEIGHT_LV7_9` | +20% 상대 가중치 |
| `SCOUT_PREFERENCE_WEIGHT_LV10` | +35% 상대 가중치 |
| `SCOUT_ABILITY_MIN` | 30 |

| 건물 레벨 | 60~69 | 70~79 | 80~84 | 85~89 | 90 |
|-----------|------:|------:|------:|------:|---:|
| Lv1~3 | 55% | 37% | 5.5% | 2.3% | 0.2% |
| Lv4~6 | 48% | 42% | 7.0% | 2.7% | 0.3% |
| Lv7~9 | 42% | 45% | 9.0% | 3.5% | 0.5% |
| Lv10 | 38% | 47% | 10.5% | 4.0% | 0.5% |
## 스킬/장비

| 키 | 값 |
|----|---:|
| `SLOT_SKILL_MAX` | 5 |
| `ACTIVE_SKILL_MAX` | 2 |
| `TOP_GRADE_SLOT_SKILL_MAX` | 1 |
| `EQUIPMENT_SLOT_COUNT` | 3 |
| `EQUIPMENT_LEVEL_MAX` | 10 |
| `FINAL_DAMAGE_REDUCTION_CAP` | 80% |
| `MAGIC_ENGRAVING_PER_EQUIPMENT` | 1 |
| `ELEMENT_TYPES` | 화염/냉기/전기/독 |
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

## 전투

| 키 | 값 |
|----|---:|
| `HP_BASE` | 80 |
| `HP_PER_VIT` | 12 |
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
| `WATCH_REST_AMBUSH_BONUS` | +5% |
| `FOREST_WATCH_REST_AMBUSH_BONUS` | +10% |
| `WATCH_MAGIC_AMBUSH_REDUCTION` | -5% |
| `STATUS_EFFECT_TYPES` | 기절/마나봉인/약화/취약/둔화 |
| `STATUS_DEFENSE_MODE` | 지속시간 감소 |
| `STATUS_DURATION_REDUCTION_CAP` | 80% |
| `WEAKEN_DEFAULT` | 주는 피해 -15% |
| `VULNERABLE_DEFAULT` | 받는 피해 +15% |
| `SLOW_DEFAULT` | 이동속도·평타속도 -20% |
| `STUN_DEFAULT` | 1.0초 |
| `MANA_SEAL_DEFAULT` | 3.0초 |
| `SHIELD_CAP` | 대상 최대 HP의 40% |
| `COMBAT_ARENA_LENGTH` | 18.0 unit |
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

| 던전 등급 | 권장 소대 전투력 | 기본 폐쇄 턴 | 자동 탐험 완료 대기 |
|-----------|-----------------:|---------------:|----------------------:|
| 하급 | 1,500~2,600 | 60턴 | 4시간 |
| 중급 | 2,600~4,300 | 65턴 | 6시간 |
| 상급 | 4,300~6,200 | 70턴 | 8시간 |
| 최상급 | 6,200~8,500 | 75턴 | 12시간 |

## 탐험 스탯 판정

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
| `INJURY_RATE_PARTY_COMBAT_DEFEAT` | 25% |
| `INJURY_RATE_EMERGENCY_ESCAPE` | 30% |
| `INJURY_RATE_SUPPLY_RETIRE` | 40% |
| `INJURY_RATE_BOSS_FAIL` | 50% |
| `INJURY_RATE_TIMEOUT` | 50% |
| `SUPPLY_DEPLETION_2_INJURY_RATE_MOD` | +10%p |

### 부상 심각도

| 원인 | 경상 | 중상 |
|------|-----:|-----:|
| 함정/미니게임 큰 실패 | 90% | 10% |
| 파티 조우 패배 | 75% | 25% |
| 비상 탈출 | 70% | 30% |
| 보급 고갈 | 60% | 40% |
| 보스 실패 | 45% | 55% |
| 던전 폐쇄 | 40% | 60% |

## 수동 탐험 보상 충전 / 자동 탐험 대기

| 키 | 값 |
|----|---:|
| `REWARD_CHARGE_MAX` | 4 |
| `REWARD_CHARGE_REGEN_SEC` | 21,600초(6시간) |
| `MANUAL_REWARDED_RUN_CHARGE_COST` | 1 |
| `AUTO_REWARDED_RUN_CHARGE_COST` | 0 |
| `PRACTICE_RUN_PERSISTENT_REWARD_RATE` | 0% |
| `AUTO_QA_DURATION_SEC` | 60초 |
| `AUTO_RELEASE_DURATION_POLICY` | 던전별 수시간, 출시 밸런스에서 확정 |

## 보급품

| 키 | 값 |
|----|---:|
| `SUPPLY_START` | 100 |
| `SUPPLY_MAX` | 100 |
| `MONTHLY_SUPPLY_START` | 110 |
| `MONTHLY_SUPPLY_MAX` | 110 |
| `MOVE_COST_NORMAL` | 10 |
| `REST_NODE_SUPPLY_GAIN` | 40 |
| `SUPPLY_DEPLETION_RETIRE_COUNT` | 4 |
| `SUPPLY_RETIRE_RESOURCE_KEEP_RATE` | 50% |
| `SUPPLY_DEPLETION_1_COMBAT_MOD` | -10% |
| `SUPPLY_DEPLETION_2_COMBAT_MOD` | -20% |
| `SUPPLY_DEPLETION_3_COMBAT_MOD` | -30% |

## 지형 보급품 소모

| 키 | 값 |
|----|---:|
| `MOVE_COST_SAFE` | 8 |
| `MOVE_COST_NORMAL_NODE` | 10 |
| `MOVE_COST_ROUGH` | 12 |
| `MOVE_COST_UNDERWATER` | 13 |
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

## 탈출/폐쇄/붕괴

| 키 | 값 |
|----|---:|
| `REST_PORT_OPEN_TURN_LOW` | 20 |
| `REST_PORT_OPEN_TURN_MID` | 22 |
| `REST_PORT_OPEN_TURN_HIGH` | 24 |
| `REST_PORT_OPEN_TURN_TOP` | 26 |
| `EMERGENCY_ESCAPE_RESOURCE_KEEP_RATE` | 50% |
| `TIMEOUT_RESOURCE_KEEP_RATE` | 30% |
| `CLOSURE_WARNING_TURN_BEFORE` | 10 |
| `CLOSURE_UNSTABLE_TURN_BEFORE` | 5 |
| `CLOSURE_UNSTABLE_SUPPLY_INCREASE` | +50% |
| `DUNGEON_COLLAPSE_RATE_NORMAL` | 1% 이하 |
| `COLLAPSE_AI_COOP_BONUS` | +50%p |
| `COLLAPSE_AI_COOP_MIN` | 80% |
| `COLLAPSE_AI_COOP_MAX` | 95% |

## 던전 테마

| 키 | 값 |
|----|----|
| `FOREST_TRACE_DURATION_BONUS` | +1턴 |
| `VOLCANO_HP_DAMAGE_PER_ACTION` | 최대 HP 3% |
| `VOLCANO_REST_RECOVERY_RATE` | 25% |
| `RUINS_MECHANIC_DIFFICULTY_MOD` | +15% |
| `RUINS_FAIL_REWARD_QUALITY_MOD` | -10% |
| `GLACIER_MOBILITY_GAIN_MOD` | -20% |
| `UNDERWATER_POST_COMBAT_SUPPLY_COST` | +5 |
| `UNDERWATER_FIRE_SKILL_MOD` | -20% |
| `UNDERWATER_ELECTRIC_ICE_SKILL_MOD` | +10% |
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
| 일반 스킬 첫 획득 | 0승급 Lv3까지 100% | 보호 규칙 정상 적용 |
| 한 캐릭터 전체 생애 일반 스킬 제안 | 11~15개 | 획득률·실패 보정 |
| 경상 발생률/성공 탐험 | 캐릭터당 3~8% | 원인별 부상률/체력 저항 |
| 중상 발생률/성공 탐험 | 캐릭터당 0.5~2% | 패배·보스 실패 비중 |
| 7일 주요 재화 순저축률 | 8~20% | 비용보다 먼저 과다 드롭 원인 확인 |
| 수동 탐험 평균 보상 우위 | 자동 대비 5~15% | 미니게임 배율·위험 선택 보상 |
| 같은 레벨 무속성 무기 30초 평타 DPS 편차 | 15% 이하 | 무기 기본 공격력 우선 조정 |
| 지속 가능한 수동 정상 보상 공급 | 계정당 하루 4회 | 수동 충전 회복/중복 소비 원장 확인 |
| 지속 가능한 자동 정상 보상 공급 | `슬롯 수 × 24시간 ÷ 던전 대기시간` | 60초 QA 값은 경제 검증에서 제외 |
| 2차 승급 인장 6개 | 중급 보스 약 9~14회 | 40% 드롭과 2실패 보호 확인 |
| 3차 승급 초월 핵 3개 | 상급 보스 약 14~20회 | 12% 드롭과 7실패 보호 확인 |


### 조정 금지 원칙

- 매칭 전투력을 실제 승률 공식으로 사용하지 않습니다.
- 자동 탐험만 별도 간이 전투식을 만들지 않습니다.
- 경제가 부족하다고 레벨업에 추가 재화 비용을 붙이지 않습니다.
- 최상급 스킬 확률을 올리는 대신 상급 스킬과 장비·교관 조합이 충분히 경쟁력 있게 유지되어야 합니다.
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
SUPPLY_RETIRE_RESOURCE_KEEP_RATE = 0.50
CRITICAL_DAMAGE_MULTIPLIER = 1.50
AI_NODE_BASE_VALUES
AI_DIRECTIVE_NODE_MODIFIERS
AI_PATH_SUPPLY_WEIGHT = 1.2
AI_PATH_TIME_WEIGHT = 1.5
AI_SCORE_TIE_EPSILON = 1.0
BOSS_RECOMMENDED_POWER_BY_GRADE
REWARD_CHARGE_MAX = 4
REWARD_CHARGE_REGEN_SEC = 21600
AUTO_REWARDED_RUN_CHARGE_COST = 0
LUCK_MAX_ADDED_RATE_PP = 15
REST_PORT_OPEN_TURN_BY_GRADE
INJURY_SEVERITY_RATE_BY_CAUSE
MONSTER_REPEAT_CLEAR_REWARD_RATE = 0.25
EQUIPMENT_TEMPLATE_POWER_SCORE
TREATMENT_TIME_AND_COST_TABLE
PROMOTION_COST_TABLE
ENGRAVING_SCROLL_TABLE
DAILY_ECONOMY_TARGETS
```

<!-- MAPLE_FLAT_COMBAT_V4 -->
## 평지 전투 데이터 소스

| 데이터 | 주요 키 |
|---|---|
| `CombatSpatialRuleData.csv` | `PARTY_SPAWN_X_1..3`, `RIVAL_SPAWN_X_1..3`, `MONSTER_CENTER_X`, `MONSTER_SPAWN_SPACING`, `PATROL_TURN_MARGIN`, `PATROL_SPEED_PER_TICK=240`, `PATROL_STEP_INTERVAL_TICKS=4`, `FIRST_WINDUP_TICK_MIN=25`, `FIRST_WINDUP_TICK_MAX=40`, `DETECTION_RANGE_MILLI`, `BODY_WIDTH_MILLI`, `BODY_HEIGHT_MILLI`, `PROJECTILE_SIZE_BP`, `DEFAULT_MAX_TARGETS=6`, `HIT_IFRAME_TICKS`, `KNOCKBACK_MILLI` |
| `WeaponReachRuleData.csv` | `weaponType`, `reachMilli`, `colliderHeightMilli`, `spriteSwingWidthPx`, `attackClass` |
| `EquipmentCatalogData.csv` | 선택적 `reachMilliOverride` |

`spriteSwingWidthPx = reachMilli / 1000 * WEAPON_PX_PER_WORLD_UNIT`이며 1px 초과 편차는
`tools/msw/weapon_reach_alignment.cjs`가 릴리스 게이트에서 실패시킨다.

`MAX_CUES=512`는 저장 상한이며 정상 전투의 목표치가 아니다. 대표 회귀 시나리오는 60%
(`307`) 이하, `droppedCues=0`, `damageCueCount=damageEventCount`를 동시에 만족해야 한다.
상한 도달이나 드롭은 밸런스 허용 오차가 아니라 릴리스 차단 결함으로 취급한다.
