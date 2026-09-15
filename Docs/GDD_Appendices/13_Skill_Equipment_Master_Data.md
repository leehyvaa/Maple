# 부록 13. 스킬 · 장비 마스터 데이터

## 보유 스킬 확인·일반 슬롯 변경 UI (2026-09-15)

- 수동 몬스터 전투의 배치 준비 화면에서 캐릭터를 클릭하면 해당 출전 대원의 보유 스킬 창(`SkillLoadoutUI`)을 연다. 닫으면 선택한 대원과 배치 좌표를 유지하며, 창이 열린 동안 전투 시작은 차단한다.
- 본부 정비의 캐릭터 탭에서도 **스킬 관리** 버튼으로 같은 창을 연다.
- 탐험 중인 출전 대원은 기존 잠금을 유지한다. 전투 준비 화면에서는 확인만 가능하고, 탐험 종료 후 본부에서 일반 슬롯을 변경한다.
- 일반 슬롯 1~5와 별도 고유 스킬 1개를 모두 표시한다. 행을 선택하면 이름과 효과 설명을 표시하고 빈 슬롯·승급 잠금 상태를 구분한다. 고유 스킬은 확인 전용이며 교체·제거 불가다.
- 일반 슬롯 → 보유 스킬석 → 변경 내용 확인 → 확정 순서다. 보유 스킬석은 4개씩 페이지로 표시한다. 무료 선택 교체나 고유 스킬 재추첨은 제공하지 않는다.
- 기존 `RequestUseSkillStone`을 재사용한다. 서버가 소유권·출전 잠금·재고 버전·스킬석 수량·무기/스탯 조건·승급별 슬롯 제한을 검사한다. 정상 사용은 스킬석 1개를 소모하며, 중복은 기존 파편 규칙으로 전환한다. 교체에 따른 숙련도 초기화·환급도 기존 규칙을 적용한다.
- 최신 계정 스냅샷으로 열고 성공 응답으로 보유 스킬과 재고를 갱신한다. 취소는 자원을 소모하지 않으며 늦게 도착한 다른 요청의 응답은 화면에 적용하지 않는다.

## 현재 적용: 생성 고유 스킬 (2026-09-15)

신규 생성 고유 스킬은 전사·도적·궁수·마법사·해적의 1차 스킬 29종(6/6/6/6/5) 중 스킬별 동일 확률로 1개를 지급합니다. 시작 대원과 스카우트 모두 적용하며, 직업 분기 간 중복은 원본 스킬 ID로 제거합니다. 계열별 동일 확률 추첨은 아닙니다. 생성 시드가 같으면 같은 결과를 반환하고, 기존 캐릭터의 18종 고유 스킬은 보존합니다. 저장 ID는 `unique_first_job_<원본ID>`입니다. 생성 Lv1·승급 Lv+1·최대 Lv5 및 전승 레벨 변환은 유지합니다. 랜덤 지급·저장·성장/전승 식별과 메이플 이름/아이콘 조회를 지원합니다. MP 발동 cue는 보유 고유 스킬 ID를 전달하고, 해당 원본의 시전자·타격 이펙트를 공격/시전 모션 시작 신호에 맞춰 한 번 재생합니다. 패시브는 MP·행동을 소모하지 않습니다. HP회복량향상은 전투 중 10초마다 Lv×3 HP를 회복하고 퀵모션은 명중·회피를 각각 Lv×1%p 증가시킵니다(Lv1~5). 다른 원본 스킬의 전투 효과는 미연결입니다.


> 관련 본문: 스킬 시스템, 장비 시스템, 전투 시스템
> 밸런스 버전: BALANCE_0.2.0

이 문서는 초기 구현에 사용하는 실제 스킬과 장비 템플릿의 정식 마스터 데이터입니다.

> 런타임 단일 원본은 `master/skills.json`, `master/equipment.json`입니다. 아래 자연어 표는 검토용 표시이며 서버가 파싱하지 않습니다.

---
## 1. 실제 스킬 마스터 데이터

### 1.1 전투 효과 공통값

| 키 | 값 | 설명 |
| --- | --- | --- |
| `CRITICAL_DAMAGE_MULTIPLIER` | 1.50 | 치명타 시 최종 피해 배율 |
| `WEAKEN_DEFAULT` | 주는 피해 -15% | 같은 ID는 강한 값만 적용 |
| `VULNERABLE_DEFAULT` | 받는 피해 +15% | 최종 피해 증가 |
| `SLOW_DEFAULT` | 이동속도·평타속도 -20% | 민첩 공식과 별도 |
| `STUN_DEFAULT` | 1.0초 행동 불가 | 상태 지속 감소 적용 |
| `MANA_SEAL_DEFAULT` | 3.0초 액티브 스킬 불가 | 평타 가능 |
| `SHIELD_CAP` | 대상 최대 HP의 40% | 서로 다른 보호막 합산 상한 |
| `BUFF_REFRESH_RULE` | 강한 수치 우선, 지속시간 갱신 | 동일 effect_id 기준 |


### 1.2 일반 슬롯 스킬 39종

`쿨타임 -`는 패시브입니다. 공격 스킬에 별도 속성이 없으면 기존 규칙대로 무기 속성을 적용합니다.

궁극 스킬에는 스탯 요구 조건이 없고, 대신 **5번 슬롯에만 장착**할 수 있습니다(4차 승급으로 해금). 액티브 스킬은 1·3·5번 슬롯에만, 패시브 스킬은 모든 슬롯에 장착할 수 있습니다. 슬롯 해금 차수와 허용 규칙은 `SkillSlotUnlockData`가 소유합니다 — [부록 09 §승급별 스킬 슬롯 해금 및 슬롯 성격](09_Character_Growth_Details.md#승급별-스킬-슬롯-해금-및-슬롯-성격) 참조.

**아래 표의 "정확한 효과"는 숙련도 Lv1 기준값입니다.** 슬롯 스킬에는 Lv1~10 숙련도가 있고,
Lv2 이상에서 `SkillMasteryScalingLogic`이 아래 §1.2.1 배율을 적용합니다.

#### 1.2.1 슬롯 스킬 숙련도 (Lv1~10)

숙련도는 **스킬이 아니라 슬롯**에 붙습니다 — `Characters` payload의 `skillSlotMetadata[slotN]`이
`{skillId, masteryLevel, masteryExp}`를 들고, `skillId`가 그 슬롯의 현재 스킬과 다르면 기록이 초기화됩니다.
따라서 **스킬을 교체하면 숙련도는 사라집니다.** 대신 그 슬롯에 투입된 누적 경험치의
`MASTERY_SWAP_REFUND_BP`(50%)만큼이 숙련의 돌로 환급됩니다(내림).

곡선과 배율은 `SkillMasteryRuleData`가 소유합니다. `requiredExp`는 **그 레벨에서 다음 레벨로** 가는 비용이고,
Lv10의 `0`이 상한 표시입니다. Lv1→Lv10 총비용은 6,200 exp(= 숙련의 돌 62개)입니다.

| 레벨 | 다음 레벨 비용 `requiredExp` | `powerBp` | `sensitiveBp` |
| --- | --- | --- | --- |
| 1 | 100 | 10000 (±0%) | 10000 (±0%) |
| 2 | 150 | 10400 (+4%) | 10100 (+1%) |
| 3 | 220 | 10800 (+8%) | 10200 (+2%) |
| 4 | 320 | 11200 (+12%) | 10300 (+3%) |
| 5 | 460 | 11600 (+16%) | 10400 (+4%) |
| 6 | 660 | 12000 (+20%) | 10500 (+5%) |
| 7 | 950 | 12400 (+24%) | 10600 (+6%) |
| 8 | 1350 | 12800 (+28%) | 10700 (+7%) |
| 9 | 1900 | 13200 (+32%) | 10800 (+8%) |
| 10 | 0 (상한) | 13600 (+36%) | 10900 (+9%) |

두 배율은 적용 대상이 다릅니다. `powerBp`는 피해·회복·보너스 스탯처럼 **출력 크기**인 필드를 곱하고,
`sensitiveBp`는 경감·저항·지속시간처럼 보수적으로 다뤄야 하는 필드에 쓰이며 쿨타임에는 **나눠서** 적용합니다.
원소 분배 비율, 관통 감쇠, 타격 횟수, 히트박스 형태는 숙련도로 움직이지 않습니다.

경험치는 두 경로로 들어옵니다.

| 경로 | 규칙 |
| --- | --- |
| 던전 정산 | 캐릭터가 받은 런 경험치의 `MASTERY_RUN_EXP_SHARE_BP`(25%)를 풀로 만들고, 숙련 가능한 슬롯 수로 **균등 분할**합니다. 스킬을 많이 든 캐릭터는 슬롯당 더 느리게 오릅니다. 캐릭터가 최대 레벨이어도 이 분배는 계속됩니다. |
| 숙련의 돌 | `mastery_stone` 1개 = `MASTERY_STONE_EXP`(100) exp. 등급 분화는 없습니다. 던전 드랍과 상점 구매로 얻습니다 — 보급 상점 `SUPPLY_MASTERY_STONE`(원정대 토큰 300 / 1개), 캐시 상점 `CASH_MASTERY_STONE`(차원 결정 20 / 5개). |

상한 초과 경험치는 이월되지 않고 버려집니다. 잠긴 슬롯도 숙련도는 올라갑니다 — 숙련은 스킬을 들고 다니는 것으로
쌓이고, 잠긴 슬롯을 전투에서 배제하는 것은 승급 규칙의 몫입니다.

시스템 상수는 `SkillSystemRuleData`가 소유합니다: `MASTERY_MAX_LEVEL` 10, `MASTERY_STONE_EXP` 100,
`MASTERY_RUN_EXP_SHARE_BP` 2500, `MASTERY_SWAP_REFUND_BP` 5000.

| ID | 이름 | 등급 | 유형 | 대상/AI 조건 | 쿨타임 | 정확한 효과 | 요구 조건 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| skill_power_strike | 강타 | 일반 | 액티브 | 전열 적 / 항상 | 6초 | 물리 공격 기준값 ×1.25. 무기 속성 적용. | 물리 무기 |
| skill_arc_bolt | 마력탄 | 일반 | 액티브 | 가장 가까운 적 / 항상 | 6초 | 마법 공격 기준값 ×1.20. 무기 속성 적용. | 마법 무기 |
| skill_minor_heal | 작은 치유 | 희귀 | 액티브 | HP 비율 최저 아군 / 75% 미만 | 8초 | (기본 회복 18 + 지능×3) ×1.00. | 없음 |
| skill_guard | 방어 태세 | 일반 | 패시브 | 자신 | - | 물리 피해 감소 +8%, 마법 피해 감소 +4%. | 없음 |
| skill_quick_step | 재빠른 발놀림 | 일반 | 패시브 | 자신 | - | 최종 회피율 +5%p. | 없음 |
| skill_watch_magic | 경계마법 | 희귀 | 패시브 | 소대 | - | 경계휴식 중 받는 기습 공격력 보너스를 추가 5%p 감소. 기존 규칙과 동일. | 지능 8 |
| skill_precise_shot | 정밀 사격 | 희귀 | 액티브 | 공중형/회피 최고 적 우선 | 7초 | 물리 기준값×1.05 + 감각×0.6 + 민첩×0.6, 명중 +15%p. | 원거리 물리 무기 |
| skill_brace_barrier | 버팀막 | 희귀 | 액티브 | 자신 / HP 70% 미만 | 10초 | 보호막 = 최대 HP 12% + 체력×1.5, 5초 지속. | 없음 |
| skill_weakening_mark | 약화 표식 | 희귀 | 액티브 | 공격력 최고 적 | 10초 | 마법 기준값×0.75 피해 후 약화 15%, 4초. | 없음 |
| skill_ore_appraisal | 광맥 감별 | 희귀 | 패시브 | 소대 | - | 최종 채광량 ×1.08. 같은 스킬은 파티 내 1회만 적용. | 힘 또는 감각 8 |
| skill_light_pack | 가벼운 짐 | 희귀 | 패시브 | 소대 | - | 노드 이동 보급품 비용 -1. 파티 합산 최대 -2, 최소 비용 1. | 체력 8 |
| skill_lucky_pouch | 행운의 주머니 | 희귀 | 패시브 | 소대 | - | 추가 일반 자원 묶음 확률 +5%p. 파티 합산 최대 +15%p. | 운 8 |
| skill_shadow_attack | 그림자 습격 | 영웅 | 액티브 | 후열 적 우선 | 8초 | 물리 기준값×1.35 + 감각×0.7 + 민첩×0.7. 기습 전투면 최종 피해 +15%. | 물리 무기, 감각 10 |
| skill_lucky_heal | 행운의 치유 | 영웅 | 액티브 | HP 비율 최저 아군 / 70% 미만 | 10초 | (기본 회복 20 + 지능×3)×1.00 + 운×1.0. 행운형. | 지능 10 |
| skill_shield_bash | 방패 강타 | 영웅 | 액티브 | 전열 적 | 9초 | 물리 기준값×1.10 + 체력×0.8, 기절 0.8초. | 근접 물리 무기, 체력 10 |
| skill_chain_lightning | 연쇄 돌풍 | 영웅 | 액티브 | 적 최대 3명 | 10초 | 주 대상 마법×1.15, 추가 대상 2명에 각각 ×0.65. 바람 50%. | 마법 무기, 지능 11 |
| skill_ice_lance | 빙결창 | 영웅 | 액티브 | 가장 가까운 적 | 8초 | 마법 기준값×1.30, 얼음 50%, 둔화 20% 4초. | 마법 무기, 지능 11 |
| skill_field_triage | 응급 처치 | 영웅 | 액티브 | 모든 아군 / 평균 HP 70% 미만 | 14초 | 각 대상 (기본 회복 10 + 지능×3)×0.55 + 감각×0.5. | 지능 10 |
| skill_hunters_mark | 사냥꾼의 표식 | 영웅 | 액티브 | 최대 HP가 가장 높은 적 | 12초 | 공격 기준값×0.40 피해 후 취약 12%, 6초. 무기 타입 적용. | 감각 10 |
| skill_detox_method | 대지의 가호 | 영웅 | 패시브 | 자신 | - | 상태이상 지속 감소 +15%, 땅 저항 +10%. | 체력 10 |
| skill_veteran_gatherer | 노련한 채집가 | 영웅 | 패시브 | 소대 | - | 파밍 Stage 1~2의 하급/상급 광석 수량 ×1.12. 희귀 확률에는 미적용. | 힘 11 |
| skill_guardian_challenge | 수호자의 도전 | 영웅 | 액티브 | 자신 (반경 6.5 내 적 최대 6명) | 12초 | 반경 6.5 내 적을 최대 6명까지 도발해 8초 동안 자신을 노리게 만듭니다. 피해는 없습니다. | 체력 10 |
| skill_rally | 집결 | 영웅 | 액티브 | 모든 아군 / 전투 시작 2초 후 | 15초 | 주는 피해 +8%, 회복량 +8%, 5초. | 감각 또는 지능 10 |
| skill_executioner_blow | 처형의 일격 | 전설 | 액티브 | HP 비율 최저 적 | 12초 | 물리 기준값×1.70. 대상 HP 35% 미만이면 최종 피해 +25%. | 물리 무기, 힘 15 |
| skill_meteor_fragment | 운석 파편 | 전설 | 액티브 | 반경 3.5 내 모든 적 | 14초 | 마법 기준값×1.45, 화염 50%, 취약 8% 4초. | 마법 무기, 지능 15 |
| skill_sanctuary | 성역 | 전설 | 액티브 | 모든 아군 / 평균 HP 65% 미만 | 16초 | 각 대상 (기본 회복 25 + 지능×3)×0.75 + 체력×0.6, 최대 HP 8% 보호막 5초. | 지능 15 |
| skill_phantom_volley | 환영 연사 | 전설 | 액티브 | 후열/공중형 우선 | 11초 | 3연타 총 물리×1.65 + 감각×0.7 + 민첩×0.7, 명중 +25%p. | 원거리 물리 무기, 민첩 15 |
| skill_fortress | 철벽 | 전설 | 패시브 | 자신/소대 | - | 자신 물리·마법 피해 감소 +12%. 전열일 때 후열 대상 피해의 15%를 자신에게 이전. | 체력 15 |
| skill_mana_seal | 마나 봉인 | 전설 | 액티브 | 액티브 스킬 수가 가장 많은 적 | 13초 | 마법 기준값×0.95, 마나봉인 2.5초. | 지능 15 |
| skill_treasure_resonance | 보물 감응 | 전설 | 패시브 | 소대 | - | 운 적용 대상 희귀 보상 기본 가중치 +15%, 추가 일반 묶음 +8%p. 파티 내 1회. | 운 15 |
| skill_pathfinder_insight | 길잡이의 통찰 | 전설 | 패시브 | 소대 | - | 파티 기동력 +2, 함정/주변 정보 판정 +5%p, 탈출 포트 탐지용 실전 감각 +3으로 취급. | 감각 15 |
| skill_titan_breaker | 거신 파쇄 | 궁극 | 액티브 | 전열/보스 우선 | 18초 | 물리 기준값×2.15, 대상 물리 피해 감소 20%p 무시. | 5번 슬롯 전용, 근접 물리 무기 |
| skill_perfect_pursuit | 완전 추적 | 궁극 | 액티브 | 회피 최고/후열 적 | 12초 | 물리×1.75 + 감각×0.75 + 민첩×0.75. 대상 회피율 80% 무시, 명중 +20%p. | 5번 슬롯 전용, 물리 무기 |
| skill_arcane_convergence | 비전 수렴 | 궁극 | 액티브 | 모든 적 | 18초 | 마법 기준값×1.95. 자체 속성은 없으며 무기 속성을 적용. | 5번 슬롯 전용, 마법 무기 |
| skill_unbreakable_oath | 불굴의 맹세 | 궁극 | 액티브 | 모든 아군 / 평균 HP 70% 미만 | 20초 | 6초 동안 자신 피해 감소 +25%, 후열 아군 피해 감소 +15%, 자신 최대 HP 15% 보호막. | 5번 슬롯 전용 |
| skill_master_explorer | 대탐험가 | 궁극 | 패시브 | 소대 | - | 함정·유적·이벤트 판정 +12%p, 탈출 포트 탐지 거리 +1노드(최대 4), 숨겨진 보상 가중치 +20%. | 5번 슬롯 전용 |
| skill_miracle_of_fortune | 행운의 기적 | 궁극 | 액티브 | 모든 아군 / 평균 HP 60% 미만 | 20초 | 각 대상 (기본 회복 30 + 지능×3)×0.90 + 운×1.2 + 파티 운 합×0.15. 25%로 상태이상 1개 해제. 행운형. | 5번 슬롯 전용 |
| skill_golden_vein | 황금 광맥 | 궁극 | 패시브 | 소대 | - | 파밍 희귀 자원 기본 확률 +8%p, 희귀 보상 가중치 +25%, 추가 일반 묶음 +15%p. 파티 내 1회. | 5번 슬롯 전용 |
| skill_guardians_grace | 수호자의 은총 | 궁극 | 액티브 | HP 비율 최저 아군 / 55% 미만 | 17초 | (기본 회복 35 + 지능×3)×1.10 + 체력×0.7, 대상이 전열이면 6초간 피해 감소 +15%. | 5번 슬롯 전용 |

#### 코드용 타기팅·태그 매핑

| 스킬 ID | `target_selector` | `tags` |
|----------|-------------------|--------|
| `skill_power_strike` | `NEAREST_ENEMY` | `physical` |
| `skill_arc_bolt` | `NEAREST_ENEMY` | `magic` |
| `skill_minor_heal` | `LOWEST_HP_RATE_ALLY` | `magic, heal, support` |
| `skill_guard` | `SELF` | `guard, defense, sustain` |
| `skill_quick_step` | `SELF` | `mobility, evasion` |
| `skill_watch_magic` | `ALL_ALLIES` | `magic, support, scout` |
| `skill_precise_shot` | `NEAREST_ENEMY` | `physical, precision, scout` |
| `skill_brace_barrier` | `SELF` | `shield, defense, sustain` |
| `skill_weakening_mark` | `HIGHEST_ATTACK_ENEMY` | `magic, support` |
| `skill_ore_appraisal` | `ALL_ALLIES` | `mining, scout, reward` |
| `skill_light_pack` | `ALL_ALLIES` | `sustain, mobility` |
| `skill_lucky_pouch` | `ALL_ALLIES` | `fortune, reward, lucky` |
| `skill_shadow_attack` | `NEAREST_ENEMY` | `physical, scout, precision` |
| `skill_lucky_heal` | `LOWEST_HP_RATE_ALLY` | `magic, heal, lucky, fortune` |
| `skill_shield_bash` | `NEAREST_ENEMY` | `physical, guard, defense` |
| `skill_chain_lightning` | `CHAIN_NEAREST_ENEMIES` | `magic, wind` |
| `skill_ice_lance` | `NEAREST_ENEMY` | `magic, precision, ice` |
| `skill_field_triage` | `ALL_ALLIES` | `magic, heal, support` |
| `skill_hunters_mark` | `HIGHEST_MAX_HP_ENEMY` | `physical, scout, support` |
| `skill_detox_method` | `SELF` | `defense, sustain` |
| `skill_veteran_gatherer` | `ALL_ALLIES` | `mining, reward` |
| `skill_rally` | `ALL_ALLIES` | `support, sustain` |
| `skill_executioner_blow` | `LOWEST_HP_RATE_ENEMY` | `physical` |
| `skill_meteor_fragment` | `NEAREST_ENEMY` | `magic, fire` |
| `skill_sanctuary` | `ALL_ALLIES` | `magic, heal, shield, sustain` |
| `skill_phantom_volley` | `NEAREST_ENEMY` | `physical, precision, scout` |
| `skill_fortress` | `SELF` | `guard, defense, sustain` |
| `skill_mana_seal` | `MOST_ACTIVE_SKILLS_ENEMY` | `magic, support` |
| `skill_treasure_resonance` | `ALL_ALLIES` | `fortune, reward, scout` |
| `skill_pathfinder_insight` | `ALL_ALLIES` | `scout, mobility, trap` |
| `skill_titan_breaker` | `NEAREST_ENEMY` | `physical, guard` |
| `skill_perfect_pursuit` | `HIGHEST_EVASION_ENEMY` | `physical, precision, mobility` |
| `skill_arcane_convergence` | `ALL_IN_BOX_ENEMIES` | `magic` |
| `skill_unbreakable_oath` | `ALL_ALLIES` | `guard, defense, shield, sustain` |
| `skill_master_explorer` | `ALL_ALLIES` | `scout, trap, reward` |
| `skill_miracle_of_fortune` | `ALL_ALLIES` | `magic, heal, fortune, lucky` |
| `skill_golden_vein` | `ALL_ALLIES` | `mining, fortune, reward` |
| `skill_guardians_grace` | `LOWEST_HP_RATE_ALLY` | `magic, heal, defense, sustain` |

- 광역 스킬은 기본 선택기로 중심 대상을 정한 뒤 구조화 효과의 `area_selector=ALL_IN_RADIUS`와 `radius`를 사용합니다.
- 연쇄 스킬은 `max_targets`, 자가/소대 패시브는 적용 범위와 중첩 정책을 JSON 필드로 저장합니다.
- 선택기 의미와 결정적 동점 처리는 [부록 18의 target selection](18_Technical_Design_Document.md#145-target-selection)을 따릅니다.


### 1.3 기존 캐릭터용 고유 스킬 18종

고유 스킬의 **생성 등급은 희소성 표기일 뿐이며 성능차가 없습니다.** 일반 12종과 희귀 6종은 같은 파워 예산을 쓰고,
캐릭터 생성 시 희귀를 타고날 확률만 1/5입니다(전 잠재력 밴드 공통 `{"COMMON":80,"RARE":20}`).

고유 스킬의 성능은 **레벨**이 올립니다. 레벨은 승급마다 +1이며 각 레벨이 슬롯 스킬 등급 밴드에 대응합니다 —
Lv1 일반 / Lv2 희귀 / Lv3 영웅 / Lv4 전설 / **Lv5 궁극**. 4차 승급을 마치면 궁극급 성능에 도달합니다.
전투력 점수는 `SkillPowerScoreData`의 `UNIQUE_LEVEL` 행이 소유하며 슬롯 등급과 같은 값(20 / 40 / 80 / 150 / 260)입니다.

18종은 **주효과 op가 서로 겹치지 않습니다.** 성능을 동일화하면 같은 축의 상·하위 쌍이 사실상 같은 스킬이 되므로,
`비전핵`(마법 피해 → 실전 지능 + 쿨감)과 `행운성`(실전 운 → 추가 자원 + 파티 운)은 효과를 다시 설계했고,
`성자의 손`·`지평의 눈`은 주효과와 부효과를 교체했습니다. 단일 효과 스킬은 주효과에 예산 전부를,
두 효과 스킬은 주효과 70% + 부효과 30%로 나눕니다.

| ID | 이름 | 생성 등급 | Lv1 (일반) | Lv2 (희귀) | Lv3 (영웅) | Lv4 (전설) | Lv5 (궁극) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| unique_guard_stance | 버티기 | 일반 | 최대 HP +5% | +6.5% | +8.5% | +11% | +15% |
| unique_sharp_sense | 예민한 감각 | 일반 | 함정 판정 +3%p, 감각 +1 | +4%p, 감각 +1 | +5%p, 감각 +2 | +7%p, 감각 +2 | +9%p, 감각 +3 |
| unique_small_mana | 작은 마력 | 일반 | 마법 피해 +4% | +5% | +7% | +9% | +12% |
| unique_steady_arm | 굳센 팔 | 일반 | 물리 피해 +4% | +5% | +7% | +9% | +12% |
| unique_calm_breath | 고른 호흡 | 일반 | 상태 지속 감소 +8% | +10% | +14% | +18% | +24% |
| unique_lucky_sign | 행운의 징조 | 일반 | 파티 운 합 계산 시 +1 | +2 | +2 | +3 | +4 |
| unique_iron_blood | 철혈 | 일반 | 부상 저항 +3%p, 최대 HP +2% | +4%p, +2.5% | +5%p, +3% | +7%p, +4% | +9%p, +5% |
| unique_pathfinder | 길눈 | 일반 | 파티 기동력 +1 | 기동력 +1, 이동 보급 -1 | 기동력 +2, 이동 보급 -1 | 기동력 +2, 이동 보급 -2 | 기동력 +3, 이동 보급 -2 |
| unique_mana_flow | 마력 순환 | 일반 | 액티브 쿨타임 -4% | -5% | -7% | -9% | -12% |
| unique_field_medic | 야전 의술 | 일반 | 회복량 +7% | +9% | +12% | +15% | +21% |
| unique_ambush_instinct | 매복 본능 | 일반 | 기습 피해 +5% | +6.5%, 흔적 -1턴 | +8.5%, 흔적 -1턴 | +11%, 흔적 -2턴 | +15%, 흔적 -2턴 |
| unique_prospector | 탐광가 | 일반 | 채광량 +7%, 희귀 가중치 +3% | +9%, +4% | +12%, +5% | +15%, +7% | +21%, +9% |
| unique_vanguard_soul | 선봉의 혼 | 희귀 | 물리·마법 피해 감소 +3%p, 최대 HP +2% | +4%p, +2.5% | +5%p, +3% | +7%p, +4% | +9%p, +5% |
| unique_horizon_eye | 지평의 눈 | 희귀 | 정밀 명중 +4%p, 감각 +1 | +5%p, 감각 +1 | +7%p, 감각 +2 | +9%p, 감각 +2 | +12%p, 감각 +3 |
| unique_arcane_core | 비전핵 | 희귀 | 지능 +1, 액티브 쿨타임 -2% | 지능 +2, -2.5% | 지능 +2, -3% | 지능 +3, -4% | 지능 +4, -5% |
| unique_saints_hand | 성자의 손 | 희귀 | 초과 회복 10%를 보호막, 회복량 +3% | 13%, +4% | 17%, +5% | 22%, +7% | 30%, +9% |
| unique_shadow_sovereign | 그림자 군주 | 희귀 | 회피 +3%p, 기습 피해 +2% | +4%p, +2.5% | +5%p, +3% | +7%p, +4% | +9%p, +5% |
| unique_fortune_star | 행운성 | 희귀 | 추가 묶음 +3%p, 파티 운 합 +1 | +4%p, +1 | +5%p, +1 | +7%p, +2 | +9%p, +2 |


### 1.4 스킬석·파편 처리

- 스킬석 사용 시 해당 스킬을 즉시 획득합니다. 스탯/무기 조건을 충족하지 못하면 사용 버튼이 비활성화되며 아이템은 보관됩니다.
- 이미 보유한 스킬석을 사용하면 일반 1, 희귀 1, 영웅 1, 전설 1, 궁극은 전설 파편 3개로 변환합니다. 일반과 희귀는 같은 하급 파편(`skill_fragment_low`)을 공유합니다.
- 슬롯 만석에서 새 스킬을 거부할 때도 같은 등급 규칙의 파편을 받습니다. 전승 스킬을 거부하면 전승 레벨 밴드에 맞춰 Lv1~2는 일반, Lv3은 영웅, Lv4는 전설 규칙을 적용합니다.
- 파편 교환: 일반 스킬 지정 교환 6, 희귀 8, 영웅 10, 전설 12. 궁극은 파편 직접 교환을 제공하지 않습니다.
- 파편으로 교환한 스킬은 경험치를 추가로 주지 않습니다.

---

## 2. 실제 장비 마스터 데이터

현재 `WeaponSourceData`·`WeaponSourceVisualData`의 478행은 무기 원본·표시 자료입니다. 이것이 478종 모두 획득 가능하다는 뜻은 아닙니다. 런타임 `EquipmentCatalogData`는 전체 장비 72행이며, 그중 출시 한손검·스태프는 아래 §2.2의 20종입니다. 원본 자료, 출시 장비, 저장 호환 템플릿의 범위를 구분합니다.

공격 타입·무기 보정·드롭 허용 여부는 런타임 장비 카탈로그를 따릅니다. 기본 공격 사거리는 1칸에 `rangeBonusCells`를 더하며, 공격 간격은 실제 장비의 `base_attack_interval_sec` → `attackIntervalMs` 전달 경로를 따릅니다. 민첩으로 무기 공격 속도를 다시 계산하지 않습니다. 사거리의 이동·타기팅 반영과 효과별 예외는 [부록 17의 배치 좌표 계약](17_Runtime_Implementation_Contract.md#배치-좌표-계약)에 둡니다.

### 2.1 시작 캐릭터 장비

신규 스카우트 영입은 아래 최초 시작 대원 세트와 별도로 **기본 힘 ≥ 지능 → `wp_rust_sword`(근접), 지능 > 힘 → `wp_ash_wand`(원거리)** 무기 1개를 지급·자동 장착합니다. 직업·역할 라벨로 선택하지 않습니다. 선택용 별칭은 `EquipmentAliasData`의 `recruit_melee`·`recruit_ranged`이며 저장값은 canonical `templateId`입니다.

| 역할 라벨 | 무기 | 방어구 | 장신구 | 의도 |
| --- | --- | --- | --- | --- |
| 전위 | `wp_rust_sword` | `ar_recruit_mail` | `ac_ration_pouch` | 근접 물리, 체력·보급 학습 |
| 정찰 | `wp_hunter_shortbow` | `ar_worn_leather` | `ac_scout_lens` | 원거리·감각·정찰 학습 |
| 마법 딜러 | `wp_ash_wand` | `ar_apprentice_robe` | `ac_mana_thread` | 마법 공격·지능 학습 |


### 2.2 출시 무기 20종 (2026-09-10)

원본 요구 레벨 90 이하의 한손검 10종·스태프 10종만 일반 무기 드롭에 사용합니다. 하급은 장비 Lv.1~4, 중급은 Lv.5~7, 상급은 Lv.8~10인 콘텐츠 분류이며, 던전 등급에 따른 장비 Lv 분포는 부록 12를 유지합니다. 원본 요구 레벨은 선정 기준이고 캐릭터 장착 요구 레벨이 아닙니다(현재 `minLevel=1`).

| 분류 | 장비 Lv | 원본 ID | 이름 | 원본 요구 Lv | AD | AP | 공격 간격(초) | 기본 공격 사거리(칸) | power_score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 하급 | 1 | 1302000 | 검 | 0 | 13 | 0 | 1 | 2 | 26 |
| 하급 | 2 | 1302007 | 카알 대검 | 10 | 17 | 0 | 1 | 2 | 33 |
| 하급 | 3 | 1302002 | 바이킹 소드 | 20 | 22 | 0 | 1.05 | 2 | 44 |
| 하급 | 4 | 1302008 | 글라디우스 | 30 | 28 | 0 | 1.05 | 2 | 55 |
| 중급 | 5 | 1302009 | 트라우스 | 40 | 35 | 0 | 1.1 | 2 | 69 |
| 중급 | 6 | 1302010 | 쥬얼 쿠아다라 | 50 | 43 | 0 | 1.1 | 2 | 86 |
| 중급 | 7 | 1302011 | 네오코라 | 60 | 52 | 0 | 1.15 | 2 | 100 |
| 상급 | 8 | 1302012 | 레드 카타나 | 70 | 62 | 0 | 1 | 2 | 122 |
| 상급 | 9 | 1302018 | 아츠 | 80 | 73 | 0 | 1.1 | 2 | 146 |
| 상급 | 10 | 1302023 | 프라우테 | 90 | 86 | 0 | 1.15 | 2 | 166 |
| 하급 | 1 | 1382000 | 나무 스태프 | 10 | 0 | 12 | 1.3 | 3 | 23 |
| 하급 | 2 | 1382004 | 고목나무 스태프 | 20 | 0 | 15 | 1.3 | 3 | 30 |
| 하급 | 3 | 1382002 | 위저드 스태프 | 25 | 0 | 20 | 1.3 | 3 | 40 |
| 하급 | 4 | 1382017 | 써클윈드 스태프 | 30 | 0 | 25 | 1.35 | 3 | 49 |
| 중급 | 5 | 1382019 | 홀 스태프 | 40 | 0 | 31 | 1.4 | 3 | 61 |
| 중급 | 6 | 1382001 | 아크 스태프 | 45 | 0 | 38 | 1.4 | 3 | 75 |
| 중급 | 7 | 1382006 | 쏜즈 | 55 | 0 | 46 | 1.45 | 3 | 89 |
| 상급 | 8 | 1382007 | 이블윙즈 | 65 | 0 | 55 | 1.3 | 4 | 110 |
| 상급 | 9 | 1382010 | 레이든 스태프 | 75 | 0 | 65 | 1.4 | 4 | 129 |
| 상급 | 10 | 1382008 | 케이그 | 85 | 0 | 76 | 1.45 | 4 | 149 |

- 공통: 무속성, 치명타율 3%, 추가 고정 옵션 없음. 한손검은 `PHYSICAL` 기본 공격과 AD, 스태프는 `MAGICAL` 기본 공격과 AP를 사용합니다.
- 사거리 = 미장착 1칸 + `rangeBonusCells`: 검 +1, 하급·중급 스태프 +2, 상급 스태프 +3. 장착 해제 시 1칸으로 돌아갑니다.
- 공격 주기는 민첩으로 줄어들지 않습니다. 엔진의 공격 간격에 비례하는 1회 피해 보정은 유지합니다. 스태프 AP는 같은 단계 검 AD의 약 88~92%로 설정해 긴 사거리와 느린 타격 빈도를 함께 반영했습니다.
- 출시 평타 기준: 기본 AD/AP 60(주능력치 20), 방어·회피 0, 이동·액티브 스킬 없는 30초/600틱. 첫 타격 2틱, 이후 `ceil(공격간격ms/50)+1`틱 간격으로 계산합니다. 투사체 비행과 피해 난수는 별도 실전 검증 대상입니다. 동일 단계 검/스태프의 이 기준 총 피해 편차는 15% 이내입니다.
- 신규 `power_score`는 같은 공격 간격의 무기 공격력 0 기준 대비 30초 추가 기대 피해를 15로 나눈 반올림 값입니다. 공통 치명타 기대 배율 1.015를 적용하고 사거리 자체의 추가 점수는 가산하지 않습니다. 생존·유틸 옵션이 없는 이번 20종의 초기 비교 기준이며, 기존 장비 점수는 보존합니다.
- Maker 30초 평타 검증(시드 417, 방어·회피·치명타 0): 프라우테 25회/4,164 피해, 케이그 20회/3,855 피해. 동일 스탯에서 차이 약 7.4%. 이는 고정 표적 기준이며 실전 파티·방어 속성·이동에 따라 달라집니다.
- 수치·선정·분포 회귀 검사: `node tools/msw/weapon_launch_regression.cjs`.

### 2.2.1 기존 호환 무기 템플릿

아래 20종은 시작 장비·기존 저장 데이터 호환용이며 `dropEnabled=false`로 일반 무기 드롭에서 제외합니다. 아래 `사거리`는 기존 x축 월드 단위 값이며 육각 보드에서는 `rangeBonusCells`가 없으므로 1칸입니다.


| ID | 이름 | Lv | 타입 | 속성/비중 | 기본 공격력 | 공격 간격 | 사거리 | 치명타 | 고정 옵션 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| wp_rust_sword | 녹슨 철검 | 1 | physical | none / 0% | 13 | 1.05초 | 0.7 | 3% | 힘 +1 |
| wp_hunter_shortbow | 사냥꾼 단궁 | 1 | physical | none / 0% | 11 | 0.95초 | 6.0 | 4% | 감각 +1 |
| wp_ash_wand | 잿빛 완드 | 1 | magic | none / 0% | 12 | 1.20초 | 5.5 | 2% | 지능 +1 |
| wp_scout_dagger | 길잡이 단검 | 2 | physical | none / 0% | 15 | 0.72초 | 0.5 | 6% | 민첩 +1 |
| wp_guard_mace | 보초 철퇴 | 2 | physical | none / 0% | 18 | 1.30초 | 0.65 | 2% | 체력 +1, 보호막 효과 +3% |
| wp_spark_rod | 돌풍 막대 | 3 | magic | wind / 30% | 22 | 1.15초 | 5.2 | 3% | 바람 스킬 피해 +4% |
| wp_frost_spear | 서리창 | 3 | physical | ice / 30% | 23 | 1.20초 | 1.2 | 3% | 정밀형 명중 +3%p |
| wp_mercenary_greatsword | 용병 대검 | 4 | physical | none / 0% | 30 | 1.55초 | 0.9 | 4% | 액티브 공격 스킬 피해 +4% |
| wp_runic_wand | 룬 완드 | 4 | magic | none / 0% | 28 | 1.10초 | 5.5 | 3% | 액티브 쿨타임 -3% |
| wp_eagle_longbow | 매눈 장궁 | 5 | physical | none / 0% | 34 | 1.00초 | 7.0 | 7% | 정밀형 명중 +6%p |
| wp_flame_blade | 화염 장검 | 5 | physical | fire / 30% | 36 | 1.08초 | 0.75 | 4% | 화염 스킬 피해 +5% |
| wp_plague_staff | 대지 지팡이 | 6 | magic | earth / 30% | 43 | 1.30초 | 5.7 | 3% | 약화 지속시간 +15% |
| wp_thunder_hammer | 질풍 망치 | 6 | physical | wind / 50% | 45 | 1.55초 | 0.7 | 3% | 기절 지속시간 +0.2초 |
| wp_shadow_twinblade | 그림자 쌍검 | 7 | physical | none / 0% | 50 | 0.62초 | 0.5 | 9% | 기습 피해 +7% |
| wp_guardian_blade | 수호자의 검 | 7 | physical | none / 0% | 54 | 1.08초 | 0.75 | 4% | 체력 +2, 보호막 효과 +6% |
| wp_frost_archon_staff | 서리군주 지팡이 | 8 | magic | ice / 50% | 65 | 1.35초 | 5.8 | 4% | 둔화 효과 +5%p |
| wp_volcanic_greatsword | 화산심장 대검 | 8 | physical | fire / 50% | 66 | 1.50초 | 0.95 | 5% | 화염 피해 +8% |
| wp_tempest_longbow | 폭풍 장궁 | 9 | physical | wind / 30% | 72 | 0.90초 | 7.2 | 9% | 감각 +2, 정밀 명중 +10%p |
| wp_worldroot_blade | 세계수 검 | 10 | physical | earth / 50% | 86 | 1.00초 | 0.8 | 6% | 힘 +4, 체력 +2, 부상 저항 +8%p |
| wp_starfall_focus | 성락 핵 | 10 | magic | wind / 50% | 88 | 1.15초 | 6.0 | 6% | 지능 +4, 감각 +2, 액티브 쿨타임 -5% |


### 2.3 방어구 템플릿

| ID | 이름 | Lv | 물리 감소 | 마법 감소 | 단일 속성 저항 | 고정 옵션 |
| --- | --- | --- | --- | --- | --- | --- |
| ar_recruit_mail | 신병 쇠사슬옷 | 1 | 8% | 2% | - | 상태이상 지속 감소 3% |
| ar_worn_leather | 낡은 가죽옷 | 1 | 5% | 3% | - | 상태이상 지속 감소 3% |
| ar_apprentice_robe | 수습 로브 | 1 | 2% | 8% | - | 상태이상 지속 감소 3% |
| ar_tracker_leather | 추적자 가죽옷 | 2 | 7% | 5% | - | 상태이상 지속 감소 5% |
| ar_ember_vest | 불씨 조끼 | 3 | 7% | 6% | 화염 저항 15% | 환경 화염 피해 -5% |
| ar_frostlined_coat | 서리안감 외투 | 3 | 6% | 7% | 얼음 저항 15% | 상태 지속 감소 6% |
| ar_runeweave_robe | 룬직조 로브 | 4 | 5% | 14% | 바람 저항 12% | 상태이상 지속 감소 8% |
| ar_bulwark_plate | 방벽 판금갑 | 5 | 20% | 7% | - | 상태이상 지속 감소 8% |
| ar_tideweave_coat | 바람직조 외투 | 5 | 10% | 14% | 바람 저항 18% | 협곡 전투 후 보급 소모 -1 |
| ar_shockmesh | 방풍 갑옷 | 6 | 14% | 14% | 바람 저항 24% | 상태 지속 감소 10% |
| ar_plaguewarden | 대지수호 흉갑 | 7 | 22% | 14% | 땅 저항 32% | 상태이상 지속 감소 12% |
| ar_glacier_mantle | 빙하 망토 | 8 | 13% | 25% | 얼음 저항 36% | 빙하 기동력 페널티 10%p 완화 |
| ar_ancient_sentinel | 고대 파수 판금 | 9 | 32% | 20% | 바람 저항 30% | 기절 지속 감소 20% |
| ar_phoenix_robe | 불사조 로브 | 9 | 18% | 32% | 화염 저항 40% | 회복량 +6% |
| ar_world_aegis | 세계수 방벽갑 | 10 | 38% | 30% | 땅 저항 50% | 환경 피해 감소 15%, 상태이상 지속 감소 20% |


### 2.4 장신구 템플릿

| ID | 이름 | Lv | 고정 옵션 |
| --- | --- | --- | --- |
| ac_copper_luck_ring | 구리 행운반지 | 1 | 운 +1 |
| ac_scout_lens | 정찰 렌즈 | 1 | 감각 +1, 함정 판정 +2%p |
| ac_mana_thread | 마력실 부적 | 1 | 지능 +1, 마법 피해 +2% |
| ac_ration_pouch | 보급 주머니 | 1 | 시작/최대 보급품 +3. 파티 합산 최대 +10 |
| ac_miner_charm | 광부의 부적 | 2 | 힘 +1, 채광량 ×1.05 |
| ac_ember_talisman | 불씨 부적 | 3 | 화염 저항 10%, 화산 환경 피해 -5% |
| ac_frost_talisman | 서리 부적 | 3 | 얼음 저항 10%, 빙하 기동력 페널티 5%p 완화 |
| ac_runic_decoder | 룬 해독기 | 4 | 지능 +2, 유적/마법 기믹 +6%p |
| ac_healer_brooch | 치유사의 브로치 | 4 | 지능 +1, 회복량 +5% |
| ac_path_compass | 길잡이 나침반 | 5 | 감각 +2, 발견한 노드의 인접 링크 위험도 공개 |
| ac_swift_anklet | 질주 발찌 | 5 | 민첩 +2, 파티 기동력 +1. 동일 효과는 최고값만 |
| ac_antidote_seal | 대지 인장 | 6 | 땅 저항 18%, 상태 지속 감소 12% |
| ac_pearl_breather | 등반 부적 | 6 | 체력 +2, 협곡 이동 보급품 비용 -2 |
| ac_treasure_ring | 보물감응 반지 | 7 | 운 +3, 희귀 보상 가중치 +8% |
| ac_escape_sigil | 탈출 인장 | 8 | 민첩 +3, 후퇴 판정 기동력 +2, 성공 비용 -2 |
| ac_watchers_monocle | 감시자의 단안경 | 9 | 감각 +4, 정밀 명중 +8%p, 흔적 해석 결과 +1단계 |
| ac_crown_fortunate_paths | 행운길의 관 | 10 | 운 +4, 감각 +2, 추가 일반 묶음 +12%p, 좋은 이벤트 가중치 +12% |


### 2.5 장비 생성·획득 규칙

- 초기 버전은 옵션 수치 랜덤폭을 사용하지 않습니다. 같은 템플릿은 같은 수치입니다.
- 방어구 기본 옵션에는 HP나 체력·힘·민첩·지능·감각·운을 직접 넣지 않습니다. 방어구는 물리/마법 피해 감소, 단일 속성 저항, 환경 피해 감소, 상태이상 지속 감소에 집중합니다.
- 장비 인스턴스에는 `template_id`, `equipment_level`, `bound_state`, `engravingSockets` (3개 독립 소켓 배열)만 개별 저장합니다.
- 시작 장비는 계정 귀속이며 분해할 수 없습니다.
- 일반 드롭 장비는 획득 후 자유롭게 캐릭터 간 이동할 수 있지만 탐험 스냅샷에 들어간 장비는 해당 탐험 완료 전까지 다른 소대에 중복 장착할 수 없습니다.
- 장신구의 파티 효과는 같은 effect_id에서 최고값 또는 명시된 합산 상한만 적용합니다.
- 모든 템플릿은 `master/equipment.json`에 정수 `power_score`를 가집니다. 매칭 전투력은 장비 레벨×25가 아니라 이 값을 합산합니다.
- `power_score`는 기준 스탯 세트의 30초 전투·생존·유틸 시뮬레이션으로 산정하고, 같은 레벨 장비라도 공격 간격·옵션에 따라 달라질 수 있습니다.
- `power_score` 조정은 실제 피해/옵션 수치를 바꾸지 않으며 매칭과 AI 위험 판단만 보정합니다.
- 동일 레벨·동일 실전 스탯·무속성 무기의 평타 DPS 편차가 15%를 넘으면 `power_score`로 숨기지 않고 무기 공격력 자체를 먼저 조정합니다.

---

## 평지 전투 스킬 스키마

| 필드 | 계약 |
|---|---|
| `targetParamsJson.hitType` | `SINGLE` 또는 `AREA` |
| `boxWidth`, `boxHeight` | 월드 유닛. 판정은 `boxWidth`로 만든 x 구간만 사용 |
| `maxTargets` | 범위 공격 몹 카운트. 기본 6 |
| `taunt` | `radiusMilli`, `durationTicks`, `maxTargets` |
| `reposition` | `mode`, `offsetMilli`, 선택적 연출 전용 `yOffsetMilli` |

| 스킬 | 대상 | 핵심 |
|---|---|---|
| `skill_guardian_challenge` | `SELF` | 반경 6500, 80틱, 최대 6명 도발 |
| `skill_shadow_attack` | `NEAREST_ENEMY` | `BEHIND_TARGET` 순간이동 후 즉시 재타겟 |

장비 사거리는 `reachMilliOverride → WeaponReachRuleData 타입 표준 → 기존 range 환산` 순서다.

### 공격 박스 내 선택자

| 런타임 규칙 | 박스 후보 처리 |
|---|---|
| `NEAREST` | x 거리, `stableIndex` 순 1명 |
| `LOWEST_HP` | HP 비율 최저 1명 |
| `HIGHEST_ATTACK` / `HIGHEST_MAX_HP` / `HIGHEST_EVASION` | 해당 값 최고 1명 |
| `MOST_ACTIVE_SKILLS` | 액티브 스킬 수 최고 1명 |
| `RANDOM_STABLE` | `stableIndex` 정렬 후보에서 RNG 1회 |
| `CHAIN_NEAREST` | 박스 내 최초 최근접 뒤 인접 확산, `maxTargets` 상한 |
| `ALL_IN_BOX_ENEMIES` | 박스 안 전원, 최근접 우선으로 `maxTargets` 상한 |

`ALL_ENEMIES` 명칭은 전장 전체 타격으로 오해되므로 데이터 계약에서 폐기한다. 처형의 일격과
완전 추적은 물리 무기 reach 이상인 `boxWidth=7`, 마나 봉인은 마법 무기 reach 이상인
`boxWidth=6`을 사용한다.

### 장비 각인 계승 (2026-09-14)

`EngravingInheritanceLogic`은 같은 부위의 동급 이상 장비로 각인 3칸을 옵션·티어·수치 그대로 이동한다. 빈 칸도 포함하며 대상의 기존 각인은 교체한다. 원본 장비와 10,000 메소를 소모한다. 양쪽 장비는 미장착·미잠금이어야 하고 혼돈 선택 대기가 없어야 한다. 대상의 기본 능력치·레벨은 유지한다. 원본이 계정 귀속이면 대상도 귀속·분해 불가가 된다. 비용 부족·저장 실패 시 장비와 메소를 함께 보존한다.

원정대 개척 패키지의 무기는 `EquipmentCatalogLogic`의 일반 Lv.7/WEAPON 템플릿 중 1개를 선택한다. 추가 능력치나 사전 각인은 없으며 계정 귀속이다.
