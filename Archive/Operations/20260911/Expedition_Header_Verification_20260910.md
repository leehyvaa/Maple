> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GameDesignDocument.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 메인 메뉴 원정대 헤더 검증 — 2026-09-10

## 구현

- HOME 제목을 숨기고 레벨 링 → 탐험대 마크 → 이름 → 작은 사선 설정 버튼으로 교체했다. 이름 실측 너비에 맞춰 버튼을 배치하고 12자 이름도 재화 HUD를 침범하지 않도록 212px로 제한한다.
- 계정 PlayerCore의 선택 필드 `expeditionProgression`에 레벨·현재 경험치·확인 레벨을 저장한다. 기존 저장 데이터의 기본값은 Lv1 / 0 XP다.
- 임시 밸런스: 일반 수동·자동 탐험 결산 1회 10 XP, 다음 레벨 필요 XP = 현재 레벨 × 100. 초과 XP 이월, 연습·미완료·취소·중복 결산 제외.
- 보상 결산 UoW에 PlayerCore와 결산 XP 영수증을 포함한다. 캐릭터 성장 큐 종료 후 공용 안내 팝업을 띄우고, 확인은 정수·호출자·요청 제한 검증을 거친 서버 RPC로 저장한다.

## Maker 실행 증거

최종 UI 수정 반영 후 Maker refresh → build 로그에서 Error 0 / Warning 15(기존 경고)를 확인하고 play했다.

| 검사 | 관찰 결과 |
|---|---|
| HOME 진입 | `TRANSITION_DONE action=OPEN_PRODUCT_HOME layer=MODAL screen=PRODUCT_HOME`; HeaderRoot 활성, 기존 HeaderText 비활성 |
| 프로필 설정 | 새 버튼의 실제 연결 메서드 `EditProfile()` 호출 → `OPEN_EXPEDITION_PROFILE` 전환 완료, 기존 편집 화면 활성 및 현재 마크 선택 상태 확인 |
| 링 | `FillAmount=0.5`, Radial360, 시계 방향, 시작점 2; 1.0 완충 및 Lv2/0.0 표시 검사 통과 |
| 긴 이름 | 긴 시험 문자열로 너비 ≤212, 버튼 위치 상한 검사 통과; MCP 직접 전달 한글은 인코딩이 손상되어 한글 12자의 실제 글리프 검증 근거로 사용하지 않음; 저장 데이터 변경 없음 |
| XP 계산 | Lv1/95 XP +10 → Lv2/5 XP, 필요 XP 200, fill 0.025; 중복 영수증·연습·미완료 지급 없음 |
| 저장 경계 | 실제 PlayerCore를 UoW로 변경한 뒤 Rollback하여 원본 PayloadJson과 완전 일치; 영구 저장 호출 없음 |
| 안내 순서 | 미해결 캐릭터 성장 count=1이면 안내 차단; 성장 없는 시험 스냅샷으로 큐 종료 → SHOW_EXPEDITION_LEVEL_UP → NoticePopup 표시 |
| 안내 내용 | 로그에서 `원정대 레벨이 올랐습니다!` 및 시험 도달 레벨 확인 |
| 확인 | 실제 버튼 연결 메서드 HandleConfirm → AcknowledgeExpeditionLevel ok=true → HOME 복귀; PendingAck 해제 및 중복 안내 생략 확인 |
| 조작 방어 | 실제 서버 레벨보다 높은 확인 레벨은 INVALID_LEVEL로 거부; 서버 레벨·XP 유지 |

스냅샷을 주입한 UI 검사와 실제 계정의 상태를 구분했다. 실계정 탐험 10회를 새로 완료하는 전체 게임 진행 테스트는 수행하지 않았다. 화면 진입은 등록된 Navigate 액션만 사용했고 모든 execute_script 뒤 normal 로그를 확인했다. 스크린샷은 링 모양과 헤더 배치 확인에만 사용했다.

## 정적 검사

- phase10 데이터, self-call resolution, architecture contract 검사 통과.
- 이번 RPC 추가 직후 보안 검사 125 RPC / 125 rate row 통과.
- 이번 변경을 반영한 전체 감사는 기존 371개 실패 외 새 실패 없음(숫자·라인 위치 변화 제외).
- 이후 작업 중 별도 시즌패스 변경이 함께 감지됐다. 해당 변경에서 삭제한 RequestGetConvenience / RequestClaimSeasonPass의 rate row 정리가 아직 완료되지 않은 시점에는 보안 검사가 실패했다. 이 결과는 헤더 RPC 검증 실패와 구분한다.

## 최종 회귀 기록 및 현재 작업 트리의 범위

Maker 실행본의 전투 6개 시나리오를 각각 두 번 실행했고 모든 fingerprint가 기존 값과 일치했다. `DE-COMBAT-FIXTURE SUMMARY ok=true scenarios=6`과 계약 검사 통과를 확인했다. 실행본의 build Error 0 / Warning 15, normal Error 0을 다시 확인하고 Maker를 중지했다.

- 원본 전투 로그: `tools/msw/fixtures/combat_determinism_runtime.log`
- 헤더·안내 흐름 로그: `tools/msw/fixtures/expedition_header_runtime_20260910.log` (MCP 로그의 잘못된 Unicode는 이스케이프로 보존)
- 검증된 전투 실행본 sourcePin: `de133e95fd995c1806f34a4e30b4d80d38f5815a6ad1d15c564a28847d987c23`

동시에 진행된 시즌패스 코드 수정으로 현재 작업 트리의 sourcePin이 실행 중 달라졌다. 따라서 전투 회귀 결과는 위 실행본에 대한 증거이며, 현재 전체 작업 트리의 combat source-pin 게이트 통과를 주장하지 않는다. 기대 fingerprint를 바꾸지 않고 검증한 실행본의 metadata만 기록했다. 별도 변경까지 합친 최신 트리는 해당 작업 종료 후 refresh/build 및 source-pin 회귀를 다시 확인해야 한다.
