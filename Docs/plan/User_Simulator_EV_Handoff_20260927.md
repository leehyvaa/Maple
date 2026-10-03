# 유저 시뮬레이터(기대값 모델) 인계서 — 2026-09-27

다른 세션은 이 문서만 읽고 이어서 작업할 수 있어야 한다. 새 세션 첫 지시 예:
"`Docs/plan/User_Simulator_EV_Handoff_20260927.md`를 읽고 §0 다음 세션 시작점부터 이어서 진행해."

## 0. 다음 세션 시작점 (2026-09-30 갱신)

### 2026-10-03 현행 콘텐츠 소모 속도 재측정 — 진행 중

사용자가 무과금 주력3명의7일차 Lv20~30,90일차 Lv50을 목표로 몬스터 스펙을 반복 조정하도록 요청했다. 기준은 하루3회 접속 후 무료 에너지 소진이며 과금·월정액·유료 에너지 구매는0이다. 기존 연구 수치·승률/시간 곡선은 참고만 하고 현재 스킬201개·새 던전 테마 순서·139행 전투 규칙·연속Lv1~50/승급 상한의 새 스냅샷으로 다시 측정한다. 실제 조정 대상은 몬스터 HP·공격 스펙이며 XP·승급 재료·에너지 규칙은 현재 정본을 사용한다.

작업 위치: `C:/Users/k05n1/AppData/Local/Temp/de-consumption-20261003-zfv5tovk`. `run-intent.json`, `bootstrap-diagnose.py`, `baseline-v4`, `combat-baseline.json`부터 확인한다. 최초 `baseline`과 `reference-pilot-v2`의 각3계정 시험은 완료 탐험0으로 판정에서 제외한다. 초기 실패는 중첩 inline `+= ... end end` 변환, 다음 실패는 내부 반복문의 들여쓰기를 메서드 끝으로 오인한 호스트 추출기였다. 두 변환을 수정해 실제 목표·탐험 메서드를 포함한8검사가 통과했다. 성장/곡선 모델41검사도 통과했다.

`monster_calibration`은 승급 레벨 초기화 가정을 제거하고 `PromotionProgressionData`의 연속 레벨 구간에서 어빌을 계산한다. 기대값 곡선은 `by_dungeon`으로 테마별 실제 결과를 우선 적용하며 정본에 없는 던전 키를 거절한다. `baseline-v4`(스냅샷 `87e8e32bc2bfdfeeaad36c5a4de669e13d838a605ca275baf7216e37bc64606e`)의 일반20던전·56성장점·각2시드 전투 표본은65.9초에 완료했다. 이 표본은 거친 병목 진단이며 정밀 승률 인증이 아니다. 중급 용암·협곡·유적 등의 일반전/보스전과 여러 정예전이 막힌다. 시작점보다 낮은 전투력 구간, 각인 성장, 표본 잡음은 추가 측정 필요다.

현재 자동 탐험 기준 표본은 호스트 보완 후 완료됐다. Maker에서는 `PACING_NATIVE_CATALOG leagueReady=true leagueCode=OK roster=3`을 확인했고, 같은 카탈로그를 구 호스트가 `LEAGUE_DATASET_MISSING`으로 읽던 차이를 보완했다. `runtime_adapter`는 실제 스냅샷 CSV의 누락 native 전달만 추가하고, 현재 라이벌/전투 드롭 클래스를 로드한다. Localization native 표면에 CSV 기반 `GetText`를 추가했고 ephemeral 관측기는 실제 호출되는 `ExplorationSettlementServiceLogic.ClaimAuto`를 감싼다(기존 Application 전용 관측기가 실제 정산을 놓친 문제). 단일 탐험에서 실제 scheduler/정산 실행과 경험치216을 확인했다.

정상 기준 코호트는 `baseline-v6`(snapshot `1c0483a469ff45814f6e274baa9ec73c13718daf82008cf86bec76de6788a943`), `reference-pilot-v6`다. 3무과금 계정·1일·7탐험, host 오류0, 138.2초, 실패 표본4회 포함이며 제한 표본의 접속 창과5분 시간은 선언 가정이다. `combat-full-domain.json`은 같은 스냅샷의 전체 합법 성장 경로에서 권장값30/60/90/120/150%에 가까운 실제 소대를 찾아20던전을4시드씩 재측정했다. 향후 낮은 파워를 미측정 높은 파워의 첫 승률로 clamp하지 않는다(`good_player_model._dungeon_curve_rate`, 모델42검사 PASS).

초기 `ev-baseline`과 `ev-domain-guard`는 각각 미측정 하위 구간 문제/좁은 등급 내 측정 범위를 발견한 진단이며 최종 성장 근거가 아니다. 전체 범위 `ev-full-domain`의 거친 기준은7일 Lv30,90일 Lv30(중급 후반 승급 재료 병목)이다. `ev-factor05`의 일괄50% 후보는7일 Lv20·첫Lv50 41일이라 너무 빠르다. 실제 게임에 없는 승률50% 도전 제한을 제거하고 승급 재료가 필요할 때 낮은 승률의 실제 반복 도전을 반영한 `ev-grind-up06`은 LOW/MID/TOP50%, UP60%에서7일 Lv20·첫Lv50 59일, `ev-grind-up055`는7일 Lv29·첫Lv50 36일이다. 이 비교는 동일 baseline 기준 처치 강도를 사용하는 1차 후보 근사이며, 최종 후보의 새 native 코호트로 처치량/시간을 재측정해야 한다. 현재 UP62.5%/65% 후보를8시드로 비교 중이다. 아직 몬스터 정본을 변경하지 않았다.

- ✅ 최신 무과금 제한 기준 표본 실행·호스트 호환 점검(3계정7탐험 완료; 정밀 성장 검증은 별도)
- 🟡 최신 전투/탈출·보스 도전 곡선 및7일/90일 성장 기준 측정(20던전 거친 전투 표본 완료)
- 🟡 몬스터 스펙 후보 반복 측정·다른 표본 확인
- ⬜ 최종 정본 반영·Maker 검증·보고

아래2026-09 기록의 옛 레벨/숲·유적 테마 사다리·과금·경제 결정 대기 항목은 이번 목표의 현재 측정 근거가 아니다. 최신 사용자 요청이 승급 속도/난이도 조정 범위를 승인하므로 옛§3-5·6의 결정 대기를 그대로 재요청하지 않는다.

### 상태

- 작업 브랜치는 `feature/ui5`다(`develop`에서 분기). 이전 작업 브랜치 `feature/post-ui4-followup`의 코드·데이터는 PR #17로 `develop`에 병합됐고, 이 §0 갱신만 `feature/ui5`에 따로 옮겼다.
- `tools/msw/balance/runs/`는 Git 제외라 스냅샷·코호트·결과 폴더는 **새 세션으로 넘어가지 않는다.** 아래 "환경 준비"로 다시 만든다(총 약 20분).
- 최신 결과 요약은 §2 "2026-09-29 (2차 세션)" 절이다. 결정 대기는 §3의 8·9번과 5·6번(승급 속도)이다.

### 환경 준비 (클라우드 컨테이너 기준)

```bash
pip install lupa                     # Lua 런타임. 없으면 코호트가 ModuleNotFoundError로 멈춘다
D=$(date +%Y%m%d); SNAP=tools/msw/balance/runs/snapshot_$D
python -B -m tools.msw.balance capture --source . --out $SNAP
python -B -m tools.msw.balance cohort --snapshot $SNAP \
  --scenario tools/msw/probes/ev_pipeline/reference_cohort_mixed_x3.json \
  --out tools/msw/balance/runs/reference_$D --workers 4          # 18계정, 약 14분
# 90일 5프로필: 프로필별로 시나리오를 나눠 병렬 실행하면 1~5분
python -B -m tools.msw.balance good-player --snapshot $SNAP \
  --scenario tools/msw/probes/ev_pipeline/ev_90d_skilled.json \
  --reference tools/msw/balance/runs/reference_$D --out tools/msw/balance/runs/ev90d_$D
```

- 코호트가 도는 동안 `tools/msw/balance/*.py`를 고치지 않는다(도구 해시 계약, §5).
- 결과 읽는 곳: `good_player_report.json`의 `profiles[].ev_model`(`meso_income_by_source`, `meso_spent_promotion`, `engraving_refine_meso_spent`, `promotion_complete_days`, `grade_first_entry`, `expedition_level_milestones`, `plateaus`).

### 다음 할 일 (우선순위)

1. **메소 과잉 결정(§3-8)을 사용자에게 받는다.** 90일 지출이 수입의 3~18%다. 후보 수치를 모델로 먼저 돌려 비교해 제시한다.
   - 상위 등급 채광 표 하향(`ManualRewardSummaryDomainLogic.BuildMiningResourceBundleWithDungeon`, 최상급 1회 11,838메소). 채광 표는 아직 Lua 하드코딩이다. 바꿀 때는 몬스터 표처럼 `SettlementRuleData` JSON으로 옮기고 모델도 스냅샷에서 읽게 한다(`DATA_EDIT_HERE.md`: 수치는 CSV).
   - 정제석 공급 확대(`daily_refine_stones`, 일일임무 80점 보상), 또는 새 메소 소모처.
   - 모델에 시설 강화(`LifecycleFacilityData.upgradeGold`)·치료 즉시완료·각인 계승 메소와 장비 분해 수입(레벨 × 100)을 넣으면 비교가 정확해진다.
2. **채광 횟수 표본화(§3-9).** 코호트 호스트가 성향 계획 JSON(`{"schemaVersion":1,"strategyId":...}`)을 `StartAutoExploration`에 넘기도록 고치면(`escape_batch.py`의 `_install_plan` 참고) TREASURE·BALANCE 표본에서 채광 횟수를 직접 잰다. 지금 코호트 TREASURE는 옛 점수 방식이라 실패율 57%, 채광 0.91회다.
3. **승급 속도(§3-5·6).** 3차가 3~6일로 목표 25~35일보다 빠르고, 4차 후 전투력이 약 7,000~7,150에서 멈춘다. 난이도·정수 드롭률·승급 재료 중 무엇으로 맞출지 사용자 결정이 필요하다.
4. 365일 실행은 사용자 지시가 있을 때만 한다(`scenarios/ev_profiles_365.json`, 사냥 4종 표본·채광·일일 메소 반영 완료).
5. 끝나면 `tools/msw/balance/README.md` 측정값 문단과 이 문서 §0·§2를 갱신한다.

### 사용자 결정·선호 (이 세션에서 확정)

- 기준 코호트는 **프로필을 다양하게, 복제본은 적게** 둔다.
- 몬스터에는 일반/정예 구분이 없다. 정예 노드에서 나왔는지만 다르고, 하급 정예 노드의 종은 중급 던전의 일반 몬스터다. 마나석은 몬스터 등급 표로 자연스럽게 차이 난다. 최상급 정예 노드(5등급)는 중급석 1 확정 + 상급석 4%.
- 무과금도 정제석 하루 3개 가정 유지. 고래는 에너지 9묶음/일 + T7 각인 하루 1소켓 그대로. 에너지 구매 횟수 제한은 두지 않는다.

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

### 파이프라인 (`tools/msw/probes/ev_pipeline/`, 커밋됨)

- `tools/msw/probes/ev_pipeline/` — 재측정 파이프라인. 원래 세션 임시 폴더에만 있던 것을 옮겼다.

| 파일 | 역할 |
|---|---|
| `escape_batch.py` | 스냅샷에서 새 계정 N개로 자동 탐험 1회씩 실행하고 결과(채광 단계·회수 자원 포함)를 JSON으로 남긴다(런당 약 35초). |
| `build_curves.py` | `dungeon_combat_bench` 결과를 역할별·등급별 단조 승률 곡선과 전투 틱 중앙값으로 만든다. |
| `fit_escape.py` | 탈출 배치 요약: 종료 원인, 역할별 전투 수·승률, 턴. |
| `build_scenario.py` | 측정값으로 `ev_profiles_365.json`의 탈출 모델, φ 곡선, 실시간 표, 예비 분대, `escape_base`를 다시 쓴다. |
| `grade_equivalence.py` | 던전별 "LOW_FOREST 권장 시점과 같은 위험도"가 되는 전투력과 권장 전투력의 비. |
| `bench_states.json` | 벤치 성장 상태 16개(레벨·승급·능력치·장비레벨·스킬등급). |
| `reference_cohort_mixed_x3.json` | **현재 기준 코호트**(6프로필 × 3복제, 10일, 리그 0회, 자동 분해). |
| `reference_cohort_x14.json`, `reference_cohort_x14_noleague.json` | 이전 기준 코호트(3프로필 × 14복제). |
| `ev_90d_skilled.json` | 90일 5프로필(drain_3, active_f2p, active_f2p_plus, mid_spender, whale). |
| `rival_override_150.json` | 과거용. 현재 CSV가 이미 150이라 불필요하다. |

### 2026-09-28 재밸런스 후 재측정 (미커밋)

- 몬스터·던전 재보정: 권장 전투력 사다리(LOW 1600~2900 / MID 3250~4000 / UP 4150~5500 / TOP 5950~6700), 정예 2마리 고정 + 던전별 약화, 일반 보스 3차 처치, 히든·차원 보스 = 같은 던전 일반 보스의 1.5·2배 능력치. 상세는 부록 08·14.
- 라이벌 `DEFAULT_PROFILE_COMBAT_PERCENT` 150 → 172: 권장=파티 LOW 0.798 / SIMILAR 0.498 / HIGH 0.193.
- 호스트: c29c9abe(EPHEMERAL_RUN_V1) 대응. `tools/msw/balance/ephemeral_expedition.py`가 제품 `Execute(AUTO_STEP/AUTO_ACK_REPLAY)`를 보내고 마지막 명령의 in-line `ClaimAuto` 후 결과 ACK를 한다. 출발 설비는 `tools/msw/probes/ephemeral_auto_dispatch_fixture.py`(삭제된 fixture 복원). 옛 스냅샷은 기존 경로(`RuntimeAdapter._ephemeral_live_model`).
- 결과: 스냅샷 `runs/snap_port`, 코호트 `runs/reference_20260928c`(42/42, 1,020탐험, 26회 접속 종료 포기), 365일 `runs/ev_profiles_365_20260928`. 시작 파티 1,644.
- **새 결함**: 기준 코호트(하급 숲 사냥 AI)에서 보스 처치가 0회라 모델의 보스 정수 수입이 0이다. 모든 프로필이 1년 내내 1차 승급·캐릭터 Lv10·전투력 4,200~4,600에 멈춘다(원정대 레벨 곡선은 이전과 같다). BOSS 성향 AI는 하급 숲 4회 중 3회를 전투 없이 시간 초과로 끝낸다.
- **2026-09-29 A안 채택**: EV 모델에 사람의 보스 3회 재도전 항 `ev_model.boss_attempt`를 넣었다(README 참조, `boss_retry_bench.py` → `build_scenario.py`의 선택 입력 `boss_curve.json`). 정수는 보스 자기 등급만 떨어뜨리므로 재료 던전을 같은 등급으로 한정했다(`_choose_material_farm_dungeon(exact_grade=True)`).
- 1년 실행은 사용자 지시 전까지 하지 않는다(90일 실행이 약 26분). 60·90일 결과: `runs/ev_profiles_60d_20260929`, `runs/ev_profiles_90d_20260929`.
  - 승급: 2차 2~7일, 3차 6~18일. 4차는 whale 33일, mid_spender 63일이고 나머지 5개 프로필은 90일 안에 못 한다.
  - 원인: 4차 승급에 상급 수중 정수 21개가 필요한데, 상급 수중 권장 5,500(등급 천장 5,536)에서 보스 처치율 0.5가 되려면 전투력 약 5,340이 필요하다. 무과금은 90일에 5,130~5,250, pass 5,337이고 하루 약 +2씩(드롭 각인) 오른다.
  - 원정대 레벨: drain_2 L30 31일, L50 88일. 하루 플레이 light 33분 ~ whale 280분. 캐릭터 탐험 탈출률 약 0.72.

### 2026-09-29 승급 대기·숙련 유저 90일 (미커밋)

- 게임: 승급 대기 1~4차 3/6/9/12시간(`LifecycleJobData`), 승급 즉시완료권(원정대 토큰 200 / 차원결정 1), 정비·탐험대원 선택 화면 "승급중" 표시.
- 모델: 보호 재조정 메소 소비, 숙련 보정 `combat_power_multiplier`·`boss_join_attempts`·`boss_min_kill_rate`(README).
- 호스트 수리: 리그 자동 탐험이 `PlaceLayoutAltar` 미로드(`ephemeral_auto_dispatch_fixture.py`)와 `_UtilLogic.RandomDouble` 스텁 부재(`ephemeral_expedition.py`, 고정 시드 LCG)로 LUAERROR를 냈다. 두 가지를 고친 뒤에도 리그 보상 상자 흐름이 코호트를 멈춰(`LEAGUE_REWARD_CHEST_UNOPENED` 뒤 탐험 0회) 이번 코호트는 **리그 경기 0회**로 돌렸다(`runs/reference_20260929/cohort_scenario_input.json`).
- 결과: 스냅샷 `runs/snap_0929`, 코호트 `runs/reference_20260929`(42/42, 922탐험), 90일 `runs/ev_profiles_90d_skilled_20260929`(drain_3, active_f2p, active_f2p_plus, mid_spender, whale).

| 프로필 | 가정 | 2차 | 상급 진입 | 3차 | 4차 | 최상급 진입 | 90일 전투력 |
|---|---|---|---|---|---|---|---|
| drain_3 | 기본 | 3 | 6 | 6 | — | — | 5,249 |
| active_f2p | 실전투력 ×1.10, 합류 2, 기준 0.35, 탈출 0.95 | 3 | 3 | 5 | 10 | 10 | 6,861 |
| active_f2p_plus | ×1.20, 합류 3, 기준 0.30 | 2 | 2 | 5 | 9 | 9 | 6,876 |
| mid_spender | 기본 | 2 | 4 | 4 | 58 | 58 | 6,960 |
| whale | 기본 | 1 | 3 | 3 | 27 | 27 | 7,081 |

- 해석: 3차까지는 목표(3차 25~35일)보다 5~7배 빠르고, 4차는 상급 수중 보스 정수 벽 하나로 "10일 또는 영원히"로 갈린다. 과금은 벽을 못 넘는다(보스 처치율은 에너지로 안 오른다). active_f2p는 20일에 콘텐츠가 끝난다(`CONTENT_END`).
- 보호 재조정: 정제석이 병목이라 90일 11~34회, 메소 11만~34만 소비에 그친다(보유 5,000만~3억). 메소 소모처로 기능하지 않는다.
- 후속(같은 날, 사용자 지시, 데이터 반영·Maker 로그 확인 완료, 미커밋)
  - 임무·리그 정제석 하루 3개 가정(`daily_refine_stones`).
  - 보호 재조정 20,000 메소(`SkillSystemRuleData.ENGRAVING_PROTECTED_REFINE_GOLD_COST`, 30,000에서 인하).
  - 마나석 환율은 100/1,000/10,000 유지(`SettlementRuleData.MANA_STONE_EXCHANGE_RATES`).
  - 구형 '전투 승리 시 마나석 묶음 20% 드롭'(`MANUAL_ITEM_BATTLE_MANA_DROP_CHANCE_BP = 0`)은 폐지하고, **채광을 주 수급처(약 67%)**, **몬스터 사냥을 보조 잔돈(약 18~25%)**으로 전환함.
    - 정제석 비용 인하(30,000→20,000)에 맞춰 1회 탐험당 총 메소 획득 기대값도 2/3 수준으로 정밀 재조정.
    - 채광(Mining): 던전 등급별 대량 마나석 확정/높은 확률 지급 + 2~10% 상위 잭팟.
    - 몬스터 처치: 개체별 던전 등급 및 일반/정예 판별 드롭 + 2~8% 상위 잭팟.
    - 보스·히든 보스·보물상자 마나석은 기존 테이블 유지.
  - 스냅샷 `runs/snap_0929b`·코호트 `runs/reference_20260929b`는 환율 17/170/1,700 시점이라 **무효**다. 새 CSV로 스냅샷·코호트(`%TEMP%\ev_20260928\ev3\cohort_x14_noleague.json`, 리그 0회)를 다시 뜬 뒤 90일 5개 프로필(`ev_0929b_90d.json`)을 돌려 메소 수입 대 재조정·승급 비용 비를 확인해야 한다(아직 실행 전).
  - `snap_0929`·`reference_20260929`도 CSV 변경 전이라 쓰지 않는다.
- 난이도만 올려 곡선을 맞추는 안을 모델로 시험했다(`%TEMP%` 솔버, 권장 전투력만 바꾸고 몬스터는 같은 비율 목표로 재보정된다고 가정). 10회 반복이 수렴하지 않았다. 중급 수중을 경로 상한(4,073) 위로 올리자 drain_3·mid_spender·whale이 90일 내내 중급 정수에 막혔고, active_f2p는 3차 29일까지 갔지만 상급 수중 정수에서 멈추거나 4차가 36~54일로 흔들렸다. 등급 권장 전투력은 경로 상한 이하여야 한다(`monster_calibration` ladder 규칙). 몬스터 재보정은 적용하지 않았고 결정 대기다(§3-6).

### 2026-09-29 (2차 세션) 채광 주 수급 경제 반영 · 기준 코호트 다양화 · 90일 재측정

변경(모두 커밋·푸시, `feature/post-ui4-followup`)

- EV 모델 마나석(메소) 수입(`README` "마나석(메소) 수입")
  - 전투 묶음 × `MANUAL_ITEM_BATTLE_MANA_DROP_CHANCE_BP`(현재 0).
  - 몬스터 개체별: `SettlementRuleData.MONSTER_MANA_DROP_BY_TIER`를 게임과 모델이 같이 읽는다. 표 등급 = max(몬스터 `sourceGradeOrder`, 던전 등급 + 정예 노드면 1). 몬스터 자체에 일반/정예 구분은 없고, 하급 정예 노드의 종은 중급 던전 일반 몬스터다(사용자 확인). 1~5등급 마리당 기대 메소 30/170/350/700/1,400. 5등급 = 최상급 정예 노드(중급석 1 확정 + 상급석 4%, 사용자 선택).
  - 채광: 선언 가정 `ev_model.mining`(탐험당 1.42회, 1/2/3단계 71/24/6%, `escape_batch.py` TREASURE 성향 계획 배치 실측). 채광 경험치·시간(12초/회)도 더한다. 채광 표는 Lua 수치를 옮긴 것이며 테스트가 Lua와 대조한다.
  - 일일임무 메소 `daily_meso` 5,000(40점 보상), 정제석 `daily_refine_stones` 3(사용자 유지 결정), 보호 재조정 20,000(데이터에서 읽음).
  - 요약에 `meso_income_by_source`, `meso_spent_promotion`, `engraving_refine_meso_spent` 추가.
- 게임 버그 수정: 마나석 개별 드롭이 없는 필드(`monsterDef.role`)로 정예를 판정해 정예 표가 한 번도 쓰이지 않았다. 등급 표 전환으로 해소했고 mLua 회귀 `tools/msw/tests/exploration/mana_stone_drop_regression.py`를 추가했다.
- 기준 코호트: `ev_pipeline/reference_cohort_mixed_x3.json` = 6프로필 × 3복제(사냥 무과금 1회/3회 접속, 사냥 월정액, 사냥 각인 예산, TREASURE, BALANCE), 리그 0회, 전 프로필 `auto_dismantle`. 사용자 원칙: **프로필은 다양하게, 복제본은 적게.**
  - EV 프로필은 `reference_profile_id`에 사냥 4종 목록을 준다(TREASURE·BALANCE는 처치가 적어 사람 사냥 표본에서 뺀다).
  - `auto_dismantle`(신규): 하루 3회 접속 계정이 40~60탐험 뒤 정산 `INVENTORY_FULL`로 멈췄다. 탐험 전 장비 여유 20칸을 유지하도록 장착·잠금·각인 외 장비를 전투력 낮은 순으로 분해한다.
- 결과 폴더: 스냅샷 `runs/snapshot_20260929c`, 코호트 `runs/reference_20260929d`(18/18, 540탐험, 4병렬 14분), 90일 `runs/ev90d_20260929/ev90_<프로필>/`(프로필별 병렬 실행).

코호트 실측(하급 숲, 탐험당)

| 프로필 | 실패율 | 처치 | 채광 | 실측 마나석 메소 | 모델 몬스터분 |
|---|---|---|---|---|---|
| 사냥 4종 | 0~1% | 7.3~9.0 | 0 | 462~495 | 387~436 |
| TREASURE(옛 성향 방식) | 57% | 5.7 | 0.91 | 691 | 300 |
| BALANCE | 3% | 7.2 | 0.69 | 692 | 418 |

- 모델 몬스터분이 실측보다 50~100 적은 만큼은 보물상자·이벤트 마나석이다(모델 미계산, 보수적).
- 코호트는 성향 계획 JSON 없이 성향 이름만 넘기므로 TREASURE·BALANCE는 옛 점수 방식이다. 채광 가정 1.42회는 계획을 넣은 배치 값이다.

90일 결과(`ev_90d_skilled.json`)

| 프로필 | 분/일 | 탐험/일 | 2·3·4차 승급일 | 상급·최상급 진입 | 90일 전투력 | 원정대 L30·L50 |
|---|---|---|---|---|---|---|
| drain_3 | 78 | 28.8 | 3·6·38 | 6·38 | 7,003 | 27·77 |
| active_f2p | 82 | 28.8 | 2·5·9 | 2·9 | 7,028 | 27·77 |
| active_f2p_plus | 83 | 28.8 | 2·5·9 | 2·9 | 7,032 | 27·77 |
| mid_spender | 216 | 80.2 | 2·4·27 | 4·27 | 7,095 | 9·26 |
| whale | 325 | 120.3 | 1·3·22 | 3·22 | 7,145 | 6·17 (L100 67) |

메소(90일 누계)

| 프로필 | 수입 | 채광 / 몬스터 / 기본+임무 | 승급 지출 | 보호 재조정 지출(회) | 90일 잔액 |
|---|---|---|---|---|---|
| drain_3 | 3,347만 | 71% / 27% / 2% | 58.5만 | 553만(276) | 2,736만 |
| active_f2p | 4,864만 | 72% / 27% / 1% | 58.5만 | 564만(282) | 4,242만 |
| mid_spender | 1억 5,768만 | 72% / 27% / 1% | 58.5만 | 585만(293) | 1억 5,124만 |
| whale | 2억 4,870만 | 72% / 27% / 1% | 58.5만 | 614만(307) | 2억 4,197만 |

- 수급 비율은 설계 목표(채광 약 67%, 몬스터 18~25%)에 가깝다.
- **메소가 크게 남는다.** 지출은 수입의 2.7%(whale)~18%(drain_3)다. 보호 재조정은 정제석(하루 3개 + 드롭)이 상한이라 하루 최대 약 6만 메소만 쓴다. 수입은 무과금도 하루 약 37만(최상급 채광 1회 11,838메소가 하급의 31배).
- 모델 밖의 메소 소모처: 시설 강화(두 시설 Lv10까지 553.8만), 치료 즉시완료, 각인 계승, 장비 분해 수입(레벨 × 100)은 계산하지 않는다. 시설 강화를 넣어도 drain_3 잔액의 약 20%다.
- 90일 전투력은 모든 프로필이 약 7,000~7,150에서 멈춘다(4차 승급 후 정체, 이전과 같음).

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
4. (A안 채택으로 해결) 새 질문: 4차 승급이 상급 수중(권장 5,500, 등급 천장 근처) 보스 정수를 요구해 무과금이 90일 안에 4차를 못 한다. 상급 수중·용암 권장 하향, 승급 재료 테마 수 축소, 또는 느린 4차를 의도로 둘지.
5. (2026-09-29) 상급·최상급 난이도는 유지한다(사용자 지시). 목표 곡선(중급 1~2일, 2차 3~5일, 상급 12~18일, 3차 25~35일, 4차×3·최상급 85~90일)에 맞추려면 승급 재료 수량·정수 드롭률과 메소 소모처를 조정해야 한다. 후보 수치는 보고에 제시했고 확인 대기다. 이후 사용자가 정수 요구량 변경 대신 난이도 상향을 제안했다(6번).
6. (2026-09-29) 성장곡선을 난이도(권장 전투력·몬스터 재보정)만으로 맞출지, 정수 드롭률·보스 처치 보상 등 에너지에 비례하는 수단과 섞을지.
7. (2026-09-29) 마나석 드롭 1/5를 보스·히든 보스·보물상자·채굴 마나석에도 적용할지. 현재는 일반 전투 묶음과 등급 상승 드롭만 줄였다.
8. (2026-09-29 2차) 메소 과잉: 90일 지출이 수입의 3~18%다. 상위 등급 채광 표 하향(최상급 1회 11,838메소), 정제석 공급 확대(메소 소모 상한 상승), 또는 새 메소 소모처 중 무엇으로 맞출지.
9. (2026-09-29 2차) 채광 횟수 가정 1.42회/탐험(광석 순회 AI)이 사냥 유저에게 맞는지. 코호트에 성향 계획 JSON을 넘기도록 호스트를 고치면 TREASURE·BALANCE 표본에서 직접 잴 수 있다.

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
  --scenario tools/msw/probes/ev_pipeline/reference_cohort_mixed_x3.json \
  --out tools/msw/balance/runs/reference_<D> --workers 4
```

- 원칙: 프로필은 다양하게, 복제본은 적게(현재 6 × 3 = 18계정). EV 프로필은 `reference_profile_id` 목록으로 쓸 표본 프로필을 고른다.
- 모든 계정이 COMPLETE이고, 고른 표본에 FAILED 탐험이 최소 1개 있어야 한다.
- 코호트 실행 중에는 `tools/msw/balance/*.py`를 고치지 않는다. 도구 해시가 바뀌면 끝난 뒤 `INVALIDATED_INPUT_CHANGED_DURING_EXECUTION`으로 무효가 된다.
- 클라우드 컨테이너(4코어)에서는 `--workers 4`가 정상이다(18계정 14분). 사용자 PC에서는 BrokenProcessPool이 난 적이 있다.
- good-player는 프로필마다 시나리오를 나눠 병렬로 돌리면 빠르다(90일 5프로필 동시).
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
  - 2026-09-29 2차 세션에서 변경 전후가 같음을 확인한 실패: `monster_skill_regression` 7E, `abandon_run_experience_regression` 1E, `equipment_option_contract_regression` 1E, `dungeon_catalog_extension_regression` 1F+1E. `test_account_authored_continuation`·`test_first_use_workflow`·`test_growth_branch_continuation`은 `runs/` 아래 로컬 픽스처가 없어서 실패한다.
- **도구 해시 계약**: 코호트는 시작 시 `tools/msw/balance/*.py`(runs·tests 제외) 해시를 기록하고, 끝날 때 다르면 `INVALIDATED_INPUT_CHANGED_DURING_EXECUTION`으로 결과 전체를 무효로 한다. 해시를 고쳐 수용하지 않고 다시 돌린다.
- **정산 INVENTORY_FULL**: 장비 60칸 중 여유가 드롭보다 적으면 정산이 막혀 계정이 미완료(`PARTIAL_EXECUTION_ERRORS`)가 된다. 플레이량이 많은 프로필은 `maintenance.auto_dismantle`을 켠다.
- **백그라운드 대기**: `pgrep -f "<패턴>"`·`pkill -f`는 그 패턴을 담은 자기 셸 명령줄에도 걸린다. 대기 루프는 `pgrep -f "[g]ood-player --snapshot"`처럼 첫 글자를 대괄호로 감싼다(자기 자신을 기다리다 45분 늦은 적이 있다).
- 마나석 모델 한계: 보물상자·이벤트 마나석은 계산하지 않는다(하급 숲 탐험당 약 50~100메소, 보수적).
- 기존 실행 폴더 `snapshot_20260927_head3`, `reference_20260927_final`, `ev_profiles_365_20260927`는 구 밸런스다. 새 결과가 나오면 삭제해도 된다.

## 6. 파일 지도

- 모델: `tools/msw/balance/good_player_model.py`, `scenario_schema.py`, `README.md`
- 시나리오: `tools/msw/balance/scenarios/ev_profiles_365.json` (+ `.evidence.json`)
- 파이프라인: `tools/msw/probes/ev_pipeline/`
- 벤치: `tools/msw/balance/dungeon_combat_bench.py`
- 작업대: `tools/msw/balance/workbench.py` → `SimulationReports/`
- 게임 기준 데이터
  - `RootDesk/MyDesk/Data/Catalogs/DungeonCatalogData.csv`(권장 전투력)
  - `SkillPowerScoreData.csv`, `EngravingRuleData.csv`, `MonsterDropData.csv`, `LifecycleJobData.csv`(승급 대기 3/6/9/12시간)
  - `SettlementRuleData.csv`(원정대 경험치), `PlayerResourceRuleData.csv`(에너지)
