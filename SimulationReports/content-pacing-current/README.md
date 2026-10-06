# 현재 콘텐츠 소모 속도 — 2026-10-06 재측정·조정

목표: **적극 무과금(하루 3회 접속·무료 에너지 소진·무과금 주력 3명)이 90일차 전후로 최상급 유적(`DUN_TOP_RUINS`, 권장 8,200)을 공략할 스펙에 도달**한다. 캐릭터 레벨은 여러 명을 키우는 구조라 목표가 아니며, 성장 속도는 장비 파밍으로 맞췄다. 기대값 모델 결과이며 실제 90일 플레이 기록은 아니다.

## 결과

| 일차 | 7 | 14 | 30 | 60 | 90 |
|---|---:|---:|---:|---:|---:|
| 소대 전투력 | 5,777 | 6,605 | 7,875 | 8,074 | **8,204** |
| 장비 전투력 | 2,058 | 2,565 | 2,810 | 2,888 | 2,953 |
| 슬롯 스킬 | 782 | 948 | 1,484 | 1,484 | 1,484 |
| 각인 | 189 | 339 | 573 | 693 | 759 |

- 최상급 유적 권장 전투력(8,200) 도달: **89일차**. 조정 전에는 19~20일차였다.
- 등급 첫 진입: 하급·중급·상급 1일차, 최상급 3일차. 레벨 50은 17일차, 승급 4차는 15일차.
- 하루 평균 114분·27탐험, 탐험 탈출 기대값 0.78, 접속 종료 사유는 대부분 에너지 소진.
- [일별 성장](daily_timeline.csv), [재실행 시나리오](scenario.json), [전투 곡선](combat_curves.json), [요약·가정](summary.json).

## 게임 DB 변경

| 항목 | 이전 | 현재 |
|---|---|---|
| 일반 몬스터 장비 확률 `normalEquipmentChanceBp` | 전 등급 10% | 하급 10% / 중급 5% / 상급 3% / 최상급 2% |
| 최상급 Lv10 비중(테마별) | 10~18% | 2~3.6% (×0.2, 테마 비율 유지) |
| 레벨 필요 경험치 | — | 변경 없음(중간에 올렸다가 되돌림) |

보스 장비(100%)·스킬석·경험치·승급 재료는 그대로다.

## 측정 근거

- 동결 스냅샷에서 현행 mLua로 실제 계정 생성·자동 탐험·정산을 실행한 90계정 1일 기준 표본(탐험 250회). 시작 파티로 권장의 0.3~1.0배 던전을 돌린 실제 탈출률: 1.0배 0.96, 0.73배 0.84, 0.56배 0.53, 0.50배 0.28, 0.43배 0.18, 0.30배 0.
- 위 탈출률에 맞춰 패배→실패 곡선을 `[[0.3,1.0],[0.45,0.67],[1.5,0.6]]`로 보정했다. 사냥 표본의 탐험당 일반 1.51·정예 0.73전.
- 전투 곡선은 `pacing_current_bench` 20던전 × 8시드 × 권장 0.4~1.5배. 보스는 같은 전투로 다른 소대가 HP 40%를 먼저 깎은 공유 보스에서 3회 도전을 쟀다(혼자 도전 시 40% 제거라는 보스 설계를 반영).

## 해석과 한계

- 레벨·승급·슬롯 스킬은 2~3주 안에 끝나고, 권장의 55~60% 전투력으로도 탈출률이 약 50%라 최상급 던전 파밍이 1주차부터 가능하다. 그래서 30일차에 이미 목표의 96%(7,875)이고 이후 장비 Lv10·각인으로 완만하게 오른다. 더 고른 곡선이 필요하면 던전 입장 제한이나 후반 장비 비중 조정이 필요하다.
- 모델의 슬롯 스킬은 레벨업·승급 시 최소 등급으로 근사하므로 스킬 파밍(스킬석·등급 강화)의 별도 페이스는 반영하지 않는다.
- 공유 보스 가정 없이 혼자 잡으면 승급 재료가 막혀 Lv40에서 두 달 이상 정체한다.
- 인간 기본 탈출 80%와 접속 패턴은 선언 가정이다. 일반전 부상·치료 대기는 정밀하게 모델링하지 않았다.

## 재측정

```text
python -m tools.msw.balance capture --out <snap>
python -m tools.msw.balance cohort --snapshot <snap> --scenario <기준 표본 시나리오> --out <ref>
python tools/msw/probes/ev_pipeline/pacing_current_bench.py --snapshot <snap> --initial-state <ref 계정 account.json> --out bench.json --seeds 8 --ratios 0.4,0.5,0.6,0.7,0.8,0.9,1.0,1.1,1.25,1.5
python tools/msw/probes/ev_pipeline/pacing_current_bench.py ... --out bench_shared.json --ratios 0.6,0.8,0.9,1.0,1.1,1.25 --boss-start-hp-bp 6000
python tools/msw/probes/ev_pipeline/pacing_scenario_from_bench.py --bench bench.json --boss-bench bench_shared.json --base scenario.json --out scenario.json
python -m tools.msw.balance good-player --snapshot <snap> --scenario scenario.json --reference <ref> --out <report>
```

기준 표본 시나리오([reference_scenario.json](reference_scenario.json))는 사냥(하급 숲)·실패(상급 유적)·탈출 표본(하급 용암·유적, 중급 숲·용암) 6프로필 × 15계정, 1일, `assumed_run_minutes` 12, `max_commands` 1024다. good-player는 기준 표본과 같은 스냅샷만 받으므로 DB를 바꾸면 기준 표본부터 다시 만든다.
