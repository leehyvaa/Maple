> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GameDesignDocument.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 2026-09-07 병합 충돌 해결

- 대상: HEAD `f76bb05f` + `origin/develop` / MERGE_HEAD `ac57aeb4`.
- 우선순위: 일반 UI는 HEAD, 배치 전투 시스템 및 전투 보드는 친구 브랜치. 정규 소대 1개 정책 유지.

## 병합 결정

- `ExpeditionDispatchLifecycleSupportLogic`: 소대 2·3 및 해당 편성 버튼을 숨기고, 현재 수동 원정 소대만 원정 종료 버튼 노출. 기존 편성 버튼과 같은 자리를 상태에 따라 교대로 사용하여 HEAD의 카드 크기·배치를 보존.
- 출정의 기존 긴급 탈출 표기를 **원정 종료**로 변경. 이 버튼의 기존 서버 명령도 `ABANDON_RUN`이었으며, 탐험 화면의 원정 포기와 동일한 명령·확인 안내를 유지한다. `EMERGENCY_ESCAPE`(보상 일부 보전)로 바꾸지 않는다. 활성 원정은 포기 → ClaimResult → 출정 재조회; FINISHED_UNCLAIMED는 기존 결과만 수령한다.
- `HeadquartersUIViewBindingLogic`: 실제 바인딩 73개로 로그 정정.
- `RewardSummaryUIViewBindingLogic`: HEAD 메소·동전 연출 8개와 RewardWindow 바인딩 모두 보존, 총 16개.
- `ExpeditionDispatchUI.ui`: HEAD의 기존 엔티티·컴포넌트 설정 보존, 종료 버튼·확인창 추가. 빌더의 버튼 이름과 좌표도 일치시킴.
- `ExpeditionPresentationUI.ui`: 전투 BattlePanel 영역은 친구 버전, 그 밖의 기존 UI는 HEAD 버전. 친구의 배치 보드 33칸과 관련 엔티티 유지. 동적 편성 Window와 중복되는 구형 고정 카드/확인·취소 버튼 20개 제거. 자동 병합된 mlua의 확인·취소 UUID를 현재 Window/ActionBar 버튼으로 재바인딩. 최종 엔티티 258개.
- 친구의 전투 격자·이동·공격·재생기 및 RequestPlacement 연동을 보존. 병합 전 HEAD에 있던 장비 명중률·속성 공격력 반영도 함께 유지.
- 문서: 부록 10의 원정 포기 절, 부록 16의 출정 화면 설명 최신화.

## 검증

- UIBuilder write의 엄격 검사 통과. 기존 레이아웃 경고는 남아 있으며 화면 전체 시각 검증은 수행하지 않음.
- Maker refresh → build → play → normal logs → stop 수행. 최종 build 607건 중 Error 0.
- `audit_self_call_resolution.cjs`: 512개 스크립트 PASS. 변경한 UI 바인딩 UUID 검사 PASS, 배치 셀 33개 확인.
- Navigate OPEN_DUNGEON_EXPEDITION 완료 및 MODAL/DUNGEON_EXPEDITION 소유권 확인. 실제 로드 상태에서 소대 2·3 숨김, 원정 종료 문구 확인.
- 클라이언트 임시 snapshot으로 원정 종료 버튼 노출·편성 버튼 숨김, 확인 안내, 취소 후 상태 복구 확인. 원래 snapshot 복원.
- 존재하지 않는 테스트 runId로 실제 원정 종료 요청 → 서버 거절 → snapshot 재조회 → IDLE/빈 원정 상태 및 편성 버튼 복구 확인. 실제 진행 중인 원정을 종료하거나 보상을 지급하는 테스트는 하지 않음.
- Navigate OPEN_SQUAD_FORMATION 완료 뒤 현재 Window/ActionBar의 확인·취소 바인딩 확인. HOME 복귀 완료.
- 실제 런타임에서 메소 연출·RewardWindow·배치 버튼 참조 유효성 확인.
- `CombatFixtureLogic:RunPlacementRegression()`: MIXED_ATTRIBUTES 및 TEMP_REDUCTION 각각 PASS, deterministic=true, moves=5, attacks=8. 시나리오당 동일 입력 두 번 실행. 전체 검사가 오래 걸려 BOSS 시작 후 중단했으며 나머지 4개와 전체 TEST_SUMMARY는 미검증.
- `git diff --check` 통과. 충돌 표식 제거 및 Git 미해결 인덱스 해소 확인.

증거 로그: `DE-MERGE END_CONFIRM_PASS`, `END_CANCEL_PASS`, `END_FAILURE_RECOVERY_PASS`, `CURRENT_SQUAD_UI_PASS`, `DE-PLACEMENT TEST_RESULT ... pass=true`.
