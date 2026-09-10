> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GameDesignDocument.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 게임 초기화 시각 통일 — 2026-09-10

## 적용 정책

- 일일: 한국 04:00 = UTC 19:00. 예: 한국 9월 11일 게임일은 UTC 9월 10일 19:00부터 시작한다.
- 주간: 월요일 한국 04:00 = 일요일 UTC 19:00.
- `UtcSchedulePolicyLogic`이 일일·주간 경계와 게임일 번호를 소유한다. 임무·리그, 월정액·출석, 시장이 직접 사용하고 연맹·탐험 주간 시드는 기존 `CalendarRuleCatalogLogic` 호환 API로 위임한다. 연맹 활동 기록의 일일 갱신도 같은 경계를 따른다.
- 월정액은 유효 기간 중 접속한 게임일에 차원결정 2개, 하루 한 번만 지급한다. 미접속일은 적립하지 않는다. 월정액과 출석의 서버 타이머가 60초마다 메모리의 지급/집계 표식을 확인하며, 이미 처리한 날에는 저장하지 않는다. 출석은 기존 로그인 fact/outbox 원자 저장 경로를 재사용한다.
- 기존 MSW epoch 날짜·주 번호를 보존한다. Unix epoch로 번호 자체를 바꾸어 월정액 수령이 장기간 차단되는 일을 방지한다. 기존 UTC 자정 수령 시각은 다음 새 경계까지 인정하고, 리그 충전 횟수도 그때까지 유지한다.
- 이벤트의 절대 UTC 일정, 월정액 30일 만료, 에너지 회복 간격, 사용자 경매 지속 시간은 그대로다.

## 검증

Maker `refresh → logs(build) → play → execute_script → logs(normal)`을 실행했다. 빌드 Error 0. 서버 fixture `tools/msw/fixtures/game_reset_schedule_checks.lua`는 실제 시간 정책·월정액·리그 메서드에 경계 직전/정각과 기존 저장 표식을 전달한다.

최종 서버 로그: `2026-09-10T06:01:34` — `DE-RESET ALL_PASS`. 바로 앞에 `TEST_MARKET_BOUNDARY_PASS`, `TEST_ONLINE_CHECK_PASS timerRegistered=true sameDayDuplicate=false`를 확인했다.

- 일일 03:59:59.999/04:00 및 주간 월요일 경계, Unix/MSW epoch 대응.
- 월정액 기존 수령 기록 유지, 정각 2개 지급, 중복 방지, 5일 공백 후에도 2개만 지급.
- 리그 기존 무료 지급 및 충전 3회 기록 유지, 새 경계에서 5장/충전 0회.
- 시장 기존 날짜의 중복 생성 차단과 새 날짜 번호·만료 시각 단위.
- 실제 접속 계정의 출석 타이머 등록 및 동일 게임일 재확인 시 출석 횟수 유지.
- 기존 `monthly_pass_server_checks.lua`: 구매 영수증·갱신·메소 배율 통과.
- 기존 `expedition_level_energy_checks.lua`: 30→130, 초과분 보존, 자연회복 및 환급 통과.
- `audit_phase10_data.cjs`, `audit_worldshop_entitlement_adapter.cjs`, `audit_security_hardening.cjs`, `git diff --check` 통과.

한계: 실제 새벽 04:00까지 접속을 유지하는 장시간 시험 및 저장 실패 주입은 수행하지 않았다. 시장 5명 전체 생성 probe는 완료 로그를 확보하지 못했으므로 통과로 판정하지 않았으며, 최종 fixture는 변경한 날짜·만료 경계 계약에 한정한다. 계정 초기화·실결제·공유 시장 저장은 수행하지 않았다.

## 함께 갱신한 문서

GameDesignDocument, Architecture_Guide, StateMachine_Matrix, 부록 01/02/11/12, Data/Catalogs/DATA_EDIT_HERE 및 LocaleLiveServiceData의 임무 초기화 안내. 같은 작업 폴더의 로딩 화면 변경은 이 작업 범위에 포함하지 않는다. `feature/expedition-level-energy`에서 작업하며 ui 브랜치 머지는 별도 지시까지 보류한다.
