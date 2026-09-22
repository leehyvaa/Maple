# 최근 1주 구현 코드리뷰 — 2026-09-22 10:54 시작

## 범위와 기준선

- 사용자 요청: 최근 1주 구현을 검토하고 실제 유의미한 문제만 수정. 이미 잘 구현된 부분의 미세 개선은 제외. Git 커밋 금지.
- 기간: 2026-09-15 00:00 KST 이후부터 검토 시작 시점까지, 커밋 132개.
- HEAD: `a9fa163662c89cf66ca292af39dfde6b4633a6c0`.
- 주간 비교 기준: `6b92b8ca396dfda2e19f8cf47a29e220da0a47d0`.
- 브랜치: `feature/post-ui4-followup`.
- `baseline.json`에 시작 당시 변경/미추적 97개 경로의 SHA-256, status, HEAD, 빈 index diff를 보존했다.
- 이전 9/22 리뷰의 importer, export/remote, viewer 페이지/NDJSON, 운영/우편/상점 수정은 이번 성과로 다시 집계하지 않았다.
- 전체 주간 변경을 목록화한 후 실제 호출 경로와 위험 경계를 선별 검토했다. 모든 변경 줄을 전수 증명했다는 뜻은 아니다.

## 확정 수정 3건 — 제품 파일 2개

### 1. 실제 장비 저장 필드와 분석 투영 필드 불일치

`EquipmentCatalogLogic.mlua:310-371`의 `BuildInventoryItem`은 `itemInstanceId`, `equipmentLevel`, `powerScore`를 저장한다. `OperatorInspectionPolicyLogic.mlua:10-23`은 저장 payload를 그대로 `data`로 반환하고, `OperatorDataExplorerLogic.mlua:148-188`은 이를 `DE_ACCOUNT_EXPORT.domains`에 담는다.

반면 기존 `analytics_store.py::_export`는 `itemId/id`, `power/level`만 읽었다. 실제 생산 스키마 형태의 합성 입력 두 장비가 `('', None), ('', None)`으로 투영되어 ID 검색·수치 조건·정렬·CSV에 필요한 값이 사라짐을 재현했다.

`itemInstanceId`를 우선 사용하고, 정렬값은 기록된 정수 `powerScore → power → equipmentLevel → level` 순으로 읽도록 보완했다. 옛 alias, 미상 값, 숫자 0, 기존 scope 참조 HMAC과 OWNER_INSPECTION 동작은 보존했다. 실제 계정이나 게임 CSV를 읽어 테스트 데이터를 만들지 않았다.

### 2. 여러 거래의 입출금을 마지막 거래 잔액과 비교하는 오류

기존 `analytics_metrics.py::economy`는 자원별 입출금을 전부 합산하면서 opening/closing은 마지막 거래 값으로 덮어썼다. 정상적인 `100+50=150`, `150-20=130` 두 거래도 불일치로 표시됐다. 반대로 서로 다른 거래의 잘못된 잔액이 합계에서 우연히 맞으면 실제 거래별 오류가 요약에서 가려졌다.

설계 근거는 통합 계획서 §12.8, 806행의 **같은 거래**에 대한 `opening + inflow - outflow = closing` 검증이다. 신규 테스트 기대값을 기존 설계 근거로 대신하지 않았다.

거래별 검산 결과로 자원 요약을 만든다. 알려진 실패는 false, 선택 거래 전체가 검증 가능한 gross이면 true, 누락된 잔액이나 NET_ONLY 혼합은 미상이다. 여러 거래의 opening/closing은 전체 보유량처럼 표시하지 않으며, 단일 선택 거래의 값은 유지한다. gross/net 합계와 기간·재화 필터는 변경하지 않았다.

### 3. 월드·환경이 다른 동일 거래 ID의 혼합

스키마와 import는 scope를 구분하지만 기존 경제 계산의 입출금 검산은 `(transaction_id, resource_id)`, 시장 이전은 `transfer_id`만 집계키로 사용했다. OWNER_INSPECTION은 ID를 원형 보존하므로 다른 world에서 같은 ID가 있는 경우 두 scope의 거래가 합쳐졌다.

검산은 `(scope, transaction_id, resource_id)`, 시장 이전은 `(scope, transfer_id)`로 분리했다. 서로 다른 world에서 한쪽 BUY와 다른 쪽 SELL만 보이면 두 건 모두 UNKNOWN이며, 동일 scope의 BUY/SELL/FEE 결과와 출력 형식은 유지한다. 양쪽 원장을 모르는 상태에서 CHECKED로 승격시키지 않는다.

## 이번 세션 변경 파일

| 파일 | 변경 |
|---|---|
| `tools/msw/liveops/analytics_store.py` | `_export` 장비 필드 매핑만 보완 |
| `tools/msw/liveops/analytics_metrics.py` | `economy`의 거래별 검산·scope 경계만 보완 |
| `tools/msw/liveops/tests/test_analytics_collection_economy_regression.py` | 신규 14개 회귀 |
| `tools/msw/liveops/verify_analytics.py` | 기존 core 검증에 신규 모듈 등록 1행 |
| `tools/msw/liveops/README.md` | 실제 장비 필드·잔액 검산·scope 구분·기존 SQLite 재변환 필요 명시 |

그 밖에는 이 증거 폴더만 생성했다. 기존 제품 파일이 이미 dirty였으므로 시작 상태의 정확한 바이트를 `before/`에 별도로 보존했고, 현재 HEAD 전체 diff를 이번 세션의 변경이라고 주장하지 않는다.

## 회귀 근거

### 신규 재현 및 수정

- 최초 12개: `python -B tools/msw/liveops/tests/test_analytics_collection_economy_regression.py -v`.
  - 수정 전 session `54659`, exit 1: 테스트 메서드 9개 실패/3개 통과. 역순 입력 subtest까지 세면 failures=10. `regression-before.json` 참조.
  - 수정 후 session `96351`, exit 0: 12 PASS. `regression-after.json` 참조.
- 독립 검토의 transfer scope 후속 2개: 같은 파일의 `-v -k transfer`.
  - 수정 전 session `61785`, exit 1: 1 FAIL/1 PASS, 서로 다른 world의 부분쌍이 1개의 CHECKED 결과로 합쳐지던 경계.
  - 수정 후는 아래 최종 core 실행에 신규 총 14개로 포함했다.

### 통합·정적 검사

- `python -B tools/msw/liveops/verify_analytics.py --suite core`.
  - 최초 수정 상태 session `55042`: 98 PASS, exit 0.
  - transfer 후속까지 반영한 session `78510`: **100 PASS, exit 0**. 신규 14개가 포함된 수이며 별도 합산하지 않는다.
  - Python 3.13 실행. 통합 로그에 미정리 loopback socket의 `ResourceWarning` 1건이 관측됐으나 실패는 아니다. 원인 미확정 경고를 게임 제품 결함으로 집계하거나 이 경고를 없애기 위한 추가 수정을 하지 않았다.
- session `72219`: `node --check tools/msw/liveops/app.js`, `node tools/msw/architecture_contract_regression.cjs`, `git diff --check` 모두 exit 0.
  - 구조 검사: scripts=615, payloadOwners=13, registeredScreens=36, supportContracts=71, failures=[].
  - Git의 기존 LF/CRLF 경고는 있었으나 diff 오류는 없었다.
- session `89971`: 정확한 `before/` 사본과 두 제품 파일의 no-index diff에서 이번 한정 수정만 확인. HEAD 유지와 staged diff 없음 확인.
- `verify.py`는 최종 동일 검사와 시작 기준선 보존을 다시 기록하는 재현용 스크립트다. 실행 결과는 `final-verification.json`의 실제 run/guard 결과로 판단한다.

### 중간 재실행의 예외 기록

최종 코드로 직접 core 100 PASS를 확인한 뒤, 로그 수집용 session `74511`에서는 기존 `test_file_upload_keeps_capability_and_batch_validation`의 인증 없는 POST 요청이 `ConnectionAbortedError [WinError 10053]`으로 종료돼 100개 중 ERROR 1건이 발생했다. `verification-http-failure.json`에 이 실패 로그를 별도 보존했다. 코드나 assertion을 바꾸거나 해당 테스트를 제외하지 않았다.

같은 테스트를 `python -B -m unittest discover -s tools/msw/liveops/tests -p test_analytics_viewer_regression.py -k test_file_upload_keeps_capability_and_batch_validation -v`로 분리 실행한 session `34808`은 1 PASS, exit 0이다. 인증 검사/응답 코드는 이번 변경 대상이 아니며, 단일 연결 중단의 환경·서버 원인을 확정했다고 주장하지 않는다.

로그 수집 스크립트 자체도 당시 오류 출력 중 cp949 `UnicodeEncodeError`로 중단됐다. 이 세션에서 새로 만든 증거 스크립트만 UTF-8 입출력으로 수정했다. 제품·공용 하네스·기존 테스트의 검사나 연결 재시도 정책은 바꾸지 않았다. 재실행의 통합 결과와 파일 보존 검사는 `final-verification.json`에 기록한다.

**최종 회수:** session `55231`, `python -B Docs/Operations/ReviewEvidence/2026-09-22/weekly-review-1054/verify.py`는 exit 0이다. core 100 PASS, JS syntax exit 0, 구조 계약 615 scripts/실패 0, `git diff --check` exit 0을 확인했다. 수정 대상 5개 경로(제품 2·등록 1·README 1·신규 테스트 1)는 검증 실행 전후 해시가 같았다. 시작 당시 97개 기존 변경 경로 중 이번에 명시 수정한 4개를 제외한 **93개 경로의 해시가 모두 보존**됐고, 예상 밖 변경은 0이다. HEAD와 빈 index도 보존됐다. 중간 HTTP 연결 중단과 ResourceWarning은 실패 기록에 남겨 두었으며 원인 해결로 간주하지 않는다.

## 게임 관련 병렬 검토

worker-1은 Combat/Skill/Character/Facility/Replay/Expedition UI의 실제 호출 연결, 선택·전승·잠금, 몬스터 스킬 및 스케줄러, 치료 즉시완료의 저장 원자성/중복 요청, 전투 결과·사망·재생 경계를 검토했다. 주간 신규 확정 결함 0이며 제품 WRITE 0이다.

아래 명령은 모두 `python -B`로 실행했고 exit 0이다. 경로 접두사는 `tools/msw/tests/`다.

| 회귀 파일 | PASS |
|---|---:|
| `lifecycle/unique_selection_inheritance_regression.py` | 8 |
| `exploration/monster_skill_regression.py` | 20 |
| `lifecycle/level_up_monster_skill_regression.py` | 9 |
| `ui/unique_skill_edit_parent_regression.py` | 5 |
| `lifecycle/clinic_instant_regression.py` | 18 |
| `lifecycle/injury_facility_completion_regression.py` | 6 |
| `exploration/combat_outcome_presentation_regression.py` | 11 |
| `exploration/combat_death_presentation_regression.py` | 5 |
| `exploration/combat_evolution_deadline_regression.py` | 8 |
| `exploration/monster_skill_scheduler_regression.py` | 9 |

실행 합계는 99 PASS이며, clinic 안에 포함된 injury 6개가 한 번 더 실행됐으므로 고유 테스트는 **93개**다. 장비 importer 후속은 읽기 전용 독립 검토했고 새 명백 결함 0을 보고했다.

worker-2는 Exploration/Shared/Operator/Market/Mail의 주간 변경과 실패·재시도 경계를 읽기 전용으로 검토했다. 기존 dirty에서 해결된 항목을 제외한 신규 주간 확정 결함 0이다. 이 범위의 테스트 실행은 **0건/미실행**이며 PASS로 집계하지 않는다. analytics 독립 검토에서 위 3번 transfer scope 경계를 발견했고 수정 후 diff·두 신규 회귀를 재검토하여 추가 명백 결함 0을 보고했다. worker-2 WRITE 0이다.

## 제한과 운영상 주의

- Maker 실행, 실제 브라우저 렌더링, 게시 월드, 운영 DB 및 실 HTTPS 호스트는 검증하지 않았다. 실제 게임 CSV·계정 데이터·기존 증거·balance 동결 경로는 수정하지 않았다.
- 장비 값이 이미 누락되어 저장된 기존 분석 SQLite는 원본 export를 다시 가져와야 복구된다. 기존 계정 DB를 마이그레이션하거나 기존 분석 파일을 일괄 덮어쓰지 않았다.
- 가명화·개인정보 정책을 완화하지 않았다. 테스트 입력은 합성 계정/ID/수치이며 생산된 게임 계정이라고 주장하지 않는다.
- Git commit, stage, reset, checkout을 수행하지 않았다.
