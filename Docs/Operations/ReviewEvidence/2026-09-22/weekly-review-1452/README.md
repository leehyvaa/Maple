# 최근 1주 코드리뷰 — 2026-09-22 14:52 KST

## 범위와 결과

- 대상: `C:\DungeonExplorers`, `feature/post-ui4-followup`, HEAD `c782783d6884de68f7d28fa88c455de5597dda92`.
- 이력 범위: 2026-09-15 14:52:41 KST 이후 비병합 커밋 123개. 이력에서 주요 실행 경로를 선정한 검토이며 모든 변경 라인·플랫폼 동작을 전수 검증했다는 뜻은 아니다.
- 검토: 전술/변이의 기존 수정·계약, 전투/리플레이 timer·lifecycle·버전 연결, 수집/반출, 분석 자료 정합성. 이미 해결된 주간 검토 사항은 이번 신규 수정·테스트 실적으로 재사용하지 않았다.
- 이번 실행 코드 수정: 분석 자료 식별 정보 오류 1건, 반출 전 원천 전체 목록 적재 1건. 별도로 기존 리플레이 테스트의 실제 진단 클래스 연결 누락을 보완했다.
- 게임 제품 `.mlua`·`.codeblock`, CSV, 밸런스 시뮬레이터, 운영 UI, 고객지원 제품 파일은 수정하지 않았다. gameplay 검토 범위의 신규 확정 제품 결함은 0건이다.

## 1. 분석 자료 ID 충돌과 완성 전 지문 저장

대상: `tools/msw/liveops/analytics_store.py`의 `mark_ready`, `Importer.finish`.

원래 `Importer.finish`는 아직 존재하지 않는 metadata `logical_fingerprint`를 빈 문자열로 대체하고, 파일명·수용 건수와 함께 ID를 만들었다. 같은 파일명·건수라면 실제 사용자·관측 기준시각·profile이 달라도 같은 package ID가 되었다. 이 ID는 현재 manifest, 조회 응답, HTML 보고서에 실제로 표시된다. 현재 사용되지 않는 커서 helper나 없는 캐시의 오염을 실행 영향으로 주장하지 않는다.

또한 `mark_ready` 뒤에 가져오기 품질 행을 삽입해 저장된 논리 지문이 최종 SQLite 내용과 일치하지 않았다. 원래 계획서 §11.4와 §12.1의 자료/분석 조건 식별, §6.4의 완성 데이터 검증 계약을 근거로 수정했다.

수정은 모든 품질 행을 먼저 기록한 뒤 한 번 계산한 최종 지문과 schema/adapter/metric 버전, profile/식별 정책, 고정 as_of로 ID를 만드는 것이다. 파일명·벽시계 완료시각은 제외한다. 명시적 package ID를 주는 기존 함수 호출 형식은 유지한다. 기존 분석 파일의 metadata를 자동 변경하지 않는다.

신규 `test_analytics_dataset_identity_regression.py`는 다른 자료/같은 건수, as_of에 따른 실제 리텐션 결과 변화, profile 분리, 다른 파일명/완료시각 재생성, 최종 품질 지문, 실제 Viewer/HTML·ZIP 왕복, 원본·기존 정상 파일 보존을 검사한다.

- RED: 10개 중 8 FAIL, 2 PASS, 1.838초, exit 1, 소유 세션 `41500`.
- GREEN: 같은 10개 모두 PASS, 2.083초, exit 0, 세션 `22416`.
- RED 원문은 소유 세션의 retained output을 회수한 텍스트다. LF로 저장했으며 원시 바이트 사본이라고 주장하지 않는다. 최초 직접 실행의 별도 시작/종료 timestamp는 없다. `identity-red.json`에 한계를 명시했다.
- `identity-green.log/json`에는 실제 stdout/stderr 병합 바이트, 명령, 시각, exit, 검사 수, 시작 source hash와 실행 중 변경 여부가 있다.

## 2. 전체 반출 전 메모리 적재

대상: `tools/msw/liveops/analytics_export.py:75`.

기존 `_documents_from_archive`와 `import_documents`는 이미 순회형 경계를 제공하지만, 호출 사이의 `list(...)`가 선택된 수집 원천 전체를 Python 객체로 먼저 적재했다. 원래 계획서 §6.4의 순차 변환 계약과 맞지 않는 대용량 경로였다. 기존 generator를 그대로 전달하는 1행만 수정했다.

신규 `test_analytics_export_streaming_regression.py`는 실제 importer partial DB 생성 후 원천 3개가 순회되는지, 최종 raw 행 3개·수집 원본·정상 ZIP이 보존되는지, 중간 순회 실패가 기존 검증된 ZIP을 교체하지 않는지 검사한다. 실제 importer를 무조건 성공하는 stub으로 바꾸지 않았다.

- RED: 2개 중 1 FAIL, 1 PASS, 0.587초, exit 1, 세션 `38934`.
- GREEN: 같은 2개 모두 PASS, 1.088초, exit 0, 세션 `58704`.
- 대규모 OOM이나 RSS를 측정하지 않았다. ZIP 해시/검증 등 다른 단계까지 상수 메모리가 되었다는 주장은 하지 않는다.
- 별도 before-copy 요청은 도구의 보안 상태 판단에서 실행 전 차단되었다. 우회 복사하지 않았으며 clean HEAD의 git blob `7814f3122ef7cac770160819b5efeabe3f08d0c3`와 시작 SHA-256을 전후 근거로 사용했다. 상세는 `worker2/summary.json`.

## 3. 리플레이 회귀 fixture 의존성 누락

대상: `tools/msw/tests/ui/live_auto_replay_ui_regression.py`만 수정.

현재 `LiveAutoExplorationUILogic:Send`는 실제 `_SupportDiagnosticLogic:BeginRequest`를 호출한다. 실제 클래스와 카탈로그 등록은 존재하지만 이전 테스트 fixture가 해당 클래스를 로드하지 않아 intended assertions 전에 nil 접근으로 중단되었다. 실제 `SupportInquiryPolicyLogic`, `SupportDiagnosticLogic`을 기존 native source harness로 로드했다. 제품이나 공용 harness를 바꾸지 않았고 기존 10개 검사 조건도 변경하지 않았다.

추가 1개 검사는 실제 진단 레코드의 action/status/subject/request ID와 `captureFailed` 부재까지 검사한다.

- RED: 기존 10개 중 6 PASS, 4 ERROR, 19.003초, exit 1.
- GREEN: 기존 10개와 신규 1개, 11 PASS, 22.200초, exit 0.
- 실제 게임 제품 결함으로 계산하지 않는다. 원본 fixture와 hash, RED/GREEN 출력, 정확 명령은 `worker1/`에 있다.

## 최종 관련 검증

모든 아래 명령은 별도 표기가 없으면 `C:\DungeonExplorers`에서 실행했다.

| 명령 | 최종 검사 | unittest 시간 | exit |
|---|---:|---:|---:|
| `python -B tools/msw/liveops/verify_analytics.py --suite core` | 165 PASS | 35.355초 | 0 |
| `python -B tools/msw/tests/exploration/combat_intro_presentation_regression.py` | 5 PASS | 9.602초 | 0 |
| `python -B tools/msw/tests/exploration/combat_evolution_deadline_regression.py` | 8 PASS | 20.430초 | 0 |
| `python -B tools/msw/tests/ui/live_auto_replay_ui_regression.py` | 11 PASS | 22.200초 | 0 |

최종 서로 다른 검사는 **189개 PASS**다. 신규 identity/streaming 12개 및 worker2의 기존 48개는 core에 포함되므로 중복 합산하지 않는다. 별도 집중 실행·RED 실행·재실행 횟수를 테스트 종류 수로 부풀리지 않는다.

통합 첫 실행(`64173`)에서는 165개 중 164 PASS/1 ERROR였다. `ViewerRegressionTests.test_file_upload_keeps_capability_and_batch_validation`의 비인증 요청에서 Windows `ConnectionAbortedError [WinError 10053]`가 발생했다. 동일 source hash 상태에서 해당 검사만 재실행해 1 PASS/0.627초/exit 0(`13882`)를 확인하고, core를 한 번 더 실행해 165 PASS(`56397`)를 확인했다. 원인을 단정하지 않으며 최초 실패 로그를 보존한다. 두 core 실행 모두 기존 테스트의 unclosed socket `ResourceWarning`이 남아 있으므로 무경고 검증이라고 표현하지 않는다.

통합 실행은 `run_validation.py`가 실제 명령을 한 번만 실행·기록한다. `analytics-core-final.*`, `viewer-auth-recheck.*`, `analytics-core-recheck.*`를 참조한다. 마지막 core 실행 중 관련 source 변경은 없었다.

worker2의 최초 48개 출력은 PowerShell이 stderr에 NativeCommandError 형식을 덧붙인 로그이므로 원시 바이트 출력이라고 주장하지 않는다. 최종 core 로그는 subprocess의 stdout/stderr 병합 바이트를 직접 저장했다.

## 변경 분리와 Git 상태

- 증거를 제외한 이번 변경 파일은 7개: 실행 Python 2개, 신규 분석 회귀 2개, 기존 UI 회귀 1개, 핵심 검사 등록/사용 안내 2개.
- `review-only.diff`는 기존 dirty 사본 또는 clean HEAD와 비교한 이번 변경만 담는다. 기존 경제 importer 수정을 이번 성과로 포함하지 않는다.
- `final-audit.json`: importer에서 바뀐 함수는 `mark_ready`, `finish`뿐이며 이전 `_gross`/`_journal` 등 나머지 함수의 AST는 보존됐다. 다른 추적된 검토 영역 파일 변화는 0건이다.
- 시작부터 존재한 밸런스 작업 중 일부 수정/임시 파일 삭제가 검토 중 관측됐다. 이번 작업은 해당 파일을 쓰거나 복원하지 않았다. 해당 차이는 final audit에서 별도로 구분했다.
- 최종 HEAD는 시작과 동일하다. staged diff는 계속 비어 있다. 커밋·stage·reset·checkout·stash하지 않았다.
- `git diff --check`는 이번 변경 경로에서 exit 0이다.

## 검증 한계

공식 MSW Skill/Maker 도구를 이 세션에서 사용할 수 없어 Maker 실행·게시 월드 검증은 하지 않았다. native source 기반 host 회귀는 실제 Maker 렌더링/네트워크 검증과 구분한다. 운영 HTTPS, 실제 계정/수집 DB, Discord 발송, 대규모 메모리 성능 측정, 전체 저장소 회귀는 실행하지 않았다. 기존에 잘 동작하거나 의도적 정책 변경으로 확인된 부분을 되돌리는 수정은 하지 않았다.
