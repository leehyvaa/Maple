# 주간 코드리뷰 — 분석 반출·검증·다운로드

## 범위와 작업 경계

- 검토 이력: 2026-09-15 00:00 KST 이후, 시작 HEAD `a9fa163662c89cf66ca292af39dfde6b4633a6c0`, `feature/post-ui4-followup`.
- 해당 기간 non-merge commit은 125개였다. 이력과 변경 목록을 기반으로 전투·탐험, 성장·시설·장착, 분석 반출 경로를 나눠 검토했다. 모든 변경 줄의 완전한 런타임 커버리지를 주장하지 않는다.
- 기존 미커밋 운영 UI·우편·분석 importer/지표·시뮬레이터 수정은 되돌리지 않았다. 이번 제품 수정은 로컬 분석·수집 Python 경로에 한정한다.
- git commit/add/reset/checkout/clean을 실행하지 않았다. 운영 서버 배포, 실제 토큰 설정, MSW 게임 DB 변경도 수행하지 않았다.

## 확정 결함과 수정

### 1. 실제 파일이 빠진 ZIP을 검증 통과시킴

`analytics_export.py:verify_package`가 ZIP에 있는 파일만 manifest와 대조했다. 정상 ZIP에서 `data/analytics.sqlite`, `app/analytics.py`, `app/app.js`를 각각 제거해도 기존 manifest가 남아 있으면 FINALIZED로 통과했다.

파일 목록을 양방향으로 비교하고 manifest의 중복 경로·자기 참조·비정규 경로를 거절한다. 기존 파일별 크기/hash와 허용 목록 제한은 유지한다.

### 2. 검증 실패한 새 다운로드가 기존 정상 파일을 덮어씀

`fetch_package`가 `.part`를 먼저 `analytics.zip`으로 교체한 뒤 검증했다. 전송 hash는 맞지만 ZIP이 아닌 바이트를 전달하면 검증 실패 전에 이전 정상 파일이 사라졌다.

`fetch_package`와 `build_package` 모두 패키지를 검증한 뒤에만 정식 이름으로 교체한다. 기존 정상 파일 보존을 회귀로 확인했다.

### 3. 이어받기가 임시 파일을 훼손하거나 재시도를 막음

기존 `_download_range`는 기존 임시 파일이 있으면 응답이 200인지 206인지 구분하지 않고 덧붙였다. 전체 응답을 Range 응답으로 오인하거나 잘못된 offset의 응답을 붙이면 hash 검사가 실패하고 임시 파일이 오염됐다. fetch를 재실행할 때마다 새 작업 ID를 만드는 것도 동일 파일 재개를 막았다.

작업 ID를 비밀값 없이 저장하고, URL·파일 hash가 같은 임시 파일만 재개한다. 200은 처음부터 쓰고, 206은 범위/길이를 검사한다. 이미 완성된 임시 파일은 hash로 확인해 재사용한다. 잘못된 길이/hash 또는 416으로 막힌 prefix는 다음 전체 다운로드를 방해하지 않게 처리한다.

### 4. 자동 redirect로 반출 토큰이 다른 원점에 전달될 수 있음

JSON 요청과 파일 요청 모두 기본 urllib redirect를 사용했다. 서로 다른 두 loopback HTTP 원점을 사용하는 합성 테스트에서 자동 redirect를 거절하지 않는 것을 확인했다.

두 요청이 공통 no-redirect opener를 사용하도록 변경했다. HTTPS 원점 설정에 경로·사용자 정보·query·fragment를 허용하지 않는다. 실제 외부 주소나 운영 토큰으로 시험하지 않았다.

### 5. 다운로드 명령의 서버 측 반출 API가 없음

`DownloadAnalytics.cmd`와 `analytics.py fetch`가 호출하는 세 경로가 기존 `collector.py`에는 없었다. 기존 승인 계획서 11.6의 최소 연결을 `analytics_remote.py` 및 기존 collector에 구현했다.

- 기본 비활성. 별도 export token과 고정 월드/환경/허용 profile을 등록한 경우에만 활성화한다. ingest 토큰으로 반출할 수 없고 export 토큰으로 ingest할 수도 없다.
- opaque ID와 고정 사본 폴더만 사용한다. 요청으로 파일 경로·SQL·DB 경로를 받지 않는다.
- 작업 생성·상태·READY ZIP 스트리밍과 단일 byte Range를 연결했다. 반출 생성 worker는 하나이며 대기 슬롯 하나만 더 허용한다.
- scope/profile 변경으로 처리 불가능해진 과거 대기와 만료 대기가 큐를 영구 점유하지 않는다.
- 실패 상태의 DB 기록이 실패해도 다음 tick에서 자신의 실패 작업만 재시도한다. READY commit의 응답만 유실된 경우 READY와 검증된 파일을 보존한다.
- 만료 정리는 반출 사본과 해당 opaque-ID 작업 폴더만 대상으로 한다. 원본 documents와 게임 저장소를 삭제하지 않는다.

## 재현 및 검증 기록

제품 수정 전 신규 핵심 회귀 6개를 실행해 1개 정상, 5개 실패 메서드를 확인했다. unittest 집계는 `failures=6, errors=1`이며 누락 파일 3종의 subtest가 포함된다. redirect 회귀는 별도로 수정 전 실패, 수정 후 통과했다.

수정 후에는 Git HEAD의 원본 `analytics_export.py`만 별도 Python 프로세스의 메모리에 로드하여 최종 반출 회귀 13개를 다시 실행했다. 원본에서는 `failures=10, errors=6`(subtest 포함)으로 결함이 재현됐다. `original-export-regressions.json`에 원본 HEAD·소스 hash·전체 출력을 저장했다. 이 비교를 위해 워킹 트리 파일을 덮어쓰거나 Git checkout을 수행하지 않았다.

독립검토에서 발견한 신규 반출 구현의 scope 전환·QUEUED 만료·실패 기록 DB 장애 경계도 먼저 재현했다. 세 회귀는 수정 전 모두 실패했고 보완 후 통과했다. 제품 결함 원인과 수정 과정에서 찾아 보완한 경계를 혼동하지 않는다.

최종 명령:

```text
python -B tools/msw/liveops/verify_analytics.py --suite core
```

**76 tests, OK, exit 0. 신규 반출/다운로드 회귀 26개가 포함된다.** 반복 실행 수를 별도 테스트 수로 더하지 않았다. `final-verification-01.json`에 실제 명령·출력·검사 전후 소스 10개 SHA-256·HEAD·스테이징 상태를 저장했다. 세 비교 모두 동일했다.

기존 HTTP 테스트 경로에서 닫히지 않은 socket의 `ResourceWarning`이 한 번 출력됐다. 테스트 실패는 아니며, 이것을 `analytics_store.py` 제품 결함으로 해석하거나 이번 수정으로 숨기지 않았다.

전투·탐험 분담 회귀:

```text
python -m unittest tools.msw.tests.exploration.tactical_action_ambush_regression tools.msw.tests.exploration.mutation_gameplay_regression tools.msw.tests.exploration.manual_command_response_regression
```

**33 tests, OK, exit 0.** 전술행동·변이던전·전투/정산 인계 및 replay 수명에서 새 확정 제품 결함은 없었다.

성장·시설 검토에서 `scout_instant_job_binding_regression.py`는 **4 tests, OK, exit 0**이었다. 치료 관련 두 회귀는 초기 fixture의 catalog 로드 누락 때문에 판정 전에 중단되어 제품 실패와 분리했다.

### 시설·치료 테스트 준비 코드 보완

`injury_facility_completion_regression.py`의 공통 준비 코드에서 실제 unique evolution·character generation·monster skill catalog와 실제 CSV를 로드하고, 필요한 실제 migration/hash 메서드를 연결했다. 몬스터 카탈로그는 서버 검증 경로로 실제 `MonsterSkillData.csv`와 `MonsterFullData.csv`를 대조한다. 제품·CSV·공용 harness는 수정하지 않았다.

이후 남은 clinic 1건은 `READY RETIRE` 예약 데이터에 현재 필수인 `legacySkillId`가 없어 정상적으로 CANCELLED가 되는 오래된 fixture였다. `clinic_instant_regression.py`의 해당 예약에 실제 카탈로그에서 얻은 유산 스킬 ID와 `INSTRUCTOR` 보상 종류를 넣었다. 원래 `CHARACTER_MIN_ROSTER` 기대값은 그대로 두고 실제 카탈로그 유효성 및 READY 유지 확인을 추가했다. 불완전한 과거 은퇴 작업을 취소하는 제품 정책을 완화하지 않았다.

최종 실행 결과:

| 명령 | 결과 |
|---|---|
| `python tools/msw/tests/lifecycle/injury_facility_completion_regression.py` | 6 tests, OK, exit 0 |
| `python -B tools/msw/tests/lifecycle/clinic_instant_regression.py` | 18 tests, OK, exit 0; 42.530초 |
| `node --test tools/msw/liveops/analysis.test.cjs` | 22 tests, 22 pass, 0 fail, exit 0 |

clinic 묶음은 공통 시설 회귀를 상속하고 일부 동일 사례를 다시 실행한다. 따라서 위 수치를 단순 합산하여 고유 테스트 총수라고 표시하지 않는다. 미세한 스타일 개선이나 검사 통과를 위한 기존 assertion 삭제·완화는 하지 않았다.

최종 소스 보존 재확인(`source-guard-01.json`): 분석 검사에 사용한 10개 파일 hash 동일, HEAD 동일, staged 경로 없음, `git diff --check` exit 0. 최종 수정은 커밋하지 않은 상태다.

## 검증 한계

테스트 자료는 임시 SQLite와 합성 문서이고 HTTP는 loopback이다. 실제 HTTPS 인증서/역방향 프록시/운영 토큰/게시 MSW/Maker 플레이 및 대용량 성능은 이 결과로 검증됐다고 주장하지 않는다. 실제 호스트와 비밀값은 생성하거나 변경하지 않았다. 활성화 설정은 `tools/msw/liveops/README.md`의 원격 분석 패키지 다운로드 절에 기록했다.
