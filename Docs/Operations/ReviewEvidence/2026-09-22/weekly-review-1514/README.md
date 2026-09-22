# 최근 1주 코드리뷰 — 2026-09-22

## 범위

시작 브랜치 `feature/post-ui4-followup`, 시작 HEAD `c782783d6884de68f7d28fa88c455de5597dda92`. `2026-09-15T00:00:00+09:00` 이후 이력 136개를 대상으로 변경 영역을 분류하고 성장·보상·고유스킬·우편·시장·운영/문의 및 분석기의 주요 호출사슬을 검토했다. 136개 커밋의 모든 코드를 전수 검증했다는 뜻은 아니다. 작업 중인 `tools/msw/balance/**`는 수정하지 않았다.

사용자 요청에 따라 실제 영향을 확인한 결함만 수정했다. 게임의 의도된 정책이나 이미 반영된 수정은 되돌리지 않았으며, 코드 스타일·추측성 방어·설계 확대를 목적으로 한 변경은 없다.

## 확정 및 수정: 로컬 분석기 새로고침 후 인증 소실 (P2)

도입 커밋 `8586f35c`, 변경 파일 `tools/msw/liveops/app.js:9`.

최초 진입 시 URL fragment에서 로컬 capability를 읽고 바로 `history.replaceState`로 제거하지만, capability를 페이지의 JS 변수에만 보관했다. 새로고침으로 JS 컨텍스트가 새로 생성되면 URL에는 이미 fragment가 없으므로 인증 헤더가 비어 실제 HTTP `/api/query`가 403으로 거절됐다. 따라서 평범한 새로고침 이후 기존 자료 조회와 보고서 생성을 이어갈 수 없었다.

8행 추가로 같은 탭의 `sessionStorage`에서 인증값을 복구하고, 새 실행 URL의 값이 이전 저장값보다 우선하도록 했다. URL 기록 제거와 서버 capability/Host/Origin 검사는 그대로다. 저장소가 없거나 접근이 거절되더라도 최초 fragment 인증은 유지한다. 영구 localStorage·쿠키·query 문자열에 인증값을 저장하지 않는다.

### 이번 변경 파일

- `tools/msw/liveops/app.js`: 재조회 인증 보존 8행.
- `tools/msw/liveops/tests/test_analytics_viewer_session_regression.py`: 실제 app.js 재초기화와 로컬 HTTP를 연결한 신규 회귀 7개.
- `tools/msw/liveops/verify_analytics.py`: 기존 검사 목록을 유지하고 신규 검사 1개 모듈 등록.
- `tools/msw/liveops/README.md`: 실제 인증 유지 동작·저장소 차단 시 한계와 회귀 범위 설명 추가.

이외에는 이 폴더의 검토 증거만 작성했다. 기존 README/검증 진입점의 미커밋 내용은 `before/`에 먼저 보관했고 원래 내용을 제거하지 않았다. 회수·복원·보상·게임 저장 스키마 및 CSV는 변경하지 않았다. 대응 문서 영향은 분석기 README에 한정되며 정본 계획의 인증 계약을 바꾸지 않았다.

## 검증

| 실행 | 결과 | unittest 시간 | 세션 |
|---|---|---:|---:|
| 신규 viewer-session, 수정 전 | 7개 중 2 FAIL / 5 PASS, exit 1 | 5.241초 | 81160 |
| 신규 viewer-session, 수정 후 | 7 PASS, exit 0 | 5.123초 | 99392 |
| 기존 viewer regression | 10 PASS, exit 0 | 6.812초 | 99392 |
| 기존 query regression | 12 PASS, exit 0 | 1.325초 | 99392 |
| 기존 remote regression | 13 PASS, exit 0 | 5.742초 | 99392 |
| `python -B tools/msw/liveops/verify_analytics.py --suite core` | 172 PASS, exit 0 | 44.740초 | 78646 |
| 성장·보상 집중 회귀 6개 명령 | 75 PASS, 각 exit 0 | 아래 원출력 참조 | 67395 |
| `python tools/msw/tests/storage/support_inquiry_regression.py` | 24 PASS, exit 0 | 55.934초 | 35552 |
| 개인 우편 ACK 별도 검토 실행 | 42 PASS, exit 0 (중복 계수 제외) | 113.995초 | 39681 |
| `python tools/msw/tests/storage/operator_operation_inbox_regression.py` | standalone 1개 진입점 PASS, exit 0 | wall 3.573초 | 59042 |

연관 42개는 core 172개에 포함되므로 합산해 고유 검사 수를 부풀리지 않는다. 성장·보상 75개는 첫 탈출 선택 보상 9, 개인 우편 ACK 42, 시장 가격 3, 은퇴 재시도 8, 고유스킬 선택/전승 8, 상세 화면 부모 5다. 명령과 원출력은 `worker1/summary.json`, `worker1/validation.log`에 있다.

worker-2의 명령/세션/exit와 원출력은 `worker2/summary.json` 및 대응 `.out`에 있다. 두 worker가 같은 개인 우편 ACK 42개를 실행했으므로 고유 검사 합계에 한 번만 넣었다. 최종 근거는 **중복 제외 unittest 271개 PASS + standalone 운영 회귀 스크립트 1개 PASS**다. 운영 standalone의 내부 assertion 개수를 임의로 test 수로 환산하지 않는다. 초기 multi-call 검증 호출 중 orchestration timeout으로 세션 식별자와 결과를 회수하지 못한 부분은 성공 근거·검사 수치에서 제외했다. 귀속 가능한 위 세션만 인수했다.

수정 전 두 실패는 fragment 제거 뒤 재조회와 새 실행 인증값으로 재진입한 뒤 재조회에서 실제 서버 인증이 거절된 결과다. 실패 로그를 삭제하거나 기대값을 낮추지 않았다. 수정 후 비인증/만료값 거절도 유지한다. Node VM의 DOM·history·탭 저장소는 명시적 호스트 포트이며, query/report는 실제 production handler와 importer-created 임시 SQLite를 통과한다.

core 실행에는 `ResourceWarning: unclosed socket` 경고 1건이 남아 있다. 실패는 없지만 무경고 검증으로 표현하지 않는다. Playwright 모듈을 찾지 못했고 실제 브라우저 렌더링 및 Maker 런타임 검증은 하지 않았다. 운영 계정·외부 Discord·게시 서버를 사용하지 않았다.

## 독립검토 및 제외 후보

worker-1이 이번 app.js 8행·신규 시험·수정 전 사본·정본 계획 §14.1을 읽기 전용으로 대조했다. 추가 명백 결함은 0건이며 별도 재실행으로 중복 계수하지 않는다.

운영 복원의 resetEpoch 검증 부재는 실제 제품에서 epoch를 변경하는 도달 가능한 경로를 확인하지 못했으므로 실사용 확정 결함에서 제외했다. Testing fixture의 임의 epoch 변경을 실제 게임 사고 재현으로 주장하지 않는다. 상세는 `independent-review.md`에 있다.

## 원본 및 변경 보존

`baseline.json`, `baseline.diff`, `baseline-index.diff`에 시작 상태를 보관했다. `our-changes.diff`는 Git HEAD 기준 전체 변경이 아니라 이번 검토 시작 사본과 수정 후 파일을 비교하므로 이전 미커밋 작업과 이번 수정을 구분한다.

세션 63448의 해시 대조에서 이번에 추가 수정한 README/verify_analytics 두 파일을 제외한 기존 dirty 19개는 시작 SHA-256과 같았다. 이번 파일에 대한 `git diff --check`도 exit 0이었다. 전체 기존 dirty 21개를 무조건 변경 없었다고 표현하지 않는다.

최종 확인 세션 86139에서 이번 네 파일은 외부 커밋 `f9c3fd51`의 내용과 차이가 없었고 `git diff --check`, `node --check tools/msw/liveops/app.js`가 통과했다. 관찰된 HEAD 전체 값은 `ab859aba8763bec4d22da5f1efc13339487d83ad`다. 마지막에 작성한 보고서/외부 Git 활동 기록/독립검토 및 worker2 증거는 별도 미커밋 증거이며 제품 코드를 다시 변경하지 않았다.

## 공유 저장소의 외부 Git 작업

**이 검토의 prime은 commit/stage/reset/clean/unstage를 실행하지 않았다.** 그런데 검토 도중 외부 작업이 Git 이력을 변경했다. `2026-09-22T15:25:04+09:00`의 `f9c3fd51`에 이번 수정 네 파일까지 포함됐고, 뒤이어 밸런스/증거 커밋을 거쳐 관찰된 HEAD는 `ab859aba`였다. 출처 프로세스의 신원은 확인하지 않았다. 외부 커밋을 되돌리거나 인덱스를 변경하지 않았다.

worker-1과 worker-2도 각각 git write 명령 0을 보고했다.

따라서 이 수정이 여전히 미커밋 상태라거나 HEAD가 시작 때와 같다고 보고할 수 없다. 중간 관찰은 `final-scope-check.json`, 후속 확인은 `external-git-activity.json`에 분리했다.
