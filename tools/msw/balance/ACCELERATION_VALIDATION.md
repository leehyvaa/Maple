# 장기·대량 분석 가속 구현 검증 — 0.3.0-dev2

이 기록은 2026-09-20 승인된 장기·대량 분석 개선 계획의 **개발 중 인수 기록**이다.
기존 `VALIDATION.md`의 0.2.1 기록을 덮어쓰지 않는다. 가속 경로의 단위 테스트나 저레벨
탐험 대조가 W2/W3, 장기 목표 정확도, 전체 계획 완료를 뜻하지 않는다.

## 기준과 수정 범위

작업 시작 HEAD: `59c325306c3f73ed4c915d508210a7ad6b449d98`, branch `feature/ui4`.
원본 도구 파일과 해시는 `runs/acceleration_v2_start_01/baseline_contract.json` 및 같은 폴더에 보존했다.
고정 입력 1,749개 파일을 검증했으며 snapshot ID는 다음과 같다.

```text
327805e6ac4bfc6880ee0a4663e366b085dc5ce623b43d19102b654eba7aae62
```

작업 환경은 Python 3.13.14 / lupa 2.6 / Lua 5.4 / Windows PowerShell 5.1이다.
이번 작업이 작성한 파일은 `tools/msw/balance/**` 아래에 한정한다. 제품 mLua/운영 CSV,
공유 harness/probe, DB 최적화 테스트, 운영 문서를 수정하지 않았다. 시작 시점부터 존재한
다른 작업의 변경과 프로세스를 정리하거나 되돌리지 않았다. 커밋·배포·서비스 DB 연결도 수행하지 않았다.

## 이미 회수한 실제 원본 대조

| 증거 | 실제 처리와 판정 | 해석 한계 |
|---|---|---|
| `runs/acceleration_host_light_01.json` | 원본/경량 각 1회 탐험. 13개 도메인·종료 결과·명령·ACK·GUID 일치. GUID 113 양쪽 동일 | 낮은 숲 던전의 제한된 입력이며 전체 콘텐츠 인증 아님 |
| `runs/acceleration_host_parity_02.json` | 같은 계정의 원본 2회 → 동결 정확 캐시+경량 2회. 전투 19회 모두 정확 캐시, 신규 원본 전투 0, 복원 fallback 0. 13개 도메인·종료·성장 누적 일치 | 다른 seed/다른 빌드의 통계적 재사용 정확도 증거 아님 |
| `tests/test_light_host_actual.py`의 pause/resume | 접속 경계 2,000ms에서 중단 후 재개. 원본/경량의 job, 중단 상태, 최종 상태, 명령·ACK·GUID 일치 | 프로세스 종료 후 계정 중간 native 상태를 복원하는 기능과 다름 |
| `runs/acceleration_kernel_actual_oracle_06.json` | 최종 전이 검증기를 적용한 자연 원본 전투 9개 수집 → 정확 캐시 9개. 상태·종료·결과 일치, 외부 RNG 소비 0/0, capture drop/error 0/0 | 그 탐험 결과는 FAILED였다. 실행 완료와 승리·성장 목표 달성을 혼동하지 않음 |
| `runs/acceleration_integration_01/workflow_result.json` | 실제 CLI 사전 계산 → 동결 bank → 같은 계정 2회 탐험, 17회 재사용/원본 보충 0. 일일 상태·목표·장부 일치. 완료 계정 재개와 워커 1/2 결과 해시 일치. 전체 workflow exit 0 | W2/W3, 독립 근사 정확도, 10배 인수, 계정 내부 native checkpoint는 검증하지 않음 |
| `runs/acceleration_integration_02/workflow_result.json` | 재개 수정·변환 캐시·보고서 보강 후 같은 실제 CLI 작업을 별도 출력에 재실행. 2회 탐험/17회 재사용/원본 보충 0, 상태·목표·장부 및 worker 1/2 재개 해시 일치, exit 0 | 이전 결과 파일을 새 버전 실행으로 재명명한 것이 아님. 같은 제한된 통합 범위 |
| `runs/acceleration_resume_stale_02/validation.json` | 자연 정찰 시작 → 탐험 중단 → 원본 수명주기 READY 갱신 → 재개. READY 및 최종 13개 도메인·GUID·명령/ACK·종료 결과가 EXACT와 일치. 2회귀 PASS/exit 0 | 별도의 체크포인트 교체 음성 사례는 합성 검증으로 분리 |
| `runs/acceleration_source_recipe_actual_01.json` | 원문 변환 캐시 OFF/ON 각각 동일 계정 2회 탐험. 회차별 전체 상태 해시·13개 도메인·GUID·RNG·종료 일치. 양쪽 전투 19회 재사용/원본 호출 0 | 변환 캐시 정합성 근거이며 독립 근사 승률/10배 성능 인증 아님 |

각 기록의 소스는 위 고정 snapshot이다. 실제 전투 모델 결과를 과거 계정 지급 JSON으로 대체하지 않는다.
전투 후의 HP·드롭·정산·성장은 현재 계정에서 원본 규칙이 적용한다.

## 성능에서 확인한 것과 확인하지 않은 것

`acceleration_host_light_01.json`의 같은 입력 1회 관측:

| 구간 | 원본 | 경량 |
|---|---:|---:|
| dispatch | 2.939954초 | 2.815145초 |
| authoredLive | 28.233168초 | 4.075505초 |
| 정산/ACK | 0.793873초 | 0.748125초 |
| 위 호스트 전체 | 32.041047초 | 7.707304초 |

중간 main checkpoint 쓰기 96회는 분석 메모리에서 묶고 마지막 main 저장 1회,
replay archive 1회 및 원본 정산을 실행했다. 생략한 저장이 소비할 GUID 순서를 유지했다.
이는 **분석 호스트의 실행 비용 감소**이며 제품 DataStorage 비용 최적화 결과가 아니다.

같은 계정 2회 대조에서는 원본 전투 19개의 순수 계산이 합계 약 0.107초였다.
따라서 전투 캐시만으로 큰 end-to-end 이득을 주장할 수 없다. 실제 큰 비용은 반복 저장·직렬화였다.
`acceleration_kernel_actual_oracle_03.json`의 캐시만 적용한 경로는 원본 31.097초 대비
캐시 32.216초로 오히려 느렸다. 이 부정 결과도 보존한다.

위 시간은 단일/소수 입력의 관측값이며, 계정 생성·전체 보고서·사전 계산을 포함한
정식 warm 10배 인수 벤치마크가 아니다. cold 사전 계산 비용, 반복 build 변화, 대량 메모리와
독립 모형 정확도를 함께 고정한 W2/W3 인수는 아직 완료하지 않았다.

### dev2 전체 CLI 관측

`runs/acceleration_cli_benchmark_01/result.json`은 같은 신규 계정의 두 탐험을
계정 생성·초기화·정산·CSV/HTML 보고서까지 포함하여 각각 별도 CLI 프로세스로 실행했다.
각 CLI는 exit 0이었고 초기/최종 상태·일일 상태·목표·metrics·원장이 일치했다.
변환 캐시 OFF/ON의 전체 계정/이벤트 의미 해시도 동일했다.

| 구성 | 전체 CLI wall time |
|---|---:|
| EXACT, 기존 fast JSON | 57.564838초 |
| BULK_FAST + 동결 전투 bank, 변환 캐시 OFF | 34.565555초 |
| BULK_FAST + 같은 bank, 변환 캐시 ON | 21.156599초 |

관측비는 EXACT 대비 약 2.72배, 변환 캐시 OFF 대비 약 1.63배다. 각 구성은 1회만
측정했으며 시작 시 다른 DB 검증 프로세스가 실행 중인 것을 확인했다. 해당 프로세스를
종료하거나 수정하지 않았다. `environment_note.json`에 이 제한을 기록했으므로
단독 유휴 환경의 반복 벤치마크나 10배 목표 달성으로 사용하지 않는다.

이 실행은 이미 동결된 bank를 사용했다. 별도 수집 실행의 사전 계산 내부 wall time은
48.450766초, CLI 전체는 51.969309초였고 bank 크기는 1,549,640bytes였다.
그 시간을 제외한 값을 cold 최초 실행시간으로 표시하지 않는다. 서로 다른 실행의
시간을 더한 값도 직접 측정한 한 번의 cold end-to-end 결과로 부르지 않는다.

## 구현한 실행 계약

`EXACT` 기본 경로와 `_result_completed`의 원본 판정은 그대로 유지한다.
빠른 모드는 명시적인 `MODELLED`/`modelTransition` 완료 계약을 별도로 사용한다.
원본 정산이 성공해도 입력 전투가 근사였다는 계보는 후속 성장과 목표 보고에 남는다.

전투 bank는 입력·seed·source fingerprint를 포함하는 정확 캐시와 seed를 제외하는 조건부
분포 셀을 분리한다. 빌드, 대원별 HP, 적 구성, 보스 HP, ID를 임의 평균화하거나 삭제하지 않는다.
원본 전투 반환값과 mutable singleton을 함께 복원한다. 정적 catalog/grid는 원본 loader로
재구성한 해시가 일치하는지 확인한다. 빠진 필드에 0/빈 배열/성공 상수를 채우지 않는다.

실행 bank는 동결되어 있으며 새 표본은 별도의 상한 있는 builder에 모은다.
기본 원본 관측 보관 상한과 디스크 bank 상한은 통계에 기록한다. 보관 상한 초과가
원본 전투 성공이나 모형 정확도 PASS로 변환되지 않는다.

대량 실행은 워커 프로세스별 독립 호스트를 사용한다. 원장 메모리 보관량, 디스크 원장 예산,
실제 어댑터 행동 예산을 분리한다. 완료 계정의 파일 해시와 COMMITTED marker를 검증한다.
재개는 완료 계정을 반복 지급하지 않고 미확정 계정을 원래 입력부터 다시 실행하는 방식이다.
중간 native Lua/RNG 상태 복원은 구현되지 않았다.

기존 STRICT 비교는 유지한다. MODEL_BALANCE 비교는 source-bound bank 경로 차이만 명시적으로
허용하며 행동·초기 상태·seed·모드·정확도 정책·예산·도구 변경은 거부한다.
PREVIEW의 조건부 목표 결과는 별도 검증 없이 PASS로 인증하지 않는다.

## 정확도 검증의 현재 범위

훈련 표본과 독립 검증 seed를 분리하고, 승패·생존·처치·대원별 HP·시간·보스 결과의
누락과 분포 차이를 검사한다. 작은 표본의 관측 일치만으로 VALIDATED를 내리지 않는다.
수치 분포는 두 one-sample DKW 반경의 합과 지표별 오류 예산을 사용한다.
공동 결과의 미관측 가능 영역 전체에 대한 지원 집합 계약은 아직 없다. 따라서 현재
공동 분포의 관측 차이는 진단용으로 남기고 `UNSEEN_JOINT_SUPPORT_NOT_BOUNDED`로
`INSUFFICIENT_VALIDATION`을 유지한다. 500+500개의 동일한 합성 결과도 자동 인증하지 않는다.

현재 VALIDATED 실행 옵션은 **정확 캐시와 원본 fallback을 사용할 수 있다**는 뜻이며,
통계적 셀의 정확도가 이미 검증됐다는 뜻이 아니다. PREVIEW 셀은 해당 증거 수준을 유지한다.
자연 저레벨 9개 전투 입력은 서로 다른 9개 셀이었다. 다른 계정·다른 HP·다른 build까지
넓게 재사용되는 적용 범위는 이 기록으로 증명하지 않는다.

## 단계별 상태

| 단계 | 현재 상태 | 남은 인수 |
|---|---|---|
| P0 | 고정 입력/원본 보존, 비용 분해, source 전이 계약 확보 | 더 다양한 던전·리그·성장 구간의 비용 분해 |
| P1 | 낮은 던전 경량 원본 및 실제 전투 exact-replay 대조 확보 | 보스·소대·다양한 환경의 독립 callsite 실증 |
| P2 | 조건 키·공동 결과·동결 bank·보충·출처 구현 | 자연 다른 seed의 넓은 재사용, HP 구간 모형, 독립 정확도 인수 |
| P3 | 기존 계정 루프에 fast 어댑터·정산·성장·오류/출처 연결 | 자연 장기 반복 승급·던전 전환·전체 리그 시즌 fast 경로 실증 |
| P4 | 경량 live, 프로세스, 원장 스트리밍, 완료 계정 재개 기반 구현 | W2/W3, 정식 메모리/10배 성능 인수, 계정 중간 checkpoint, 탐험 macro |
| P5 | 기존 STRICT 보존, 명시 MODEL_BALANCE 계약과 PREVIEW 판정 추가 | fast sweep/bank 변경/독립 shortlist/agent-pack의 실제 전체 설계 반복 |
| P6 | 좁은 회귀와 실제 host 대조 회수 | 최종 코드 동결 전체 회귀 및 실제 CLI 통합 실행 종료 기록 |

이 표의 미완료 항목을 파일 수나 단위 테스트 수로 완료 처리하지 않는다.

## 중단 후 회수한 실행 상태

재개 시 HEAD는 `0af0a02a6daf3b75c558761a2142af121dff4ea5`이다. 작업 중 다른 주체의 WIP 커밋으로
추적 상태가 달라졌지만 이번 에이전트는 stage/commit/reset을 수행하지 않았다. 제품·DB 관련
기존 변경을 그대로 유지한다.

`acceleration_integration_01`은 중간 RUNNING이 아니라 최종 종료까지 회수했다.
단계별 종료 코드는 precompute 0, frozen-account 0, 명시적인 1계정 제한 4,
resume 0, parallel 0이다. 계정 제한의 4는 예상한 `PAUSED_COHORT_WORK_BUDGET`이며
실패를 `--allow-partial`로 숨긴 것이 아니다. 부모 manifest 확정 직전 중단 경계도
기존 완료 shard를 그대로 복구했으며, 완료 계정을 다시 계산하거나 덮어쓰지 않았다.

2회 탐험 동결 재사용은 논리 전투 17회/정확 캐시 17회/보충 0이었다. 별도 두 replica의
병렬 실행은 논리 전투 15회/정확 캐시 10회/원본 보충 5회였다. 따라서 다른 seed에서도
모든 전투가 재사용된다고 주장하지 않는다. 관측한 worker lifetime peak는 각 실행의
`performance.json`에 있고, 동시 전체 메모리 최대치는 측정하지 않았으므로 합산하지 않는다.

이전 `runs/acceleration_regression_01/run_regression.py`는 파일만 있었고 결과나 로그가 없었다.
재개 후 표준 `python -B -X utf8 -m unittest discover -s tools/msw/balance/tests -p "test_*.py" -v`
명령을 실제 실행하여 **182개 PASS, 0 FAIL/ERROR, 1,227.432초, exit 0**을 회수했다.
`runs/acceleration_regression_01/standard_discovery_result.json`에 터미널 종료 결과와 도구/테스트
해시 유지 검사를 기록했다. guard는 실행 시작 직전이 아니라 실행 중 캡처한 것으로 그대로 명시했다.
이 결과는 아래 dev2 수정 전의 전체 단일 프로세스 회귀이며, 수정 후 전체 회귀와 구분한다.

## dev2에서 실제 재현하여 수정한 결함

### 탐험 재개가 독립 수명주기 갱신을 덮는 문제

`runs/acceleration_resume_stale_01/diagnostic.json`은 원래 기본 계정의 정찰권으로 시작한
자연 입력이다. 정찰 시간 21,600,000ms 뒤 GET_LIFECYCLE가 READY/dataVersion 5를
확정했는데, 이전 BULK_FAST는 재개 시 첫 window의 작업 복사본을 다시 저장해
RUNNING/dataVersion 105로 끝났다. EXACT는 READY/dataVersion 106을 유지했다.

경량 함수 설치와 window 재개 준비를 분리했다. 매 재개는 최신 PendingJobs 전체를
바탕으로 하되 해당 AUTO job의 identity/version/checkpoint를 확인하고 원본 LoadSession을
사용한다. 다른 수명주기 갱신 때문에 전체 dataVersion이 올랐다는 이유만으로 거부하지 않는다.
반면 해당 탐험의 체크포인트가 바뀌면 옛 상태로 덮지 않고 실패를 표시한다.
수정 후 자연 입력의 원본 대조와 합성 체크포인트 불일치 검사, **2개 회귀/exit 0**을 회수했다.

### 원본 변환의 반복 비용

정상 cProfile `runs/acceleration_host_profile_resume_01`은 전투 9회 재사용/원본 0이었다.
관측된 load_class 1,090회/12.233초와 regex sub 14,245회/6.860초는 중첩 cumulative 값이며
더하면 안 된다. 다른 검증과 동시 실행하여 단독 wall-time 인수 자료로 사용하지 않는다.

`source_recipe_cache.py`는 스냅샷 harness 모듈의 로컬 regex 두 경계만 캐시한다.
파일 원문은 계속 읽고, 정확한 입력 문자열과 검증된 원본 assignment 코드에만 캐시를 적용한다.
Lua table/function/계정 상태는 보관하지 않는다. 전체 582개 mLua 파일/7,712개 메서드에 대해
원본 변환·첫 변환·캐시 적중의 문자열 일치를 검사했다. 변환 보관량은 4,096개/64MiB 추정
텍스트 크기로 제한하며 code fingerprint도 128개로 제한한다.

실제 같은 계정 두 탐험의 ON/OFF 대조에서 두 번째 탐험은 복합 대입 변환
**9,889회 요청/9,889회 적중/원본 변환 호출 0**, 메서드 분리는
726회 요청/726회 적중/원본 호출 0이었다. 전체 상태와 RNG/GUID 결과는 OFF와 같았다.
이는 두 번째 탐험의 불필요한 변환을 없앴다는 뜻이지 탐험 전체 계산을 없앴다는 뜻은 아니다.

### 보고서·비교의 누락과 잘못된 판정

고정 bank ID를 잘못된 provider 속성에서 읽어 null로 기록하던 문제를 수정했다.
적중이 없는 계정도 설정된 bank를 식별한다. cohort 필드를 추가한 뒤 전체 최종 fidelity
manifest를 해시하도록 수정했다. 두 항목은 수정 전 2개 실패를 직접 재현한 뒤 회귀로 고정했다.

`sweep`는 검증되지 않은 모형 결과를 확정적인 INFEASIBLE 또는 FEASIBLE로 바꾸지 않고
UNVALIDATED로 남긴다. EXACT의 전투 카운터가 계측되지 않은 경우 null과 명시 상태를
쓰며 전투가 0회라고 보고하지 않는다. 관련 판정·스키마·보고·재개 회귀 **38개 PASS/exit 0**을 회수했다.

## 자동 치료 실제 실패 수정 및 중단 작업 회수 (2026-09-21)

상세 원문과 과거 회귀 회수 기록은 `runs/acceleration_autoheal_repair_20260921_01/`에 있다.
`prior_suite_recovery_and_preflight.json`의 201 tests / 1214.868s / OK / exit 0은
사용자 인계로 전달된 session 55913의 기존 표준 단일 프로세스 discovery 결과다.
새 실행 또는 `run_parallel.py` 결과가 아니다. 기존 RUNNING guard는 실행 중 캡처였으며 그대로 보존한다.

`before_fix`의 실제 첫날 재현에서 free/energy 모두 치료 작업 JOB_1을 저장한 뒤
`BuildClientSnapshotJson` 누락으로 실패했다. 원본 일반 치료 시작 비용은 0이며 즉시 완료 견적과 다르다.
마지막 확인 상태를 최신 상태로 위장하지 않았고, 오류 후 후속 실행 차단을 유지했다.
수정은 `domain_actions.py`에서 원본 projection 메서드와 getter를 누락된 prototype에 연결하는 8행이다.
제품 mLua, 운영 CSV, shared harness/probe, baseline 및 frozen bank의 bytes는 이 수정 대상이 아니다.

집중 회귀 `test_autoheal_projection`은 2 tests / 95.341s / OK / exit 0이었다.
EXACT/경량 경로의 13개 도메인, 만료 1ms 전 거부, READY 저장, 수령, 중복 요청, 재출전을 대조했다.
별도 음성 회귀는 실제 커밋 후 projection 오류와 마지막 확인 상태/진입 차단을 확인한다.
그 집중 실행 중 타 감사 파일이 변경됐으므로 이 결과 자체를 전역 동결 전체 회귀로 부르지 않는다.

첫 7일 통합 시도 `natural_week_cli_01`은 source drift 감지로 exit 4였고 인수에서 제외했다.
기존 파일은 보존했다. 별도 `natural_week_cli_02`의 session 99365 종료 결과는
**exit 0 / wrapper 128.0698449s / 3계정 완료 / 탐험 28회 / 리그 19회**이며 시작·종료 해시가 같았다.
중단 후에는 이 종료 결과를 회수했으며 같은 명령을 중복 실행하지 않았다.

무료/에너지 예산 계정은 각각 치료 시작/수령 6회, 탐험 총 8회, 리그 6회, 최종 레벨 [4,4,4]다.
탐험 8회는 첫 치료 수령 이후에 완료됐으며, 마지막 치료 수령 이후 완료된 탐험은 2회다.
각인 예산 계정은 탐험 12회, 리그 7회, 레벨 [5,5,5]이며 마지막 치료 요청은
`CHARACTER_LEVELUP_PENDING`으로 원본에서 거부됐다. 세 원장 모두 PASS이고 host unknown은 false다.
승급/다이아는 모두 CENSORED이며 반복 승급·전체 시즌 검증으로 확대하지 않는다.

실제 전투 326회 중 정확 캐시 재사용 16회, 원본 310회다. 약 4.91% 재사용률은 대량 가속 인수가 아니다.
관측 기간은 21계정-일, 의미 있는 활동일도 21계정-일이지만 탐험/리그 완료가 있는 날은 19계정-일이다.
최대 관측 worker lifetime peak는 615,018,496 bytes이며 동시 전체 메모리 최대값은 측정하지 않았다.
공개 events에는 명시적인 READY delta가 없어 7일 감사의 READY 관측은 null로 유지한다.
정확한 READY 시각/저장 검증은 위 집중 회귀의 별도 증거다.

## 수정본의 새 전체 회귀 — 220 PASS

`runs/acceleration_autoheal_repair_20260921_01/full_regression_01/`에 새 표준 실행을 기록했다.
session 35303은 실제 종료까지 회수됐고, 결과는 **220 tests / 1608.997s / OK / exit 0**이다.
recorder wall-time은 1610.3034132s이며 `accepted_frozen_execution=true`다.
이번 guard는 `BEFORE_CHILD_PROCESS_START`에 캡처했고, 도구·테스트·시나리오 89파일 및
명시 입력의 시작/종료 SHA가 같았다. 이전 201 tests 인계 기록과 별개의 실행이다.

실제 child 명령은 다음과 같으며 `run_parallel.py`를 사용하지 않았다.

```powershell
python -B -X utf8 -m unittest discover -s tools/msw/balance/tests -p "test_*.py" -v
```

새 치료 양성/음성 2개, 활동 감사 10개, 첫 사용 workflow 7개를 포함한다.
또한 원본 변환 대조는 582개 mLua/7,712개 메서드에 대해 다시 수행했다.
stdout의 감사 출력 경로 INPUT_ERROR 2개는 예상한 음성 테스트이며 전체 child 실패가 아니다.
stderr 로그 SHA는 `9cf75734afe67f7ec326a7a55a559a7daa32df8babacbf058203637e678b3682`다.

이 회귀는 별도 첫 사용 workflow 및 일부 타 작업과 동시 실행됐다. 따라서 시간은
해당 실행의 실제 관측값이지 단독 벤치마크나 가속 배수 인수 값이 아니다.
220 PASS도 아직 실행 중인 단계나 원래 장기·대량 계획 전체의 완료를 대신하지 않는다.

## 자연 30일 확장 — 실제 실패 보존

`runs/acceleration_natural_month_20260921_01/`에서 원래 자연 7일 입력을 별도 사본으로 확장했다.
변경한 필드는 id, description, horizon_days=30, report_days=[1,7,14,30]뿐이다.
3프로필, seed=11, 초기 재화·치료·행동 정책·15분 접속·bank·원본 보충 예산 1024는 그대로다.
원본 입력 bytes와 모든 비허용 필드의 일치를 `input_validation.json`에 기록했다.

첫 실행은 **exit 4 / wrapper 345.2523141s / PARTIAL_EXECUTION_ERRORS**였다.
시작·종료 도구/입력/bank 해시는 같았지만 성공 실행은 아니다. stdout의 accounts=3/3은
처리 결과 3개가 기록됐다는 뜻이며 **30일 완료 계정 수는 0**이다. 자동 재실행하지 않았다.

무료 계정은 17일 관측 중 탐험 17회와 리그 14회를 정산한 뒤
`AUTHORED_LIVE / LUAERROR / TreasureChestUnlockSupportLogic / Advance / line 9`에서 멈췄다.
`host_state_unknown=true`, `LAST_VERIFIED_BEFORE_HOST_ERROR`이며 원장도 UNKNOWN이다.
원장 불일치가 원인은 아니었다. 해당 계정의 관측 차이 109개는 unexplained_difference=0이지만,
실행이 불완전하므로 UNKNOWN_INCOMPLETE_ACCOUNT로 유지한다. 오류 뒤 승급·다이아 목표를 CENSORED로 바꾸지 않는다.
보물상자 지원 의존성 누락의 정확한 지점은 별도 원본 호스트 재현으로 확인한다.

에너지/각인 계정은 `BrokenProcessPool` / ERROR_WORKER이며 확정 계정 산출물이 없다.
미확정 partial events는 원인 진단에만 사용하고 모집단·최종 성장·처리량으로 집계하지 않는다.
OS에는 Python worker의 access violation(0xc0000005)이 기록됐지만 PID와 profile의 매핑은 없으므로
어느 프로필이 직접 충돌했는지나 메모리 부족이 원인이라고 단정하지 않는다.

상세 원문은 `terminal_review_v1.json`, 원장/호스트 구분은
`terminal_review_host_ledger_distinction_v2.json`이다. 활동 감사도 exit 4이며
`INCOMPLETE_OR_ERROR_EVIDENCE_AUDIT`, complete=0, incomplete/error=3, integrity_errors=[]다.
이 실행은 첫 사용 EXACT workflow와 동시였고 W2/W3·속도·전체 시즌·장기 안정성 인수 자료가 아니다.

## 첫 사용 전체 workflow 실제 인수

`runs/acceleration_first_use_20260921_01/actual/workflow_result.json`의 최종 상태는
**PASS_BOUNDED_FIRST_USE_EXACT_VALIDATION**이다. session 93009의 실제 parent/child 종료를 모두 회수했고
둘 다 exit 0이었다. 별도 recorder는 `RECORDER_INTEGRITY_PASS`이고 시작·종료 도구/입력 해시가 같다.
처음 helper import가 실패했던 session 83794는 child 미시작 preflight 실패로 보존했고,
이를 gameplay 실행이나 성공한 새 검증으로 세지 않았다.

기준, 10→9 후보, 기준 별도 재실행, sweep의 기준/9/8, 후보 별도 EXACT 재실행까지
**7개 보고서 × 3프로필 = 21회 계정 실행**을 회수했다. 독립 유저 21명이 아니다.
각 보고서는 모두 계정 COMPLETE, 원장 PASS, host unknown=false이며 탐험 정산은 무료/에너지/각인별
2/2/4회였다. 기준 A/A와 후보 별도 재실행 모두 `PASS_IDENTICAL_BASELINE_REPLAY`였다.
명시한 hard 목표 3개는 PASS, 정산 6회/첫 승급의 soft 목표 6개는 OBSERVED FAIL을 유지했다.
9/8 sweep의 FEASIBLE은 명시 hard 목표만의 판정이고, 목표 전체 달성이나 권장 운영값을 뜻하지 않는다.
agent-pack은 `READY_FOR_EVIDENCE_BASED_AGENT_REVIEW`이며 원문 의도·수치 근거를 연결했다.

workflow wall-time은 3610.4209134s, recorder wall-time은 3613.625s다.
다른 검증과 동시 실행됐으므로 단독 성능·10배 가속·대량 처리량 인수로 쓰지 않는다.
EXACT 실행에 모델 bank는 사용하지 않았고 model_hashes={}를 명시했다.

workflow_result SHA256:
`6a38afb3d3ea9464b6713655617e63f0047a75880a095fd22a6ac28058ebb92d`

종료 후 `validated_source_archive/`에 이 실행의 도구 42/테스트 35/시나리오 14개,
총 91개 원문 bytes를 별도 보관했다. 시작=종료=복사본 해시 일치를 확인했으며,
archive manifest SHA256은 `6419efdb6da178713524af1eca66365e4977785f93cc7edef02234408ed9e02b`다.
이 보관본은 재실행 결과가 아니며, 이후 장기 경로 수정본과 이번 검증 버전을 구분하기 위한 기록이다.

이번 인수는 보물상자 지원 클래스 추가 수정 전의 2일 EXACT 범위다.
30일 워커 충돌, 전체 시즌, 반복 승급, W2/W3, 넓은 근사 정확도, 계정 내부 임의 시점 재개를
이 인수에 포함하지 않는다. 실제 기획 질문의 관측 해석은 `FIRST_USE_FINDINGS.md`에 있다.

## 보물상자 누락 분리 및 워커 진단 보강

`runs/acceleration_treasure_dependency_20260921_01/probe_result_v2.json`의 원본 호스트 재현에서
누락된 것은 `ParseUnlockArgument` 하나가 아니라 `_TreasureChestUnlockSupportLogic` global 전체였다.
정확한 frozen probe는 baseline 내부 사본(SHA `8844cae2160c21a1af982c4ea5e936a28f2455b5ea1d5c820266c003090b0056`)이다.
root의 shared probe를 수정하자는 초기 draft는 철회했고 실제 적용하지 않았다.
수정은 `runtime_adapter.py`의 기존 load-if-missing 목록에 원본 지원 클래스를 연결하는 방식이다.
보물상자 reward/token 규칙이나 기존 global을 덮어쓰지 않는다.

원인 분리용 consumed-node 호출은 원본의 `NODE_CONSUMED` 거부를 확인한 음성/진입 검사이며,
자연 보물상자 보상 성공이 아니다. 최종 원본 보상·중복 방지 회귀와 실제 자연 실행은 별도 기록한다.

수정 전 별도 단일 각인 프로필 11일 prefix를
`runs/acceleration_worker_crash_prime_20260921_01/`에서 `-X faulthandler`, workers=1로 실행했다.
session 22310 / child PID 23584는 **exit 0 / 175.9360413s / 1계정 COMPLETE / 탐험 15회 / 리그 10회**였다.
전투는 193회(재사용 13/원본 180), 최대 관측 worker lifetime working set은 637,374,464 bytes였다.
도구·입력·bank 해시는 시작/종료가 같았고 stderr는 비어 있었다.
단일 프로필·11일에 한정해 충돌이 재현되지 않은 것이며 30일/다중 워커 충돌의 해결 증거가 아니다.

`cohort_runner.py`는 이제 게임 호출 전에 `ATTEMPT_STARTED.json`에 실제 job/profile/PID,
Python 버전, faulthandler 활성 여부와 호스트 wall-clock 밀리초를 기록한다.
상태는 `STARTED_NOT_COMMITTED`이며 진단 자료이지 완료 계정 결과가 아니다.
완료 시 파일 해시에만 포함하며 계정 의미 해시·원장·재시도·UNKNOWN 판정을 바꾸지 않는다.
faulthandler를 전역에서 켜거나 끄지 않으며 게임/server 시각도 바꾸지 않는다.

새 storage 진단 3개와 기존 cohort 5개의 집중 회귀는 **8 tests / 0.682s / OK / exit 0**이었다.
자료는 `runs/acceleration_worker_metadata_20260921_01/validation_01/`에 있다.
게임 호출 전 기록 존재, 예외 전파와 no-COMMITTED/UNKNOWN 보존, 기록 변조 거부,
PID/호스트 시각 차이가 계정 의미 해시를 바꾸지 않음을 확인했다.
이 변경은 충돌의 프로필 귀속을 돕는 진단 보강이며 native 충돌 자체의 수정이라고 부르지 않는다.

보물상자 집중 회귀는 `runs/acceleration_treasure_regression_20260921_02/`에 기록했다.
첫 실행은 5 tests / 31.454s / exit 1이었다. 지원 클래스는 연결됐지만 실제 보상 카탈로그가
호스트에 없어 2개 검사가 실패했으며, 테스트 fixture에 수동 주입하지 않고 실제 호스트 로더를 보강했다.
두 번째 실행은 5 tests / 31.111s / exit 1이었다. 원본 지급은 성공했으나 새 테스트가
반환 객체에 없는 보상 필드를 참조했다. 원본 `party.lastTreasureChestReward`와 실제 재고 변화 대조로
테스트를 정정했으며 키 소비·노드 소비·중복 미지급 검사를 유지했다.

최종 실행은 **5 tests / 26.891s / OK / exit 0**이다. 원본 토큰/종류/점수 경계, 기존 global 보존,
실제 원본 보상·키 소비·노드 소비, 동일 토큰 재요청의 지급 상태 불변, missing dependency의 호스트 실패를 검증했다.
원본 자원 ID와 지급 record를 사용하며 고정 성공 stub나 보상 기본값을 넣지 않았다.
세 실행의 실패와 성공 원문은 각각 별도 보존돼 있다. 이는 synthetic 직접 메서드 회귀이며
자연 30일/다중 워커 성공을 대신하지 않는다.

최종 도구 SHA256: `runtime_adapter.py`
`33f3fc7d7520f10ae9a43f1cc65bb1feb52fd0b89615e4534511daa2db52d8de`,
`cohort_runner.py` `6fa4c751bc172125198667364fcca29efb2ffe47499683ea931ab4a5489808ee`.
새 테스트 SHA256: `test_treasure_host_dependencies.py`
`b5357c0bff586ad9a60ae00a697a762f589fd111482fa8cbb3a1b3c0294546dd`,
`test_worker_attempt_diagnostics.py` `332b44ae4dc6f1b11654d633b14b07208defab1033b8dfc8447da86f91d98c89`.

## 보물상자 수정 후 자연 30일 — 3계정 완료

`runs/acceleration_post_treasure_20260921_01/natural_month_cohort_01`은 원래 실패한 30일 입력을
변경하지 않고 새 계정·새 출력으로 실행한 결과다. 기존 오류 계정을 복구하거나 재시도하지 않았다.
session 8926 / child PID 26384의 실제 종료는 **exit 0 / wrapper 476.5886501s**였다.
cohort 내부 invocation은 471.8828336s이며 3/3 COMPLETE, 오류 계정 0이었다.
recorder는 `runs/acceleration_autoheal_repair_20260921_01/natural_month_post_treasure_01/`에 있다.
시작·종료의 도구·테스트·시나리오와 명시 입력/bank SHA가 같고 `accepted_frozen_execution=true`다.

실제 작업량은 탐험 정산 **102회**, 리그 완료 **78회**, 전투 **1,331회**다.
전투 재사용은 **72회(5.4095%)**, 원본 보충은 **1,259회**다. wrapper 전체 시간으로 나눈
관측 처리량은 탐험 정산 약 12.84회/분, 리그 완료 약 9.82회/분이다.
사전 계산 비용은 이 시간에 포함되지 않았고 같은 작업의 EXACT 대조 시간도 없으므로 가속 배수를 산출하지 않는다.
최대 관측 단일 worker lifetime peak는 925,630,464 bytes(882.75 MiB)이며,
동시 전체 메모리 peak는 측정하지 않았다. lifetime peak를 더해 동시 메모리인 것처럼 보고하지 않는다.

| 프로필 | 탐험 정산 | 리그 완료/시도 | 치료 시작/수령 완료 | 최종 세 대원 | 승급 |
|---|---:|---:|---:|---|---:|
| free | 34 | 26/30 | 29/29 | 각각 레벨 7, 경험치 760, 부상 없음 | 0 |
| energy_budget | 34 | 26/30 | 29/29 | 각각 레벨 7, 경험치 760, 부상 없음 | 0 |
| engraving_budget | 34 | 26/30 | 20/20 | 각각 레벨 7, 경험치 676, 부상 없음 | 0 |

세 원장은 모두 PASS, 최종 상태는 OBSERVED_AT_HORIZON, host_state_unknown=false다.
관측 기간과 의미 있는 활동일은 각각 90계정-일이지만, 탐험/리그 완료가 있는 날은 78계정-일이다.
정상 부상/작업 잠금 및 LEVELUP_PENDING 치료 거부는 오류로 숨기거나 재화를 추가해 제거하지 않았다.
공개 events에는 치료 READY delta가 없으므로 여전히 NOT_OBSERVED/null로 남긴다.
치료 수령과 HEAVY→NONE은 관측됐으며, 정확한 READY 시각은 별도 원본 단위 회귀의 범위다.

세 계정의 탐험은 모두 DUN_LOW_FOREST이며 던전 전환은 0회다.
리그는 첫 시즌 생성 뒤 BRONZE/REGULAR/currentRound=27, seasonIndex=1,
seasonHistory 항목 0으로 끝났다. 따라서 전체 시즌·반복 승급·던전 전환을 완료했다고 부르지 않는다.
settlement_6, level_2, expedition_2는 REACHED이고 promotion_1과 diamond는 CENSORED다.
이 새 성공 실행에는 UNKNOWN 목표가 없지만, 과거 실패 실행의 UNKNOWN은 그대로 보존한다.

free의 이전 오류 시각 1415400000ms에서 새 committed EXPEDITION은 OK/completed=true이며
원본 scheduler/Advance/정산 실행이 기록돼 있다. 원장에도 실제 탐험 순변화가 있다.
다만 공개 출력에 TreasureChest/ResolveMiniGame 식별자가 없어, 그 순변화를 보물상자 보상에
직접 귀속시키지는 않는다. 보물상자 보상·중복 방지는 원본 직접 메서드 회귀에서 별도로 검증했다.

감사는 기존 activity_audit CLI로 실행했고 **exit 0 / 2.2800333s / COMPLETE_EVIDENCE_AUDIT**였다.
모든 COMMITTED의 metadata/account/events/flows 파일 해시가 실제 bytes와 같으며 integrity_errors=[]다.
`runs/acceleration_worker_metadata_20260921_01/month30_audit_summary.json`에 세 프로필 상세를 기록했다.
감사 원문 SHA는 `8b545624feff2786785a14b79c6f6e7d8320e70add14a75ba2d75c7396885c4f`,
요약 SHA는 `11a56b117d4d76acd7951a89611577b8027dafb8d5696e5d0657176d0f0fb14f`다.

이 30일 실행에서 과거 native worker 충돌은 재현되지 않았다. 그 충돌의 원인을 수정했다고
확정한 것은 아니며, W2/W3·반복 안정성·10배·다른 상태 근사 정확도 인수로 확대하지 않는다.

## 수정 전후 7일 회귀 — 상태·원장 정확 일치

같은 원래 7일 입력을 새 도구로 실행한 session 10333은 **exit 0 / 147.7023562s**,
3계정 COMPLETE / 탐험 28회 / 리그 19회였다. 시작·종료 해시는 같았다.
출력은 `runs/acceleration_post_treasure_20260921_01/natural_week_cohort_01`이고,
recorder는 `runs/acceleration_autoheal_repair_20260921_01/natural_week_post_treasure_01/`이다.
이 실행은 새 전체 회귀와 동시였으므로 이전 128.0698s와 단독 속도 비교를 하지 않는다.

기존 accepted `natural_week_cohort_02`와 새 계정 3개를 읽기 대조한 결과,
6계정의 COMMITTED/원장/host 상태가 모두 정상이며 세 프로필 모두
**semantic_sha256 및 resource_flows.jsonl.gz SHA256이 정확히 같았다**.
semantic_value는 host_timing_ms/hostTimingMs만 제외하며 게임 시각과 경제 필드를 제외하지 않는다.

scenario, snapshot, bank는 같지만 도구의 runtime_adapter.py와 cohort_runner.py 두 파일이 다르다.
따라서 계약 해시는 다르며 `CROSS_VERSION_SOURCE_REGRESSION_SAME_INPUT`으로 기록했다.
동일 도구의 paired-input 계약을 우회하거나 이번 비교를 다른 상태 근사 정확도 인증으로 부르지 않았다.
근거는 `runs/acceleration_treasure_regression_20260921_02/week_postfix_parity_v1.json`,
SHA `a1e72407fc9c7b1667299641f19f41c186ed5324d74d11389bfa674e6d238d9f`다.

### 30일의 승급 미달성 원인

완료 계정과 원본 표를 읽기 대조했다. auto_promote는 세 프로필 모두 true지만
`player_policies.plan_maintenance`는 원본 최대 레벨인 **10**에 도달한 뒤에만
승급 작업·재화 조건을 검사한다. 최종 9대원은 모두 레벨 7이고 START_PROMOTION 요청은 0건이다.
따라서 이번 승급 미관측은 **승급 자격에 도달하기 전 관측 기간 종료**이며 호스트 실행 오류가 아니다.
동시에 승급 호스트 경로 자체를 이번 30일 실행이 검증한 것도 아니다.

첫 승급 PROMOTE_0의 원본 비용은 메소 5,000, 재료 없음, 소요시간 0이다.
세 계정의 마지막 메소는 각각 66,665 / 99,984 / 97,390이지만 자격 레벨 검사 뒤의
재화 검사까지 진입하지 않았다. 후속 승급 재료가 부족할 수 있다는 별도 관측으로
첫 승급이 없었던 원인을 설명하지 않는다. 미래 승급 시점도 이 결과에서 확정하지 않는다.
근거는 `runs/acceleration_treasure_regression_20260921_02/month30_promotion_boundary_read_review_v1.json`,
SHA `08b6da668d5f302dc8626bfe3e138384984ef7980b7c52576010c426bfc0c2ac`다.

## 최종 수정본 표준 전체 회귀 — 228 PASS

session 47411 / child PID 13828의 새 표준 단일 프로세스 discovery를 종료까지 회수했다.
결과는 **228 tests / 1251.640s / OK / parent·child exit 0**이며 recorder wall-time은 1252.6650260s다.
이전 220개에 새 보물상자 5개와 워커 진단 3개를 포함한 마지막 수정본의 결과다.
실제 child 명령은 다음과 같으며 `run_parallel.py`가 아니다.

```powershell
python -B -X utf8 -X faulthandler -m unittest discover -s tools/msw/balance/tests -p "test_*.py" -v
```

기록은 `runs/acceleration_autoheal_repair_20260921_01/full_regression_02/`이다.
guard는 BEFORE_CHILD_PROCESS_START에 캡처됐고 도구/테스트/JSON 시나리오 91개 및 명시 입력은
시작·종료 해시가 같았다. `accepted_frozen_execution=true`다.
stderr SHA는 `e3bc9083a6993decd4b1b05b54fab2f800e16425a052a8c370e35e42c7590a2a`,
finish receipt SHA는 `f794313ea0ff064a01463615510dbc4355699f2551c304f3abc0f20c6ec34ba6`다.
stdout의 감사 출력 INPUT_ERROR 2개는 예상된 음성 테스트이며, 마지막 원본 문자열 대조는
582 mLua / 7,712 methods / 15,424 compound calls였다.
초반에 별도 7일 cohort와 겹쳐 실행했으므로 시간을 단독 벤치마크나 이전 회귀 대비 가속 배수로 쓰지 않는다.

마지막 읽기 전용 인수 검사 session 79535는 **exit 0 / PASS_EVIDENCE_INTEGRITY**였다.
보호한 과거 31파일, baseline 1,749파일, 이전 첫 사용 원문 archive와 workflow receipt의 고정 SHA를 검증했다.
새 7일/30일 cohort의 계약/입력/도구/COMMITTED/원장/완료/host-known 조건도 모두 같은 최종 회귀판과 일치했다.
이전 첫 사용판 대비 도구 변경은 runtime_adapter.py, cohort_runner.py 두 파일이며,
새 테스트 파일은 test_treasure_host_dependencies.py, test_worker_attempt_diagnostics.py 두 개다.

최종 인수 JSON은 `runs/acceleration_post_treasure_20260921_01/final_evidence_v1.json`,
SHA `8f4e5c3817efc3dfa943a5f8b721d1699b549f74e0afc9c4ffdde5bd97d21b3e`다.
이 검사는 완료된 증거를 읽은 것이며 새로운 플레이/근사 정확도 실험이 아니다.

session 32886은 이 인수 JSON의 실제 소스 91파일을 별도 `validated_source_archive/`에 보관했고 exit 0이었다.
archive manifest SHA는 `a444e5f92272dc22441aba553234c35a1f771aee4338b016f191f618b968cc32`다.
현재 archive는 전체 회귀가 해시한 42도구/37테스트/12 JSON 시나리오이고,
이전 첫 사용 archive의 91개는 42도구/35테스트/14 JSON·TXT 시나리오다. 같은 파일 구성이라는 뜻은 아니다.
두 archive 모두 원문 보존이지 그 사본을 다시 실행한 결과나 독립 배포 패키지는 아니다.

첫 사용의 일곱 보고서 전체 workflow는 이전 archive판에서 완료했고, 이후 최소 호스트 수정판은
228개 전체 회귀와 7일/30일 실제 실행 및 7일 교차 버전 정확 일치로 검증했다.
최신 판에서 일곱 보고서 workflow 전체를 다시 실행했다고 기록하지 않는다.
