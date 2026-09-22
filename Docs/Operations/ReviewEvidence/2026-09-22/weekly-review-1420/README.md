# 주간 코드리뷰 — 2026-09-22 14:20 KST

## 결과와 범위

최근 7일 `2026-09-15T14:20:00+09:00` 이후 비병합 커밋 124개를 변경 범위로 삼아 전투·탐험·재생·정산, 성장·재화·우편·시장·업적, LiveOps 분석기의 중요한 경계를 검토했다. 커밋 목록은 `commit-history.txt`에 있다. 모든 변경 파일의 모든 분기나 실제 Maker 화면을 전수 검증했다는 의미는 아니다.

시작 HEAD는 `c782783d6884de68f7d28fa88c455de5597dda92`, 브랜치는 `feature/post-ui4-followup`이다. 새 확정 결함은 경제 분석의 원장/상세 병합 1건이다. 전투·탐험과 성장·재화 독립 검토에서는 새 확정 결함이 없어 제품 코드를 변경하지 않았다. 이미 수정된 정책을 이전 기획으로 되돌리거나 미세한 스타일 수정을 하지 않았다.

## 수정한 결함: 같은 거래의 순변화 중복 및 원장 잔액 유실

대상은 `tools/msw/liveops/analytics_store.py`의 `Importer._gross`와 `Importer._journal`이다. 게임 지갑이나 정산 지급을 바꾼 것이 아니라 분석용 SQLite 생성의 오류를 수정했다.

원래 계약은 `Docs/plan/DungeonExplorers_LiveOps_Analytics_Unified_Simple_Plan_v2_20260922.md` §6.5, 특히 370–372행 및 §12.8에 있다. 확정 원장이 net의 권위이며, 명시적으로 연결된 gross 상세는 해당 거래를 설명하는 자료이지 두 번째 수입이 아니다. 신규 회귀의 기대값을 원래 설계의 근거로 사용하지 않았다.

합성 원장 `opening=100, closing=170, delta=70`과 같은 scope·transaction_id·resource_id의 상세 `IN=100, OUT=30`을 실제 `import_documents → SQLite → calculate(economy)`로 가져왔다.

| 입력 순서 | 수정 전 | 수정 후 |
| --- | --- | --- |
| 원장 → 상세 IN → 상세 OUT | net=140, gross=100/30 | net=70, gross=100/30 |
| 상세 IN → 상세 OUT → 원장 | net=70이지만 원장 잔액이 NULL로 유실 | net=70, opening=100, closing=170 |
| 상세 일부만 존재 | 원장 net에 상세를 더하거나 상세 net을 그대로 사용 | 원장 net 유지, 알려진 잔액과의 불일치는 기존 검산에서 표시 |

수정 전 수치 재현은 `economy-linked-net-before.json`에 기록했다. `_gross`는 현재 거래의 `source_ref`가 `raw_records`의 확정 원장을 가리키면 기존 net을 유지한다. `_journal`은 같은 거래가 먼저 생성되었더라도 원장 net과 알려진 잔액을 반영하고 원장 출처를 보존한다. 상세 legs와 GROSS coverage는 유지하며, 모르는 잔액은 기존에 관측된 값을 지우지 않는다. 스키마·게임 원장·CSV·저장 하네스 변경은 없다.

명시적으로 일치하는 ID만 연결한다. 서로 다른 거래 ID를 같은 시각이나 금액이라는 이유로 합치지 않고, 다른 scope와 재화도 분리한다. 기존의 gross 잔액 COALESCE 2줄 수정은 그대로 보존했다.

## 이번 작업의 변경 파일

| 파일 | 이번 변경 |
| --- | --- |
| `tools/msw/liveops/analytics_store.py` | 위 두 SQL 갱신 경계 수정 |
| `tools/msw/liveops/tests/test_analytics_economy_journal_regression.py` | 실제 importer/SQLite를 사용하는 신규 회귀 10개 |
| `tools/msw/liveops/verify_analytics.py` | 기존 핵심 검사에 신규 모듈 1개 등록 |
| `tools/msw/liveops/README.md` | 원장/상세 연결 규칙, 검증 및 기존 자료 재생성 안내 |

작업 전부터 수정되어 있던 세 파일의 원문은 `before/`에 보관했다. `before-manifest.json`에 바이트 수와 SHA-256이 있으며, `pre-existing-liveops.diff`는 기존 변경, `this-review-only.diff`는 해당 사본 이후 이번 변경만 보여준다. 신규 테스트는 별도 신규 파일이다.

## 실행 및 검증

| 검사 | 세션 | 결과 |
| --- | --- | --- |
| 원본 importer 수치 재현 | 49573 | 실행 exit 0, 잘못된 net=140 확인 |
| 신규 회귀, 제품 수정 전 | 39307 | exit 1, 10 tests 실행 중 실패 기록 39개; 순열 subtest 포함 |
| 동일 신규 회귀, 수정 후 | 76241 | exit 0, 10 tests PASS |
| 분석기 핵심 검사 | 57233 | exit 0, 153 tests PASS, 신규 10개 포함 |
| 전투·탐험 집중 회귀 | worker1 / 4486 | 다섯 명령 모두 exit 0, 51 tests PASS |
| 성장·재화 집중 회귀 | worker2 / 12986 | 다섯 명령 모두 exit 0, 70 tests PASS |

신규 회귀의 별도 실행 10개를 중복 합산하지 않으면 분석기 153 + 게임 121 = **274 tests PASS**다. 테스트 수는 unittest가 보고한 수이고, 순열·반출 profile 조합은 subtest로 별도 포함된다.

```text
python -B tools/msw/liveops/tests/test_analytics_economy_journal_regression.py -v
python -B tools/msw/liveops/verify_analytics.py --suite core
```

`economy-journal-red.*`, `economy-journal-green.*`, `analytics-core.*`에 실제 명령·exit·출력을 보관했다. 신규 회귀는 모든 도착 순열, 두 반출 profile, 상세 일부 누락, 원장/상세 잔액 우선순위, 0과 음수 net, 재전송, ID·재화·scope 격리, JSON/NDJSON, 원장 단독 입력을 다룬다. 원천 입력 객체가 변경되지 않는지도 검사한다.

`worker1/validation.log`와 `worker2/retained-output.log`는 각 소유 worker가 완료 세션에서 회수한 원출력이다. 두 worker의 `summary.json`에는 정확한 명령과 결과가 있으며, `worker2/validation.log`는 별도 요약이다. Prime은 다른 소유 세션을 직접 재조회할 수 없었지만 보존된 원출력 파일을 확인하여 각각 51개와 70개의 통과 수치를 대조했다. 출력 보관을 위해 테스트를 다시 실행하지 않았다. Worker2가 기존 계획과 실제 SQL을 근거로 이번 제품 diff와 신규 회귀를 읽기 전용 독립 검토했으며 새 확정 결함은 0이었다.

최종 로그 집계의 첫 시도는 worker2 요약 파일에도 `Ran ... tests` 원문이 있다고 가정해 assertion에 실패했다. 테스트 실패가 아니라 로그 형식 가정 오류이며 `final-validation-parser-check.json`에 보존했다. 이후 소유 worker가 원출력 전문을 보완했고, `final-validation.json`은 세 원출력의 테스트 수 합계 274, HEAD 동일·staged diff 없음·변경 파일 diff check 통과를 확인한 최종 기록이다.

분석기 핵심 검사의 로그에는 테스트용 loopback socket에 관한 `ResourceWarning` 1건이 있지만 실패는 없었다. 이번 확정 결함과 무관한 테스트 경고를 없애기 위해 하네스를 바꾸지 않았다.

## 기존 변경과 Git 상태

`baseline.json`과 `preservation.json`에 시작/검사 시점 상태를 기록했다. 초기 status 문자열의 첫 공백이 제거되어 `Docs/Architecture_Guide.md` 해시가 첫 manifest에서 빠졌고, 이 파일을 수정하기 전에 별도 `baseline-supplement.json`으로 보완했다. 그 해시를 최초 시점의 해시라고 소급 주장하지 않는다.

보존 점검 시 HEAD는 시작과 동일했고 staged diff는 비어 있었다. 커밋·staging·reset·checkout·stash를 하지 않았다. Git index 파일의 물리적 바이트 해시는 시작과 달랐으므로 index 바이트 동일성은 주장하지 않는다.

검토 중 이번 작업 밖의 `OperatorWorkspaceUILogic.mlua`, `runtime_adapter.py`, `_debug_atomic_error.py` 해시 변경과 추가 운영 UI/시뮬레이터 파일 변경이 관측되었다. 해당 경로는 이번 수정으로 포함하거나 되돌리지 않았다. 실제 경로별 비교와 당시 status는 `preservation.json`에 있다. 기존 liveops의 변경은 앞서 보관한 사본과 대조해 이번 수정에서 유지했다.

## 검증 한계와 기존 분석 자료

게임 검사는 제품 mLua를 호스트 하네스로 실행한 회귀이며 Maker 실제 플레이·실기 UI·게시 서버 검증이 아니다. 분석기 검사는 합성 기록·임시 SQLite와 loopback 서비스를 사용했고 실제 운영 계정이나 외부 비밀 설정에 접근하지 않았다. 대용량 성능 전체 검사도 이번에 실행하지 않았다.

이미 잘못 생성된 분석 SQLite는 코드 수정만으로 자동 고쳐지지 않는다. 보관한 수집 원본을 수정된 도구로 다시 가져오거나 패키지를 재생성해야 한다. 이번 작업은 원본 수집 DB와 기존 분석 파일을 자동 변경하지 않았다.
