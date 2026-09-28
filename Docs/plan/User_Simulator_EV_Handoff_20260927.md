# 유저 시뮬레이터(기대값 모델) 인계서 — 2026-09-27

다른 세션은 이 문서만 읽고 이어서 작업할 수 있어야 한다. 새 세션 첫 지시 예:
"`Docs/plan/User_Simulator_EV_Handoff_20260927.md`를 읽고 §4 재실행 절차부터 이어서 진행해."

## 1. 목표 (사용자 요구 원문 요약)

- 유저 시뮬레이터를 레벨 밸런스의 **만능키**로 만든다: 몬스터·던전 권장 전투력, 원정대/캐릭터/승급 경험치, 성장 속도.
- 프로필: 라이트(하루 1시간), 소진형(재화 내에서 도는 유저, **하루 평균 플레이 시간을 수학적으로 산출**), 과금형(차원결정 1개 = 에너지 100, 보유 상한 1000, T7 장비각인).
- 원정대 레벨: 한 달 ≈ 30레벨, 1년 ≈ 100레벨, 100 이후는 훨씬 느리게(현재 데이터로 달성, 아래 §3).
- 사람은 몬스터 약 3연전 후 야영으로 HP를 채우므로 **탈출률 ~80%**가 정상.
- 라이벌 탐험대(낮음/중간/높음 3구간)는 **권장 전투력을 딱 맞췄을 때 승률 ~50%**.
- 자동 탐험 AI는 성향별로 탈출 확률이 높아야 하고, **매번 시뮬레이션을 돌리지 않도록 수학 모델로 반영**.
- 성장 정체(예: 12~17일차 모든 프로필 정지)를 찾는 것이 목적. 근거가 명확하면 던전 권장 전투력을 낮추거나 장비·스킬을 강화하는 제안을 한다.

## 2. 현재 상태

### 커밋된 것 (51a0ba84까지)

- `tools/msw/balance/good_player_model.py`
  - 야영 탈출 모델 `escape_model`: 풀피 단일 전투 승률 곡선 × 탐험당 전투 수 × 패배→실패 비율.
  - 전투력 비율별 패배→실패 곡선 `loss_failure_curve`.
  - 예비 분대 `reserve_squad`: 승급 중에는 대원을 출정시킬 수 없다(`GetExpeditionEligibility`).
  - 몬스터 드롭 각인 주문서의 기대 전투력: 소켓당 최고 티어 유지(`RollEngravingTier` + `max(oldRank,newRank)`).
  - 등급별 실시간 모델, 에너지 구매, 원정대 레벨 규칙, 정체 구간(`plateaus`) 보고.
- `tools/msw/balance/scenario_schema.py`: 위 필드 검증.
- `tools/msw/balance/tests/test_good_player_ev_model.py`: 15개 OK.
- `tools/msw/balance/scenarios/ev_profiles_365.json` 및 `.evidence.json`: 7개 프로필(light, drain_1~3, pass, mid_spender, whale).
- `tools/msw/balance/README.md` "기대값 모델 `ev_model` 확장" 절: 모델 설명.
- 게임 쪽(이전 턴에 반영·커밋)
  - 휴식 노드는 보급을 전부 회복한다(파티당 노드 1회).
  - 자동 탐험 AI의 막힌 경로 회피(`BLOCKED_HOP_AVOID_TURNS`)와 `SHELTER_HELD` 상황 보정.
  - `DEFAULT_PROFILE_COMBAT_PERCENT` = 150.
  - 에너지 구매 UI.
  - 원정대 경험치 곡선.

### 미커밋 (이번 인계에서 추가)

- `tools/msw/probes/ev_pipeline/` — 재측정 파이프라인. 원래 세션 임시 폴더에만 있던 것을 옮겼다.

| 파일 | 역할 |
|---|---|
| `escape_batch.py` | 스냅샷에서 새 계정 N개로 자동 탐험 1회씩 실행하고 결과를 JSON으로 남긴다(런당 약 35초). |
| `build_curves.py` | `dungeon_combat_bench` 결과를 역할별·등급별 단조 승률 곡선과 전투 틱 중앙값으로 만든다. |
| `fit_escape.py` | 탈출 배치 요약: 종료 원인, 역할별 전투 수·승률, 턴. |
| `build_scenario.py` | 측정값으로 `ev_profiles_365.json`의 탈출 모델, φ 곡선, 실시간 표, 예비 분대, `escape_base`를 다시 쓴다. |
| `grade_equivalence.py` | 던전별 "LOW_FOREST 권장 시점과 같은 위험도"가 되는 전투력과 권장 전투력의 비. |
| `bench_states.json` | 벤치 성장 상태 16개(레벨·승급·능력치·장비레벨·스킬등급). |
| `reference_cohort_x14.json` | 기준 코호트 시나리오(3프로필 × 14복제, 10일). |
| `rival_override_150.json` | 과거용. 현재 CSV가 이미 150이라 불필요하다. |

### 과거 결과 (구 밸런스 — 이제 무효, 비교용)

스냅샷: `14a9e667` + 탐험 AI 수정. 장비·스킬 밸런스 커밋(25b84269, 51a0ba84)과 새 전투력 기준 **이전**이다.

- 원정대 레벨: drain_2(하루 2회 접속)는 L30이 31일차, L100이 362일차로 목표 충족.
- 하루 플레이: light 33분(에너지가 바닥나 1시간을 못 채움), drain_1 33분, drain_2 64분, drain_3 72분, pass 121분, mid_spender 207분, whale 318분.
- **핵심 결함**: 4차 승급(14~34일차) 이후 모든 프로필의 전투력 성장이 사실상 멈춘다.
  - 60→365일에 +3~4%뿐이고, 드롭 각인만 남는다.
  - 메소는 연 5,800만~9억 누적되는데 쓸 곳이 없다.
  - whale은 249일차에 콘텐츠가 끝난다.
- 12~17일차 정지의 원인은 7일짜리 3차 승급 동안 파티 전원이 출정 불가였던 것이다(당시 모델에 예비 분대 없음).
- 등급별 위험도 환산(`grade_equivalence.py`): LOW 1.00 / MID 0.88 / UPPER 1.01 / **TOP 0.75**.
  - TOP 권장 전투력이 실제 위험보다 약 25% 높고, TOP_FOREST(환산 6,719)가 UP_UNDERWATER(8,190)보다 쉽다(역전).
  - 1년 도달 전투력 약 7,800~8,200은 TOP_SNOW, TOP_LAVA, TOP_UNDERWATER 권장(10,600~12,200)에 영원히 못 미친다.
- 라이벌: 파티 = 권장일 때 슬롯 평균 승률 0.66(LOW 0.868 / SIMILAR 0.518 / HIGH 0.113). 상태별 편차가 크다.
- AI 성향(LOW_FOREST 12회): MONSTER_HUNT·BALANCE 탈출 0.917(동일 행동)이다. BOSS, PARTY_HUNT, TREASURE, TREASURE_HUNTER는 전투 0회이고, BOSS와 PARTY_HUNT는 경험치 0이다.

## 3. 사용자 결정 대기

1. **TOP 권장 전투력** (재측정 후 수치로 다시 제시):
   - A: 권장 전투력을 실제 위험도로 하향한다(등급 순서가 역전된다).
   - B: 권장 전투력을 유지하고 TOP 몬스터를 약 34% 강화한다(장기 성장 콘텐츠가 필요하다).
   - C(권장): TOP을 UPPER 위(약 8,400~10,000)로 재배치하고 몬스터를 맞추며, 장기 성장(메소 소모형 강화, 은퇴·교관 순환 등)을 함께 둔다.
2. 4차 승급 이후 장기 성장 수단과 메소 소모처.
3. AI 성향 BOSS, PARTY_HUNT, TREASURE가 전투를 전혀 하지 않는 것이 의도인지.

기획 의도가 바뀌는 항목이므로 수치·문구를 먼저 제시하고 확인받은 뒤 반영한다(AGENTS.md 규칙).

## 4. 재실행 절차 (새 밸런스 기준)

모든 명령은 저장소 루트에서 실행한다. `tools/msw/balance/runs/`는 Git 제외 폴더다. 작업 폴더 `<W>`는 시스템 임시 폴더에 둔다(프로젝트 규칙). `<D>` = 오늘 날짜.

### 4.0 먼저 확인할 것 — 전투력 기준 변경

- 새 기준(`tools/msw/balance/POWER_BALANCE.md`)
  - 캐릭터 총점 = 기본 스탯 10점 + 그룹별 평균 점수 + 기존 각인 점수.
  - 장비는 `SkillPowerScoreData`의 `EQUIPMENT_<SLOT>_LEVEL` 슬롯·레벨 평균이다. 무기 L10 385, 방어구 139, 장신구 41.
  - 장비 카탈로그 캐시 `powerScore`도 이 값과 일치함을 확인했다.
- 모델의 파티 전투력(`good_player_model.py`)은 아래를 더한다. 새 기준에서도 제품 매칭 전투력과 같은 단위인지 **먼저 대조한다.**
  - `_initial_power_context`: 기준 계정의 스탯 × 10, 아이템 캐시 `powerScore`.
  - `_unique_power`와 `_expected_slot_skill_power`: `SkillPowerScoreData`.
  - `_equipment_rows`: 카탈로그 `powerScore`.
  - `_engraving_tiers`: `EngravingRuleData.powerScore`.
- 제품 쪽 기준은 `SkillGrowthRuleCatalogLogic.GetPowerScore` / `ParseSkillPowerScoreData`다. 어긋나면 모델을 고치고 테스트를 추가한다. 틀린 단위로 돌리면 모든 비율(φ, 던전 선택, 등급 환산)이 틀린다.
- 파티 최대 장비 점수가 과거 2,000에서 약 1,695(3 × (385+139+41))로 바뀌므로 1년 천장도 달라진다.

### 4.1 스냅샷

```bash
python -B -m tools.msw.balance capture --source . --out tools/msw/balance/runs/snapshot_<D>
```

- 작업 트리(미커밋 포함)를 그대로 찍는다. 다른 작업자가 밸런스를 편집 중이면 끝난 뒤 찍는다.
- 이후 모든 단계는 **같은 스냅샷**을 쓴다(기준 코호트와 분석 스냅샷이 다르면 good-player가 거절한다).

### 4.2 기준 코호트

```bash
python -B -m tools.msw.balance cohort --snapshot tools/msw/balance/runs/snapshot_<D> \
  --scenario tools/msw/probes/ev_pipeline/reference_cohort_x14.json \
  --out tools/msw/balance/runs/reference_<D> --workers 2
```

- 42/42 계정이 COMPLETE이고 FAILED 탐험 표본이 최소 1개 있어야 한다.
- `--workers 4`는 BrokenProcessPool이 났다.
- 한 계정이 ASSERTIONERROR로 미완료면 `--resume`한다.
  - 원인은 호스트 계약 결함이다: 코호트 계정 1개에서 실시간 에너지 재생이 저장되지 않는다.
  - 계속 실패하면 count를 줄여 다시 실행한다(과거 16 → 14).

### 4.3 몬스터 승률 벤치 → 곡선

```bash
REF=$(ls -d tools/msw/balance/runs/reference_<D>/accounts/p000-r000000/attempt-*/account.json | head -1)
python -B -m tools.msw.balance.dungeon_combat_bench --root . --reference-account "$REF" \
  --states tools/msw/probes/ev_pipeline/bench_states.json --seeds 16 --out <W>/bench_curve
python -B tools/msw/probes/ev_pipeline/build_curves.py <W>/bench_curve > <W>/curves.json
```

- `bench_states.json`의 `gear_level`·`skill_grades`가 새 장비·스킬 체계에서도 유효한지 먼저 확인한다(등급명 RARE/EPIC 등).
- `--root`는 소스 루트다. 과거에는 HEAD 워크트리를 썼다. 스냅샷과 같은 내용이어야 한다.

### 4.4 라이벌 벤치 (권장 = 파티)

```bash
python -B -m tools.msw.balance.dungeon_combat_bench --root . --reference-account "$REF" \
  --states tools/msw/probes/ev_pipeline/bench_states.json --seeds 16 --rival-ratios 1.0 --out <W>/bench_rival
```

- `--rival-ratios`는 라이벌만 측정한다(몬스터 곡선은 4.3에서 따로).
- 목표는 SIMILAR 밴드 약 0.5다. 벗어나면 `SnapshotMatchRuleData.DEFAULT_PROFILE_COMBAT_PERCENT`를 조정하는 후보로 보고한다(`--overrides`로 미리보기 가능).

### 4.5 탈출 배치

```bash
SNAP=tools/msw/balance/runs/snapshot_<D>; P=tools/msw/probes/ev_pipeline/escape_batch.py
for s in MONSTER_HUNT BALANCE BOSS PARTY_HUNT TREASURE TREASURE_HUNTER; do
  python -B $P $SNAP DUN_LOW_FOREST $s 12 <W>/esc_forest_$s.json > <W>/esc_forest_$s.log 2>&1 & done; wait
python -B $P $SNAP DUN_LOW_RUINS MONSTER_HUNT 12 <W>/esc_ruins_MONSTER_HUNT.json
for d in DUN_LOW_SNOW DUN_LOW_UNDERWATER DUN_MID_FOREST DUN_MID_LAVA DUN_UP_FOREST; do
  python -B $P $SNAP $d MONSTER_HUNT 12 <W>/phi_$d.json > <W>/phi_$d.log 2>&1 & done; wait
python -B tools/msw/probes/ev_pipeline/fit_escape.py <W>/esc_*.json <W>/phi_*.json
```

- 12회 배치당 약 7분이다. 5~6개 병렬이 가능하다.
- φ 배치 던전은 시작 파티 전투력 ÷ 권장 전투력이 약 0.3~0.9에 고르게 퍼지도록 고른다. 시작 전투력이 바뀌면 던전 목록도 바꾼다.
  - 과거에는 비율 0.46~0.8 사이 중·상급 측정점이 없어 보간했다. 가능하면 이 구간 던전을 추가한다.

### 4.6 시작 파티 전투력

- 기존 시나리오를 `horizon_days` 1로 복사해 good-player를 한 번 돌린다.
- 요약 `profiles[].ev_model.reserve_squad_power`가 EV 모델 단위의 시작 파티 전투력이다(과거 1,554).

### 4.7 시나리오 재생성 → 30일 점검 → 365일

```bash
python -B tools/msw/probes/ev_pipeline/build_scenario.py --snapshot $SNAP --work <W> --start-power <4.6 값>
python -B -m tools.msw.balance check --scenario tools/msw/balance/scenarios/ev_profiles_365.json --snapshot $SNAP
# 30일 점검: 시나리오를 복사해 horizon_days=30, 프로필 3개(light, drain_1, whale)로 good-player 실행
python -B -m tools.msw.balance good-player --snapshot $SNAP --scenario tools/msw/balance/scenarios/ev_profiles_365.json \
  --reference tools/msw/balance/runs/reference_<D> --out tools/msw/balance/runs/ev_profiles_365_<D>   # 약 20~25분, 백그라운드
python -B -m tools.msw.balance.workbench --calibration tools/msw/balance/runs/ev_profiles_365_<D>/good_player_report.json
python -B tools/msw/probes/ev_pipeline/grade_equivalence.py --snapshot $SNAP --ceiling <1년 무과금 전투력>,<whale 전투력>
```

- 30일 점검 기준: 권장의 절반 이하 전투력으로 첫날 MID, 둘째 날 TOP에 들어가면 φ 곡선이 잘못된 것이다.
- `build_scenario.py`는 같은 입력으로 현재 시나리오를 재현함을 확인했다(설명 문자열만 다름).

### 4.8 보고 항목

- 프로필별 하루 플레이 분·탐험 수, 원정대 L10/20/30/50/100 도달일(목표: 2회 접속 기준 L30 ≈ 30일, L100 ≈ 365일).
- 승급 1~4차 완료일, 등급 첫 진입일, 정체 구간과 병목, 60/120/180/365일 전투력.
- 등급별 위험도 환산비와 1년 천장 대비 도달 불가 던전.
- 라이벌 밴드 승률, AI 성향별 탈출·처치.
- 끝나면 `tools/msw/balance/README.md`의 측정값 문단과 이 문서 §2를 갱신한다.

## 5. 함정과 알려진 문제

- **good-player 거절 조건**: 기준 코호트 스냅샷 ≠ 분석 스냅샷, 코호트 미완료, FAILED 탐험 표본 없음.
- `runtime_adapter._install_source_method`: 스냅샷에 없는 메서드를 주입하면 "boundary changed" AssertionError가 난다. 옛 스냅샷용 가드가 `domain_actions._authored_methods`에 있다.
- **Maker 런타임에서 Logic 메서드 재할당은 금지**다. 스텁 검증은 호스트 추적으로 한다.
- 폴더 안에 cwd를 두고 `rm -rf`하면 실패한다.
- 12회 배치는 해상도가 낮다. 탈출 0/1은 반 회 안쪽으로 클램프한 뒤 역산한다.
- 모델 한계(보수적)
  - 예비 분대 자체의 성장은 무시한다.
  - 정제석, 각인 옵션 종류, 은퇴·교관, 시장은 계산하지 않는다.
  - 사람 라이벌 조우 0.3회/탐험과 수동 조작 2.5초/명령은 선언 가정이다.
- 기존부터 실패하는 테스트(HEAD와 동일): `auto_decision_cache` 5E, npc 14E, journal 5F+14E. 이번 작업 때문이 아니다.
- 기존 실행 폴더 `snapshot_20260927_head3`, `reference_20260927_final`, `ev_profiles_365_20260927`는 구 밸런스다. 새 결과가 나오면 삭제해도 된다.

## 6. 파일 지도

- 모델: `tools/msw/balance/good_player_model.py`, `scenario_schema.py`, `README.md`
- 시나리오: `tools/msw/balance/scenarios/ev_profiles_365.json` (+ `.evidence.json`)
- 파이프라인: `tools/msw/probes/ev_pipeline/`
- 벤치: `tools/msw/balance/dungeon_combat_bench.py`
- 작업대: `tools/msw/balance/workbench.py` → `SimulationReports/`
- 게임 기준 데이터
  - `RootDesk/MyDesk/Data/Catalogs/DungeonCatalogData.csv`(권장 전투력)
  - `SkillPowerScoreData.csv`, `EngravingRuleData.csv`, `MonsterDropData.csv`, `LifecycleJobData.csv`(승급 1/3/7일)
  - `SettlementRuleData.csv`(원정대 경험치), `PlayerResourceRuleData.csv`(에너지)
