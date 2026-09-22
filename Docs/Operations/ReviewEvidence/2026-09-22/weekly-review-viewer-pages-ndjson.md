# 주간 코드 리뷰 — 분석 화면의 페이지·파일 열기

## 범위와 기준

2026-09-15 00:00 KST 이후 커밋을 대상으로 이력과 현재 작업 트리를 비교했다. 기준 HEAD는 `a9fa163662c89cf66ca292af39dfde6b4633a6c0`, 주간 이전 기준은 `6b92b8ca396dfda2e19f8cf47a29e220da0a47d0`이다. 커밋 132개와 변경 파일 목록을 확인한 뒤 전투·고유/몬스터 스킬, 성장·시설·정산 저장, 신규 분석기 사용 경로를 집중 검토했다. 변경 파일 1,973개 전부를 줄 단위로 검토했다는 뜻은 아니다.

기존 미커밋 수정과 앞선 리뷰 결과는 이번 수정으로 집계하지 않았다. 기존 변경 파일의 해시와 수정 대상 5개 파일의 원문을 `.builder-work/weekly-review-20260922-current/`에 보관했다. 커밋·스테이징·reset·checkout을 실행하지 않았다.

## 확정하고 수정한 제품 결함 2건

### 1. 계정·컬렉션 목록에서 101행 이후에 접근할 수 없음

`8586f35c`의 신규 로컬 분석기에서 서버는 `next_cursor`를 반환하지만 화면의 `render()`는 항상 커서 없는 첫 100행만 요청했다. HTML에도 다음/이전 페이지 제어가 없어, 서버에 자료가 있어도 화면에서 뒤쪽 행을 볼 수 없었다.

`tools/msw/liveops/app.js`와 `index.html`에 기존 서버 커서를 사용하는 이전·다음을 연결했다. 커서에는 조회 당시 필터를 유지하고, 조건 적용·화면 전환·파일 변경은 첫 페이지부터 시작한다. 성공 응답 이후에만 페이지 상태를 바꾸므로 실패한 다음 페이지를 다시 요청할 수 있다. 이전 조회의 늦은 성공·오류·완료 처리는 새 조회에 반영하지 않는다. CSV/HTML 전체 결과 반출은 변경하지 않았다.

### 2. 메인 자료 파일 선택창이 허용하는 NDJSON을 열 수 없음

`index.html`은 NDJSON/JSONL을 선택할 수 있게 하고 `app.js`는 파일을 `/api/dataset/open`에 전송하지만, `analytics_http.py`의 해당 경로는 단일 JSON 파서만 호출했다. 정상적인 두 문서 NDJSON도 HTTP 400 `JSON_INVALID`로 실패했다.

기존 JSON 객체·배열 처리를 먼저 유지하고 JSON 구문 오류인 비어 있지 않은 입력만 기존 `import_ndjson`으로 처리한다. 행당 2,100,000바이트 제한, 기존 8 MiB 요청 한도, 문서 검증과 권한 검사는 유지한다. 중간 행 오류나 빈 파일이 현재 분석 자료를 바꾸지 않는다. 새로운 패키지 형식이나 별도 분석 엔진은 추가하지 않았다.

## 검증

`tools/msw/liveops/tests/test_analytics_viewer_regression.py`를 추가하고 `verify_analytics.py --suite core`에 등록했다. 초기 8개 회귀는 수정 전 6 FAIL / 2 PASS(session 98587), 수정 후 8 PASS(session 62369)였다. 파일 선택 이벤트부터 조회까지의 연결과 빈 파일 보존을 추가한 최종 회귀는 10 PASS(session 50462)이다.

최종 통합 검증(session 52072):

| 명령 | 결과 |
| --- | --- |
| `python -B tools/msw/liveops/verify_analytics.py --suite core` | 86 tests PASS, exit 0; 신규 10개 포함 |
| `node --check tools/msw/liveops/app.js` | exit 0 |
| `node tools/msw/architecture_contract_regression.cjs` | scripts 615, payloadOwners 13, registeredScreens 36, supportContracts 71, failures 0 |
| `git diff --check` | exit 0 |

최종 명령·출력·소스 실행 전후 SHA-256은 `weekly-review-viewer-pages-ndjson-verification-final.json`에 기록했다. 기록한 분석기 소스 6개는 검증 전후 동일하다. 통합 회귀는 통과했으나 종료되지 않은 소켓에 대한 `ResourceWarning`도 출력되었으며 원문 로그에 보존했다.

전투·스킬 독립 검토에서 추가 확정 결함은 없었다. `monster_skill_scheduler_regression.py` 9 PASS, `unique_selection_inheritance_regression.py` 8 PASS, `inherited_bulwark_prevented_regression.py` 8 PASS, `inherited_unique_combat_regression.py` 6 PASS로 총 31 PASS였다. 해당 게임 제품 코드는 변경하지 않았다.

성장·시설·정산 독립 검토에서도 추가 확정 제품 결함은 없었다. `retirement_claim_retry_regression.py` 8 PASS, `facility_upgrade_retry_regression.py` 8 PASS, `growth_settlement_review_regression.py` 4 PASS, `settlement_support_evidence_regression.py` 5 PASS로 총 25 PASS였다. `manual_replay_retention_failure_regression.py`는 첫 테스트 통과 후 두 번째 장시간 실행을 중단했으므로 완료된 회귀 수에 포함하지 않는다.

별도로 `lifecycle_start_cost_binding_regression.py`는 주간 캐릭터 정규화 변경의 신규 카탈로그 의존성을 준비하지 않아 처음에 5개 테스트에서 6 ERROR가 발생했다. 이 한 파일의 로더에 실제 Unique/Monster/SkillDefinition/Combat 카탈로그, 실제 CSV 5개와 관련 마이그레이션·해시 메서드만 연결했다. 서버 실행환경 판정은 네이티브 `Logic:IsServer` 선언에 맞춘 호스트 포트 1개를 사용하고, 각 카탈로그는 실제 `EnsureLoaded` 성공을 검사한다. 기존 starter CSV 값·Lua 시험 시나리오·assertion을 변경하거나 카탈로그 준비 완료를 강제로 설정하지 않았다. 같은 명령 `python tools/msw/tests/lifecycle/lifecycle_start_cost_binding_regression.py` 재실행 결과 5 PASS, exit 0(session 58006)이다. 이는 시험 준비부 보완이며 게임 제품 결함 건수에 포함하지 않는다. 앞서 중단한 장기 회귀 프로세스도 종료 상태임을 확인했다.

최종 독립 재실행(session 79408)에서도 같은 5개 테스트가 통과했다. 원래 Python 함수 AST와 Lua fixture 문자열이 HEAD와 동일하고, 이전부터 존재하던 프런트엔드 필터 수정도 유지됨을 프로그램으로 확인했다. 수정 대상 밖의 시작 시점 해시 기록 56개는 변화가 없었으며 HEAD는 기준 값과 동일하고 Git index도 비어 있다. 최종 분석 테스트에서 사용한 소스 해시도 그대로다. 이 보존 검사는 `.builder-work/weekly-review-20260922-current/final-guard.json`에 기록했다.

수정된 분석기 세 제품 파일은 별도 READ ONLY 검토에서도 새 명백 결함 0건으로 확인했다. 테스트의 기대값 자체를 기존 설계의 근거로 삼지 않았다.

## 문서와 검증 한계

`tools/msw/liveops/README.md`의 자료 파일 지원 형식·용량·실패 시 보존, 이전/다음 페이지 사용법과 검증 설명을 갱신했다. 게임 GDD·상태머신·게임 CSV·게임 제품 스크립트에는 이번 분석기 수정으로 인한 변경이 없다.

HTTP 검증은 임시 SQLite와 로컬 loopback 서버에서 수행했다. 프런트엔드 검증은 실제 `app.js`의 이벤트 처리와 HTTP를 실행하지만 DOM은 Node 시험 포트다. 실제 브라우저 렌더링, Maker 플레이, 운영 계정/운영 HTTPS, 장기 대량 실행 및 저장소 전체 회귀를 검증했다는 뜻은 아니다.
