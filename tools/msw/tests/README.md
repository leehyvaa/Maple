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

- 재사용 입력: tools/msw/fixtures/
- 재사용 조사 도구: tools/msw/probes/
- 반복 실행 로그·임시 소스·중간 결과: 프로젝트 밖 시스템 임시 폴더
- 선별 근거: [ReviewEvidence 보관 기준](../../../Docs/Operations/ReviewEvidence/README.md)
- 호스트 포트는 Maker 타입·렌더·실제 DB 검증을 대신하지 않는다. 운영 데이터에는 테스트를 실행하지 않는다.
