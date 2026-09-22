# 한정 독립검토 및 후보 판정

## 분석기 수정

worker-1은 `app.js`의 이번 8행과 신규 `test_analytics_viewer_session_regression.py`, 수정 전 사본 및 통합 분석기 계획 §14.1을 읽기 전용으로 대조했다. 추가 명백 결함은 0건이다. 최초 fragment 전달 후 URL 기록 제거와 `X-Analytics-Capability` 헤더 인증을 유지하며, 저장소 접근이 없거나 거절될 때 최초 진입을 막지 않는 것을 확인했다. 신규 시험은 실제 app.js를 새 Node VM 컨텍스트에서 실행하고 동일 탭 저장소 포트만 유지하며, 임시 importer-created SQLite와 실제 로컬 HTTP handler를 사용한다. 독립검토에서 테스트를 다시 실행한 것은 아니다.

## 수정하지 않은 운영 복원 후보

worker-2가 `OperatorOperationLogic.Restore/ApplyRestore`의 resetEpoch 비교 부재를 후보로 보고했다. 원 회수 receipt에 resetEpoch가 기록되고 현재 복원 경로에서 비교하지 않는다는 소스 관찰은 맞다. 최신 운영 UI/UX 계획 §8에도 해당 검증 요구가 있다.

다만 prime과 worker-2가 실제 제품의 resetEpoch 변경 경로를 한정 확인한 결과, 현재 값 생성/할당은 계정 초기화와 구형 데이터 이행의 0 설정이며, nonzero 변경은 Testing fixture에서만 확인됐다. 임의로 epoch를 변경한 합성 사례를 실제 게임에서 발생하는 결함으로 확대하지 않았다. 현재 사용자 요청의 '확실히 부족한 부분만 수정' 범위에서는 실사용 확정 결함으로 세지 않고 제품·기존 시험을 변경하지 않았다.

## 검증 한계

Node DOM/탭 저장소 포트는 실제 브라우저 엔진의 sessionStorage 구현이나 화면 렌더링 검증이 아니다. 현재 환경에서 Playwright 모듈을 찾지 못했다. 성장·보상·운영/문의의 mLua 시험도 명시적인 호스트 포트 기반이며 Maker 실행 검증으로 표현하지 않는다.

prime과 두 worker 모두 git commit/stage/reset/clean/unstage를 실행하지 않았다. 작업 도중 외부 프로세스가 이번 변경까지 커밋한 관찰은 `external-git-activity.json`에 별도로 남겼다.
