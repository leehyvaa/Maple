# 탐험 UI/UX 5.1~5.6 구현 기록

> 작업일: 2026-08-20
> 기준 문서: `Exploration_UIUX_Redesign_Plan.md` 5.1~5.6
> 범위: `탐험하기` 이후 소대·던전·대원·방식 선택, 자동 탐험, 수동 노드맵

## 구현 요약

### 5.1 소대 현황

- 세 소대의 주 행동 카드와 `캐릭터 편성` 보조 행동을 시각적으로 분리했다.
- 소대 카드는 상태와 대원 요약을 왼쪽 정렬로 읽게 하고, 편성 버튼은 독립된 88px 이상 터치 영역을 유지한다.
- 수동·자동 탐험이나 작업 잠금이 없는 대기 소대에서만 편성 버튼을 활성화한다.

### 5.2 던전 선택

- 던전 카드를 누르는 즉시 다음 단계로 넘어가던 동작을 `선택 → 상세 확인 → 선택완료`로 변경했다.
- 선택한 카드에 별도 marker를 표시하고, 테마·노드 수·권장 전투력·예상 시간·현재 소대 전투력·환경 요약을 하단에 보여 준다.
- 기존 `ConfirmMembersButton`을 던전과 대원 단계가 함께 쓰는 확인 버튼으로 재사용해 버튼 경로와 UUID 계약을 유지했다.

### 5.3 출전 대원 선택

- 후보 목록 위에 1·2·3번 선택 슬롯을 고정 배치했다.
- 대원을 고르거나 해제할 때 슬롯 이름과 활성 marker를 즉시 갱신한다.
- 후보 목록과 상세 패널의 높이를 조정해 선택 슬롯과 겹치지 않게 했다.

### 5.4 탐험 방식 선택

- 수동·자동 카드를 같은 크기와 정보 위계로 확장했다.
- 마지막 단계 하단에 소대 ID, 던전, 선택 대원 3명의 누적 요약을 표시한다.
- 기존 수동 슬롯 점유 문구와 비활성 제약은 유지한다.

### 5.5 자동 탐험

- 5개 주 목표, 행동 성향, 토큰 사용을 세 개의 시각 그룹으로 분리했다.
- 전략 변경 시 `소대 · 던전 · 전략 요약`을 즉시 갱신한다.
- 대기 화면은 결과 수령 버튼을 새로고침보다 크게 강조하고 취소 행동은 위험 색으로 분리했다.
- 리플레이 속도 제어와 진행·완료 행동을 서로 다른 행으로 분리했다.
- 100×100으로 남아 있던 `ScreenRoot`를 1920×1080 stretch 기준으로 복구했다.

### 5.6 수동 탐험 노드맵

- 지도 면적은 유지하고 상단의 보급품·기동력·폐쇄·탈출 포트 상태를 한 줄 chip 체계로 정렬했다.
- 우측 명령 패널을 상태 요약, 긴급 탈출, 노드 행동, 가방의 세 시각 그룹으로 분리했다.
- 탈출·노드 행동·가방·원정 포기·포기 확인 버튼을 최소 88px 높이로 보정했다.
- `원정 포기`는 지도 좌하단을 유지하면서 위험 색을 적용했고, 노드 기능 선택 팝업의 제목·본문 겹침을 제거했다.

## 유지한 계약

- 런타임 화면 전환은 `_UIScreenStateLogic:Navigate(action, payloadJson)` 경로를 유지한다.
- 소대 저장, 수동 시작, 자동 파견과 결과 수령은 기존 서버 권위 요청을 그대로 사용한다.
- 기존 UI 엔티티의 UUID와 mLua 바인딩은 유지하고, 새 장식·marker는 경로 조회만 사용한다.
- `.ui` 세 파일은 원본을 직접 편집하지 않고 UIBuilder로 로드·수정·검증·출력했다.

## 변경 파일

- `ui/ExpeditionDispatchUI.ui`
- `ui/AutoExplorationUI.ui`
- `ui/ManualExplorationUI.ui`
- `RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchUILogic.mlua`
- `RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchLifecycleSupportLogic.mlua`
- `RootDesk/MyDesk/Exploration/Auto/UI/AutoExplorationUILogic.mlua`
- `Docs/UIUX_Exploration_Redesign/Exploration_UIUX_Redesign_Plan.md`
- `Docs/UIUX_Exploration_Redesign/Implementation_5.1-5.6.md`
- `Docs/GDD_Appendices/07_Screens_User_Flows.md`
- `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`

## 검증 기록

- UIBuilder strict write: 세 UI 모두 통과.
- `ui_lint`: `ExpeditionDispatchUI`, `AutoExplorationUI` 경고 없음. `ManualExplorationUI`에는 전체 화면 Window 예약영역 2건과 이번 범위 밖의 사건/활동 연출 2건이 남아 있다.
- ASCII layout preview: 1920×1080 기준 진행 rail, 전략 그룹, 수동 HUD·명령 패널 배치 확인.
- 프로젝트 `audit_ui_qa`: 이번 대상 세 UI의 실패·경고 0건. 전체 감사 종료 코드는 이번 범위 밖 화면의 기존 항목 때문에 1이다.
- Maker workspace refresh 및 build: 오류 0건. 기존 메서드의 경고 9건이 남았고 이번 변경 메서드와 겹치지 않는다.
- Maker play: `_UIScreenStateLogic:Navigate`로 `OPEN_DUNGEON_EXPEDITION`, `OPEN_AUTO`, `OPEN_MANUAL`을 차례로 열어 실제 화면을 확인했다.
- Runtime log: Error/Warning 없이 Info만 기록됐다. `DE-DISPATCH UI_READY ... steps=4`, `DE-DUNGEON-UI OPEN flow=SQUADS-DUNGEON-MEMBERS-MODE`, `DE-MANUAL MAP_POOL_READY`, `DE-HUD OWNER=MANUAL_MAP`, `DE-MANUAL NODE_INPUT_READY`를 확인했다.
