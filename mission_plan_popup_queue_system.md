# Mission: 팝업 알림 큐(Queue) 시스템 설계 및 순차적 팝업 노출 메커니즘 계획서 작성

## 1. Original Task (유저 질문 및 요청)
"탐험 도중에 팝업알림창이 여러개 동시에 뜨면 지금 어떻게 되는거지? 내 기획상으론 하나의 알림을 닫으면 다른 알림 팝업창이 보여야 하거든 프로그래밍적으론 동일 팝업UI를 닫았다가 다시 열리게 연출하고 내용만 바꾸는 식으로 하면 되는데 지금 혹시 팝업이 동시에 두개가 뜨면 하나는 안떠버리나?, 팝업 알림도 큐같은곳에 넣고 순차적으로 알림이 뜨게 관리해야 할 것 같은데"

## 2. Root Cause & Current System Analysis (코드베이스 분석)
DevSpace를 통해 프로젝트의 다음 파일들을 상세히 분석하고 계획을 수립하세요:

### 2.1 현재 팝업 알림 시스템의 구조와 문제점
1. **단일 팝업 덮어쓰기 (`RootDesk/MyDesk/Shared/UIShell/NoticePopupLogic.mlua`)**:
   - `NoticePopupLogic:Show(message, reason)`는 `/ui/PopupGroup` 엔티티를 직접 제어하며, 큐(Queue) 상태 관리가 없음.
   - 팝업이 이미 화면에 떠 있는(`PopupRoot.Enable == true`) 상태에서 다른 알림이 `Show()`를 호출하면, 텍스트(`MessageEntity.Text`)를 그대로 덮어쓰며 이전 메시지는 영구 유실됨.
   - 사용자가 [확인(OK)] 버튼을 누르면 `Hide()`가 실행되어 `PopupRoot.Enable = false`가 되므로, 동시에 발생한 복수의 알림 중 마지막 덮어쓴 알림 하나만 보고 창이 닫혀버림.
2. **탐험 중 동시 발생 시나리오**:
   - 탐험 도중 턴 진행 시 다음과 같은 알림들이 동일 턴/프레임에 동시에 트리거될 수 있음:
     - 던전 폐쇄 경고 (`MANUAL_DUNGEON_CLOSURE_WARNING`)
     - 붕괴 활성화 알림 (`MANUAL_DUNGEON_COLLAPSE_ACTIVE`)
     - 지진 발생 알림 (`MANUAL_DUNGEON_EARTHQUAKE`)
     - 보급/물자 부족 경고 (`MANUAL_OUT_OF_SUPPLIES`)
     - 월드 알림/강화보스 포효 알림 등
   - 이 경우 사용자에게 모든 중요 정보가 전달되지 못하고 일부 알림이 증발하는 심각한 UX 결함이 발생함.

### 2.2 관련 핵심 파일 목록
- **전역 알림 팝업 및 UI 셸**:
  - `RootDesk/MyDesk/Shared/UIShell/NoticePopupLogic.mlua` (전역 알림 팝업 로직)
  - `ui/PopupGroup.ui` (공용 팝업 UI 계층 구조 및 엔티티)
  - `RootDesk/MyDesk/Shared/UIShell/UIScreenCoordinatorLogic.mlua` (화면 전환 및 세션 생명주기)
  - `RootDesk/MyDesk/Shared/UIShell/UIScreenSessionResetLogic.mlua` (세션 초기화)
- **탐험 팝업 발송부**:
  - `RootDesk/MyDesk/Exploration/UI/ManualExplorationMapGraphPresenterLogic.mlua` (`SupportPresentClosureWarningPopup`, `SupportPresentCollapseActivePopup`, `SupportPresentEarthquakePopup`)
  - `RootDesk/MyDesk/Exploration/UI/ManualExplorationMapGraphRequestPresenterLogic.mlua` (물자 부족 등)
  - `RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua`

## 3. Cognitive Profile & Requirements for the Plan
본 계획서는 바로 코드로 구현할 수 있을 정도로 구체적이고 완결성 있게 작성되어야 합니다. 다음 항목들을 명확히 설계하세요:

1. **FIFO 팝업 큐(Queue) 아키텍처 및 상태 모델**:
   - `NoticeQueue` 데이터 구조 설계: `{ message, reason, onConfirm, onCancel, priority, timestamp }`
   - `IsShowing` / `CurrentNotice` 상태 관리.
   - `Show(message, reason, onConfirm)` 호출 시:
     - 현재 표시 중인 팝업이 없으면 즉시 표시 (`PopupRoot.Enable = true`).
     - 이미 팝업이 열려 있으면 큐의 맨 뒤에 enqueue.
   - [확인] 또는 [취소] 클릭 시:
     - 현재 팝업의 콜백 실행.
     - 큐에 대기 중인 항목이 있으면 dequeue하여 다음 팝업으로 전환 (팝업이 살짝 닫혔다 다시 열리는 자연스러운 전환 연출 또는 텍스트 갱신 + 포커스 갱신).
     - 큐가 완전히 비었을 때에만 최종 `Hide()` (`PopupRoot.Enable = false`).

2. **중복 억제(Deduplication) 및 큐 오버플로우 방어**:
   - 동일한 `reason` 또는 동일한 `message`가 큐에 대기 중일 때의 중복 등록 방지 정책.
   - 최대 큐 크기 제한(Cap, 예: 10개) 및 예외 처리.

3. **화면 전환 / 세션 리셋과의 정합성**:
   - 던전 퇴장, 원정 완료, 타이틀/본부 화면 전환 등 세션이 바뀔 때 잔여 큐를 안전하게 비우는 `ClearQueue()` / `ResetSession()` 규약.

4. **전환 연출 (UX Polish)**:
   - 연속된 팝업이 뜰 때 사용자가 "새 알림이 떴다"는 것을 인지할 수 있는 연출 (짧은 팝업 닫힘/열림 트윈, 사운드 재생, 버튼 상태 리셋 등).

5. **수정할 파일 목록과 단계별 구현 가이드 및 검증 체크리스트**:
   - 대상 파일, 메서드, 상태 필드를 명시하고 Maker MCP 및 회귀 검증 절차 작성.
