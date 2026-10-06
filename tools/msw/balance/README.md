# 성장·경제·플레이타임 분석 도구

현행 몬스터 스펙 조정은 monster_attrition_balance → monster_attrition_publish → 필요 시 monster_attrition_refine → 실제 반영 데이터의 --validate-only 검사를 사용합니다. 일반은 권장 전투력 대표 3인 소대의 회복 없는 3연승·4번째 패배, 보스는 일반 6마리·약화 정예 1마리와의 동시 전투, 히든·차원은 각각 1.5배·2배 일반 보스와 남은 HP 비율 비교가 기준입니다. 정예 HP·공격을 별도로 낮추는 과거 monster_calibration_apply --stages elite는 현행 데이터에서 거부합니다. 중간 측정·CSV 백업은 시스템 임시 폴더에 두며 최종 결과는 SimulationReports/monster-balance-current/와 monster_attrition_report로 관리합니다. 최종 보고서는 실제 반영 데이터의 별도 시드 검사만 집계합니다. 기준 입력은 	ools/msw/fixtures/monster_attrition_reference.json이며, 부분 재검증은 --dungeons <ID> --validate-only --merge-verified로 기존 결과를 보존합니다. 변경한 보스를 비교 대상으로 쓰는 히든·차원은 함께 재검증하고 입력 서명을 대조합니다.


현재 스킬 반복 조정은 [진행 보고서](../../../SimulationReports/skill-iterative-audit/index.html)와 `power_skill_iterative`를 따른다. 원본 쿨타임의0.5–2배와 타수·중첩·대상 수·범위·활성 기믹을 보존해 수치 후보를 측정한다. 고정 원본 목표와 별도 개발/검증 시드를 사용하며 게임 데이터 발행은 별도 저작/생성 검사 후 진행한다. 아래 빠른 선별은 이 작업의 이전 단계이며 탐색 결과는 최종 합격이 아니다.

기믹 회귀의 기존 수치 예제는 `tools/msw/fixtures/skill_mechanics_scalar_cases.json`으로 통제한다. 현행 효과 그래프·타수·대상 수·중첩/발동 조건·활성 기능은 복원하지 않으며, 현재151종 전체 실행 검사는 실제 신규 수치를 그대로 사용한다. 고정 예제 회귀를 현재 수치의 밸런스 합격으로 합산하지 않는다. Maker 카탈로그 전달과 별도 시드 전투 측정도 따로 검증한다.

최신 스킬 조정은 [빠른1차 선별](../../../SimulationReports/skill-quick-audit/index.html)을 따른다. `power_skill_quick --reference-work <이전 동결 조사 폴더> --work <새 프로젝트 밖 작업 폴더> --out <결과 폴더>`는 2시드·대표 문맥으로 전체201개를 먼저 선별한다. 승점과 남은 체력 기여를 나누고 큰 후보를 확인·보정·재측정한 뒤 최종 후보의 정밀 검증으로 넘어간다. 2026-10-02 첫 선별은99초·새36,298전·오류0으로 끝났다. 선별 완료는±20% 최종 합격이 아니다. 기존 [정밀 조사](../../../SimulationReports/skill-current-audit/index.html)는21개 결과를 보존하고 중단했다. 상세 조건·호스트 범위·판정 한계는 [POWER_BALANCE.md](POWER_BALANCE.md)의 현재 스킬 조정 순서를 따른다.

현재 장비 밸런싱 정책은 [POWER_BALANCE.md](POWER_BALANCE.md)와 `SimulationReports/equipment-current-audit/`를 따른다. **수치 가치70%·1대1/3대3 전투 기여30%**로 이전 슬롯·레벨 목표 대비±20%를 검사하고 사거리·공격 간격을 고정한다. 2026-10-02 승인28종의 실제 수치를 반영했으며 공개 `EQUIPMENT_<SLOT>_LEVEL` 점수표·캐시는 보존했다. 새 실측 평균으로 표시를 재교정했다고 취급하지 않는다. 과거 수학 예산 단독 fitting으로 새 승인 수치를 다시 덮어쓰지 않는다. 테마 유틸의활성가치/2 회계와 스킬 단독70%·시너지30% 및1.5배성장 검증은 별도다. 개별 평가값은 프론트에서 공개하지 않는다.

전투력 배분 검토는 [전투력 시뮬레이터](POWER_SIMULATOR.md)를 사용한다.
현재 mLua 캐릭터·장비·전투 함수를 실행해 1v1/3v3, 스탯·무기 레벨·스킬 등급·개수의
통제 비교와 등급 내 이상치를 출력한다. 현재 고정 진입점은 `SimulationReports/combat-power-value/index.html`이다.
[`power_value`](POWER_VALUE.md)는 단독 기여 70%와 별도 검증 시드에서 측정한 시너지 고점 기여 30%를 합산한다.
단독·고점 원점수, 고점을 만든 조합, 재현 여부와 잠정 상태를 함께 제공하며 게임 점수에 자동 적용하지 않는다.
`power_study`는 여러 성장·스탯 분배·장비·스킬·동료 조건에서 짝비교 평균과 편차,
스킬 개수의 무작위 합법 장착 순서, 네 구성 시너지, 반복 이상치의 ID별 중복 제거 목록을 제공한다.
기존 `power_study`는 완료 조건 체크포인트 재개와 기준 상대를 고정한 수치 후보 비교를 지원한다.
호스트 PvP 실험의 대칭화 조건과 표본 한계를 결과에 남기며 게임 수치를 자동 적용하지 않는다.

## 활동 경험치 전환 (2026-09-22)

루트의 `SimulationReports/index.html`은 한글 성장 밸런스 연구실이다. `SimulationReports/새로고침.cmd` 또는 `python -B -m tools.msw.balance.workbench`로 현재 입력 자료를 다시 만든다. 작업대는 읽은 스냅샷을 출력 직전에 다시 검증하며, 입력이 바뀌었으면 기존 고정 보고서를 덮어쓰기 전에 실패한다. 날짜별 예상 성장과 DB 수치 조정을 제공하며 저장한 JSON은 기존 `overlay` 명령과 호환된다. 화면 계산은 행동량 가정을 적용하는 수학적 예상이며 실제 전투·에너지·장비·부상 시뮬레이션은 아니다.

새 규칙은 채광·몬스터·보스 경험치를 `dungeonExperience`에 누적한 뒤 탈출 보존율을 한 번 적용한다. `runtime_adapter`는 `xpCargoSources.experienceSettlement`와 원본 활동 장부를 함께 내보낸다. 옛 스냅샷은 원래 규칙을 유지하며 새 `DungeonExperienceLogic`을 혼합하지 않는다.

`good_player_model`은 새 규칙에서 전리품 경험치를 계산하지 않는다. 기준 코호트와 분석 스냅샷이 다르면 재실행하도록 거부한다. 동일 스냅샷 내 등급 확장은 관측 처치량과 몬스터 풀 가중치, 채광·보스 기본량 비율을 이용하는 근사다. 경험치 DB를 바꾼 후보는 실제 탐험 기준 자료부터 재생성한다. 기존 10일·30일 코호트는 새 규칙의 검증 자료가 아니다.

계산 시작과 최종 보고서 저장 직전에 스냅샷 해시를 검증한다. 계산 중 스냅샷 입력 파일이 바뀌면 결과를 저장하지 않고 오류로 종료하며, 출력 폴더가 새로 생기거나 기존 보고서가 덮어써지지 않는다. 회귀 검증: `python -B -m unittest tools.msw.balance.tests.test_good_player_publication -v`.

기준 코호트도 완료 상태만 믿지 않고 모든 계획 계정의 확정 파일 해시와 탐험 사건의 순번·건수를 검증한다. `account.json` 또는 `events.jsonl.gz`가 확정 후 바뀌었거나 검증에 필요한 명세가 없으면 예상 성장 계산에 사용하지 않는다. 계산 중 기준 manifest가 바뀌거나 저장 직전 파일 해시가 달라진 경우에도 새 결과를 게시하지 않아 기존 보고서를 보존한다. 원본 자료를 자동 수정하거나 해시를 다시 매겨 수용하지 않으며, 손상된 기준 자료는 정상 보관본을 사용하거나 실제 기준 코호트를 재실행해야 한다. 이 검사는 입력 무결성 확인이며 외부 동시 쓰기를 잠그는 기능은 아니다.

이 모델의 접속은 창 길이와 무관하게 보유 에너지를 소진하되, `start_utc_ms + horizon_days × 24시간` 안에 완료할 수 있는 탐험만 계산한다. 마지막 탐험이 기간을 넘기면 그 탐험의 비용·보상·성장을 미리 반영하지 않는다. 자연 회복량이 입장 비용 이상이어도 관측 종료에서 멈추며, 긴 접속이 이미 지나간 다음 날짜의 접속 시각은 다시 실행하지 않는다. 일반적인 짧은 탐험에서는 원정대 레벨업 에너지와 탐험 중 자연 회복분을 같은 접속에서 사용하는 동작을 유지한다.

접속 시작은 하루의 모든 `login_windows`를 시각순으로 적용한다. 주말에는 기준 날짜와 `calendar_timezone_offset_minutes`(기본 +540분)로 선택한 `weekend_login_windows`가 평일 일정을 대체하며, 빈 일정이나 `absent_days`에는 접속을 만들지 않는다. 오전 소진 이후 저녁까지 자연 회복한 에너지도 다음 접속에서 사용한다. 일일 에너지 교환 한도는 접속마다 초기화하지 않고, 월정액 일일 지급도 기존 게임 날짜 기준의 중복 방지를 유지한다. 이전 예상 보고서는 자동 갱신되지 않으므로 다중·주말 접속이 있는 결과는 모델을 다시 실행해야 한다.

## 현행 콘텐츠 소모 속도 조정 (2026-10-03)

성장·경제 측정 기록은 [콘텐츠 소모 속도 보고서](../../../SimulationReports/content-pacing-current/README.md)에 보존한다. 몬스터 스펙 변경 이후의 전투 검증은 monster-balance-current가 기준이며 이전 성장 보고서의 승률을 현행 수치로 사용하지 않는다. 아래2026-09 곡선은 옛 측정 기록이며 현재 수치의 검증 자료로 재사용하지 않는다. 새20던전 곡선은 `by_dungeon`을 우선하고 그 밑의 미측정 파워 구간은0으로 처리한다. 기본/등급별 곡선 대체 경로는 유지한다.

프로필 `reference_profile_id`는 사냥 강도를 잴 표본 하나 또는 ID목록이다. `failure_reference_profile_id`는 실제 FAILED 정산 표본을 별도 선택한다(생략하면 같은 프로필). 없는 실패 표본이나 미완료·손상 코호트는 거절한다. 두 표본 수와 ID를 요약에 남긴다. 성공만 관측됐다는 이유로 패배 위험을0으로 만들지 않는다.

`boss_attempt.failure_recovery_minutes`는 실제 치료 DB에서 읽어 선언하는 실패 치료 대기(생략0)다. 누적 기대 실패1회마다 접속을 끝내고 치료 시간이 지난 다음 접속에 재개하는 결정론적 근사이며 active playtime에는 더하지 않는다. 치료 중 자연 회복을 반영하되 자동으로 끝없는 소진 접속을 만들지 않는다. 일반전 부상과 승리한 재도전의 치료는 이 항목이 인증하지 않는다. 동결 관측의 던전별 XP·정적 보상·레벨 변화 전 스킬 기대값 캐시는 계산값을 바꾸지 않는다.

## 기대값 모델 `ev_model` 확장 (2026-09-27)

시나리오 루트와 프로필에 `ev_model`을 넣으면 good-player 모델이 아래 규칙으로 동작한다. 없으면 기존 동작과 같다.

- **던전 선택**: `clear_curve`(전투력 비율 → 4연전 완주율)를 등급별로 보간해 `min_clear_rate` 이상인 가장 높은 던전을 고른다. 곡선은 `dungeon_combat_bench`의 16개 성장 상태 × 20던전 측정값에 단조 보정을 적용한 것이다. 승급 재료 던전은 `material_min_clear_rate`를 쓴다.
- **탈출 확률**: `escape_base`(프로필 값, 없으면 CLI `--safe-escape-probability`) × 전투 계수. 보존율·장비·재료·골드도 탐험별 탈출 확률로 계산한다. 활동 경험치의 탈출 분기는 기준 코호트의 실제 탈출 표본을 쓴다.
- **야영 탈출 모델 `escape_model`** (`clear_curve`보다 우선): 플레이어·AI 모두 전투 후 야영으로 HP를 채우므로 연전 누적 대신 **풀피 단일 전투 승률**을 쓴다. 전투 계수 = Π역할 `(1 − loss_failure_share × (1 − win_역할(r)))^battles_per_run[역할]`. `win_curves`는 역할(`normal`/`elite`/`rival`)별 `default`·`by_grade` 곡선, `r`은 파티 전투력 ÷ 권장 전투력이다. `escape_base`는 전투와 무관한 실패(항구 미발견·보급 고갈)를 뺀 기본 탈출률로, 사람 프로필은 권장 전투력에서 하급 탈출이 80%가 되도록 정하고(현재 0.853), AI 프로필은 성향별 실측값을 넣는다. 곡선만 바꿔 다시 계산하면 되므로 성향·밴드 조정마다 시뮬레이션을 다시 돌릴 필요가 없다.
  - **`loss_failure_curve`**(있으면 `loss_failure_share` 대신 사용): 전투력 비율별 패배→실패 비율. 약할수록 한 번 진 전투가 전멸·실패로 이어지므로 비율이 오를수록 감소해야 한다(스키마가 검사). 고정 φ를 쓰면 권장의 1/3 전투력으로 첫날 중급·둘째 날 최상급에 들어가는 비현실적 결과가 나온다.
  - 이전 측정 기록(2026-09-28 재밸런스 후, `scenarios/ev_profiles_365.json`, 상세 `ev_profiles_365.evidence.json`): 사냥 성향 36회 기준 탐험당 일반 1.78·정예 1.03전, 사람 라이벌 조우 0.3회/탐험(선언 가정). 시작 파티 1,644. 실측 탈출: 하급 숲(비율 1.03) 1.0, 하급 유적(0.84) 0.917, 하급 설원·수중(0.73/0.57) 1.0, 중급 숲(0.51) 0.583, 중급 설원(0.46) 0.917, 상급 숲(0.40) 0.083, 최상급 숲(0.28) 0.25. 12회 표본의 잡음으로 φ 단조 회귀가 두 점(0.336→0.508, 0.688 이상→0.454)으로 뭉쳤다. 라이벌 곡선은 `DEFAULT_PROFILE_COMBAT_PERCENT` 172에서 권장=파티 슬롯 평균 0.626(LOW 0.798 / SIMILAR 0.498 / HIGH 0.193). AI 성향별 하급 숲 탈출률은 MONSTER_HUNT·BALANCE·PARTY_HUNT·TREASURE·TREASURE_HUNTER 1.0, BOSS 0.25(4회 중 3회가 전투 없이 시간 초과)다.
  - 기준 코호트는 제품의 EPHEMERAL_RUN_V1(자동 탐험 RAM 전용) 경로로 돈다. 접속 종료 시 진행 중이던 자동 탐험은 제품 규칙대로 포기되며(`EPHEMERAL_ABANDONED_ON_DISCONNECT`, 코호트 1,020회 중 26회), 이런 탐험은 표본에서 빠진다.
  - 성향 곡선을 다시 만들 때: `dungeon_combat_bench`(`--rival-ratios`는 라이벌만 측정하므로 몬스터 곡선은 옵션 없이 따로 실행) → 등급별 단조 곡선, 캠핑 AI 탐험 배치 → 전투 수·φ·성향별 `escape_base`.
- **시간**: `run_minutes_by_grade`의 등급별 탈출/실패 분을 탈출 확률로 가중한다. 프로필 `daily_play_minutes`는 하루 누적 플레이 상한이다. 현재 표는 수동 조작 1명령 2.5초(선언 가정), 탐험 1회 진입·결과 30초, 턴당 행동 0.35회(추적 36행동/102턴), 하급 탈출 90.5턴(2026-09-28), 등급별 포트 개방 360/420/480/540틱 비례, 전투는 등급별 중앙 틱×50ms, 실패는 탈출의 0.8배다: 하급 1.83분, 중급 2.14분, 상급 2.40분, 최상급 2.61분.
- **원정대 레벨**: `ExpeditionProgressionDomainLogic.RequiredXp`(BASE + STEP × L, 소프트캡 이후 배율)와 `ENERGY_HOLD_MAX` 상한을 그대로 따른다. 옛 카탈로그는 `L × STEP`을 유지한다.
- **에너지 구매**: 프로필 `energy_purchase_bundles_per_day`·`daily_crystal_income`, 제품 규칙 `ENERGY_PURCHASE_AMOUNT`/`ENERGY_PURCHASE_CRYSTAL_COST`/`ENERGY_HOLD_MAX`. 에너지가 떨어졌을 때 그날 남은 묶음·보유 결정·보유 상한 안에서 산다. `monthly_pass_renew`는 월정액을 만료 때마다 갱신한다.
- **예비 분대 `reserve_squad`**: 승급 작업 중인 대원은 탐험에 보낼 수 없다(`CharacterDataComponent.GetEligibility` → `GetExpeditionEligibility`). 이 항목이 없으면 승급 기간(3·6·9·12시간) 내내 탐험 0회로 계산되고, 있으면 시작 파티 전투력 × `power_ratio`의 예비 3인이 그동안 에너지를 쓴다. 예비 탐험은 원정대 경험치·골드·재료·장비 드롭을 주고, 주력 캐릭터 경험치와 예비 대원 자체 성장은 계산하지 않는다(보수적). 행별 `squad`, 일별 `reserve_runs`, 요약 `reserve_squad_runs`로 구분한다.
- **보스 도전 `boss_attempt`**(2026-09-28 채택): 승급 정수는 보스 전용이고 코호트 AI는 보스를 잡지 않으므로, 승급 재료가 부족하면 사람이 **그 정수 등급·테마의 던전**에서 일반 보스를 한 소대로 최대 3회 재도전한다고 선언한다(던전 인스턴스 안에서 보스 HP 유지, 부상 없음→경상→중상). `kill_curve`는 `ev_pipeline/boss_retry_bench.py` 실측(20던전 × 권장의 60~150% × 16시드)의 3차까지 처치율이며, 권장 전투력에서 0.65~0.78, 110%에서 1.0, 90%에서 0.06~0.14다. 처치율이 `min_kill_rate`(0.5) 이상인 던전만 재료 던전으로 고르고, 3패하면 중상 소대는 실패(`failed_escape` 0)로 본다. 도전 시간은 `attempt_seconds_by_grade`(시도당 중앙 전투 틱 × 50ms)를 더한다. 보스 활동 경험치와 탐험 후 부상 치료는 계산하지 않는다(보수적). 요약 `boss_attempt_runs`·`boss_expected_kills`.
- **드롭 각인**(`ev_model`이 있으면 항상): 처치당 `MonsterDropData`의 `engraving_scroll*` 기대 개수 × 보존율을 누적한다. 카오스 주문서 1장은 빈 소켓부터 채우고(대원당 무기·방어구·장신구 × 3소켓), 다 찬 뒤에는 한 소켓을 `RollEngravingTier`로 다시 굴려 더 좋은 쪽을 고른다(`APPLY_CANDIDATE`/`KEEP_PREVIOUS`). 채워진 소켓 수는 min(소켓 수, 주문서 수)이고, 채워진 소켓마다 n회(≥1) 굴림의 최고 티어 확률 F(k)^n − F(k−1)^n을 쓴다. 주문서가 1장 미만이면 그 비율만큼의 소켓만 찬다(2026-09-30 수정: 이전에는 소켓당 굴림이 1 미만일 때 27소켓이 모두 T1로 찬 것처럼 계산해 첫날 약 270점을 부풀렸다). 선언 예산(`engraving`)과 둘 중 큰 값을 적용한다. 옵션 종류는 계산하지 않는다. 요약 `drop_engraving_scrolls`(주문서만)·`engraving_occupied_sockets`.
- **각인**: `engraving`의 등급(T7 등) 소켓당 `EngravingRuleData.powerScore`를 하루 `sockets_per_day`씩 채우는 예산 가정이다. 비용·실패 확률은 계산하지 않는다.
- **정제 메소 소비**(2026-09-29, 2026-09-30 갱신): 처치당 `engraving_refine_stone` 기대 개수 × 보존율을 쌓고, 다음 승급 골드 비용 × 대원 수를 남긴 뒤 정제 1회당 기대 메소를 써서 채워진 소켓의 `max(old, new)` 굴림에 더한다. 정제석은 빈 소켓에 쓸 수 없으므로(`SOCKET_EMPTY_CANNOT_REFINE`) 주문서로 소켓이 1개 이상 찰 때까지 쌓아 둔다. 비용은 `SkillSystemRuleData`의 `ENGRAVING_REFINE_GOLD_COST`(일반, 하락 가능)와 `ENGRAVING_PROTECTED_REFINE_GOLD_COST`(보호) 총액이며, 전투력을 잃지 않는 플레이어는 최저 점수 구간(T1·T2) 소켓에만 일반 정제를 쓴다고 보고 그 확률로 두 가격을 가중한다. 보호 가격이 없으면 정제하지 않는다. 요약 `engraving_refine_rolls`·`engraving_refine_meso_spent`·`engraving_refine_stones_unspent`. 프로필 `daily_refine_stones`(0~100)는 임무·리그로 매일 받는 정제석을 선언하며(현재 시나리오 3개), 요약 `engraving_refine_stones_daily_income`에 누계를 남긴다. 상점 정제석(차원결정)과 장비 교체 시 각인 계승 비용(`ENGRAVING_INHERIT_GOLD_COST`)은 계산하지 않는다.
- **마나석(메소) 수입**(2026-09-29 경제 개편): 스냅샷에 `ExplorationNumericRuleData.MANUAL_ITEM_BATTLE_MANA_DROP_CHANCE_BP`가 있으면 새 규칙, 없으면 옛 규칙(전투마다 묶음 + 등급 상승 4%)을 쓴다. 새 규칙은 세 갈래를 더해 정산 환율(`MANA_STONE_EXCHANGE_RATES`)로 메소를 만든다.
  - 전투 묶음: 기존 묶음 × 드롭 확률(현재 0).
  - 몬스터 개체별: 승리한 전투의 처치마다 `SettlementRuleData.MONSTER_MANA_DROP_BY_TIER`의 등급 표를 쓴다(`ManaStoneGradeUpDropPolicyLogic.RollForDefeatedMonster`, 모델도 같은 행을 스냅샷에서 읽는다). 표 등급 = max(몬스터 `sourceGradeOrder`, 던전 등급 + 정예 노드면 1)이다. 몬스터 자체에는 일반/정예 구분이 없고, 하급 정예 노드의 종은 중급 던전의 일반 몬스터이므로 같은 표를 쓴다. 최상급 정예 노드만 5등급이다. 현재 1~5등급 마리당 기대 메소는 30/170/350/700/1,400이다. 확정 수량은 그대로, 확률은 floor(확률 × 보상 bp)로 반복 전투(5,000bp)에서 줄어든다. 처치 수는 기준 표본의 보상 대상 처치(상한 60)와 반복 처치, 역할 비율이며, 역할별 몬스터 등급은 목표 던전 풀의 가중치로 평균한다.
  - 채광: 루트 `mining`(선언 가정) — `activities_per_run`(프로필 `mining_activities_per_run`으로 덮기), 단계 비율 `stage_share`, `score_fraction`, `seconds_per_activity`, `evidence`. ORE 채광 1회는 등급별 표(`ManualRewardSummaryDomainLogic.BuildMiningResourceBundleWithDungeon`)의 확정 수량 + floor(확률 × 단계 보상 bp)(`ExplorationGradeRuleData.stage*RewardBp`, 장애물 패널티 0 가정)다. 기준 코호트의 사냥 AI는 채광을 하지 않으므로(0회/탐험), 선언 횟수에서 표본 평균을 뺀 만큼 채광 경험치(`miningExpMin~Max` × 점수 보너스)도 더하고 탐험 시간에 채광 시간을 더한다. 현재 값은 광석 순회 AI 실측 1.42회/탐험(1·2·3단계 71/24/6%)이다.
  - 채광 표만 Lua 수치를 옮긴 것이며 `tests/test_mana_income_model.py`가 Lua 소스와 대조한다. Lua를 바꾸면 표도 같이 바꾼다.
  - 프로필 `daily_meso`는 일일임무 메소(40점 보상 5,000, 출석 + 탐험 완료 1·3회로 도달)를 접속한 날마다 더한다.
  - 요약 `meso_income_by_source`(`mana_mining`/`mana_monster`/`mana_battle_bundle`/`base_gold`/`daily_mission`, 보존율·월정액 배율 적용 후), `meso_spent_promotion`, `mining_activities_per_run`. 시설 강화(`LifecycleFacilityData.upgradeGold`)·치료 즉시완료·각인 계승 메소는 계산하지 않는다.
- **숙련 유저 보정**(2026-09-29, 프로필 `ev_model`): `combat_power_multiplier`(0.5~3)는 스킬 시너지로 실전투력이 표시 전투력보다 높다는 가정으로 던전 완주·보스 처치의 전투력 비율에만 곱한다(표시 전투력·던전 권장 비교는 그대로). `boss_join_attempts`(1~10)는 AI 파티가 이미 싸우는 보스에 합류하는 기회 수로 처치율을 1 − (1 − k)^n으로 올린다. `boss_min_kill_rate`는 공유 `boss_attempt.min_kill_rate`를 프로필별로 덮는다. 요약 `combat_power_multiplier`·`boss_join_attempts`. 회귀 `tests/test_skilled_player_model.py`.
- **표본 공유**: `reference_profile_id`로 다른 기준 프로필의 표본을 쓰고, `ALL`이면 기준 코호트 전체 표본을 합친다. 목록(예: 사냥 프로필 4종)을 주면 그 프로필들의 표본만 합친다. 기준 코호트는 프로필을 다양하게, 복제본은 적게 둔다(`ev_pipeline/reference_cohort_mixed_x3.json`: 사냥 4종 + TREASURE + BALANCE, 각 3복제).
- **출력**: 보고서 `profiles[].ev_model`에 하루 평균 플레이 분·탐험 수, 접속 종료 사유, 원정대 레벨·승급·등급 첫 진입 일차, 정체 구간(`plateaus`)과 그 병목을 기록한다. `daily_timeline.csv`는 일별 상태와 병목(`CHARACTER_XP`, `PROMOTION_MATERIAL_LOCKED:<재료>`, `POWER_FOR_NEXT_DUNGEON` 등)을 담는다.

- **작업대 보정**: `python -B -m tools.msw.balance.workbench --calibration <good_player_report.json>`은 프로필별 하루 탐험 수·탈출률·중급/상급/최상급 첫 진입 일차를 `SimulationReports` 작업대의 선택 목록으로 넣는다(도달하지 못한 등급은 366일).

회귀 검증: `python -B -m unittest tools.msw.balance.tests.test_good_player_ev_model -v`.

사용자가 최종 결과를 확인하는 고정 진입점은 프로젝트 루트의
[`SimulationReports/index.html`](../../../SimulationReports/index.html)입니다. 새 최종 보고서를 전달할 때
이 목록을 함께 갱신합니다. 원본 실행 결과와 상세 파일은 기존 `runs/` 경로에 보존합니다.

이 폴더는 **운영 게임과 분리된 호스트 분석 도구**입니다. 현재 mLua와 CSV를 읽기 전용 스냅샷으로 고정하고,
실제 계정 생성·탐험·정산·성장 메서드를 호출하여 가상 계정의 상태를 이어갑니다.
CSV 숫자만 합산한 결과를 플레이 검증이라고 부르지 않습니다. Native MSW/Maker 실행 결과도 아닙니다.

완료 라벨은 **지정한 작은 시나리오의 관측 기간을 실행했다는 뜻**이지, 최상급 던전·다이아·대량 유저 예측까지
모두 검증했다는 뜻이 아닙니다. `runs/smoke01`은 과거 진단 자료이며 최신 검증으로 재사용하지 않습니다.

가속 작업 이전의 확정 기록은 **0.2.1 / `runs/continuation_final_03`**입니다. 전체 회귀 126 PASS,
통합 실행 `PASS_BOUNDED_INTEGRATION`, 실제 산출물 검사 145 PASS를 회수했습니다.
`VALIDATION.md`에 재현 명령·해시·실패 수정 이력·장기 미검증 범위를 기록했고,
해당 실행 당시 문서는 `runs/continuation_final_03/VALIDATION_FINAL.md`에 함께 보존했습니다.
`runs/continuation_final_02`는 검사 오판으로 exit 4였던 이전 기록이므로 최신 성공 결과와 섞지 않습니다.

## 장기·대량 분석 개발 경로 — 0.3.0-dev2

자동 치료와 보물상자 호스트 의존성 및 워커 진단 수정 후의 최신 표준 전체 회귀는
**228 PASS / 1251.640s / exit 0**입니다. 기록은
`runs/acceleration_autoheal_repair_20260921_01/full_regression_02/`에 있으며
도구·테스트·시나리오와 명시 입력의 시작/종료 해시가 같습니다. 이전 201 PASS 인계 기록과
자동 치료 수정 직후의 220 PASS는 별도 과거 검증으로 보존합니다.
같은 수정본으로 자연 30일 3프로필을 완료했고(탐험 102회/리그 78회/원장 3 PASS),
원래 7일 입력의 세 프로필 상태·원장 해시도 이전 검증본과 일치했습니다.
최종 인수 범위와 제한은 `runs/acceleration_post_treasure_20260921_01/ACCEPTANCE.md`에 있습니다.
사용 범위와 실행 방법은 `FIRST_USE.md`, 완료된 기준·후보의 기획 관측은 `FIRST_USE_FINDINGS.md`를 확인하세요.

`EXACT`는 기존 기본 실행 경로입니다. `runtime.mode`를 생략해도 정밀 경로를 사용합니다.
`HYBRID`는 동결 전투 bank의 결과와 원본 탐험·정산을 연결합니다. `quality=PREVIEW`는
조건이 같은 셀에서 다른 source seed의 공동 결과를 사용할 수 있으나, 독립 정확도 검증이 아닙니다.
`quality=VALIDATED`에서는 정확 캐시 또는 검증 증거가 있는 셀만 사용하고 나머지 전투를 원본으로 보충합니다.
`max_reference_battles`는 계정별 보충 예산이며 소진을 정상 미달성으로 바꾸지 않습니다.

`BULK_FAST` 요청의 탐험 매크로 모형은 아직 구현되지 않았습니다. 현재는 전투 provider와
원본 `Advance` 기반 메모리 탐험 드라이버를 결합하고 중간 분석용 체크포인트를 일괄 처리합니다.
이는 W2/W3·10배 end-to-end 인수 완료를 뜻하지 않습니다. `HYBRID`는 현재 원래 live 요청 래퍼를
보존한 전투 provider 경로이며, 두 모드의 실제 처리 경계는 `fidelity_manifest.json`에 구분합니다.
전투 캐시 적중과 전체 속도 향상은 서로 다릅니다. 실제 병목 및 단계별 범위는
`ACCELERATION_VALIDATION.md`와 실행별 `performance.json`을 확인합니다.

Fast 호스트는 기본적으로 `runtime.source_recipe_cache=true`를 사용합니다. 같은 원본 텍스트의
메서드 분리·복합 대입 변환만 제한된 캐시에 보관하고, Lua 함수·컴포넌트·난수·계정 상태는
매 호스트에 새로 생성합니다. `false`이면 기존 변환 경로를 그대로 사용합니다. EXACT에는
이 옵션을 적용하지 않으며 명시하면 입력 오류로 거부합니다. 통계의 byte estimate는 보관된
텍스트 크기이지 프로세스 전체 메모리 사용량이 아닙니다.

경량 탐험을 접속 경계에서 중단했다가 재개할 때는 최신 PendingJobs를 다시 읽습니다.
그 사이 GET_LIFECYCLE로 확정된 READY 등 독립 변경은 유지하고, 탐험 자체의 버전/체크포인트가
달라졌으면 옛 작업 상태를 덮어쓰지 않습니다. 이 경계는 자연 기본 계정의 정찰 작업으로 원본과 대조했습니다.

다음 명령은 **같은 계정 루프에서 실제 자연 전투를 수집**합니다. 학습 중인 표를 다시 추출하지 않고,
수집 종료 후 내용 주소형 파일로 동결합니다. 운영 CSV나 중간 계정 상태를 변경하지 않습니다.

```powershell
python -B -m tools.msw.balance battle-precompute --snapshot tools/msw/balance/runs/baseline_inputs --scenario tools/msw/balance/scenarios/acceleration_vertical.json --out tools/msw/balance/runs/precompute_new --max-reference-battles 256
```

`kernel_manifest.json`이 가리키는 bank 파일의 **정확한 경로**를 실행 시나리오의
`runtime.kernel_bank`에 넣습니다. 상대 경로는 저장소 루트에서 실행한 현재 작업 디렉터리 기준입니다.
bank 자체를 편집하거나 학습 결과를 운영 CSV로 복사하지 않습니다. source snapshot이 바뀌면
현재 구현은 bank 전체를 보수적으로 무효화합니다. 부분 무효화는 아직 인증하지 않았습니다.

```json
{"runtime":{"mode":"HYBRID","quality":"PREVIEW","max_commands":192,
            "max_reference_battles":256,"kernel_bank":"tools/msw/balance/runs/precompute_new/bank/실제_생성된_파일.json"}}
```

이는 전체 시나리오가 아닌 `runtime` 부분의 예시입니다. 없는 파일 경로를 자동으로 채우지 않습니다.
기존 `run` 명령으로 실행하면 상세 성장·장비·스킬·원장 보고서에 `fidelity_manifest.json`,
`accuracy_report.json`, `model_coverage.csv`가 추가됩니다. 후속 원본 성장 함수가 성공하더라도
근사 전투가 원본 관측으로 격상되지 않습니다. PREVIEW 목표 검사 결과는 `UNVALIDATED`입니다.
`sweep`도 해당 후보를 검증된 FEASIBLE 또는 확정 INFEASIBLE로 바꾸지 않고
`UNVALIDATED`와 별도 후보 목록에 남깁니다. 고정 bank ID는 적중이 0회여도 기록됩니다.

기존 `compare`의 기본 `STRICT` 계약은 scenario hash까지 동일해야 합니다. 원본과 직접 overlay의
전투 bank 경로만 달라지는 빠른 A/B는 `compare --contract MODEL_BALANCE`를 명시합니다.
이 계약도 행동·seed·초기 게임 상태·실행 모드·정확도 정책·예산·도구 버전 변경은 거부합니다.
원래 scenario hash 양쪽을 그대로 기록하며, PREVIEW 비교를 독립 정확도 인증이나 EXACT 재현으로 취급하지 않습니다.

대량 실행은 워커별 독립 프로세스, 디스크 원장, 완료 계정 단위 확정과 재개를 제공합니다.

```powershell
python -B -m tools.msw.balance cohort --snapshot tools/msw/balance/runs/baseline_inputs --scenario tools/msw/balance/scenarios/acceleration_worker_parity.json --out tools/msw/balance/runs/cohort_new --workers 2
python -B -m tools.msw.balance cohort --snapshot tools/msw/balance/runs/baseline_inputs --scenario tools/msw/balance/scenarios/acceleration_worker_parity.json --out tools/msw/balance/runs/cohort_new --workers 1 --resume
python -B -m tools.msw.balance cohort-report --out tools/msw/balance/runs/cohort_new
```

재개는 **완료 계정은 재사용하고 미확정 계정은 동일 초기 seed부터 다시 실행**하는 방식입니다.
중단된 Lua 객체를 복원하거나 계정 중간부터 상수 시간으로 재개하는 기능은 아닙니다.
source·scenario·tool·bank·계산/디스크 예산이 달라지면 재개를 거부합니다.
이전 실행이 `INVALIDATED_INPUT_CHANGED_DURING_EXECUTION`이면 입력을 원래 값으로 되돌렸더라도 재개하지 않고 새 출력에서 다시 실행합니다.
`--max-accounts`는 이번 호출에서 처리할 계정 수만 제한하므로 다음 호출에서 나머지를 이어 실행할 수 있습니다.
작업량 제한으로 남은 계정, 오류 계정, 기간 내 미달성을 분리하고 전체 예정 계정을 분모에 남깁니다.

`--simulation-work-budget`은 원본 어댑터 행동/탐험 진입 횟수 상한입니다. 전투 틱 수 상한은 아닙니다.
`--retained-diagnostic-budget`은 메모리 꼬리 로그 개수이고, `--streamed-event-storage-budget`은
계정별 원시 이벤트 저널 바이트 상한입니다. 원장 예산을 넘기면 계정이 INCOMPLETE가 됩니다.
대량 출력의 `accounts/<job>/attempt-*/account.json`에는 일별 대원·성장·스킬·장비·최종 상태가,
`events.jsonl.gz`와 `resource_flows.jsonl.gz`에는 순서와 해시가 확인되는 상세 원장이 들어 있습니다.
`COMMITTED.json` 없는 시도는 집계하지 않습니다. `summary.sqlite`는 제한된 메모리 캐시로
일별 통계와 정확한 표본 순서 분위수를 계산하며, 대시보드는 거대한 전체 이벤트 대신 계정 파일을 연결합니다.

상세 근거가 있는 새 부하 자료만 인수 증거로 사용합니다. 합성 저장/재개 회귀 통과는
자연 성장·승급·전체 리그 시즌 또는 대량 성능 검증을 대신하지 않습니다.

## 연결 검증과 재현 가능한 전체 작업 흐름

자동 치료를 포함한 제한된 EXACT 기획 검토의 실행 방법과 결과 해석은 `FIRST_USE.md`를 참고하세요.
같은 입력의 입장 비용 10→9가 재화와 플레이 횟수에 미친 실제 관측은 `FIRST_USE_FINDINGS.md`에 있습니다.
새 첫 사용 흐름은 `python -B -X utf8 -m tools.msw.balance.first_use_validation_workflow --out <새_출력_폴더>`입니다.
아래의 기존 성장 분기용 진단 workflow와 별도이며, 새 실행의 최종 status와 종료 코드로 통과 여부를 판단합니다.

자동 치료 수정 뒤의 자연 7일 기록은 `runs/acceleration_autoheal_repair_20260921_01/natural_week_cohort_02`입니다.
3계정 모두 관측 기간을 완료했고, 무료/에너지 예산 프로필은 각각 치료 시작/수령 6회와 탐험 정산 총 8회를 기록했습니다.
탐험 8회는 첫 치료 수령 이후이며, 마지막 수령 이후에는 2회입니다. 각인 예산 프로필은 탐험 12회를 정산했습니다.
세 계정의 원장은 PASS이며, 승급과 다이아 목표는 7일 관측기간 내 미관측(CENSORED)입니다.
같은 폴더의 이전 `natural_week_cohort`는 실행 중 도구 변경으로 무효화된 기록이므로 인수 증거로 사용하지 않습니다.
상세 행동 감사는 `runs/acceleration_activity_audit_20260921_01/autoheal_repaired_v3_review.json`을 확인하세요.
달력 경과일, 실제 활동일, 탐험/리그 완료일을 서로 같은 처리량으로 세지 않습니다.

고정 입력 `runs/baseline_inputs`를 유지한 상태에서 다음 명령은 무료/월정액 에너지/각인 예산 3프로필,
입장 비용 10→9 후보, 별도 기준 재실행·동일 초기 상태 비교·명시적 목표 검사, 후보 9/8의 제한된 탐색, 원문 의도 AI 패키지,
성장 분기용 **별도 진단 overlay** 실행을 묶습니다. 새 출력 이름을 사용하세요.

```powershell
python -B -m tools.msw.balance.validation_workflow --out tools/msw/balance/runs/continuation_final_04
```

`workflow_result.json`은 실제 실행한 단계와 비어 있지 않은 성장·스킬·승급·던전 전환 증거를 검사합니다.
위 `continuation_final_04`는 새 실행 이름의 예시이며, 이미 존재하면 다른 이름을 사용합니다.
검사를 만족하지 못하면 nonzero로 종료합니다. `workflow_progress.json`이나 중간 PASS만으로 전체 통과를 판단하지 않습니다.
실제 최종 결과 경로와 명령·회귀 기록은 `VALIDATION.md`를 확인하세요.

도구의 검증 성공과 후보의 채택 판정은 다릅니다. 후보가 명시적 목표에 실패하면 그 결과를 그대로
`candidate_acceptance`에 남깁니다. 초기 지급 UNKNOWN, 호스트 오류, 성장 액션 또는 실제 변화 0회는
COMPLETE 계정이나 순변화 원장 PASS로 대신할 수 없습니다. 정상적인 목표 미달성 CENSORED는 숨기지 않습니다.

`continuation_growth_branch_overlay.json`의 경험치·마나석 환전액 증폭은 연결 분기를 작은 표본으로 실행하기 위한
**변경 규칙 입력**입니다. 현행 밸런스 성장 예측, 무료/유료 유저 표본, 권장 운영 수치에 포함하지 않습니다.
분석기가 중간 계정·보상·성공률을 만들어 넣는 대신, 변경 스냅샷의 실제 정산 메서드가 지급하고 원본 성장·승급이 소비합니다.
성장 진단의 `min_clear_rate=0.0`은 패배한 첫 관측 뒤에도 다음 던전을 시험하는 **진단 전용 행동 정책**입니다.
이는 실제 승률이 0이라는 모델도, 정상 탈출·안정 파밍의 합격 기준도, 운영 권고도 아닙니다.
`test_growth_branch_continuation`은 원래의 서로 다른 실제 정산 던전 검사를 유지하며,
정산의 3명 레벨 변화·스킬 슬롯 변화·승급 비용 차감·완료 수령의 승급 값까지 검사합니다.

## 기본 실행

저장소 루트에서 Python과 기존 호스트 테스트의 `lupa` 의존성을 사용합니다.
새 서버, 실서비스 DB, 결제 계정 또는 API 키가 필요하지 않습니다.

```powershell
python -m pip install -r tools/msw/security_test_requirements.txt
python -B -m tools.msw.balance --help
python -B -m tools.msw.balance capture --out tools/msw/balance/runs/inputs_01
python -B -m tools.msw.balance check --snapshot tools/msw/balance/runs/inputs_01 --scenario tools/msw/balance/scenarios/smoke.json
python -B -m tools.msw.balance run --snapshot tools/msw/balance/runs/inputs_01 --scenario tools/msw/balance/scenarios/smoke.json --out tools/msw/balance/runs/smoke_01
```

출력 디렉터리는 비어 있어야 합니다. 기존 결과에 덮어쓰기하지 않습니다.
실행 도중 소스 스냅샷이나 분석 코드가 변경되면 그 실행은 실패합니다. 테스트와 데이터 편집은 최종 비교 실행과 분리합니다.

`smoke.json`은 작은 실행 확인용입니다. 5분이라는 탐험 시간은 **명시적 가정**이며 실제 플레이 시간 측정값이 아닙니다.
`three_profiles.json`은 유한 결정 예산과 동일 접속시간을 비교하는 편집 가능한 예시입니다.
이 파일이 존재한다는 것만으로 7일 전체 실행이나 모든 고과금 성장 경로를 검증한 것은 아닙니다.

## 어떤 결과가 나오는가

| 파일 | 내용 |
|---|---|
| `dashboard.html` | 외부 서버 없이 열리는 목표 기간·성장·달성률·경제·병목 화면 |
| `report.json` | 전체 결과, 시나리오, 실행 버전, 표본 계정, 검증 범위 |
| `targets.csv` | 목표별 P10/P50/P90, 도달 계정 수, 미달성·UNKNOWN |
| `daily.csv`, `characters.csv` | 계정·날짜별 대원 레벨, 승급, 경험치, 능력치와 관측 상태 |
| `skill_slots.csv`, `character_stats.csv` | 대원·날짜·슬롯별 장착 스킬, 숙련도 경험치/레벨 및 개별 스탯 |
| `equipped_items.csv`, `engraving_sockets.csv` | 실제 장착 인스턴스·템플릿·레벨·각인 옵션/티어/값 |
| `daily_resources.csv`, `economy.csv` | 재화별 보유량, 실제 순변화와 소비/공급 사유 |
| `resource_flows.csv`, `resource_reconciliation.csv` | 행동별 순변화 및 시작 잔액 + 관측 변화 = 종료 잔액의 대조 |
| `run_outcomes.csv` | 탐험·리그 정산, 정상 탈출/보스 증거, 접속 중단·재개와 source/host 시간 |
| `events.jsonl`, `events.csv` | 행동과 정산의 시간순 원장. 출처와 전후 상태 포함 |
| `bottlenecks.csv` | 실제로 막힌 조건, 영향받은 계정 수, 부족 재료 |
| `metric_catalog.json` | 관측된 시계열의 경로·단위·집계 해석 |
| `coverage.json` | 실제 실행된 경로, 미지원 경로, 입력 가정 |
| `input_manifest.json`, `scenario.json` | 재현에 사용한 정확한 입력 |
| `reproducibility.json` | 계정별 초기 상태·의미 있는 전체 결과의 해시; 이것만으로 재실행 일치를 주장하지 않음 |
| `data/atlas.json` | 관련 CSV 원본 행, 정확한 행·열·파일 해시, 정적 코드 참조 |
| `data/knobs.csv` | 수정 후보 숫자와 JSON 내부 위치, 현재값, 제약 |
| `data/resource_flows.csv` | 몬스터 드롭·승급 소모·상점 교환의 데이터 연결 |

`knobs`의 정적 참조는 **이 숫자가 어디에서 사용될 수 있는지**를 찾는 도구이지,
모든 행이 해당 실행에서 사용되었다는 증거가 아닙니다. `enabled=false`, 과거 호환 수치,
기획 목표와 실제 보상 수치를 구별해야 합니다.

## AI 에이전트에게 느낌을 전달하는 흐름

예를 들어 “초반은 시원하게 성장하되 2차 승급 재료 때문에 너무 오래 막히지 않았으면 한다”는 원문을
텍스트 파일로 저장한 뒤, 같은 입력 스냅샷의 결과와 함께 패키지로 만듭니다.

```powershell
python -B -m tools.msw.balance agent-pack --snapshot tools/msw/balance/runs/inputs_01 --report tools/msw/balance/runs/smoke_01/report.json --intent-file tools/msw/balance/scenarios/intent.example.txt --out tools/msw/balance/runs/design_packet_01
```

에이전트는 원문 → 대상 프로필과 목표 사건 → 명시적 P50/P90·실패율·접속 부담 기준 → 실제 병목 →
정확한 CSV 변경 셀 → 같은 시드의 변경 전후 결과 순서로 작업해야 합니다.
이 도구는 주관적 문장을 임의의 목표 일수로 바꾸거나, 모델/API를 몰래 호출하지 않습니다.
`intent_contract.json`의 주제 분류는 검색 힌트이고 `goals.example.json`의 null은 아직 결정되지 않은 값입니다.

### 분석용 변경안

```json
{
  "schema_version": 1,
  "base_snapshot_id": "정확한 입력 해시",
  "intent": "같은 접속시간에서 입장 비용 민감도를 비교",
  "changes": [{
    "table": "PlayerResourceRuleData",
    "selector": {"ruleId": "ENERGY_COST_PER_EXPEDITION"},
    "column": "numberValue",
    "old_value": "10",
    "new_value": 9,
    "rationale": "설계 확정안이 아니라 단일 변수 영향도 비교"
  }]
}
```

```powershell
python -B -m tools.msw.balance overlay --snapshot tools/msw/balance/runs/inputs_01 --changes changes.json --out tools/msw/balance/runs/candidate_inputs_01
python -B -m tools.msw.balance run --snapshot tools/msw/balance/runs/candidate_inputs_01 --scenario tools/msw/balance/scenarios/smoke.json --out tools/msw/balance/runs/candidate_01
python -B -m tools.msw.balance compare --baseline tools/msw/balance/runs/smoke_01/report.json --candidate tools/msw/balance/runs/candidate_01/report.json --out tools/msw/balance/runs/comparison_01
```

원본 `RootDesk`에는 쓰지 않습니다. 오래된 `old_value`, 잘못된 확률 합계, 0인 회복 간격,
ID·호환 스키마·활성 여부·기획 합격 목표 변경은 거절합니다.
JSON 셀 내부 숫자는 `json_pointer`로 정확히 지정할 수 있습니다.

### 목표 검사와 제한된 후보 탐색

`compare --goals <goals.json>`은 실제 목표 통계가 기준에 맞는지 검사합니다.
`sweep`은 최대 6개 수치의 명시적 후보 목록을 조합하되 최대 32개 후보까지만 실행합니다.
자동으로 무한 탐색하거나 결과를 운영 데이터에 반영하지 않습니다.
UNKNOWN은 성공 판정이나 최적 후보로 처리하지 않습니다.

```json
{
  "schema_version": 1,
  "goals": [{
    "id": "first-settlement-in-session",
    "profile_id": "free",
    "target_id": "first_settlement",
    "statistic": "p50_days",
    "operator": "<=",
    "value": 1,
    "priority": "hard",
    "rationale": "예시 시나리오의 첫 접속일 안에 첫 정산이 가능한지 확인"
  }]
}
```

## 시나리오의 축

과금과 접속시간은 분리합니다. 같은 seed는 같은 초기 계정 생성 조건을 사용합니다.
예산을 바꾸면서 초기 캐릭터 운까지 달라지지 않게 합니다.

### 0.2.0의 재현 계약

같은 seed만으로 비교가 재현된다고 가정하지 않습니다. 보고서에는 초기 지급 적용 뒤 첫 행동 전의
`initial_state`, snapshot의 부모/변경 셀, 시나리오·도구 해시와 native RNG 관측을 기록합니다.
`compare`는 이 증거가 없는 과거 보고서, 다른 초기 상태·도구·시나리오 또는 관계없는 입력을 거절합니다.
옛 기준 한쪽과 새 도구 후보 한쪽을 섞지 말고 양쪽을 다시 실행해야 합니다.

통합 실행의 `baseline_repeat`는 동일 기준을 별도로 다시 실행합니다. `baseline_replay_check.json`은
실제 계정의 상태·행동 순서·목표·원장·원본 가상 시각·난수 관측을 대조하며 호스트 계산시간만 제외합니다.
시나리오가 같은지 확인하는 것과 재실행 결과가 같은지 확인하는 것은 서로 다른 검사입니다.

원본 각인은 `SkillEconomyCatalogLogic`의 `math.random`을 사용합니다. 0.1.0 호스트는 계정 seed를
GUID에는 연결했지만 이 native RNG에는 연결하지 않아, 같은 기준을 재실행해도 각인이 달라질 수 있었습니다.
`native_random.py`는 **같은 Lua 버전의 원래 math.random/randomseed 함수**에 계정 seed를 한 번 공급하고,
원본 호출 인자·순서를 그대로 유지한 하나의 스트림을 dispatch/live/정산/재접속 호스트 사이에 보존합니다.
제품 `DeterministicRandomLogic`이나 각인 확률·RNG 알고리즘은 변경하지 않습니다.
이는 재현 가능한 호스트 native 입력이며 게시 MSW 엔진의 비트 단위 RNG 일치 검증은 아닙니다.
원본이 인자 없이 다시 시드하면 이를 고정값으로 숨기지 않고 `nondeterministic_source_reseed`로 표시합니다.

0.2.1의 통합 검사는 숫자 `delta`뿐 아니라 관측한 `before/after`를 비교합니다.
예를 들어 실제 스킬 슬롯 `"" → "SK_SLOT_04"`는 숫자 delta가 0이어도 상태 변화입니다.
반대로 성공 응답만 있거나 before/after가 같고 delta만 양수이면 변화 증거로 인정하지 않습니다.
재화의 숫자 원장 값을 문자열 변화 횟수로 바꾸는 것은 아닙니다.

### 상세 출력의 빈 값

초기 대원의 `unique_skill_grade`는 원본 `character.uniqueSkillGrade`가 저장되지 않아 빈 값입니다.
`unique_v2_*` 진화형 스킬의 CSV에도 grade 열이 없습니다. 원본 loader가 반환하는
`generation_grade=COMMON`은 **카탈로그 파생 주석**이지 저장된 캐릭터 등급이나 추첨 필터가 아닙니다.
따라서 빈 필드를 COMMON으로 채우지 않습니다. 고유 스킬 ID·실제 레벨과 슬롯별 숙련도는 별도로 남습니다.
스킬 슬롯이 전부 비어 있는 기준 입력에서는 원본 숙련도 metadata도 없지만, 실제 장착 후에는
`skill_slots.csv`에 `mastery_level/mastery_exp/source/grade/inherited_level`이 기록됩니다.

`policy`는 탐험 지침 `SAFE/FAST/TREASURE/BOSS`, `growth_policy`는 레벨업 선택 방침입니다.
`skill_priority`와 `equipment_policy`는 유저의 행동 가정입니다. 이런 선호를 실제 측정된 최적 전략으로 부르지 않습니다.
`scheduled_actions`는 날짜·분 단위로 실제 지원 액션을 예약하는 시나리오 입력입니다. 현실 알림을 만들지 않습니다.

초기 결정은 유한한 초기 조건입니다. 월정액은 보유를 가정하되 지급과 배율은 원본 규칙을 사용합니다.
실제 결제 검증·월 예산→플랫폼 결제액 환산과는 다릅니다. 지원되지 않는 소비 정책은 결과에서 구별해야 합니다.
초기 200 + 첫날 월정액 2 = 202는 `initialProfileEvidence`의 실제 적용 전후 값으로 확인합니다.
월정액 지급액의 실제 열은 `CommerceRuleData.integerValue`입니다. 이미 적용한 초기 지급을 다시 더하지 않습니다.
누락되거나 모순된 지급 증거는 UNKNOWN/NOT_APPLIED로 구별하고 계정의 후속 진행을 막습니다.
정상적인 INITIAL_PROFILE 중복 응답 및 명시적 에너지 교환의 성공은 시나리오 트랜잭션으로 집계하되,
`authoritative=false`를 유지하여 검증된 제품 기능이나 탐험 성공으로 바꾸지 않습니다.
차원 결정 1개→에너지100은 사용자 제안 규칙으로 `energy_exchange.mode=SCENARIO_RULE`을 명시해야 합니다.
원본에 구현된 교환이라고 주장하지 않습니다.

## 결과 해석의 필수 구분

**입력 에너지 공급량 ≠ 실제 입장 횟수 ≠ 실제 클리어 횟수**입니다.
월정액·레벨업으로 에너지가 상한을 넘으면 자연회복 기회 손실이 발생하지만 초과 에너지를 삭제하지 않습니다.
손실은 실제 지갑 차감 원장과 분리합니다.

**달력 경과일 ≠ 실제 접속시간 ≠ 능동 조작시간 ≠ 호스트 계산시간**입니다.
승급 준비는 다른 대원과 병렬로 진행될 수 있고 재료·경험치를 같은 탐험에서 얻으므로,
필요 시간들을 단순 합산하지 않습니다. 접속하지 않은 동안 월정액 일일 보상을 새로 지급하지 않습니다.

**미달성(CENSORED)** 은 관측 종료까지 목표에 도달하지 않았다는 뜻입니다.
**UNKNOWN** 은 필요한 경로·입력·검증이 없어 판정하지 못했다는 뜻입니다.
목표 달성자만 모아 계산한 평균을 전체 유저 P90으로 내놓지 않습니다.
확률 구간은 시드 표본의 불확실성일 뿐, 모델·접속시간 가정의 정확성을 보장하지 않습니다.

**던전 권장 전투력은 승률 공식이 아닙니다.** 실제 소대·스킬·장비·행동·전투 결과를 사용합니다.
최상급 전체·다이아 경쟁·모든 스킬 조합을 검증했다고 하려면 해당 실제 경로와 표본이 별도로 필요합니다.

## 구조와 변경 경계

`catalog_snapshot` → `runtime_adapter` / `domain_actions` → `account_simulator` / `player_policies`
→ `metrics` / `report` → `compare` / `search` / `agent_interface`.

기존 `credit_*` 실행 기반을 **고정된 입력 트리에서 읽기 전용으로 재사용**합니다.
코덱, 계정 저장, 보상 정산, 권한 검증의 제품 함수를 분석 편의를 위해 수정하지 않습니다.
Native JSON·시계·파일 조회·메모리 저장 포트와 실제 게임 로직의 경계를 보고서에 남깁니다.

## 테스트

```powershell
python -B -m unittest discover -s tools/msw/balance/tests -p "test_*.py" -v
```

분석 수학·변경안 검증 테스트의 작은 합성 입력은 플레이 결과 표본에 포함하지 않습니다.
실제 연결 테스트는 `runs/baseline_inputs` 스냅샷을 요구합니다. 없으면 먼저 capture를 실행하거나
테스트의 고정 입력 경로를 의도적으로 지정해야 합니다. 외부 제품 코드를 변경해 테스트를 맞추지 않습니다.

현재 구현에서 실제로 통과한 검증과 아직 검증하지 못한 범위는 `VALIDATION.md` 및 각 실행의
`coverage.json`으로 확인합니다. 경로가 코드에 등록되어 있다는 사실과 실제 시나리오에서 실행되었다는 사실은 다릅니다.
