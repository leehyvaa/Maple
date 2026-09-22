# 최근 1주 코드리뷰 — 분석 조회 필터 수정

검토 기준: 2026-09-15 KST 이후 커밋 132개(merge 포함)의 변경 영역을 분류하고 전투·탐험·스킬·성장·은퇴/교관·시설·상점/이적시장·분석 조회의 주요 경로를 검토했다. 모든 변경 행이나 모든 기능을 실행 검증한 것은 아니다.

시작/최종 HEAD: `a9fa163662c89cf66ca292af39dfde6b4633a6c0`, branch `feature/post-ui4-followup`.

## 확정하여 수정한 문제

### 1. 기간과 재화 필터를 집계 대상에 일관되게 적용하지 않음

- 도입 커밋: `8586f35c`의 로컬 분석 구현. 기존 카탈로그는 해당 지표에 기간 필터를 허용하지만 계산부가 전체 테이블을 읽었다.
- 영향: 개요의 신규 수, 성장 XP/에너지, 경제, 기술 품질의 요청 집계, 계정 스냅샷에 선택 기간 밖 자료가 포함됐다. 경제 상세 검산/이전 내역에는 선택하지 않은 재화의 거래까지 나타났다. 같은 필터를 사용하는 화면·CSV·HTML 보고서 모두 영향을 받는 계산 경계다.
- 재현: 시각 99/100/150/200에 각각 XP·gold 10/20/30/40을 기록하고 `[100,200)`을 조회하면 50이어야 하지만 100으로 집계됐다. 계정 행도 2개가 아니라 4개, 성공 서버 요청은 1개가 아니라 3개였다.
- 수정: `analytics_metrics.py:46-54`의 내부 SQL 조건을 사용해 시작 포함/종료 제외로 모집단을 선택한다. 성장/에너지와 요청은 사건 시각, 경제는 거래 시각, 계정은 관측 시각을 사용한다. 한쪽 경계만 지정한 경우도 적용하고 시각 미상 자료를 선택 기간에 임의 배치하지 않는다. 무필터 조회에서는 기존 전체 모집단을 유지한다.
- 경제: `analytics_metrics.py:291-303`에서 기간·재화를 만족하는 거래를 먼저 고르고 동일 scope/transaction/resource의 모든 입출금 항목을 연결한다. 합계·검산·이전 내역이 같은 선택 집합을 사용하며 거래 내부 항목을 시각으로 잘라 잔액 대조를 훼손하지 않는다.
- 기존 저장 누계의 기간 직전 기준점과 세대 전환 계산은 변경하지 않았다.

### 2. 날짜 설정 후 컬렉션·데이터 관리 탭 조회가 거절됨

- 원인: `app.js`의 공통 `filters()`가 기간을 지원하지 않는 지표에도 날짜 키를 보냈다. 서버는 정상적으로 `FILTER_UNSUPPORTED`를 반환했다.
- 수정: `app.js:26-34`에서 컬렉션·데이터 관리·활동창의 날짜 키 전송을 제외한다. 컬렉션 검색 조건과 다른 탭으로 돌아갔을 때 원래 날짜 입력은 유지한다. 서버의 필터 허용 목록은 완화하지 않았다.
- 검증: 실제 `app.js`를 Node VM에서 실행하여 탭별 전송값과 KST 날짜 경계를 확인하고, 서버가 미지원 필터를 계속 거절하는지도 확인했다. 실제 브라우저 렌더링 검증은 아니다.

## 수정 범위

| 파일 | 이번 변경 |
|---|---|
| `tools/msw/liveops/analytics_metrics.py` | 기간·재화 선택 조건을 실제 조회와 상세 집계에 적용 |
| `tools/msw/liveops/app.js` | 미지원 탭에 날짜 키를 보내지 않음 |
| `tools/msw/liveops/tests/test_analytics_query_regression.py` | 독립 기대값을 사용하는 신규 회귀 12개 |
| `tools/msw/liveops/verify_analytics.py` | 기존 importer 검사를 유지하면서 신규 회귀를 핵심 실행 목록에 추가 |
| `tools/msw/liveops/README.md` | 기간 경계·경제 거래 단위·미지원 탭 계약 설명 |

기존 기획·설계의 필터 계약에 구현을 맞춘 수정이다. 게임 밸런스·보상 규칙·데이터 스키마·수집 이벤트를 변경하지 않아 GDD/상태표/데이터 편집 문서 수정은 필요하지 않았다. 기존 dirty Architecture 문서·우편·운영 UI·분석 가져오기·시뮬레이터와 테스트 이동 작업은 그대로 보존했다.

## 실행 결과

| 명령 | 결과 |
|---|---|
| 수정 전 `python -B tools/msw/liveops/tests/test_analytics_query_regression.py -v` | 12개 중 10개 테스트 실패, 2개 통과; 하위 검사 포함 실패 항목 17개, exit 1 |
| 수정 후 같은 명령 | 12/12 PASS, exit 0 |
| `python -B tools/msw/liveops/verify_analytics.py --suite core` | 기존 38개 + 신규 12개 = 50/50 PASS, exit 0 |
| `python tools/msw/tests/ui/passive_presentation_regression.py` | 6/6 PASS, 읽기 전용 분담 실행 |
| `python tools/msw/tests/exploration/monster_skill_regression.py` | 20/20 PASS, 읽기 전용 분담 실행 |
| `python tools/msw/tests/exploration/combat_evolution_deadline_regression.py` | 8/8 PASS, 읽기 전용 분담 실행 |
| `python tools/msw/tests/lifecycle/retirement_claim_retry_regression.py` | 8/8 PASS, 읽기 전용 분담 실행 |
| `python tools/msw/tests/lifecycle/facility_upgrade_retry_regression.py` | 8/8 PASS, 읽기 전용 분담 실행 |
| `python tools/msw/tests/lifecycle/retirement_auto_occupancy_regression.py` | 5/5 PASS, 읽기 전용 분담 실행 |
| `python tools/msw/tests/economy/market_pricing_regression.py` | 3/3 PASS, 읽기 전용 분담 실행 |
| `python tools/msw/tests/economy/first_escape_objective_regression.py` | 현재 기존 dirty 테스트 기준 9/9 PASS, 읽기 전용 분담 실행 |
| `git diff --check` | exit 0, 공백 오류 없음 |

중복 실행을 제외한 관련 회귀는 총 117개 통과다. 전체 프로젝트 회귀를 모두 통과했다는 의미는 아니다. 전투·탐험과 성장·경제 분담 조사에서는 이번 범위의 신규 확정 결함이 없었다. 수정된 제품 2개 파일의 독립 읽기 전용 diff 검토도 추가 명백한 오류 0건이었다.

신규 검사는 시작/종료 경계, 한쪽 기간, 빈 결과, 시각 미상/0, 무필터 합계 보존, 조회 전후 논리 지문 불변, 거래 내부 항목 보존, 선택하지 않은 재화 배제, 페이지와 전체 CSV의 동일 모집단, 탭별 필터를 검증한다. 기존 핵심 검사에는 패키지·가명화·레거시 가져오기·재시도·저장 누계 기준점 검사가 포함된다.

## 증거와 Git 보존

- `baseline.json`: 수정 전 HEAD/index/status와 기존 파일 SHA-256.
- `analytics_metrics.py.before`, `app.js.before`, `verify_analytics.py.before`: 이번 수정 전 워킹트리 원본.
- `before-tests.json`, `after-tests.json`: 신규 회귀의 정확한 명령·stdout/stderr·exit.
- `core-verification.json`: 핵심 50개 명령·stdout/stderr·exit와 실행 전후 분석 소스 해시/HEAD 동일성.
- `verify_worktree.py`, `final-state.json`: 기존 파일 해시 대조, 최종 status/diff/index/HEAD. 이번 변경 파일 외 기존 파일의 변경은 없었고 HEAD와 index도 동일했다.

본 세션과 분담 작업은 commit/add/reset/revert/checkout/stash를 실행하지 않았다. 이번 변경은 미커밋 상태다. 테스트는 합성 입력·임시 SQLite·기존 로컬 호스트 하네스를 사용했다. 실제 게임/Maker, 운영 HTTPS/Discord, 실계정 DB, 전체 회귀, 장기 시뮬레이션·대용량 성능은 실행하지 않았다.
