# 몬스터 스킬 밸런스 v2 검증 — 2026-09-28

대상: `D:/NexonMaple/Maple`, 전투 버전 `placement-hex-56-monster-balance-v12`.

106종 효과와 등급을 적용하고 희귀도와 스킬 유형을 분리했다. 등급별 개수는 35/28/22/13/8, 유형별 개수는 액티브 78·패시브 13·궁극 15다. 바위는 시전자 최대 HP의 10%, 존속 0.5초이며 보스와 뒤 칸이 막힌 대상에는 생성하지 않는다. MP는 초당 0.3 자연 회복하고 최대 3에서 합법적인 다음 행동에 전량 소모한다.

## 로컬 검사

Python/Lupa 회귀 검사 86개 통과:

| 파일 | 통과 수 |
|---|---:|
| monster_skill_v2_effect_regression.py | 19 |
| monster_skill_v2_mana_regression.py | 7 |
| exploration/basic_attack_projectile_regression.py | 15 |
| level_up_monster_skill_regression.py | 9 |
| monster_skill_regression.py | 20 |
| exploration/monster_skill_scheduler_regression.py | 9 |
| ui/combat_effect_lifetime_regression.py | 7 |

기존 효과·스케줄러 호환 검사는 동결한 v1 fixture를 사용한다. v2 검사는 별도 효과·마나 테스트와 아래 Maker 전투 실행으로 구분한다. 효과 검사는 장애물 HP·타깃·파괴·만료, 궁극 유형, 마나 이동, 지속 피해 마지막 틱의 유닛 순서 독립성, 중첩·반사·격리·장판 이탈 등을 포함한다.

`apply_monster_skill_v2.cjs --check`, `generate_monster_skills.cjs --check`, `git diff --check` 통과.

## Maker 실행 증거

Maker Refresh → Play 후 서버 타이머에서 `MonsterSkillV2FixtureLogic:Run()` 및 `RunBattles()`를 실행했다. 2026-09-28 17:08:12 KST 로그:

```text
V2_QA_ALL106_PASS count=106 mpAfter10Seconds=3
V2_QA_BATTLE_PASS id=mon_horned_mushroom casts=1 rocks=0 areas=0 replayMatch=true
V2_QA_BATTLE_PASS id=mon_forest_mix_golem_elite casts=1 rocks=1 areas=0 replayMatch=true
V2_QA_BATTLE_PASS id=mon_hector casts=1 rocks=0 areas=1 replayMatch=true
V2_FINAL_RESULT=true nil
```

106종 각각의 실행과 MP 10초 완충을 확인했다. 대표 전투 3개는 같은 시드로 두 번 실행해 cue 결과가 일치했다. 최종 Maker build 로그는 비어 있었고 normal 로그에서 Error가 없었다. 클라이언트는 `_UIScreenStateLogic:Navigate("OPEN_SKILL_SHOWCASE", "")`로 열어 `DE-SHOWCASE OPEN sources=156 isolated=true`를 확인했다.

## 검증 한계와 변경 범위

106종 전부의 화면상 모션·이펙트를 육안으로 검수한 결과는 아니다. 바위·장판·투사체 생성 cue 및 서버 전투를 검증했으며 실제 화면의 크기와 가독성은 플레이 중 추가 확인할 수 있다. 테스트 후 Maker는 편집 모드로 복귀했다.

사용자 승인에 따라 기본 공격 투사체 선행 변경도 함께 포함한다. 별도 작업인 사각 찌르기 1.8배 크기 조정은 커밋에서 제외하고 로컬에 보존한다. GDD, 부록 12·13·17·18, Architecture Guide, StateMachine Matrix, 데이터·에셋 편집 안내 및 구현 계약을 현재 코드에 맞춰 갱신했다.
