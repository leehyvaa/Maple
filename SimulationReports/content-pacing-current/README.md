> 2026-10-05 몬스터 스펙과 정예 피해 규칙이 변경되었습니다. 이 보고서의 이전 성장·경제 측정은 보존하지만 당시 전투 승률은 현행 스펙의 검증 자료가 아닙니다. 현행 몬스터 검증은 [몬스터 밸런스](../monster-balance-current/README.md)를 따릅니다.

# 현재 콘텐츠 소모 속도 — 1차 조정 결과

2026-10-03 게임 DB에 반영하고 최신 스킬·몬스터·물리/마법 피해 판정으로 재측정했다. 하루3회 접속하는 무과금 주력3명의 기대값 모델 결과는 **7일 Lv30, 첫 Lv50 약83일, 90일 Lv50**이다. 실제90일 플레이 기록이나 정밀 승률 인증은 아니다.

| 대상 | 이전 생성 스펙 대비 HP | 물리·마법 공격력 |
|---|---:|---:|
| 중급5던전 일반 보스 | 90% | 90% |
| 상급5던전 일반 보스 | 60% | 60% |

정본은 `RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv`의 `DUNGEON_ROLE_STAT_BP_JSON`이다. 새 보스 생성부터 적용한다. 일반·정예·히든·차원 보스, 경험치·승급 비용/재료·에너지 규칙, 무기·스킬 기믹과 속도는 이 조정으로 바꾸지 않았다. 일반3~4마리·정예2마리, 정예 등장 공격력−30%, 하급 숲1280/80% 보정, 테마 순서를 유지한다.

## 결과와 근거

| 시점 | 주력 레벨 |
|---|---:|
| 7일 | 30 |
| 30일 | 40 |
| 60일 | 40 |
| 첫 Lv50 | 83일 |
| 90일 | 50 |

- [일별 성장](daily_timeline.csv), [실제 DB 변경10개](monster_stat_changes.csv), [현재 전투 곡선](combat_curves.json), [재실행 시나리오](scenario.json), [요약과 가정](summary.json).
- 최신 동결 소스 `cedd33dafc098a87a5bf13c94f058ddcf32ea107df8ecb51f9f85e249e07c0f6`:20던전8시드, 핵심 중급/상급 유적은 겹치지 않는9~24시드를 추가해24시드로 확인했다.
- 실제 생성·탐험·정산 코드를 실행한6가상계정1일 표본:12탐험 사건 중 실제 종료11·접속 종료 중단1. 사냥 강도는 하급 숲 실제 성공4회, 실패 정산은 상급 유적 실제 실패4회만 사용했다. 중단을 실패로 바꾸지 않았다.
- 현재 사냥 표본의 일반2.25·정예0.75전/탐험, 전투 패배가 있었던 실패3회/패배9전으로 위험 계수1/3을 추정했다. 이 값은 제한 표본의 근사다.
- 성장 모델70검사 통과. Maker 실제 서버에서 보스 배율10개·조우60개·139행·정예7000bp를 확인했다: `PACING_APPLIED_NATIVE_DONE changedBoss=10 encounters=60 rules=139 eliteAttackBp=7000`(16:08:26).

## 계산 범위

무료 에너지를 우선 사용하며 유료 구매·월정액은0이다. 예비 소대는 가정하지 않았다. 주력 치료·승급으로 출정할 수 없는 때에는 에너지가 남을 수 있다. 기본 탈출80%는 인간 플레이 계획 가정이고, 자동 탐험4회 성공을 사람의 정확한 탈출률로 취급하지 않는다.

보스3회 도전 실패의 치료 대기는 실제 `HEAL_HEAVY.durationMs=7200000`을 읽는다. 누적 기대 실패가1회가 될 때 해당 접속을 종료하고 다음 접속까지 기다리는 결정론적 근사다. 일반전 부상과 재도전 후 승리한 소대의 치료, 각인 옵션별 전투 효과, 조합별 모든 상성은 정밀하게 모델링하지 않았다. 전투력 구간 사이에는 단조 보간을 쓰며 관측보다 약한 파티에 첫 승률을 그대로 부여하지 않는다.

측정 뒤 추가된 검사 cue 소유권 정리와 동일한 틱 환산 위임은 소스 대조에서 수치 변경이 없음을 확인했다. 앞으로 피해·쿨타임·드롭·성장·몬스터 수치가 바뀌면 기준 탐험과 곡선을 재측정해야 한다.

Maker 전체 빌드에는 이번 DB 조정 밖의 기존 서명 오류5건이 관측된다. 보스 생성 검증은 확인했지만 전체 빌드 오류0이라고 보고하지 않는다. 전투 재생 cue 예산 초과는 생성 승패 검증과 별도 한계다.

## 재측정

`tools/msw/probes/ev_pipeline/pacing_current_bench.py`는 동결 스냅샷과 실제 `account.json`의 `initial_state`를 받아 현행 연속Lv1~50의 합법 성장 상태로 실제 전투를 실행한다. `--start-seed`로 독립 시드를 추가할 수 있다. 새 기준 코호트가 같은 스냅샷에서 완료된 뒤 아래처럼 실행한다.

```text
python tools/msw/probes/ev_pipeline/pacing_current_bench.py --snapshot <snapshot> --initial-state <account.json> --out <new-bench.json> --seeds 16
python -m tools.msw.balance good-player --snapshot <snapshot> --scenario SimulationReports/content-pacing-current/scenario.json --reference <completed-current-reference> --out <new-report>
```

이 시나리오의 곡선은 이번 수치 전용이다. 숫자를 바꾼 다음에는 `combat_curves.json`을 새로 측정해 `by_dungeon` 곡선과 관측량을 갱신해야 한다.
