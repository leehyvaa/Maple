# 성장·경제·플레이타임 분석기 최종 검증 기록 — 0.2.1

확정 시각: 2026-09-20T21:19:45.725561+09:00. 이 문서는 종료 결과와 생성물을 회수한 **오프라인 호스트 검증** 기록이다.
원래 장기 성장·대량 계정·다이아 및 실플레이 보정의 전체 인수를 선언하지 않는다.

## 1. 결론과 증거 위치

최종 작업 묶음은 `runs/continuation_final_03`이다. 통합 `PASS_BOUNDED_INTEGRATION`,
전체 회귀 **126 PASS / 0 FAIL / 0 ERROR / 0 SKIP**,
별도 72·168시간 원본 수명주기 경계 **2 PASS**, 산출물 검사 **145 PASS**를 확인했다.
도구·테스트·시나리오 해시는 실행 전후 같으며, 기준 재실행의 모든 계정 결과는 호스트 계산시간만 제외하고 동일하다.

`workflow_result.json`, `artifact_inspection.json`, `baseline_replay_check.json`과
`runs/continuation_execution_03.json`을 함께 읽는다. 폴더 존재나 중간 RUNNING 기록으로 완료를 판단한 것이 아니다.
모든 최종 명령은 실제 종료 코드를 회수했으며 `--allow-partial`을 사용하지 않았다.

## 2. 작업 범위와 환경

프로젝트 `C:\DungeonExplorers`, 연결 경로 `/dungeonexplorers`.
브랜치 `feature/ui4`, 시작/실행 HEAD `a49a0b91c2283d1b552ebf96319701805b9e8f9a`.
Python 3.13.14 / lupa 2.6 / Lua 5.4 / Windows PowerShell 5.1.
이 세션의 쓰기는 `tools/msw/balance/**`만 사용했다. 제품 mLua/운영 CSV, 공유 harness/probe,
DB 최적화 테스트, Docs, 결제·배포·DataStorage는 변경하지 않았다. Git checkout/reset/clean/revert/stage/commit/push도 하지 않았다.
작업 전부터 존재하던 다른 변경은 보존했다. 고정 입력 `runs/baseline_inputs`는 검사했고 수정하지 않았다.

## 3. 실제 수정한 결함과 보호 조건

### 성장 연속 실행

최초 `runs/continuation_growth_repro_02.log`는 1 FAIL/exit 1이었다.
레벨업·스킬·승급은 이미 원본에서 일어났지만 최초 숲 정산은 패배였고,
진단 프로필의 관측 성공률 문턱 0.5 때문에 정상 정책이 같은 던전을 유지하여 다중 던전 assertion이 실패했다.
`continuation_growth_branch.json`의 문턱 0.0은 **패배 관측 뒤에도 다음 던전을 시험하는 진단 전용 행동 가정**이다.
실제 승률·클리어 판정·보상을 바꾸지 않으며 운영 권고가 아니다. 3회 정산 목표와 원래 서로 다른 실제 던전 assertion은 유지했다.
추가로 실제 세 대원의 정산 레벨 변화, 빈 슬롯의 실제 스킬 장착, 승급 비용 차감 및 완료 수령의 승급 증가를 검사한다.
기존 choose_dungeon/보유 스킬석 정책을 다시 구현하지 않았다.

### 초기 지급 및 명시적 교환

`CommerceRuleData`의 실제 지급 열은 `integerValue`인데 검증기가 `numberValue`를 조회하던 오류를 수정했다.
`INITIAL_PROFILE`의 정상 DUPLICATE와 `ENERGY_EXCHANGE`의 명시적 SCENARIO_RULE 성공이
`authoritative=false`라는 이유로 실패 집계되던 문제도 별도 시나리오 트랜잭션 판정으로 해결했다.
제품 검증 결과로 바꾸지 않으며 authoritative=false를 유지한다.

initialProfileEvidence의 실제 balance_before/balance_after/초기 결정/첫날 지급을 프로필과 원본 규칙에 대조한다.
200+2=202, 20+2=22를 확인했고 중복 지급하지 않는다. 증거 누락 UNKNOWN과 모순 NOT_APPLIED는 구별하며
필수 초기 조건이 검증되지 않으면 해당 계정은 INITIAL_PROFILE_UNVERIFIED로 멈춘다.
실제 무지급/지급·월정액 없음/있음·동일일·다음일·비접속일·정확한 만료·유한 교환/중복/잔고부족 회귀가 통과했다.

### 재현성 및 각인 오차

`runs/repro_audit_02/pre_native_rng.json`은 에너지 교환·입장 **전** 동일 초기 상태와 시드의
기준 A/A/후보 각인 결과가 달랐음을 실제로 기록했다. 원본 각인 `math.random`의 native 초기 시드가
계정 시드에 연결되지 않았기 때문이다. 따라서 옛 guardian_str_t3 REACHED/CENSORED 차이는 에너지 10→9의 확정 효과로 사용할 수 없다.

`native_random.py`는 같은 Lua 버전의 원래 math.random/randomseed 함수를 사용하며 계정 시드를 한 번 공급한다.
호스트를 다시 만들 때도 스트림을 이어가고 원본 호출 순서·인자·확률·DeterministicRandomLogic을 바꾸지 않는다.
혼합 호출 220회/원본 명시적 재시드 대조, 서로 끼어드는 계정의 격리, 실제 원본 각인 3회 A/A/B 대조가 통과했다.
이는 재현 가능한 **native 호스트 입력**이지 게시 MSW RNG의 비트 단위 일치 검증이 아니다.

보고서 초기 상태·스냅샷의 직접 overlay 관계·시나리오·도구 해시가 다르면 비교를 거절한다.
동일 기준은 실제로 다시 실행하고 source 시각·행동 순서·상태·목표·원장·RNG 결과를 모두 비교한다.
제외 항목은 `hostTimingMs`와 `host_timing_ms`뿐이다.

### 최종 검사 오판도 수정 후 재실행

0.2.0의 `continuation_final_02`는 전체 회귀 124 PASS였지만 workflow exit 4였다.
스킬 슬롯은 `"" → "SK_SLOT_04"`로 3명 모두 변했는데 숫자 delta가 0이라 변화 집계가 0으로 오판되었다.
기존 실패 결과를 그대로 보존했다. 0.2.1의 observed_state_changed는 실제 before/after를 JSON 의미로 비교한다.
성공 응답만 있거나 before/after가 같으면 인정하지 않으며, 재화의 숫자 delta를 조작하지 않는다.
양성/음성 회귀 2개를 추가한 뒤 **기준·반복 기준·후보·sweep·성장·전체 회귀를 모두 새 03 폴더에 재실행**했다.

## 4. 명령·종료·로그

| 실행 | exit | 결과 | 호스트 초 | 기록 |
|---|---|---|---|---|
| regression | 0 | 126 | 717.967 | tools/msw/balance/runs/continuation_regression_03.log |
| workflow | 0 | PASS_BOUNDED_INTEGRATION | 609.843 | tools/msw/balance/runs/continuation_workflow_03.log |
| 72/168h boundary | 0 | 2 PASS, 0 FAIL/ERROR/SKIP | 24.025 | runs/continuation_promotion_boundaries_04.log |
| artifact inspection | 0 | 145 PASS | 검사 시간은 게임 시간이 아님 | runs/continuation_final_03/artifact_inspection.json |
| git diff --check | 0 | PASS | — | runs/continuation_execution_03.json |

```powershell
python -B tools/msw/balance/runs/continuation_execution_03.py
# 위 수집기가 실제로 실행하고 종료를 회수한 두 명령:
python -B -m unittest discover -s tools/msw/balance/tests -p "test_*.py" -v
python -B -m tools.msw.balance.validation_workflow --out tools/msw/balance/runs/continuation_final_03
python -B tools/msw/balance/runs/continuation_promotion_boundaries_04.py
python -B tools/msw/balance/runs/inspect_continuation_final_02.py tools/msw/balance/runs/continuation_final_03 tools/msw/balance/runs/continuation_execution_03.json
git diff --check -- tools/msw/balance
```

기존 출력과 로그는 덮어쓰지 않는다. 위는 **이미 실행한 명령**이며 재실행에는 새 출력 경로가 필요하다.
initial_profile_regression_02 및 native_rng_regression_02는 수정 중 확보한 별도 증거다.
72/168h 추가 검사 최초 03은 완료 작업이 삭제된다는 잘못된 fixture 기대에서 실패했다.
원본 FacilityJobDomainLogic:ClaimJob의 411–443행은 CLAIMED 작업/claimOperationId를 보존하므로,
04는 그 정확한 보존값·수령 결과·재시도 무추가 지급을 검사했다. 원본을 바꿔 테스트에 맞추지 않았다.

## 5. 입력·도구·시나리오 해시

| 대상 | 값 |
|---|---|
| 기준 source snapshot | 327805e6ac4bfc6880ee0a4663e366b085dc5ce623b43d19102b654eba7aae62 |
| 입장 비용 9 candidate snapshot | 4e3f91be5aa54355e1693cbd29543baf079482db3257bf371ab9ba790e85310d |
| sweep 입장 비용 8 snapshot | fb351afecdbd8299705d42626f998ec4f1e857cfdfe2902f98a7cccd34ce2c8e |
| 성장 진단 snapshot | 9bf2bb6fb803f8ef78e4196b643a352ec88e6953b847132370406487363b9c9b |
| 삼프로필 scenario | 477bce9ec968dcf465ea8bce73ab49beeca1730cf5e2b72e39a4be200ac1a7a6 |
| 성장 진단 scenario | 227e1562f860b976e00e39c51c7e3834c650201dcaf406a501a65fa5d5da1711 |
| 도구 25개 파일 해시 사전의 canonical SHA-256 | bd4d6f8b886dc4047dfadc12e7eca604320d5a293d624813d4373c06c4fffb72 |
| 시드 | 11 (삼프로필·기준 반복·후보·성장); 추가 timer는 201/301 |

개별 도구 파일 SHA-256은 각 report.execution.tool_source_hashes 및 `agent_pack/pack_manifest.json`에 있다.
테스트/시나리오 파일별 해시와 로그 SHA-256·프로세스 PID·종료 상태는 execution manifest에 있다.
초기 상태/결과 계정별 SHA-256은 `baseline_replay_check.json`에 있다. 같은 seed만으로 재현성을 가정하지 않았다.

## 6. 삼프로필 기준/후보 실제 결과

프로필마다 1계정, seed 11, 관측 1일, 접속 5분의 진단 가정이다. 각 칸의 두 값은 기준 / 후보이다.

| 프로필 | 실제 초기 결정 | 실제 정산 수 | 종료 에너지 | 종료 메소 | 종료 결정 | guardian_str_t3 |
|---|---|---|---|---|---|---|
| free | 0 | 1 / 1 | 100 / 100 | 127 / 127 | 0 / 0 | CENSORED / CENSORED |
| energy_budget | 22 | 1 / 1 | 190 / 191 | 190 / 190 | 23 / 23 | CENSORED / CENSORED |
| engraving_budget | 202 | 1 / 1 | 190 / 191 | 84 / 84 | 195 / 195 | CENSORED / CENSORED |

입장 소비는 각 프로필에서 10→9, 원장은 전부 PASS다. 월정액 에너지/각인 프로필의 종료 에너지는 1 증가했다.
무료 프로필은 후속 자연회복으로 둘 다 100이 되어 종료 잔액에는 차이가 남지 않는다.
이 작은 5분 접속 입력에서는 추가 정산·성장 단축이 관측되지 않았다. 정상 탈출과 보스 처치는 모두 0이다.
정산 처리 성공을 던전 성공으로 바꾸지 않았다. guardian_str_t3는 두 입력 모두 CENSORED이며
각인 결과·난수 관측도 일치한다. 목표 스킬·정상 탈출·미도달 P90을 성공/0일로 채우지 않는다.

월정액의 별도 LOGIN +2는 초기 지급 중복이 아니다. 시나리오 시작은 2026-09-19 15:00 UTC
(한국 9월 20일 00:00), 첫 예약 LOGIN은 9시간 뒤이므로 source의 UTC 게임일을 넘는다.
초기 22/202와 이후 새 게임일 +2, 실제 교환/상점 소비를 서로 다른 event로 기록한다.
실제 결제나 원화 지출을 검증한 것이 아니며 명시한 초기 보유 조건이다.

명시적 후보 진단 목표는 3개이며 상태는
`PASS_EXPLICIT_DIAGNOSTIC_GOALS`이다. 목표 일수·과금액을 사용자 대신 확정한 것이 아니다.
sweep는 입장비 9/8 두 후보 모두 실제 실행했고 각 후보는 설정한 진단 목표에서 FEASIBLE이다.
이것을 장기 경제 안정성/고과금 격차의 적정성 또는 운영 채택 권고로 확대하지 않는다.

## 7. 실제 성장 및 대기 경계 증거

성장 overlay의 실제 정산 던전: DUN_LOW_FOREST, DUN_LOW_RUINS, DUN_LOW_SNOW.

| 성공한 원본 행동 | 횟수 |
|---|---|
| RESOLVE_LEVEL_UP | 38 |
| RESOLVE_SKILL_CHOICE | 3 |
| START_PROMOTION | 3 |
| CLAIM_LIFECYCLE_JOB | 3 |

실제 세 대원의 레벨 변화, 3개의 스킬 슬롯 변화,
3회의 승급 비용과
3회의 수령 후 승급 증가를 확인했다.
XP 7→4900/메소 100→5000은 source가 적용한 진단 규칙이며 현행 밸런스나 사용자 표본에 섞지 않았다.
preferred_skill_usable 목표는 CENSORED 그대로다. 다른 스킬 선택 성공을 원하는 스킬 조합 성공으로 바꾸지 않는다.

전체 회귀의 24시간 승급 검사는 시작→deadline-1 RUNNING→정확한 deadline READY→원본 완료 수령을 실행했다.
추가 72·168시간은 독립 합성 경계 입력에서 같은 source를 사용했다.

| 규칙 | 대기 시간 | 승급 | 메소 차감 | 정수별 차감 | 원본 상태 | 조기 수령 | 재수령 무추가 지급 |
|---|---|---|---|---|---|---|---|
| PROMOTE_3 | 168 | 3 → 4 | 120000 | {"MAT_FOREST_ESSENCE_UP":20,"MAT_LAVA_ESSENCE_UP":20,"MAT_RUINS_ESSENCE_UP":20,"MAT_SNOW_ESSENCE_UP":20,"MAT_UNDERWATER_ESSENCE_UP":20} | RUNNING → READY | JOB_NOT_READY | True |
| PROMOTE_2 | 72 | 2 → 3 | 50000 | {"MAT_FOREST_ESSENCE_MID":15,"MAT_LAVA_ESSENCE_MID":15,"MAT_RUINS_ESSENCE_MID":15,"MAT_SNOW_ESSENCE_MID":15,"MAT_UNDERWATER_ESSENCE_MID":15} | RUNNING → READY | JOB_NOT_READY | True |

두 추가 계정은 재료·레벨을 **첫 테스트 행동 전 경계 fixture로만 제공**했고 source 실행 중 READY/승급/보상은 주입하지 않았다.
그래도 자연 파밍이나 0→1→2→3→4 연속 전체 계정의 달성일을 측정한 것은 아니다.

## 8. 상세 파일과 AI 작업 패키지

기준 `baseline/`, 반복 `baseline_repeat/`, 후보 입력 `candidate_inputs/`, 후보 `candidate/`, 비교 `comparison/`,
두 후보 탐색 `sweep/search_result.json`, 원문 패키지 `agent_pack/`, 성장 진단 `branch_validation/`에 있다.
각 실행의 dashboard.html, report.json, characters.csv, skill_slots.csv, character_stats.csv,
equipped_items.csv, engraving_sockets.csv, daily_resources.csv, resource_flows.csv,
resource_reconciliation.csv, run_outcomes.csv, targets.csv, bottlenecks.csv를 실제로 읽고 검사했다.

산출물 145개 검사는 비어 있지 않은 행·열, 실제 캐릭터/장비/숙련도,
회계 원장, 미달성 분모와 미도달 P90, HTML 안에 포함된 실제 summary/scenario, 원문 intent의 보존을 검사했다.
HTML은 구조·내장 JSON을 검사했고 브라우저 픽셀 렌더링 검증을 했다고 주장하지 않는다.

성장 CSV에서 세 캐릭터의 실제 slot1=SK_SLOT_04, mastery_level=10/mastery_exp=0,
source=GENERAL, grade=COMMON, inherited_level=0을 확인했다. 초기 빈 슬롯에는 원본 metadata가 없으므로
그 시점의 빈 값은 생략된 실제 숙련도 값이 아니다.

**고유 스킬 등급 주의:** 초기 대원 원본은 uniqueSkillId/uniqueSkillLevel을 저장하지만 uniqueSkillGrade를 저장하지 않는다.
진화형 UniqueSkillEvolutionData CSV에도 grade 열이 없다. loader가 generation_grade=COMMON을 반환하나
이는 LOADER_DERIVED_CATALOG_ANNOTATION이고 NOT_CHARACTER_PERSISTED_GRADE / NOT_CSV_GRADE_COLUMN / NOT_SELECTION_FILTER다.
따라서 unique_skill_grade의 빈 원본 값을 임의 COMMON으로 채우지 않았다. 성장 진단의 실제 고유 스킬 레벨은 2다.
근거: CharacterDataSupportLogic 생성부 241–255, UniqueSkillEvolutionCatalogLogic 61–71.

agent-pack는 사용자 원문 의도를 그대로 포함하며 3개 주제,
3579개의 관련 수치 위치를 전달한다.
전체 atlas에는 21080개 수치 셀과
10321개 JSON pointer 내부 수치가 있다.
selector/column/JSON pointer와 CSV 행 번호·SHA가 실제 출력에 존재한다.
정적 참조 목록은 실제 실행된 소비 경로를 모두 증명하는 것이 아니라 검토 위치를 알려주는 힌트다.
사용자 의도의 목표 일수·성공률·과금 액수는 발명하지 않으며 변경안은 운영 CSV에 자동 반영하지 않는다.

## 9. 성능과 원본 결과 일치

| 실행 | 호스트 초 | 계정-일 | 관측 계정-일/초 | 실제 정산 |
|---|---|---|---|---|
| baseline | 111.747 | 3 | 0.02685 | 3 |
| baseline_repeat | 99.687 | 3 | 0.03009 | 3 |
| candidate | 96.311 | 3 | 0.03115 | 3 |
| branch_validation | 101.890 | 1 | 0.00981 | 3 |

위 처리량은 이 작은 입력에서 계정 수×관측 일수/실행시간을 나눈 값이다. 대량 처리 성능의 추정값이 아니다.
전체 회귀와 workflow를 병행했고 부하가 달라질 수 있다. 프로세스 피크 working set은
회귀 395448320 bytes,
workflow 475766784 bytes로 기록했다.
호스트 계산시간은 접속시간/능동 조작시간/source 가상 시간과 다르다.

동일 실제 탐험 original/oracle/fast JSON 대조는 13개 논리 도메인·terminal·97 commands가 모두 같았다.
oracle은 2067243개 encode를 원래 encoder와 byte 대조했다.
호스트 초: original 35.131,
oracle 49.043, fast 26.702.
기록은 `runs/continuation_native_runtime_parity_3.json`. 근사 전투·보상 재사용은 하지 않았다.
outcome_cache는 JSON/투영 캐시이며 전투 결과 캐시나 대규모 가속 엔진은 아직 완성된 것으로 주장하지 않는다.

## 10. 남아 있는 검증 범위와 영향

리그의 실제 반복 호출, 원본 30경기 스케줄, 조건부 플레이오프 3경기, ACK 뒤 다음 시즌 생성은 source 코드상 연결되어 있다.
그러나 실제 회귀는 한 라운드/중단 재개와 합성 시즌 경계 fixture다. 30경기·플레이오프 전체를 실제 전투로 이어
다이아에 도달한 장기 표본은 이번에 확보하지 않았다. 따라서 다이아 도달일·상위권 유지·P90을 확정할 수 없다.

승급 정책은 현재 단계로 PROMOTE_0..3을 반복 조회하며 4승급까지 연결되어 있다.
즉시 및 24/72/168시간 경계 증거가 있더라도 실제 XP·5종 재료를 반복 파밍해 0→4승급까지 진행한 모집단 검증은 아니다.
최상급 던전 안정 파밍, 장기 스킬 조합, 과금 격차와 희귀 꼬리 분포는 긴 입력·표본 실행이 더 필요하다.

5분 한 판·관리 0분·능동 비율0.5는 시나리오 가정이다. 실플레이 시간·접속 분포·선택 지연,
실제 결제 상품/원화 가격 및 다이아 상대 고스트 모집단은 제공되지 않아 보정하지 않았다.
필요한 검증된 가격/SKU가 없는 양수 월 결제 예산은 명시적으로 거절하며 조용히 무시하지 않는다.
결정1→에너지100은 SCENARIO_RULE이다.

순변화 원장 PASS는 행동 내부에서 상쇄된 총 유입/유출이나 혼합 지갑의 무료/유료 소비 배분을 완전 측정했다는 뜻이 아니다.
ERROR_HOST_BOUNDARY 계정은 후속 source 호출과 오염된 집계를 차단한다. 정상 CENSORED와 UNKNOWN을 구분한다.
수정·실행 가능한 연결을 대신하는 가짜 성공률·가짜 재료·가짜 전투력·가짜 P90은 추가하지 않았다.

## 11. 이번 세션에서 변경한 분석 파일

핵심: __init__.py, account_simulator.py, runtime_adapter.py, report.py, compare.py, validation_workflow.py,
신규 native_random.py, reproducibility.py.
회귀: tests/test_account_simulator.py, test_account_authored_continuation.py, test_growth_branch_continuation.py,
신규 test_initial_profile_evidence.py, test_native_random.py, test_reproducibility.py.
진단 시나리오: scenarios/continuation_growth_branch.json. 문서: README.md, VALIDATION.md.
새 실행·audit·수집기·로그·추가 timer boundary는 runs 아래에만 있다.
작업 전부터 있던 domain_actions/player_policies/dungeon_policy 등의 변경을 이 세션이 새로 구현했다고 주장하지 않는다.
