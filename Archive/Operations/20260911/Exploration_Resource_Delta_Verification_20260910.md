> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GameDesignDocument.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 탐험 보급품·기동력 증감 검증

- Maker Refresh 후 build 오류 0, 기존 경고 15.
- `Navigate(OPEN_DUNGEON_EXPEDITION)` → 기존 소대/던전/대원 선택 → `OPEN_MANUAL`의 `MODAL/MANUAL_DUNGEON` 전환 완료 로그 확인.
- 실제 `MoveToNode` 버튼 경로: 보급품 50에서 이동 비용 10 소모, `RESOURCE_DELTA_CREATE resource=SUPPLY amount=-10` 및 1.1초 후 destroy 확인.
- 동일 화면의 Render 경로에 증감 fixture를 넣고 중복 Render: `+10`, `+2`, `-2`가 각각 한 번 생성. 관측을 위해 수명만 일시적으로 5초로 늘리고, 상승 좌표·1.15 미만 scale·1 미만 alpha와 초록/빨강 FontColor를 로그로 확인. 제거 후 수명 1.1초 복원 확인.
- 서버 canonical `MOBILITY_FLAT` +2/3틱 및 +1/이번 탐험: 12틱까지 합산, 13틱에 임시 +2만 만료, 1000틱에서도 영구 +1 유지. 왕복 보급품 -10/+10도 별도 내역으로 기록.
- 실제 Run 복사본의 `AdvanceDungeonTick` 두 번: +2/2틱 효과가 게이지를 13씩 두 번 충전한 뒤 기동력 11로 복귀 (`gauge=26`).
- 자동 관측자의 첫 자원 스냅샷에서 변화 이전 supply/mobility를 복원하는 fixture 통과. 기존 점수 trace가 자원 수치를 과거로 되돌리지 않도록 새 아카이브는 resourceSnapshot만 사용.
- 실험 전 13개 영속 도메인의 PayloadJson을 백업. HOME 전환 완료 후 Hydrate 및 원자적 저장으로 복구했고 `CHK_RESOURCE_RESTORE_DONE` 확인.
- 정적 검증: canonical dungeon content, architecture contract regression, self-call resolution, security hardening 통과.
- 최종 수정 후 재빌드 오류 0/기존 경고 15, Play 런타임 오류 0. 관측자 변경 시 타 파티 resourceSnapshot 제거 및 음수 지속 틱 거부를 실행 검증 (`CHK_RESOURCE_FINAL_PRIVACY_AND_VALIDATION_PASS`).
- 실행 근거: `tools/msw/fixtures/exploration_resource_delta_runtime_20260910.json`.

짧은 연출의 숫자·색상·좌표는 실행 로그로 판정했다. 스크린샷을 근거로 작은 텍스트를 판독하지 않았다.
