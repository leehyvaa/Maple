# 부록 14. 몬스터 · 이벤트 마스터 데이터

> 관련 본문: 몬스터 노드, 보스전, 이벤트 노드, 드롭
> 밸런스 버전: BALANCE_0.2.0

이 문서는 일반 몬스터·엘리트·보스와 이벤트 선택지의 정식 마스터 데이터입니다. 현재 런타임 권위는 `MonsterFullData` 56종, 던전 20종의 개별 풀, 이벤트 59종입니다. 보상 수치는 부록 12를 함께 참조합니다.

---
## 1. 일반 몬스터·엘리트·보스 마스터 데이터

### 1.1 몬스터 피해 공식

```text
몬스터 패턴 원피해 = monster.attack × pattern.coefficient
주 피해 적용 후 피해 = 원피해 × 대상의 물리/마법 방어 보정 × 기타 보정
속성 패턴이면 pattern.element_ratio만큼 기존 속성 분할 공식을 적용
```

- 몬스터 공격은 별도 표기가 없으면 치명타가 없습니다.
- `attack_interval`은 기본 공격 간격입니다. 액티브 패턴 쿨타임은 별도입니다.
- 보스의 광역 공격은 각 캐릭터에게 표기 계수의 피해를 개별 적용합니다.
- 보스는 내부 전투에서 120초가 지나도 승패가 나지 않으면 실패로 처리합니다. 일반/엘리트 전투 제한은 90초입니다.

### 1.2 핵심 몬스터 표와 런타임 카탈로그

아래 표는 최초 핵심 32종의 기획 기준을 보존합니다. 이후 추가된 하급 테마 몬스터를 포함한 전체 56종의 현재 수치와 스킬은 `MonsterFullData.csv`가 권위입니다. 던전별 일반/정예/보스 후보는 `DungeonMonsterPoolData.csv`, 히든 보스와 전용 기동력(`mobility`)은 `DungeonHiddenBossPoolData.csv`, 차원 보스는 `DungeonDimensionalBossPoolData.csv`에서 독립적으로 편집합니다(§1.2.1 배정 규칙 참조).

각 몬스터는 `MonsterVisualData.csv`의 `modelId`(공식 리소스 팩 ID, 예: `mob/0210100.img`)를 기준으로 스프라이트·애니메이션·사운드 에셋이 통합 관리됩니다. 전투 리플레이 모션은 `stand/move/hit/die`만 사용하므로 `attackRuid` 열을 추가하지 않습니다. attack/damage/die는 SFX 열(`attackSfxRuid`·`damageSfxRuid`·`dieSfxRuid`)입니다.

| ID | 이름 | 던전 | 테마 | 등급 | HP | 공격 | 타입/간격 | 물감 | 마감 | 회피 | 속성 방어 | 패턴 | 드롭 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| mon_slime | 슬라임 | 하급 | 숲 | 일반 | 120 | 16 | 물리 / 1.00초 | 3% | 0% | 3% | 모두 중립 | 물기 1.00(전열) | dt_normal_low |
| mon_orange_mushroom | 주황버섯 | 하급 | 숲 | 일반 | 190 | 22 | 물리 / 1.15초 | 6% | 3% | 7% | 모두 중립 | 물기 1.00; 도약 1.30, CD 7초(후열 우선) | dt_normal_low |
| mon_green_mushroom | 초록버섯 | 하급 | 숲 | 일반 | 150 | 24 | 마법 / 1.40초 | 2% | 10% | 2% | 독 반감, 화염 약점 | 포자탄 1.00; 약화 구름 0.65 광역+약화 4초, CD 10초 | dt_normal_low |
| mon_horned_mushroom | 뿔버섯 | 하급 | 숲 | 일반 | 160 | 21 | 물리 / 1.25초 | 4% | 4% | 6% | 모두 중립 | 가시 화살 1.00; 조준 사격 1.15 명중+15%p, CD 6초 | dt_normal_low |
| mon_stump | 스텀프 | 하급 | 숲 | 엘리트 | 680 | 31 | 물리 / 1.15초 | 12% | 10% | 12% | 독 반감, 화염 약점 | 암습 1.45+취약10% 4초, CD8; 가시 난무 0.75 광역, CD10 | dt_elite_low |
| boss_mix_golem | 믹스골렘 | 하급 | 숲 | 보스 | 3200 | 34 | 물리 / 1.70초 | 18% | 22% | 2% | 모두 중립 | 골렘 강타 1.20 광역 CD7; 대지 구속 0.80+기절1초 후열 CD10; 돌가죽 물/마감+15%p 5초 CD14 | dt_boss_low |
| mon_red_drake | 레드드레이크 | 중급 | 화산 | 일반 | 300 | 31 | 마법 / 1.10초 | 8% | 12% | 8% | 화염 반감, 냉기 약점 | 불씨탄 1.00 화염50%; 점화 0.80+취약8% 4초 CD8 | dt_normal_mid |
| mon_dark_drake | 다크드레이크 | 중급 | 화산 | 일반 | 420 | 38 | 물리 / 1.25초 | 16% | 8% | 5% | 화염 반감, 냉기 약점 | 물기 1.00; 돌진 1.35 전열 CD7 | dt_normal_mid |
| mon_red_centaur | 붉은켄타우로스 | 중급 | 화산 | 일반 | 290 | 42 | 마법 / 1.45초 | 6% | 18% | 3% | 화염 반감, 냉기 약점 | 용암탄 1.15 화염50%; 열파 0.60 광역+약화4초 CD10 | dt_normal_mid |
| mon_manon | 마뇽 | 중급 | 화산 | 엘리트 | 1500 | 55 | 물리 / 1.60초 | 26% | 14% | 0% | 화염 무효, 냉기 약점 | 용암 주먹 1.15 화염50%; 지면 강타 1.20 광역 CD8; 과열 자신 피해+15% 5초 CD12 | dt_elite_mid |
| boss_crimson_balrog | 크림슨발록 | 중급 | 화산 | 보스 | 7600 | 60 | 물리 / 1.45초 | 22% | 24% | 5% | 화염 반감, 냉기 약점 | 화염 숨결 1.25 광역 화염50% CD8; 꼬리치기 1.05+기절0.8초 CD7; 분화 0.80 광역 3회 CD14 | dt_boss_mid |
| mon_stige | 스티지 | 중급 | 고대 유적 | 일반 | 340 | 34 | 물리 / 1.20초 | 18% | 10% | 4% | 전기 반감, 독 약점 | 룬검 1.00; 방어 룬 물리감소+10%p 5초 CD10 | dt_normal_mid |
| mon_dark_stone_golem | 다크스톤골렘 | 중급 | 고대 유적 | 일반 | 260 | 40 | 마법 / 1.35초 | 5% | 20% | 12% | 전기 반감, 독 약점 | 전광 1.00 전기50%; 마나 교란 0.70+마나봉인2초 CD9 | dt_normal_mid |
| mon_evil_eye | 이블아이 | 중급 | 고대 유적 | 일반 | 480 | 41 | 물리 / 1.50초 | 24% | 12% | 0% | 냉기 반감, 전기 약점 | 석권 1.00; 파쇄 1.35 전열 CD8 | dt_normal_mid |
| mon_jr_wraith | 주니어레이스 | 중급 | 고대 유적 | 엘리트 | 1650 | 58 | 마법 / 1.35초 | 22% | 22% | 5% | 전기 반감, 독 약점 | 봉인광 1.10; 마나봉인 0.80+2.5초 CD9; 룬 폭발 1.00 광역 CD12 | dt_elite_mid |
| boss_skelegon | 스켈레곤 | 중급 | 고대 유적 | 보스 | 8200 | 63 | 물리 / 1.70초 | 28% | 25% | 1% | 전기 반감, 독 약점 | 거신권 1.10; 기록 삭제 0.90 광역+약화5초 CD9; 봉인 장벽 마감+20%p 5초 CD14 | dt_boss_mid |
| mon_dark_pepe | 다크페페 | 상급 | 빙하 | 일반 | 680 | 58 | 물리 / 1.10초 | 16% | 14% | 12% | 냉기 반감, 화염 약점 | 빙아 1.00 냉기30%; 급습 1.25+둔화3초 CD7 | dt_normal_high |
| mon_yeti_pepe | 예티와페페 | 상급 | 빙하 | 일반 | 520 | 64 | 물리 / 0.95초 | 8% | 18% | 22% | 냉기 반감, 화염 약점 | 빙정탄 0.90 냉기50%; 급강하 1.20 명중+10%p CD6 | dt_normal_high |
| mon_hector | 헥터 | 상급 | 빙하 | 일반 | 620 | 70 | 마법 / 1.45초 | 10% | 28% | 4% | 냉기 반감, 화염 약점 | 서리창 1.10 냉기50%; 동결 예고 0.75 광역+둔화5초 CD9 | dt_normal_high |
| mon_dark_yeti | 다크예티 | 상급 | 빙하 | 엘리트 | 3300 | 86 | 물리 / 1.65초 | 30% | 18% | 2% | 냉기 반감, 화염 약점 | 몽둥이 1.10; 빙벽 강타 1.30 광역 냉기50% CD9; 포효 약화5초 CD12 | dt_elite_high |
| boss_zakum | 자쿰 | 상급 | 빙하 | 보스 | 15800 | 96 | 마법 / 1.50초 | 28% | 30% | 8% | 냉기 반감, 화염 약점 | 빙결 숨결 1.20 광역 냉기50% CD8; 꼬리 폭풍 1.00 광역+둔화4초 CD7; 절대빙벽 피해감소+20%p 6초 CD15 | dt_boss_high |
| mon_bonefish | 본피쉬 | 상급 | 수중 | 일반 | 760 | 60 | 물리 / 1.20초 | 26% | 16% | 5% | 독 반감, 전기 약점 | 집게 1.00; 갑각 방어 물감+12%p 5초 CD10 | dt_normal_high |
| mon_shark | 샤크 | 상급 | 수중 | 일반 | 560 | 68 | 마법 / 1.05초 | 8% | 22% | 18% | 전기 반감, 냉기 약점 | 감전 1.00 전기50%; 전류 도약 0.75 최대3명 CD8 | dt_normal_high |
| mon_blood_harp | 블러드하프 | 상급 | 수중 | 일반 | 650 | 75 | 마법 / 1.45초 | 12% | 30% | 5% | 독 반감, 전기 약점 | 심해탄 1.10 독50%; 침묵 파동 0.70 광역+마나봉인2초 CD10 | dt_normal_high |
| mon_krilla | 크릴라 | 상급 | 수중 | 엘리트 | 3500 | 90 | 물리 / 1.45초 | 32% | 25% | 4% | 독 반감, 전기 약점 | 산호검 1.05; 방패돌진 1.25+기절0.8초 CD8; 보호 자세 피해감소+15%p 5초 CD12 | dt_elite_high |
| boss_leviathan | 레비아탄 | 상급 | 수중 | 보스 | 16800 | 100 | 물리 / 1.55초 | 30% | 32% | 6% | 독 반감, 전기 약점 | 해일 1.15 광역 냉기50% CD8; 심해 압박 0.85 광역+약화5초 CD9; 포식 1.45 최저HP 대상 CD12 | dt_boss_high |
| mon_fire_pyrope | 파이어파이로프 | 최상급 | 화산 | 일반 | 1100 | 90 | 마법 / 1.20초 | 18% | 35% | 18% | 화염 무효, 냉기 약점 | 화염깃 1.00 화염50%; 재점화 HP20% 1회 회복 | dt_normal_top |
| mon_thanatos | 타나토스 | 최상급 | 고대 유적 | 일반 | 1400 | 98 | 물리 / 1.35초 | 36% | 26% | 6% | 전기 반감, 독 약점 | 처형검 1.10; 봉인참 1.00+마나봉인2.5초 CD8 | dt_normal_top |
| mon_blue_centaur | 푸른켄타우로스 | 최상급 | 빙하 | 일반 | 980 | 108 | 마법 / 1.40초 | 12% | 38% | 24% | 냉기 무효, 화염 약점 | 영도탄 1.05 냉기50%; 빙결 파동 0.80 광역+둔화5초 CD9 | dt_normal_top |
| mon_cyti | 사이티 | 최상급 | 수중 | 일반 | 1500 | 102 | 물리 / 1.15초 | 34% | 28% | 14% | 독 무효, 전기 약점 | 심연도 1.00 독50%; 배후참 1.35 후열 CD7 | dt_normal_top |
| boss_papulatus | 파풀라투스 | 최상급 | 고대 유적 | 보스 | 30000 | 150 | 마법 / 1.45초 | 40% | 40% | 10% | 독 반감, 전기 약점 | 차원파 1.15 광역 CD7; 중력 우물 0.80 광역+둔화5초 CD9; 공허 봉인 0.90+마나봉인3초 CD11; 붕괴 1.40 광역 HP30% 이하 CD12 | dt_boss_top |
| boss_horntail | 혼테일 | 최상급 | 심해(어비스) | 보스 | 32000 | 160 | 마법 / 1.45초 | 40% | 40% | 10% | 독 반감, 전기 약점 | 용의 포효 1.25 광역 CD7; 메테오 1.40 광역 CD10; 생명 흡수 0.90 CD12; 드래곤 노바 1.50 광역 CD15 | dt_boss_top |
| boss_dimensional_forest | 차원의 숲 지배자 | 최상급 | 숲 | 차원보스 | 35000 | 170 | 물리 / 1.30초 | 42% | 42% | 12% | 독 반감, 화염 약점 | 차원 가시 1.30 광역 CD6; 차원 포효 1.10 광역+약화5초 CD8; 차원 왜곡 방어+20%p CD12 | dt_boss_top |
| boss_dimensional_ruins | 차원의 유적 거신 | 최상급 | 고대 유적 | 차원보스 | 36000 | 175 | 마법 / 1.40초 | 45% | 45% | 10% | 전기 반감, 독 약점 | 고대 차원파 1.35 광역 CD7; 차원 압축 1.20 광역+기절1초 CD10; 시공 봉인 마나봉인3초 CD11 | dt_boss_top |
| boss_dimensional_snow | 차원의 설원 군주 | 최상급 | 빙하 | 차원보스 | 34000 | 165 | 마법 / 1.35초 | 40% | 45% | 14% | 냉기 무효, 화염 약점 | 차원 블리자드 1.30 광역 냉기50% CD7; 절대영도 1.15 광역+둔화5초 CD8; 빙하 왜곡 보호막 CD14 | dt_boss_top |
| boss_dimensional_lava | 차원의 용암 파괴자 | 최상급 | 화산 | 차원보스 | 37000 | 180 | 물리 / 1.45초 | 44% | 40% | 10% | 화염 무효, 냉기 약점 | 차원 분화 1.40 광역 화염50% CD7; 멸망의 불길 1.20 광역 CD9; 용암 갑주 반사10% CD13 | dt_boss_top |
| boss_dimensional_underwater | 차원의 심해 심연체 | 최상급 | 심해(어비스) | 차원보스 | 35000 | 170 | 마법 / 1.25초 | 42% | 44% | 15% | 독 무효, 전기 약점 | 심연의 해일 1.35 광역 CD6; 차원 소용돌이 1.15 광역+마나봉인2.5초 CD9; 심해 공허 회피+10%p CD12 | dt_boss_top |


#### 1.2.1 히든 보스·차원 보스 출현 규칙

두 보스는 서로 다른 축으로 배정됩니다. 위 표는 몬스터 마스터 데이터이고, 어느 던전에 무엇이 나오는지는
아래 계약과 두 풀 CSV가 권위입니다.

- **히든 보스 = 테마별 1종, 등급 무관**: 숲 `boss_mix_golem`, 고대 유적 `boss_papulatus`,
  빙하 `boss_zakum`, 화산 `boss_crimson_balrog`, 심해(어비스) `boss_horntail`.
  `DungeonHiddenBossPoolData.csv`는 던전당 1행(테마 5종 × 등급 4단 = 20행)입니다.
- **차원 보스 = 등급별 1종, 테마 무관**: 하급 `boss_dimensional_forest`,
  중급 `boss_dimensional_snow`, 상급 `boss_dimensional_lava`, 최상급 `boss_dimensional_ruins`.
  `DungeonDimensionalBossPoolData.csv`도 던전당 1행(20행)이며 `boss_dimensional_underwater`는
  현재 어느 풀에도 편성되지 않은 예비 스탯 행입니다.
- 두 풀 모두 키당 후보가 1개이므로 런타임은 추첨하지 않고 그 행을 그대로 사용합니다.

### 1.3 보스 세부 티어 보정

표의 보스 스탯은 `standard` 기준입니다. 강화·히든·차원 보스는 같은 보스 템플릿에 아래 보정을 적용합니다.

| 보스 티어 | HP | 공격 | 물리/마법 감소 | 회피 | 패턴 쿨타임 | 자원 보상 | 스킬석/장비 확률 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `standard` | ×1.00 | ×1.00 | 변화 없음 | 변화 없음 | ×1.00 | ×1.00 | 기본값 |
| `empowered` | ×1.50 | ×1.50 | 각각 +5%p | +2%p | ×0.95 | ×1.25 | 각각 +15%p |
| `hidden` | ×1.75 | ×1.30 | 각각 +8%p | +3%p | ×0.90 | ×1.60 | 각각 +25%p |
| `dimensional` | ×2.50 | ×1.60 | 각각 +12%p | +5%p | ×0.80 | ×2.00 | 각각 +40%p |

#### 1.3.1 히든 보스 던전 등급 디버프

히든 보스는 테마당 1종이라 네 등급의 던전이 같은 보스를 공유합니다. **최상급 던전에서만 위 `hidden`
티어 수치 그대로 등장**하고, 등급이 한 단계씩 낮아질 때마다 아래 디버프가 하나씩 누적됩니다.
최상위 던전에서 히든 보스를 잡을 이유를 만드는 장치입니다.

| 던전 등급 | 누적 스택 | 적용되는 디버프 |
|---|---:|---|
| 최상급 (`gradeOrder=4`) | 0 | 없음 (권위 스탯 그대로) |
| 상급 (`3`) | 1 | 최대 HP ×0.70 |
| 중급 (`2`) | 2 | + 공격·마법 ×0.75 |
| 하급 (`1`) | 3 | + 방어·저항·회피 ×0.60 |

- 스택 수는 `HIDDEN_BOSS_DEBUFF_STACKS_GRADE_1..4`, 배율은 `HIDDEN_BOSS_DEBUFF_STACK_1_HP_BP` /
  `_2_ATTACK_BP` / `_3_GUARD_BP`(`ExplorationNumericRuleData.csv`)가 권위입니다.
- 던전 등급을 해석할 수 없으면 최상급 행으로 떨어져 디버프가 걸리지 않습니다.
- 차원 보스는 등급별로 개체가 다르므로 이 디버프를 적용하지 않습니다.

- 피해 감소는 각 50%, 회피는 30%를 넘지 않습니다.
- 확률은 100%를 넘지 않으며, 확정 장비는 추가 장비 독립 판정으로 바뀝니다.
- 경험치는 [부록 12의 보스 처치 경험치](12_Progression_Economy_Master_Data.md#14-보스-처치-경험치) 티어별 표를 사용합니다.

### 1.3.2 몬스터별 드롭 데이터 계약

- `MonsterDropData.csv`의 복합키는 `(monsterId, dropContext, entryId)`입니다. `BASE`는 일반·정예·보스 전투, `HIDDEN`은 히든 보스 전투에서 사용합니다. 런타임은 `DIMENSIONAL` 컨텍스트도 읽을 수 있지만 현재 저작된 행은 없습니다.
- 각 행은 `itemTemplateId`, `itemKind`, `chanceBp`, `minQuantity`, `maxQuantity`, `minGradeOrder`를 소유합니다. 스킬석은 `itemKind=SKILL_STONE`, `itemTemplateId=skill_stone.<canonical skillId>`로 특정 스킬과 확률을 몬스터 행에 직접 저작합니다. 현재 269행 구성은 `BASE` 하급재료 61 + `BASE` 중급재료 61 + `BASE` 상급재료 61 + `BASE` 스킬석 61(몬스터 61종 전원) + `HIDDEN` 재료 10 + `HIDDEN` 각성 스킬석 5 + `HIDDEN` 큐레이션 스킬석 10입니다.
- **`minGradeOrder`는 히든 테이블 및 BASE 승급재료의 등급 노출을 결정합니다.** `BASE` 승급재료는 하급(`theme_material`, `minGradeOrder=1`), 중급(`theme_material_mid`, `minGradeOrder=2`), 상급(`theme_material_up`, `minGradeOrder=3`)으로 던전 등급에 맞춰 필터링되며, 스킬석 등 기타 `BASE` 행은 `minGradeOrder=1`입니다. 히든 보스는 테마당 1종이라 드롭 테이블도 네 등급이 공유하므로, 등급이 낮아질수록 도달 가능한 엔트리 수를 줄입니다 (최상급 4개 → 상급 3개 → 중급 2개 → 하급 1개).
  - 히든 4엔트리 순서: `1` 각성 정수 → `2` 봉인 조각 → `3` 스킬석 → `4` 각성 스킬석.
- **히든 드롭 확률은 등급별로 크게 감쇠합니다.** `MANUAL_HIDDEN_DROP_CHANCE_BP_GRADE_1..4` = 2500 / 4500 / 7000 / 10000 bp를 `HIDDEN` 엔트리 확률에 곱합니다(최상급만 감쇠 없음).
- **히든 보스 처치는 히든 테이블과 함께 그 몬스터의 `BASE` 테이블도 굴립니다.** 즉 히든 전용 4종 외에 던전 난이도에 맞는 일반 장비·재료도 지급됩니다. 등급 적합성은 정산 등급(`normalEquipmentChanceBp`)과 `MANUAL_HIDDEN_BOSS_EQUIPMENT_BONUS_BP` 가산으로 결정됩니다.
- 전투 승리 시 실제 쓰러진 `monsterId`에 기반하여 전투 완료 즉시 실시간으로 드롭을 생성해 인-런 카고(`recoveredItems`)에 적재하고 보상 요약 팝업을 표시합니다. (첫 처치는 100% 기준 확률, 2회차 이후 재처치는 50% 배율 일괄 적용).
- 몬스터별 경험치 값은 저장하지 않습니다. 회수된 자원/아이템과 보스 티어 성과만 탐험 종료 시 경험치로 환산합니다.

### 1.4 몬스터 노드 편성 규칙

- **평상시 (비붕괴 상태, `collapseActive == false`)**:
  - **일반 몬스터 노드**: 해당 던전의 일반 몬스터 풀(`DungeonMonsterPoolData.csv`)에서 대표 몬스터 1종류를 가중치 추첨하고, 해당 **동일한 단일 종류(Single-species Pack) 3~4마리**(`DUNGEON_NORMAL_MONSTER_COUNT_MIN=3`, `MAX=4`)가 편성되어 전투에 돌입합니다.
  - **엘리트 노드**: 정예 풀에서 추첨된 **엘리트 1마리 + 일반 미니언 2마리**(`DUNGEON_ELITE_MINION_COUNT_MIN=2`, `MAX=2`, 총 3마리)가 편성됩니다.
- **던전 붕괴 시 (`collapseActive == true`)**:
  - **일반 몬스터 노드 (몬스터 노드 변이)**: 던전 붕괴로 인해 생태계가 교란되어, 던전 일반 몬스터 풀에서 슬롯별 독립 가중치 추첨으로 **총 5마리의 다품종 혼합 팩(Mixed Multi-species Pack)**(`DUNGEON_COLLAPSE_NORMAL_MONSTER_COUNT_MIN=5`, `MAX=5`)이 출현합니다.
  - **엘리트 노드 (몬스터 노드 변이)**: **엘리트 1마리 + 일반 미니언 4마리**(`DUNGEON_COLLAPSE_ELITE_MINION_COUNT_MIN=4`, `MAX=4`, 총 5마리)의 강화 믹스 팩이 편성됩니다.
- **보스 노드 / 히든 보스 노드 / 차원 보스 노드**: 던전 등급/히든 풀/차원 보스 풀의 단일 보스 1마리가 출현합니다. (붕괴 여부와 무관하게 단일 보스 유지).

### 1.5 전투 조우·교전 시작 (11차)

| 조우 유형 | 연출 | 전투 시작 |
|---|---|---|
| **몬스터 노드** | 별도 대치 연출 없음 | tick 1부터 서버 FSM 즉시 교전. 스폰 좌표는 `PARTY_SPAWN_X_*` / `MONSTER_CENTER_X` |
| **라이벌 소대** | `APPROACH_CHOICE` 접근·대치 연출(전투 cue 없음) | 플레이어 ATTACK 선택 시 `STANDOFF_GAP_MILLI`·`MONSTER_SPAWN_SPACING`에서 유도한 대치 좌표에서 헤드리스 전투 시작 |

클라이언트 좌표는 `ARENA_MIN/MAX`·`ARENA_TRAVEL_X` 유도식을 공유한다. 전투 리플레이 좌표의 유일한 출처는 서버 `SPAWN` cue다.

---

## 2. 이벤트 노드 마스터 데이터

### 2.1 이벤트 선택 규칙

1. 현재 테마 전용 이벤트 가중치 합을 40%, 공용 이벤트 가중치 합을 60%로 정규화합니다.
2. 좋은 이벤트/희귀 보상에만 기존 행운 보너스율을 한 번 적용합니다.
3. 일반 이벤트는 이벤트 노드의 파티별 재사용 잠금이 끝나면 다시 추첨될 수 있습니다. 히든 보스 봉인 A/B 이벤트만 던전 인스턴스 전역에서 종류별 1회로 제한합니다.
4. 표에서 같은 이벤트 ID가 여러 선택지로 반복되어도 기본 가중치는 이벤트 ID당 한 번만 계산합니다.
5. 선택지의 스탯 판정은 기존 공통 탐험 판정식을 사용합니다. 표의 난이도는 `쉬움/보통/어려움/특수` 보정입니다.
6. HP 피해는 별도 표기가 없으면 각 파티원의 최대 HP 기준이며 부상을 직접 발생시키지 않습니다. `큰 실패`가 명시된 경우에만 기존 15% 부상 원인 판정을 수행합니다.
7. 표에 `큰 실패`가 명시된 선택지는 마스터 데이터에 `major_fail_enabled=true`를 저장합니다.

### 2.2 일반 이벤트 19종 + 던전별 봉인 이벤트 40종

| 이벤트 ID | 이름 | 풀 | 성격 | 기본 가중치 | 선택지 | 확률·결과 | 판정 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| evt_abandoned_cart | 버려진 보급 수레 | 공용 | 좋음 | 10 | 회수 | 보급품 +25, 성장 재화 +40. 확정. | - |
| evt_abandoned_cart | 버려진 보급 수레 | 공용 | 위험 | 10 | 정밀 수색 | 감각/보통. 성공: 보급 +35, 하급 광석 4~6, 8% 하급 스킬석. 실패: 매복 몬스터 전투. | 최고 감각 |
| evt_collapsed_mine | 무너진 갱도 | 공용 | 위험 | 9 | 강제로 파낸다 | 힘/어려움. 성공: 해당 등급 파밍 Stage1의 120%. 실패: 전원 HP -12%, 큰 실패 부상 판정. | 최고 힘 |
| evt_collapsed_mine | 무너진 갱도 | 공용 | 중립 | 9 | 우회한다 | 아무 보상·피해 없이 종료. | - |
| evt_sealed_chest | 봉인된 상자 | 공용 | 위험 | 9 | 해제한다 | 감각/보통. 성공: 장비 드롭 판정 1회 + 희귀 자원 20%. 실패: 전원 HP -8%, 행동권 1회 추가 소비. | 팀 전체 실전 감각 합의 3인 환산값 |
| evt_wounded_scout | 부상당한 정찰대원 | 공용 | 좋음 | 8 | 보급품 10을 나눈다 | 주변 3노드의 타입/점유/탈출 포트 상태 공개, 전원 HP 10% 회복. | 보급 10 필요 |
| evt_wounded_scout | 부상당한 정찰대원 | 공용 | 중립 | 8 | 지나친다 | 효과 없음. | - |
| evt_echo_merchant | 잔향 상인 | 공용 | 거래 | 7 | 광석 교환 | 하급 광석 10 → 상급 광석 4, 한 번만. | 하급 광석 10 필요 |
| evt_echo_merchant | 잔향 상인 | 공용 | 거래 | 7 | 치료 물자 구매 | 성장 재화 120 → 보급 +30, 전원 HP 15% 회복. | 성장 재화 120 필요 |
| evt_forgotten_camp | 잊힌 야영지 | 공용 | 중립 | 7 | 수색한다 | 감각/보통. 성공: 보급품 +20, 성장 재화 +60, 20%로 하급 스킬석. 실패: 보급품 +10만 획득. | 최고 감각 |
| evt_ancient_shrine | 낡은 제단 | 공용 | 위험 | 8 | 해석한다 | 지능/어려움. 성공: 이번 탐험 피해·회복 +8%. 실패: 전원 마나봉인 1개 전투 동안. | 최고 지능 |
| evt_lucky_fountain | 행운의 샘 | 공용 | 좋음 | 8 | 하급 광석 5를 바친다 | 60% 성장 재화 180, 30% 희귀 자원 1, 10% 중급 스킬석. 운 보정은 이 선택의 한 번만 적용. | 하급 광석 5 필요 |
| evt_fairy_ring | 요정의 고리 | 숲 | 좋음 | 20 | 원을 지킨다 | 감각/보통. 성공: 흔적 전부 제거, 보급 +20, 희귀 자원 30%. 실패: 효과 없이 종료. | 최고 감각 |
| evt_predator_tracks | 거대 포식자 흔적 | 숲 | 위험 | 20 | 추적한다 | 감각/어려움. 성공: 다음 엘리트 노드 위치 공개, 엘리트 드롭 +20%. 실패: 즉시 엘리트 전투, 기습당함. | 최고 감각 |
| evt_cooling_vent | 냉각 분출구 | 화산 | 좋음 | 20 | 휴식한다 | 전원 HP 20% 회복, 다음 3행동 화산 환경 피해 면역. | - |
| evt_magma_vein | 마그마 광맥 | 화산 | 위험 | 20 | 채굴한다 | 힘/특수. 성공: 상급 광석 8~12, 희귀 1. 실패: 전원 HP -15%, 큰 실패 부상 판정. | 최고 힘 |
| evt_rune_console | 룬 제어반 | 고대 유적 | 좋음 | 20 | 재가동한다 | 지능/어려움. 성공: 맵 전체 연결·이벤트와 자원 채집 구역의 함정 위험 공개. 실패: 성장 재화 10% 손실, 최소 30 최대 150. | 최고 지능 |
| evt_clockwork_vault | 태엽 금고 | 고대 유적 | 위험 | 20 | 동기화한다 | 감각/특수. 성공: 장비 판정 2회 중 높은 레벨 1개 획득. 실패: 전원 HP -10%, 행동권 추가 1회. | 팀 전체 실전 감각 합의 3인 환산값 |
| evt_frozen_survivor | 얼어붙은 생존자 | 빙하 | 좋음 | 20 | 구조한다 | 체력/보통. 성공: 보급 +35, 다음 이동 2회 기동 페널티 제거. 실패: 보급 -10. | 평균 체력 |
| evt_cracking_ice | 갈라지는 빙판 | 빙하 | 위험 | 20 | 질주한다 | 민첩/어려움. 성공: 인접 노드 2칸을 즉시 이동. 실패: 전원 HP -12%, 보급 -15. | 평균 민첩 |
| evt_air_pocket | 고립된 공기주머니 | 수중 | 좋음 | 20 | 정비한다 | 보급 +40, 전원 HP 15% 회복, 수중 전투 후 보급 소모 1회 면제. | - |
| evt_sunken_altar | 침몰한 제단 | 수중 | 위험 | 20 | 봉헌한다 | 운/어려움. 성공: 희귀 자원 2~3, 12% 상급 스킬석. 실패: 보급 -20, 약화 상태로 다음 전투 시작. | 파티 운 환산 |
| evt_luminous_bloom_forest | 정령 이슬꽃 채집 | 숲 | 특수 | 3 | 채집한다 | `luminous_bloom_forest` 1개 획득 + 일반 보스 1.5배 강화(`EMPOWER_BOSS`) + 전역 포효 알림. | 보스 생존·미강화 원샷 |
| evt_luminous_bloom_forest | 정령 이슬꽃 채집 | 숲 | 중립 | 3 | 지나친다 | 아무 일 없이 종료. | - |
| evt_luminous_bloom_lava | 잿불꽃 채집 | 화산 | 특수 | 3 | 채집한다 | `luminous_bloom_lava` 1개 획득 + 일반 보스 1.5배 강화(`EMPOWER_BOSS`) + 전역 포효 알림. | 보스 생존·미강화 원샷 |
| evt_luminous_bloom_lava | 잿불꽃 채집 | 화산 | 중립 | 3 | 지나친다 | 아무 일 없이 종료. | - |
| evt_luminous_bloom_snow | 빙정꽃 채집 | 빙하 | 특수 | 3 | 채집한다 | `luminous_bloom_snow` 1개 획득 + 일반 보스 1.5배 강화(`EMPOWER_BOSS`) + 전역 포효 알림. | 보스 생존·미강화 원샷 |
| evt_luminous_bloom_snow | 빙정꽃 채집 | 빙하 | 중립 | 3 | 지나친다 | 아무 일 없이 종료. | - |
| evt_luminous_bloom_ruins | 룬빛꽃 채집 | 고대 유적 | 특수 | 3 | 채집한다 | `luminous_bloom_ruins` 1개 획득 + 일반 보스 1.5배 강화(`EMPOWER_BOSS`) + 전역 포효 알림. | 보스 생존·미강화 원샷 |
| evt_luminous_bloom_ruins | 룬빛꽃 채집 | 고대 유적 | 중립 | 3 | 지나친다 | 아무 일 없이 종료. | - |
| evt_luminous_bloom_underwater | 심해 산호꽃 채집 | 수중 | 특수 | 3 | 채집한다 | `luminous_bloom_underwater` 1개 획득 + 일반 보스 1.5배 강화(`EMPOWER_BOSS`) + 전역 포효 알림. | 보스 생존·미강화 원샷 |
| evt_luminous_bloom_underwater | 심해 산호꽃 채집 | 수중 | 중립 | 3 | 지나친다 | 아무 일 없이 종료. | - |
| evt_treasure_key_cache | 비밀 열쇠 보관함 | 공용 | 좋음 | 10 | 회수 | 보물 상자 열쇠 획득. | - |

> 선택형 차원문·무작위 이동 이벤트는 사용하지 않습니다. 무작위 노드 이동은 저확률 이상 현상인 던전 붕괴 상태에서만 발생합니다.

### 2.3 던전별 봉인 A/B 이벤트

- `EventPoolData.csv`는 테마 공용 풀이 아니라 `dungeonId`별 풀입니다. 각 던전은 공용/테마 이벤트와 자기 던전의 A/B 봉인 이벤트만 참조합니다.
- `EventData.hiddenBossTriggerId`는 `A`, `B`, 빈 값만 허용합니다. A/B 행은 `notificationLocaleKey`가 필수이며, 알림 원문은 `LocaleAdventureData.csv`에서 던전별로 편집합니다.
  - **발동 당사자 소대**: 이벤트에 명시된 상세 상호작용 스토리 문구(예: *"모닥불감으로 고른 속 빈 고목을 베는 순간, 뿌리 아래에서 거대한 무언가가 몸을 뒤척이며 땅을 울립니다."*)가 알림으로 출력됩니다.
  - **던전 내 타 소대**: 관측자 시점의 테마별 원거리 징조/울음소리 문구(`event.hidden_seal.distant_omen.{theme}`, 예: *"숲 깊은 곳에서 거대한 짐승이 깨어나는 듯한 울음소리가 메아리칩니다."*)가 알림으로 출력됩니다.
- A 또는 B가 발동되면 같은 종류의 이벤트는 전역 후보에서 제거됩니다. 둘이 모두 발동하면 `DungeonHiddenBossPoolData.csv`의 해당 던전 행(테마별 1종)에서 보스 및 기동력을 읽어 Run에 동결하고, 스폰 노드에 오버레이 배치 후 탐험대 추격/노드 순찰 이동을 개시합니다.

### 2.4 이벤트 효과 연산 계약 (canonical operations)

선택지의 효과는 `EventEffectData.csv`가 **작성 권위**이고, `EventChoiceData.csv`의
`costJson`·`successJson`·`failureJson`·`majorFailureJson` 4열은
`build_event_effect_data.cjs`가 만드는 **생성 산출물**입니다. JSON 열을 직접 손으로 고치지 마세요.

- 한 행이 효과 하나입니다. `phase`는 `COST`·`SUCCESS`·`FAILURE`·`MAJOR_FAILURE`.
- 같은 `choiceId`+`phase` 안에서는 `seq` 오름차순으로 적용되며, 첫 실패에서 중단됩니다.
- `WEIGHTED_REWARD`의 하위 효과는 `parentSeq`로 부모를 가리키고 `weight`로 추첨 가중치를 적습니다. 같은 `weight` 값끼리 한 묶음(entry)이 됩니다.
- 열로 표현되지 않는 파라미터만 `extraJson`에 적습니다.
- 허용 연산은 아래 31종뿐입니다. 런타임 권위는 `DungeonContentRepositoryParseLogic.ValidateCanonicalOperations`이며, 실제 동작은 `DungeonEventLogic.SupportApplyCanonical*Op`입니다. `audit_canonical_dungeon_content.cjs`가 op 이름과 필수 열을 검사합니다.

비율(`rate` 타입)은 `0.12 = 12%`처럼 소수로 적습니다(basis point 아님). 런타임이 `MANUAL_BP_FULL`로 환산합니다.

| op | 필수 열 | 의미 |
| --- | --- | --- |
| `SUPPLY_FLAT` | `value` | 보급품 증감(음수 허용). 0~`maxSupply`로 클램프 |
| `RESOURCE_FLAT` | `resourceId`, `value` | 자원 정액 지급(음수=회수) |
| `RESOURCE_RANGE` | `resourceId`, `value`, `valueMax` | `value`~`valueMax` 범위 결정론적 난수 지급 |
| `RESOURCE_FLAT_CHANCE` | `resourceId`, `value`, `rate` | `rate` 확률로 정액 지급 |
| `RESOURCE_RATE_LOSS` | `resourceId`, `rate` | 보유량의 `rate` 비율 손실. `value`=하한, `valueMax`=상한 |
| `PARTY_HEAL_MAX_HP_RATE` | `value` | 최대 HP 대비 비율 회복 |
| `PARTY_MAX_HP_DAMAGE_RATE` | `value` | 최대 HP 대비 비율 피해(탐험대 전체) |
| `TARGET_MAX_HP_DAMAGE_RATE` | `value` | 위와 동일 처리 |
| `DROP_SKILL_STONE` | `grade`, `rate` | `rate` 확률로 스킬석 보류 보상 +1. `grade`=`LOW`\|`MID`\|`HIGH` |
| `ROLL_EQUIPMENT_DROP` | `count` | 장비 굴림 횟수 추가(최소 1) |
| `ROLL_EQUIPMENT_DROP_KEEP_HIGHEST` | `count` | `count`회 굴려 최상위 1개만 유지 |
| `ROLL_INJURY` | `cause` | 부상 판정 예약. 최초 원인만 기록 |
| `CONSUME_ACTION` | `value` | 행동 게이지 소모(단위=`MANUAL_EVENT_ACTION_GAUGE_UNIT`) |
| `RUN_MODIFIER` | `value` | 탐험 피해·회복 증가율(두 키에 동일 적용) |
| `NEXT_COMBAT_START_STATUS` | `status` | 다음 전투 시작 상태. `MANA_SEAL`·`WEAKEN`은 전용 플래그 |
| `NEXT_ELITE_DROP_RATE` | `value` | 다음 정예 드롭률 가산 |
| `REVEAL_NODES` | `count` | 현재 노드 기준 반경 `count` 공개 |
| `REVEAL_MAP_FIELDS` | — | 맵 전체 및 간선 공개 |
| `REVEAL_NEXT_NODE_TYPE` | `nodeType` | 노드 타입 공개. 현재 `ELITE`만 반응 |
| `REMOVE_ALL_TRACES` | — | 해당 소대의 모든 흔적 제거 |
| `START_MONSTER_ENCOUNTER` | `poolId` | 일반 전투 발생. `MonsterEncounterPoolData` FK |
| `START_ELITE_ENCOUNTER` | — | 정예 전투 발생 |
| `ENVIRONMENT_DAMAGE_IMMUNITY` | `theme`, `count` | 환경 피해 면역 행동 수 |
| `IGNORE_THEME_MOBILITY_PENALTY` | `theme`, `count` | 이동 패널티 무시 이동 수 |
| `MOVE_ALONG_SELECTED_PATH` | `count` | 무료 이동 크레딧 `count` |
| `IGNORE_POST_COMBAT_SUPPLY_COST` | `theme`, `count` | 전투 후 보급 소모 면제 횟수 |
| `GRANT_FARM_PROFILE_RATE` | `value` | 파밍 수율 배율 |
| `TRIGGER_EARTHQUAKE` | — | 던전 지진 발생 |
| `WEIGHTED_REWARD` | — | 가중 추첨. 하위 효과는 `parentSeq`+`weight`로 연결 |
| `EMPOWER_BOSS` | — | 던전 일반 보스를 1.5배 강화 보스로 전이 및 분노 포효 전역 알림 |
| `GRANT_TREASURE_KEY` | — | 보물 상자 열쇠 획득 |

### 2.5 이벤트 내러티브 및 2단계 UI 연출 마스터

이벤트 노드는 진입 시 **[1단계: 상황 제시 (Prompt Phase)]** ➔ 유저 선택 ➔ **[2단계: 결과 확인 (Result Phase)]** ➔ [확인] 클릭 시 종료(보상 팝업 또는 지도 복귀)의 2단계 흐름으로 동작합니다.

#### 1. 이벤트 상황 제시 텍스트 (Prompt Story)

| 이벤트 ID | 상황 제시 텍스트 (Prompt) | 선택지 1 (액션) | 선택지 2 / 우회 (패스) |
|---|---|---|---|
| `evt_abandoned_cart` | 누군가 버리고 간 낡은 보급 수레를 발견했습니다. 당분간 대원들의 배를 채울 수 있는 물자가 남아있는 것 같습니다. 어떻게 하시겠습니까? | 보급품 회수 / 정밀 수색 | - |
| `evt_collapsed_mine` | 단단한 암석으로 입구가 무너져 내린 갱도를 발견했습니다. 무너진 바위 틈새로 풍부한 광맥의 기운이 느껴집니다. 위험을 무릅쓰고 강제로 채굴해 볼까요? | 강제 채굴 | 우회하기 |
| `evt_sealed_chest` | 신비로운 마법의 룬으로 봉인된 보물상자를 발견했습니다. 손재주를 발휘해 잠금 해제를 시도해 볼까요? | 봉인 해제 | 지나가기 |
| `evt_wounded_scout` | 길가에 쓰러져 신음하는 다른 탐험대의 부상당한 정찰대원을 발견했습니다. 보급품을 나누어 도와줄까요? | 보급품 나누기 | 지나치기 |
| `evt_echo_merchant` | 던전의 잔향 속에서 방랑하는 신비한 떠돌이 상인을 만났습니다. 특별한 물품 거래를 제안해옵니다. | 광석 거래 / 의약품 구매 | 거절하기 |
| `evt_forgotten_camp` | 누군가 서둘러 떠난 듯한 버려진 야영지를 발견했습니다. 쓸만한 물자가 남아있는지 수색해 볼까요? | 수색하기 | - |
| `evt_ancient_shrine` | 희미한 고대 주문이 새겨진 낡은 제단이 있습니다. 비문을 해석하면 신비로운 축복을 받을 수 있을 것 같습니다. | 비문 해석 | - |
| `evt_lucky_fountain` | 반짝이는 샘물이 솟아나는 신비한 분수대를 발견했습니다. 광석을 공물로 바치면 정령의 행운이 찾아온다고 합니다. | 공물 바치기 | - |
| `evt_treasure_key_cache` | 벽면에 단단히 고정된 녹슨 비밀 보관함을 발견했습니다. 상자를 열 수 있는 열쇠가 들어있는 것 같습니다. | 걸쇠 해제 | - |
| `evt_fairy_ring` | 버섯들이 둥글게 자라난 신비한 요정의 고리를 발견했습니다. 요정들이 우리의 접근을 경계하고 있습니다. | 고리 정돈 | - |
| `evt_predator_tracks` | 바닥에 거대한 맹수의 발자국과 찢긴 나무껍질이 보입니다. 발자국을 추적해 볼까요? | 발자국 추적 | - |
| `evt_cooling_vent` | 뜨거운 용암 지대 한가운데에서 시원한 지하수가 뿜어져 나오는 냉각 분출구를 발견했습니다. 잠시 쉬어갈까요? | 휴식하기 | - |
| `evt_magma_vein` | 끓어오르는 용암 틈새로 붉게 타오르는 고순도 상급 광맥이 드러나 있습니다. 채굴을 시도해 볼까요? | 마그마 채굴 | - |
| `evt_rune_console` | 유적의 방어 시스템과 연결된 고대 룬 제어반이 작동하고 있습니다. 시스템을 재가동해 볼까요? | 시스템 재가동 | - |
| `evt_clockwork_vault` | 수많은 톱니바퀴가 맞물려 돌아가는 거대한 태엽 금고를 발견했습니다. 톱니를 동기화해 볼까요? | 톱니 동기화 | - |
| `evt_frozen_survivor` | 얼음벽 아래에 눈보라에 갇혀 저체온증으로 쓰러진 조난자를 발견했습니다. 구조를 시도할까요? | 조난자 구조 | - |
| `evt_cracking_ice` | 바닥의 빙판에 거대한 균열이 생기며 무너져 내리기 시작합니다! 전력 질주로 돌파해 볼까요? | 전력 질주 | - |
| `evt_air_pocket` | 해저 동굴 천장에 산소가 가득 찬 거대한 공기주머니를 발견했습니다. 장비를 정비해 볼까요? | 장비 정비 | - |
| `evt_sunken_altar` | 심해 깊은 곳에 가라앉은 고대 해신(海神)의 제단이 푸른빛을 내뿜고 있습니다. 공물을 바쳐 볼까요? | 해신 공물 | - |
| `evt_dungeon_earthquake` | 쿠구구궁! 던전 전체가 격렬하게 흔들리며 주변 통로가 붕괴되기 시작합니다! | 흔들림 견디기 (단일) | - |
| `evt_luminous_bloom_*` | 은은한 빛을 뿜어내는 신비한 꽃이 피어있습니다. 채집 시 수호 보스가 분노합니다. 채집하시겠습니까? | 채집한다 | 지나친다 |
| `evt_hidden_seal_*` | 고대 히든 보스를 결속하고 있는 봉인의 균열에서 강력한 마력이 흘러나오고 있습니다. | 징조를 살핀다 (단일) | - |

#### 2. 선택 및 판정 결과 텍스트 (Result Story)

* **성공 결과**:
  * `evt_collapsed_mine`: *"대원들이 힘을 합쳐 낙석을 부수고 숨겨진 광맥을 개척했습니다! (채굴 효율이 상승했습니다)"*
  * `evt_sealed_chest`: *"상자의 봉인 룬을 완벽하게 해제하는 데 성공했습니다! 상자 안에서 값진 전리품을 획득했습니다."*
  * `evt_wounded_scout`: *"부상당한 정찰대원에게 비상식량을 나누어 주었습니다. 대원이 감사를 표하며 인근 지형 지도를 건네주었습니다!"*
  * `evt_fairy_ring`: *"요정들에게 해를 끼치지 않고 고리를 정돈해주자, 요정들이 우리의 흔적을 지워주고 선물을 건네주었습니다!"*
* **실패 결과 (대원/파티 피격)**:
  * `evt_sealed_chest`: *"봉인 해제에 실패하여 방어 마법이 폭발했습니다! 대원들이 피해를 입었습니다."*
  * `evt_collapsed_mine`: *"무리하게 바위를 부수려다 대규모 낙석이 무너져 내려 대원이 큰 부상을 입었습니다!"* / *"바위를 부수려다 추가 낙석이 쏟아져 대원들이 피해를 입었습니다!"*
  * `evt_magma_vein`: *"용암 광맥이 폭발하며 거대한 화염에 휩싸여 대원이 큰 부상을 입었습니다!"* / *"뿜어져 나온 열기에 대원들이 화상을 입었습니다!"*
  * `evt_clockwork_vault`: *"태엽 스프링이 오작동하여 튕겨져 나와 대원들을 타격했습니다!"*
  * `evt_sunken_altar`: *"해신의 진노를 사 수압이 급상승하며 대원들이 약화되었습니다."*
  * 일반 실패 공통: *"사건 해결에 실패하여 파티가 피해를 입었습니다."*
* **우회/지나가기 결과**:
  * `evt_collapsed_mine`: *"위험한 갱도를 뒤로하고 안전한 길로 우회하기로 했습니다."*
  * `evt_sealed_chest`: *"함정의 위험을 무릅쓰지 않고 상자를 지나쳐 가기로 했습니다."*
  * `evt_wounded_scout`: *"지금은 우리의 안전이 우선입니다. 조용히 지나쳤습니다."*
  * `evt_echo_merchant`: *"상인의 제안을 정중히 거절하고 갈 길을 계속 갔습니다."*
  * 공통 기본 우회: *"지금은 갈 길이 바쁘니 무리하지 않고 조용히 지나쳐 가기로 했습니다."*

## 3. 하급 숲 샘플 맵 외부 풀


부록 15의 하급 숲 샘플 맵이 자원 채집 활동에서 참조하는 함정 풀과 이벤트 풀은 아래 값을 사용합니다. 맵 로딩 시 같은 마스터 데이터 버전에서 모든 ID가 해석되어야 합니다.

### 3.1 함정 마스터

| 함정 ID | 이름 | 기본 가중치 | 탐지 판정 | 탐지 실패 결과 | 큰 실패 추가 결과 |
|---------|------|------------:|-----------|----------------|-------------------|
| `trap_thorn_snare` | 가시 올가미 | 35 | 최고 감각/보통 | 전열 캐릭터 최대 HP 10% 피해, 다음 전투 시작 시 둔화 4초 | 해당 캐릭터 부상 판정 |
| `trap_spore_cloud` | 포자 구름 | 30 | 최고 감각/쉬움 | 보급품 -5, 다음 전투 시작 시 전원 약화 4초 | 부상 없음 |
| `trap_falling_log` | 낙하 통나무 | 20 | 최고 감각/어려움 | 전원 최대 HP 10% 피해 | 캐릭터별 부상 판정 |
| `trap_hidden_pit` | 숨은 구덩이 | 15 | 최고 감각/어려움 | 무작위 파티원 1명 최대 HP 20% 피해, 행동권 1회 추가 소비 | 피해 대상 부상 판정 |

- 탐지 성공 시 자원 채집 경로의 해당 위험 위치를 공개하고, 대원이 해체한 뒤 피해 없이 채집을 계속합니다.
- 큰 실패는 [부록 05의 공통 탐험 판정식](05_Formulas.md#공통-탐험-판정식)에 따라 판정 실패이면서 쉬움/보통/어려움은 자연 100, 특수는 자연 98~100일 때만 발생합니다.
- 상태이상 지속시간에는 대상의 상태이상 지속 감소율을 적용합니다.

### 3.2 풀 구성

| 풀 ID | 구성 |
|-------|------|
| `trap_forest_low` | `trap_thorn_snare:35`, `trap_spore_cloud:30`, `trap_falling_log:20`, `trap_hidden_pit:15` |
| `event_pool_dun_low_forest` 공용 60% | 공용 이벤트 9종(`evt_dungeon_earthquake` 포함) |
| `event_pool_dun_low_forest` 숲 전용 40% | `evt_fairy_ring`, `evt_predator_tracks`, `evt_hidden_seal_dun_low_forest_a`, `evt_hidden_seal_dun_low_forest_b` |

이벤트 풀 안에서는 2.1의 이벤트 기본 가중치와 운 보정을 사용해 다시 정규화합니다. 일반 이벤트는 재사용 가능하고, 이미 발동한 봉인 트리거 ID만 후보에서 제외합니다.

### 3.3 하급 숲 몬스터 편성 풀

| 풀 ID | encounter ID | 가중치 | 구성 |
|-------|--------------|-------:|------|
| `pool_forest_low_normal_a` | `enc_slime_swarm` | 40 | `mon_slime` 3~4 |
| `pool_forest_low_normal_a` | `enc_orange_pack` | 35 | `mon_orange_mushroom` 2~3 |
| `pool_forest_low_normal_a` | `enc_horned_patrol` | 25 | `mon_horned_mushroom` 1~2 + `mon_slime` 1~2 |
| `pool_forest_low_normal_b` | `enc_green_pack` | 35 | `mon_green_mushroom` 1 + `mon_slime` 2~3 |
| `pool_forest_low_normal_b` | `enc_orange_horned` | 35 | `mon_orange_mushroom` 1~2 + `mon_horned_mushroom` 1 |
| `pool_forest_low_normal_b` | `enc_slime_dense` | 30 | `mon_slime` 4 |
| `pool_forest_low_inner` | `enc_stump_elite` | 25 | `mon_stump` 1 |
| `pool_forest_low_inner` | `enc_orange_alpha` | 40 | `mon_orange_mushroom` 3 + `mon_horned_mushroom` 1 |
| `pool_forest_low_inner` | `enc_green_coven` | 35 | `mon_green_mushroom` 2 + `mon_slime` 1~2 |

일반 이벤트 원본은 `master/events.json`이며 생성기가 일반 이벤트 19종에 던전별 A/B 40종을 합쳐 이벤트 59종·선택지 63개·던전 이벤트 풀 참조 260개를 만듭니다. 몬스터 확장, 던전별 후보, 히든 보스, 차원 보스, 몬스터별 드롭은 각각 `MonsterFullData.csv`, `DungeonMonsterPoolData.csv`, `DungeonHiddenBossPoolData.csv`, `DungeonDimensionalBossPoolData.csv`, `MonsterDropData.csv`가 현재 권위입니다. 런타임 `DungeonContentRepositoryLogic`은 타입·중복·FK·던전별 풀 범위와 BASE/HIDDEN 드롭 커버리지를 모두 검증한 뒤에만 게시합니다.


---

## 몬스터 공격 데이터 계약

`basicAttackJson`과 `patternsJson`은 `selector`, `hit_type`, `box_width`,
`box_height`, `max_targets`를 소유한다. 적 선택은 기본적으로 `NEAREST_ENEMY`이며
공중 몬스터도 지상 몬스터와 동일한 x 구간 판정을 사용한다.
