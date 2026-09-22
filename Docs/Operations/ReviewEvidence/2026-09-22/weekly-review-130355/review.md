# 최근 1주 코드 리뷰 — 2026-09-22 13:03 시작

## 범위와 결과

- 사용자 요청: 최근 1주 구현을 검토하고 확실한 실질 결함만 최소 수정. 정상 구현·미세 개선 지적 제외. Git 커밋 금지.
- Git 범위: 2026-09-15 00:00 KST 이후 132개 커밋. 시작 HEAD `a9fa163662c89cf66ca292af39dfde6b4633a6c0`, branch `feature/post-ui4-followup`, 주간 기준 이전 커밋 `6b92b8ca396dfda2e19f8cf47a29e220da0a47d0`.
- 주간 변경으로 검토 대상을 선정하고, 실제 수집 문서→분석 SQLite→계산과 저장·Support·Operator·Mail 연결 경계를 선별 검토했다. 132개 커밋의 모든 실행 경로를 전수 검증했다는 뜻은 아니다.
- 확정 결함 4건을 수정했다. 이번 제품 변경은 `tools/msw/liveops/analytics_metrics.py`, `analytics_store.py` 두 파일의 관련 함수뿐이다. 게임 mLua·CSV·SQLite DDL은 변경하지 않았다.
- 이전 리뷰의 미커밋 수정은 이번 성과로 다시 세지 않았다. Git 커밋·스테이징·리셋·체크아웃을 하지 않았다.

## 1. 반복 대원 성장으로 목표 도달 인원이 과대 집계됨

`analytics_metrics.growth_energy`는 대원별 XP 변경 행을 `reached`로 더하면서 분모는 고유 사용자 수로 계산했다. 한 사용자 대원 두 명이 9→10이 되면 사용자 1명 중 도달 2명이 됐다. 이미 도달한 뒤의 10→11, 11→12 기록도 미상 사용자로 반복 차감해 다른 미도달 사용자가 사라질 수 있었다.

선택 기간의 `(scope, subject_key)` 집합으로 도달·미상·미도달을 계산한다. 확인된 통과는 이후 고레벨 관측으로 미상 분류되지 않으며, 기간 밖의 통과 기록은 끌어오지 않는다. XP 원천·적용·상한 손실은 계속 변경 행 전체의 합계다. 사용자 없는 XP도 수치는 유지하되 인원으로 만들지 않는다.

설계 근거는 기존 metric_catalog의 사용자 분모와 통합 계획서 §12.7의 도달자/미도달자/고레벨 첫 관측 구분이다. 신규 테스트의 기대값 자체를 설계 근거로 삼지 않았다.

## 2. 행동 경로 사용자 수가 반복 횟수로 표시됨

`analytics_metrics.paths`는 같은 사용자가 같은 탐험 입장→정산을 두 번 반복하면 `users=2`로 기록했다. 기존 metric_catalog의 numerator=users, 계획서 §13.2의 경로별 사용자 수와 불일치한다.

사용자별 전이 집합을 만든 뒤 각 전이의 고유 사용자를 센다. 다른 scope의 사용자는 분리하고 식별자 없는 사건을 가상의 한 사용자로 연결하지 않는다. 기간 필터·사건 순서·중복 가져오기 처리는 유지한다.

## 3. 저장 누적 요청이 마지막 버킷 값으로 덮어써짐

`Importer._health`는 `storage.buckets` 순회에서 `attempts = bucket['attempts']`로 누계를 덮어썼다. 실제 `DiagnosticLogLogic.StorageMetricsSnapshot`은 Get/Set 등 버킷별 별도 누계를 내보낸다. 기존 10회에서 Get 12회와 새 Set 1회가 관측된 시험에서 증가량 +3 대신 -9가 계산됐다. 마지막 버킷이 I/O 없는 `Activity`이면 그 관측 횟수가 저장 요청처럼 들어갔다.

실제 네이티브 저장 요청 그룹의 버킷 전체를 합산하고 `Activity`는 제외한다. `omittedStorageBuckets`와 `droppedPageObservations`, 잘못된 버킷 수치가 있으면 누계는 NULL/미상으로 둔다. `_analytics_raw`에도 허용된 숫자 생산자 정보·누락 정보·버킷 종류만 보존하며 임의 private 필드는 복사하지 않는다.

생산자 근거: `DiagnosticLogLogic.mlua`의 `StorageMethodSpec`, `BeginStorageObservation`, `StorageMetricsSnapshot`; `LiveOpsObservationLogic.mlua`의 25KB 표본 제한과 버킷 생략 표시. 실제 게임 저장 요청이나 플랫폼 과금을 실행한 시험은 아니다.

## 4. 서로 다른 서버·월드의 누적값을 이어서 차분함

`technical_quality`는 모든 storage 표본을 시간순으로 나열하고 generation만 같으면 직전 표본과 차분했다. 서로 다른 두 서버가 10→15와 100→107로 증가한 시험에서 합계 12 대신 97이 나왔다.

기존 `metric_windows.producer` TEXT에 `storage:<instanceToken>`을 기록하고 `(scope, producer)`별 기준값을 유지한다. 동일 generation이고 양쪽 누계가 확인되는 구간만 차분한다. 세대 변경·역전·기준 부재·잘린 표본 뒤의 첫 복구 표본은 계산하지 않고 품질 사유를 표시한다. 생산자 미상은 서로 연결하지 않는다. 비교 가능 구간이 없으면 미상이고, 정상 두 표본의 누계가 같으면 0이다. 확인한 구간 수와 미확인 구간 수를 별도로 반환한다.

기존 계획서 §12.9의 scope/생산자/generation별 차분 계약을 구현한 것이다. DDL이나 기존 분석 파일을 마이그레이션하지 않았다. 구 분석 파일의 `producer=storage`는 서버 식별과 버킷 합계가 이미 사라졌으므로 새 계산에서 미상 처리한다. 원본 자료를 다시 가져와야 해당 지표가 복구된다.

## 회귀와 독립 검토

새 테스트는 실제 `import_documents → SQLite → calculate`를 거친다. 임시 DB와 합성 사건/진단 표본만 사용하며 기존 수집 DB·운영 계정·외부 Discord에 연결하지 않는다.

| 검사 | 결과 | 세션/근거 |
|---|---:|---|
| 신규 사용자 집계 10개, 최초 수정 전 | 9 FAIL / 1 PASS | 33364, population-before.json |
| 신규 저장 집계 최초 10개, 수정 전 | 10 FAIL | 10911, storage-before.json |
| 최종 신규 21개에 시작 시점 제품을 메모리로 적용 | 20 FAIL / 1 PASS, ERROR 0 | 69847, red-final.json |
| 신규 사용자 집계 현재 제품 | 10 PASS / exit 0 | 73612 |
| 신규 저장 집계 현재 제품 | 11 PASS / exit 0 | 14509 |
| `python -B tools/msw/liveops/verify_analytics.py --suite core` | **121 PASS / exit 0** | 92685, core-final.json |
| `python tools/msw/tests/storage/support_inquiry_regression.py` | 24 PASS / exit 0 | worker-2, 73068 |
| `python tools/msw/tests/storage/support_discord_regression.py` | 10 PASS / exit 0 | worker-2, 73068 |
| `python tools/msw/tests/storage/liveops_expansion_regression.py` | 20 PASS / exit 0 | worker-2, 73068 |
| `node tools/msw/architecture_contract_regression.cjs` | 615 scripts / 0 failures / exit 0 | 97890 |
| Python 구문 검사·`git diff --check` | PASS / exit 0 | 97890 |

현재 제품의 중복 없는 unittest 합계는 **175개**다. 신규 21개는 core 121개에 포함되며 별도 합산하지 않았다. 의도된 수정 전 실패와 동일 명령 재실행도 중복 합산하지 않았다.

core 최초 실행은 121개 중 120개 통과, 기존 F11 준비부만 실패했다. F11은 서버 정보가 없는 `producer=storage` 행을 직접 삽입했다. 실제 health 문서 5개와 instanceToken, native Get 버킷을 가져오게 준비부만 보완했다. 5개 시각/세대/누계, 기대값 12, 기간 필터와 활동창 합집합/원시합계 assertion은 전부 그대로다. 모든 기존 assertion의 AST 보존을 검사했다. 최종 같은 명령이 121개 통과했다.

기존 loopback HTTP 시험에서 소켓 정리 ResourceWarning이 출력됐지만 실패는 없었다. 관련 없는 시험 정리·스타일 변경으로 범위를 늘리지 않았다.

저장 집계 수정과 F11 준비부는 worker-2가 시작 시점 before와 현행·실제 게임 생산자 계약을 READ ONLY 독립 대조했고 새 확정 결함 0건이었다. 전투·성장 별도 검토 worker-1은 결과를 회수하지 못했으므로 그 검토·실행을 완료 범위나 수치에 포함하지 않았다.

## 변경 보존과 문서

시작 시 기존 dirty/untracked 161경로를 `baseline.json`에 해시로 기록했다. 최종 156경로는 바이트 단위로 그대로다. 나머지 5경로만 이번 변경을 덧붙였다: 제품 2개, 기존 F11 테스트 파일, 검증 진입점, LiveOps README. 신규 회귀 파일 2개를 추가해 기존 core 검사에 등록했다.

제품 함수 변경은 metrics의 `growth_energy`, `paths`, `technical_quality`와 store의 `_analytics_raw`, `_health`로 제한됨을 AST로 검증했다. README 기존 본문은 그대로 유지하고 계산·미상·구 자료 재가져오기·검증 계약만 추가했다. 게임 규칙/CSV/상태 전이/제품 mLua 수정은 없으며 Architecture/GDD/StateMachine 검색 및 관련 분석 계획서 대조에서 별도 게임 문서 변경 필요가 없었다.

`validation-preservation.json`에 HEAD·빈 인덱스 보존, 기존 파일 해시, 함수 변경 범위, 기존 assertion 보존, 구문·정적 검사를 저장했다. `before/`는 이번 수정 직전 파일의 증거 사본이며 Git 원복을 수행한 것이 아니다.

실제 Maker Refresh/Build/Play, 전 게임 통합 회귀, 장기 밸런스/대규모 분석 부하는 실행하지 않았다. 이번 결과를 해당 검증의 대체 근거로 사용하지 않는다.
