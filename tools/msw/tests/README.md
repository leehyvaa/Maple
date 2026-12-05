# MSW 검사 실행 안내

검사는 변경한 범위를 명시해서 실행한다. 인자 없는 실행은 안내만 출력하며 테스트·감사를 시작하지 않는다. 문서·캐시·연구 산출물 정리에는 회귀 실행을 요구하지 않는다. 사용자가 실행하지 말라고 한 세션에서는 실행하지 않고 그 사실을 남긴다.

## 실행 범위

| 선택 | 용도 |
|---|---|
| live | 저장 호환성·영수증·권한·라이브 기능 차단·주요 정산 복구 15개 파일 |
| storage / economy / exploration / league / lifecycle / ui / combat | 변경한 기능의 회귀 |
| tooling | 생성기·검사 도구를 변경했을 때 |
| core | test_catalog.json에 등록된 핵심 분류의 넓은 호환 묶음. 일상 필수 실행이 아니다 |
| all | 전체 호스트 검사를 명시적으로 요청했을 때만 |
| maker --list | 수동 Maker 자료 목록. 이 실행기는 Maker를 구동하지 않는다 |
| resilience | 배포 게이트·메모리 장애 포트와 복원력 회귀. 이 그룹 통과만으로 전체 B3 통과를 뜻하지 않는다 |

~~~powershell
# 인자가 없으면 안내만 출력
node tools/msw/tests/run_architecture_review.cjs
# 필요할 때 선택하여 실행
node tools/msw/tests/run_architecture_review.cjs --suite live
node tools/msw/tests/run_architecture_review.cjs --suite league
node tools/msw/tests/run_architecture_review.cjs --file tools/msw/tests/ui/manual_settlement_route_regression.py
# 실행 없이 목록만 보기
node tools/msw/tests/run_architecture_review.cjs --suite live --list
# 전체 실행은 명시적으로 선택
node tools/msw/tests/run_architecture_review.cjs --suite all
~~~

Python 의존성은 tools/msw/security_test_requirements.txt를 따른다. 필요한 경우 --lua-deps <경로>를 함께 전달한다. --lua-deps만 지정해도 실행 범위를 고르지 않으면 검사를 시작하지 않는다.

## 중복 실행과 과거 결과

- 테스트별 목적·분류와 live의 파일 목록은 [test_catalog.json](test_catalog.json) 한 곳에서 관리한다. README에 개별 파일 설명과 날짜별 PASS 기록을 중복해서 누적하지 않는다.
- 새 검사는 실제 발생한 결함 또는 중요한 계약을 보호할 때 추가한다. 구현 문자열·줄 수만 복제하는 검사는 우선 통합한다. 기능별 파일 수를 맞추기 위한 추가/삭제는 하지 않는다.
- 데이터 읽기·변경·저장·재접속, 실패 원본 보존, 중복 지급 방지는 라이브 서비스 동안 유지한다. 차단된 기능에도 기존 보유분·영수증 보호가 필요하다.
- 같은 검사를 suite, 개별 실행, 종합 감사로 이어서 반복하지 않는다. 새 변경이나 실패 원인이 생긴 영향 범위만 다시 고른다.
- 성공 기록 재사용이 필요한 작업은 --file / --case Class.test_name / --state <JSON>을 사용한다. --report-only --state <JSON>은 저장된 결과만 읽는다.
- 어떤 범위를 실행했는지와 실행하지 않은 범위를 적는다. live 통과는 모든 기능·전체 출시 검증의 통과가 아니다.
- 병합으로 들어온 미완성 WIP 검사도 목적·분류를 등록한다. 등록은 PASS가 아니며, 아직 없는 구현을 요구하는 검사는 해당 전제를 미확인으로 보고한다. 선택하지 않은 검사를 skip/expected failure로 바꾸거나 전체 suite에서 숨기지 않는다. 이번 배포의 여섯 조건 밖의 WIP 미완료는 [출시 보호 기록](../../../Docs/Operations/Live_Release_Hardening.md)에 구분한다.

## 감사는 별도 선택

~~~powershell
# 인자가 없으면 실행하지 않는다
node tools/msw/audit_release.cjs
# 전체 호스트 정적 감사가 필요한 경우
node tools/msw/audit_release.cjs --code-only
# 기존 전체 프로필을 명시적으로 실행할 경우
node tools/msw/audit_release.cjs --full
# 이미 저장한 결과 표시: 자식 감사나 테스트를 실행하지 않는다
node tools/msw/gate_report.cjs <saved-report.json> [failure-filter]
~~~

종합 감사의 규칙과 실패 판정은 유지한다. 크기 예산·역할 목록·과거 이행 지표를 일상 수정마다 모두 재실행하지 않는다. 감사 결과를 확인하려고 gate_report를 열어도 새 감사가 시작되지 않는다.

## 보관

현재 배포 게이트는 `node tools/msw/live_resilience_gate.cjs --live-base 24652947a --scope six --summary <프로젝트 밖 JSON 경로>`로 실행한다. 실제 Server RPC197개(2026-10-23 영혼석·전술 장비·무한의탑·리그 1:1 대전·공방 RPC, 2026-10-26 마나 정제소 RPC 5개 반영 후)와 사용자 지정 여섯 완료 조건만 판정하며 내부 callback/표시 함수의 전수 증거는 차단 조건이 아니다. `--scan-only`는 실행 없는 조사이며 NOT_RUN을 포함하므로 배포 통과가 아니다. `--snapshot <이미 로컬에 있는 계정 사본>`은 운영 DB 접근 없이 승인된 사본을 읽는 기존 롤백 회귀에 전달된다. 이 게이트는 Maker·네트워크·운영 DB를 호출하지 않는다.

`fixtures/resilience/`의 기존77행·handler·scenario 전수 감사는 `--scope extended`로 보존한다. 현재 six 게이트도 skip·expected failure·빈 assertion을 PASS로 인정하지 않는다. 호스트 결과와 Maker의 실제 핵심 흐름·현재 라이브 왕복·같은 조건 비용을 구분하며, 필수 Maker 결과가 없으면 배포 준비 완료로 판정하지 않는다.

과거 extended B3는 `build_resilience_source_map.cjs --check`와 `check_catalog_inputs.cjs --check`를 읽기 전용 검사로 실행한다. 별칭 CSV는 동결된7개 저장 코덱의 지문·순번·이름 유일성과 비교하며 변경·삭제·재사용을 거부한다. 전체 RLS 사본 생성·fallback은 제거했으며 `--scan-only`는 제품 회귀 실행 결과를 만들지 않는다.

- 재사용 입력: tools/msw/fixtures/
- 재사용 조사 도구: tools/msw/probes/
- 반복 실행 로그·임시 소스·중간 결과: 프로젝트 밖 시스템 임시 폴더
- 선별 근거: [ReviewEvidence 보관 기준](../../../Docs/Operations/ReviewEvidence/README.md)
- 호스트 포트는 Maker 타입·렌더·실제 DB 검증을 대신하지 않는다. 운영 데이터에는 테스트를 실행하지 않는다.
