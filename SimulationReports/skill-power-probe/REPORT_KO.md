# 슬롯 스킬 전투력 조정 (2026-10-06)

도구: `python -B -X utf8 -m tools.msw.balance.skill_power_probe --out <폴더> --seeds 8` / `skill_power_rescale --report <probe> --log <log>`

## 방법
- 전투 속도: 측정 당시 모든 피해 ×2/3로 전투 시간을 약 1.5배로 했고, 커밋 시에는 데미지 표기를 보존하도록 같은 효과의 HP 1.5배(캐릭터 120+체력×15+힘×3, 몬스터·장신구 HP ×1.5)로 교체했다. %HP 회복·보호막의 상대 효과는 두 방식이 같다. 일반 3~7초→5~9초, 보스 17~22초→25~30초.
- 기준: 스탯 15, Lv5 무기(검/지팡이), Lv5 방어구, 고유 철벽 1단계(MP를 쓰지 않는 패시브). 슬롯 스킬은 MP 3을 고유 액티브와 공유하므로 액티브 고유를 기준으로 쓰면 스킬 가치가 왜곡된다.
- 지표: 대상 유/무 거울전(시드 8, 진영 교대)의 종료 HP 비율 차. 주스탯+체력 +3/+6의 같은 지표로 환산(1포인트 = 18점, 장비와 같은 척도).
- 단독 S, 같은 시너지 코드 지원 2개를 양쪽에 둔 고점 H(단독보다 낮으면 S). 내부 전투력 C = 0.7S + 0.3H. 물리·마법 × 1:1·3:3 평균.
- 등급 표시 전투력: 일반 50 / 희귀 70 / 영웅 100 / 전설 140 / 궁극 200 (전승·고유 단계 점수도 같은 등급값).
- 조정: ±20% 밖 스킬의 피해·지속피해·회복·보호막·버프/디버프 수치만 비율 조정(1차 ×0.4~2.5, 2차는 반응한 스킬만 누적 ×1/3~3). 쿨타임·지속시간·범위·대상 수·타수·상한·발동 조건은 유지.

## 결과: 104/127종이 ±20% 이내

초기 실측 중앙값(조정 전): 일반 66 / 희귀 76 / 영웅 91 / 전설 116 / 궁극 109.

## 범위 밖으로 남은 스킬

| 등급 | 스킬 | C | 기준 대비 |
|---|---|---:|---:|
| COMMON | 어둠의 반전 온기 (`skill_monster_mon_ruins_dark_leatty`) | 14.9 | 0.30 |
| COMMON | 마력 가속 룬 (`skill_monster_mon_stige`) | 21.2 | 0.42 |
| COMMON | 달궈진 집게 (`skill_monster_boss_normal_king_clang`) | 64.2 | 1.28 |
| RARE | 도깨비 재주 (`skill_monster_mon_ruins_blin`) | 0.0 | 0.00 |
| RARE | 저주 비늘 (`skill_monster_mon_forest_curse_eye`) | 21.8 | 0.31 |
| RARE | 집행 낙인 (`skill_monster_invader_g1_elite`) | 24.5 | 0.35 |
| RARE | 눈보라 돌풍 (`skill_monster_mon_yeti`) | 45.6 | 0.65 |
| EPIC | 엘리쟈의 침묵 (`skill_monster_mon_ruins_eliza`) | 13.7 | 0.14 |
| EPIC | 침공 나팔 (`skill_monster_invader_g2_elite`) | 16.8 | 0.17 |
| EPIC | 침식 서리 발걸음 (`skill_monster_invader_g3_scout`) | 19.0 | 0.19 |
| EPIC | 해적의 경계 (`skill_monster_mon_lava_pirate`) | 33.6 | 0.34 |
| EPIC | 상승 기류 (`skill_monster_boss_hidden_griffey__tailwind`) | 48.1 | 0.48 |
| EPIC | 충격 튕겨내기 (`skill_monster_mon_forest_copper_drake`) | 63.9 | 0.64 |
| EPIC | 혼합 암석피부 (`skill_monster_mon_forest_mix_golem`) | 78.9 | 0.79 |
| LEGENDARY | 심연의 역재생 (`skill_monster_invader_g4_scout`) | 0.0 | 0.00 |
| LEGENDARY | 영구동토 빙벽 (`skill_monster_mon_dark_yeti`) | 13.7 | 0.10 |
| LEGENDARY | 감독관의 절대영도 렌즈 (`skill_monster_invader_g3_elite`) | 60.4 | 0.43 |
| LEGENDARY | 꺼지지 않는 심지 (`skill_monster_mon_fire_pyrope`) | 62.7 | 0.45 |
| LEGENDARY | 잿빛 날개 (`skill_monster_mon_forest_jr_balrog_roster`) | 67.7 | 0.48 |
| LEGENDARY | 거울의 권능 (`skill_monster_boss_dimensional_ruins__absolute_power`) | 95.6 | 0.68 |
| ULTIMATE | 낙인 폭발 (`skill_monster_boss_dimensional_snow__void_charge`) | 63.5 | 0.32 |
| ULTIMATE | 몽환의 권능 (`skill_monster_boss_dimensional_lava__abyss_overdrive`) | 105.4 | 0.53 |
| ULTIMATE | 에너지 과부하 (`skill_monster_boss_dimensional_forest__dark_focus`) | 111.9 | 0.56 |

대부분 마나·쿨타임·침묵·아군 지원·방어 패시브로, 1:1/3:3 거울전에서 수치를 올려도 효과가 측정되지 않는 유틸이다. 탐험·보스전 가치는 이 측정에 포함되지 않는다. 시드 8의 빠른 선별이므로 개별 값은 ±10~20점 오차를 가진다.
