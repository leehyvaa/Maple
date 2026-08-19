# Notice Popup FIFO Queue Implementation Plan

## 1. 목적과 최종 결론

이 문서는 공용 `PopupGroup`을 **한 개만 재사용**하면서, 같은 프레임 또는 짧은 시간 안에 여러 알림이 발생해도 앞 알림을 덮어쓰지 않고 **FIFO 순서로 하나씩 확인한 뒤 다음 알림을 표시**하도록 만드는 상세 구현 계획이다.

현재 작업 트리의 실제 코드와 `ui/PopupGroup.ui`를 기준으로 다음 결론을 고정한다.

1. 큐의 소유자는 탐험 화면이 아니라 **공용 셸 `NoticePopupLogic`**으로 둔다.
   - 현재 `NoticePopupLogic`은 수동 탐험뿐 아니라 본부·동맹·원정 유지보수에서도 사용된다.
   - 탐험 전용 큐로 만들면 동일 `PopupGroup`을 공유하는 다른 화면의 동시 알림 문제를 해결하지 못한다.
2. `PopupGroup.ui`는 **1차 구현에서 수정하지 않는다.**
   - 이미 단일 메시지, OK/Cancel 버튼, 전체 화면 입력 차단 배경, 루트 `CanvasGroupComponent`를 갖고 있다.
   - 큐는 동일 엔티티에 내용만 갈아끼우는 런타임 상태 문제다.
3. 기본 순서는 **엄격한 FIFO**로 고정한다.
   - `priority`는 레코드에 보존하되 v1에서는 표시 순서를 재정렬하지 않는다.
   - 현재 `ManualExplorationMapGraphPresenterLogic:SupportRender()`의 호출 순서인 `closure warning -> collapse active -> earthquake`가 그대로 사용자 표시 순서가 된다.
4. 기존 `Show(string message, string reason) -> boolean`은 **호환 API로 유지**한다.
   - 기존 호출부를 한 번에 모두 바꾸지 않아도 큐 효과를 즉시 얻는다.
   - 고급 옵션/콜백/semantic dedup이 필요한 호출부에는 `ShowNotice(table notice)`를 추가한다.
5. 새 메서드에 `any onConfirm` / `any onCancel` 파라미터를 직접 추가하지 않는다.
   - 프로젝트의 `any` 파라미터 강제 규정과 `Docs/Operations/Any_Parameter_Migration.md`를 고려해, 콜백은 ClientOnly 로컬 `table` 레코드의 필드로 전달한다.
   - 기존 `OkHandler` / `CancelHandler`의 `property any`는 `EventHandlerBase` 보관 용도이므로 그대로 유지한다.
6. 세션 전환 시 기본 알림은 제거하되, **전환 직전에 의도적으로 띄운 알림은 1회 보존할 수 있어야 한다.**
   - 실제 코드에서 `MANUAL_DUNGEON_TIMEOUT`은 팝업을 `Show()`한 직후 `SHOW_MANUAL_SETTLEMENT`로 Navigate한다.
   - 따라서 `UIScreenSessionResetLogic:ResetCurrent()`에서 무조건 전체 큐를 삭제하면 강제 퇴각 안내가 사용자에게 보이기도 전에 사라진다.
   - 기본 정책은 `DROP`, 예외는 `KEEP_ONCE`로 둔다.
7. 중복 제거는 단순 `reason` 또는 `message`만으로 하지 않는다.
   - `MANUAL_DUNGEON_EARTHQUAKE`는 여러 cycle에서 **같은 reason/같은 message**가 정상적으로 반복될 수 있다.
   - semantic instance key와 짧은 burst dedup을 분리한다.
8. 대기 큐 상한은 **10개**로 둔다. 현재 표시 중인 `CurrentNotice`는 이 10개에 포함하지 않는다.
   - 최대 outstanding은 `현재 1 + 대기 10 = 11`이다.
   - cap 도달 시 기존 큐 항목을 조용히 버리거나 priority로 재정렬하지 않고 신규 항목을 거절하고 경고 로그를 남긴다.
9. 알림 전환은 루트 `CanvasGroupComponent.GroupAlpha`와 짧은 gap을 사용한다.
   - 첫 패치는 복잡한 풀 tween보다 `alpha=0 -> 짧은 timer -> 다음 텍스트/버튼 상태 적용 -> alpha=1` 방식으로 구현한다.
   - 버튼을 transition 동안 disable하고 다음 항목에서 다시 enable해 연타/선택 상태 잔류를 방지한다.
10. 이 변경은 `.map`, Body/physics, TileMapMode를 변경하지 않는다. map-mode별 플랫폼 규칙은 이번 구현 범위에 적용되지 않는다.

---

## 2. 현재 구현에서 확인한 사실

### 2.1 `NoticePopupLogic`은 현재 단일 슬롯이다

대상:

- `RootDesk/MyDesk/Shared/UIShell/NoticePopupLogic.mlua`

현재 `Show(message, reason)`의 흐름은 다음과 같다.

```text
Show(message, reason)
  -> PopupMessage.Text = message
  -> OK 버튼 x=0으로 이동
  -> Cancel Entity Enable=false
  -> PopupRoot.Enable=true
  -> return true
```

현재 상태에는 다음이 없다.

- 표시 중 여부
- 대기 큐
- 현재 알림 레코드
- semantic dedup
- queue cap
- transition lock
- session reset API
- confirm/cancel callback

`OnBeginPlay -> Initialize()`는 OK/Cancel의 `ButtonClickEvent`를 모두 `self.Hide`에 연결한다. 따라서 버튼을 누르면 현재 팝업을 닫는 것 외에는 어떤 소비/advance 동작도 일어나지 않는다.

### 2.2 실제 overwrite 경로

현재 `Show()`는 `PopupRoot.Enable == true`인지 확인하지 않는다.

따라서:

```text
Show("A", "A_REASON")
Show("B", "B_REASON")
Show("C", "C_REASON")
```

가 같은 프레임 또는 사용자가 A를 닫기 전에 실행되면 실제 화면은 같은 `PopupMessage`를 A -> B -> C로 즉시 덮어쓴다. 사용자에게는 마지막 C만 남고 A/B는 복구할 상태가 없다.

### 2.3 수동 탐험은 같은 Render pass에서 실제로 3개 알림을 연속 요청할 수 있다

`ManualExplorationMapGraphPresenterLogic:SupportRender()`는 마지막 부분에서 순서대로 호출한다.

```text
SupportPresentClosureWarningPopup(view)
SupportPresentCollapseActivePopup(view)
SupportPresentEarthquakePopup(view)
```

각 메서드는 조건이 맞으면 `_NoticePopupLogic:Show(...)`를 호출한다.

현재 주석에는:

```text
Earthquake notices last so a same-frame closure warning cannot overwrite them.
```

이라는 overwrite 회피 의도가 들어 있다. 즉 현재 코드는 큐가 없다는 전제에서 **마지막 쓰기 우선**으로 지진 알림을 보호하고 있다.

큐 도입 후에는 이 workaround를 제거/수정한다. 같은 frame에서 세 조건이 모두 맞으면 다음 순서가 된다.

```text
1. MANUAL_DUNGEON_CLOSURE_WARNING
2. MANUAL_DUNGEON_COLLAPSE_ACTIVE
3. MANUAL_DUNGEON_EARTHQUAKE
```

사용자가 1을 확인하면 2, 다시 확인하면 3이 열린다.

### 2.4 수동 탐험의 one-shot producer flag와 `Show()` 반환값 계약

세 presenter는 `Show()` 성공 뒤 다음 producer-side flag를 갱신한다.

- `ClosureWarningPopupShown`
- `CollapseActivePopupShown`
- `EarthquakePopupCycleShown`

따라서 새 `Show()`의 `true` 의미는 단순히 "지금 화면에 보였다"가 아니라 다음으로 정의해야 한다.

> **해당 알림이 표시됐거나, 큐에 정상 접수됐거나, 이미 동등한 pending 알림으로 대표되고 있다.**

반대로 `false`는 다음과 같은 실제 접수 실패만 뜻한다.

- Popup entity/binding 사용 불가
- 큐 cap 초과로 신규 notice를 보존할 수 없음
- 레코드가 구조적으로 잘못되어 표시할 수 없음

이 계약을 지켜야 기존 one-shot flag가 enqueue 성공 시 즉시 올라가고, 매 `Render()`마다 같은 항목을 다시 enqueue하지 않는다.

### 2.5 현재 `_NoticePopupLogic:Show` 호출부는 공용이다

현재 작업 트리 검색 기준 직접 호출은 14곳이다.

수동 탐험:

- `ManualExplorationMapGraphPresenterLogic.mlua` 3곳
- `ManualExplorationMapGraphRequestPresenterLogic.mlua` 2곳

본부/동맹:

- `HeadquartersAlliancePresenterLogic.mlua` 5곳
- `HeadquartersUILogic.mlua` 2곳

원정 유지보수:

- `ExpeditionMaintenanceUILogic.mlua` 1곳
- `ExpeditionMaintenanceActionControllerLogic.mlua` 1곳

따라서 큐 자체를 `ManualExplorationUILogic`에 두면 안 된다.

### 2.6 `MANUAL_DUNGEON_TIMEOUT`은 navigation 직전 notice다

`ManualExplorationMapGraphRequestPresenterLogic`에는 timeout notice가 두 경로에 있다.

```text
_NoticePopupLogic:Show(..., "MANUAL_DUNGEON_TIMEOUT")
_UIScreenStateLogic:Navigate("SHOW_MANUAL_SETTLEMENT", ...)
```

또는 동일 의미로 `plan.navigateAction`을 즉시 Navigate한다.

`SHOW_MANUAL_SETTLEMENT`은 현재 `UIScreenCoordinatorLogic:PreservesExplorationSession()`의 preserve 목록에 없다. 따라서 Navigate는:

```text
UIScreenCoordinatorLogic:Route()
  -> ResetConflictingUiSession()
  -> UIScreenSessionResetLogic:ResetCurrent()
  -> settlement route
```

를 통과한다.

이 때문에 큐 reset을 중앙에 추가할 때 **timeout notice를 무조건 DROP하면 기존 안내가 사라지는 회귀가 생긴다.**

### 2.7 중앙 세션 리셋 경로

`UIScreenCoordinatorLogic:Route()`는 다음 액션만 exploration session을 보존한다.

- `START_MANUAL_REPLAY`
- `OPEN_REWARD_SUMMARY`
- `RESUME_MANUAL`
- `START_AUTO_BATTLE_REPLAY`
- `RESUME_AUTO_REPLAY`
- `OPEN_DIALOG`
- `OPEN_OPERATOR_COMMAND`

그 외 route는 `UIScreenSessionResetLogic:ResetCurrent()`를 호출한다.

따라서 큐의 stale 정리를 각 화면 `Close()`마다 중복 구현하지 말고 **이 중앙 reset을 기본 hook으로 사용**한다. 단, §2.6 때문에 notice별 reset policy가 필요하다.

### 2.8 `ManualExplorationUILogic` 자체는 큐 소유자가 아니다

`ManualExplorationUILogic:ResetSession()`은 현재:

- reward summary handoff reset
- request/poll support reset
- map pool release

를 담당한다.

그리고 producer one-shot 상태는 facade property로 이미 존재한다.

따라서 v1 큐 도입에서 `ManualExplorationUILogic`에 별도 `NoticeQueue`를 추가하지 않는다. producer flag는 그대로 유지하고 공용 shell queue와 역할을 분리한다.

### 2.9 `PopupGroup.ui`는 런타임 큐에 필요한 UI 요소를 이미 갖고 있다

UIBuilder로 현재 `ui/PopupGroup.ui`를 검사한 결과:

```text
PopupGroup
  UIGroupComponent.DefaultShow = false
  UIGroupComponent.GroupOrder  = 26
  CanvasGroupComponent.GroupAlpha = 1
  CanvasGroupComponent.BlocksRaycasts = true
  CanvasGroupComponent.Interactable = true
  PopupBack                          full-screen raycast target
  PopupPanel
    PopupBtnOK                       authored pos x=-195, y=55
    PopupBtnCancel                   authored pos x=+195, y=55
    PopupMessage                     TextComponent
```

중요점:

1. `PopupGroup` 내부에 controller를 두지 않고 외부의 항상 실행되는 `@Logic`이 소유하므로 `DefaultShow=false`여도 큐 로직 자체는 멈추지 않는다.
2. 루트 `CanvasGroupComponent`가 있어 별도 UI entity를 추가하지 않고도 전체 popup subtree를 fade할 수 있다.
3. 메시지는 현재 `TextComponent`이고 `NoticePopupLogic.Show()`가 `TextComponent` 우선 + `TextGUIRendererComponent` fallback을 이미 갖고 있다. 큐 작업과 동시에 text component migration을 묶지 않는다.
4. 현재 `Show()`는 single-action notice일 때 OK를 x=0으로 옮기고 Cancel을 숨긴다. 콜백 기반 two-button notice를 도입하면 authored 위치를 복구하는 로직이 필요하다.

참고로 `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`는 공통 `PopupGroup` GroupOrder를 50으로 적고 있지만 현재 UIBuilder 결과는 26이다. 이는 이번 FIFO 큐와 직접 관계없는 기존 문서/구현 차이이므로 **같은 패치에서 임의로 수정하지 않는다.** 레이어링 문제가 재현될 때 별도 정합성 작업으로 처리한다.

### 2.10 `MANUAL_OUT_OF_SUPPLIES`와 empowered boss world notice의 현재 상태

현재 작업 트리에는 `MANUAL_OUT_OF_SUPPLIES` reason을 발송하는 코드가 없다. 따라서 이번 큐 계획에서 이를 "현재 중복 호출"로 간주하지 않는다. 향후 producer가 생기면 공용 `ShowNotice()`에 연결한다.

강화 보스 포효는 현재:

- `event.empowered_boss.roar` locale/data가 존재하고,
- `DungeonEventLogic`이 notification key를 생성하며,
- `ManualExplorationActivityPresenterLogic:BuildEventView()`는 activity notification을 event 본문에 포함할 수 있다.

또한 별도 empowered-boss 구현 계획에서 `pendingWorldNotificationLocaleKey`의 client consumer가 아직 미완성임이 확인되어 있다.

따라서 큐 구현이 domain world-notification projection까지 동시에 책임지지 않는다. 그 projection이 완성될 때 최종 client consumer가 `NoticePopupLogic:ShowNotice()`를 사용하도록 연결한다.

---

## 3. 목표 상태 모델

### 3.1 `NoticePopupLogic` 신규/변경 property

권장 상태는 다음과 같다.

```text
property table NoticeQueue = nil
property table CurrentNotice = nil
property boolean IsShowing = false
property boolean IsTransitioning = false
property integer MaxQueueSize = 10
property integer TransitionTimerId = 0
property integer SessionGeneration = 0
property number TransitionGapSeconds = 0.08
property number BurstDedupWindowSeconds = 0.25
property Vector2 OkAuthoredPosition = Vector2(0, 0)
property Vector2 CancelAuthoredPosition = Vector2(0, 0)
```

기존 유지:

```text
PopupRoot
MessageEntity
OkEntity
CancelEntity
OkHandler        -- property any: EventHandlerBase 보관용
CancelHandler    -- property any: EventHandlerBase 보관용
```

`NoticeQueue`는 **현재 표시 항목을 포함하지 않는 waiting FIFO**다.

### 3.2 notice record

미션에서 요구한 기본 필드를 유지한다.

```text
{
  message,
  reason,
  onConfirm,
  onCancel,
  priority,
  timestamp
}
```

실제 구현에는 다음 metadata를 추가한다.

```text
{
  dedupKey,       -- optional semantic instance key
  resetPolicy     -- "DROP" | "KEEP_ONCE"
}
```

필드 의미:

| 필드 | 의미 |
|---|---|
| `message` | 사용자에게 표시할 최종 문자열 |
| `reason` | 로그/분석용 semantic reason |
| `onConfirm` | OK 확인 뒤 실행할 ClientOnly 로컬 callback, 없으면 nil |
| `onCancel` | Cancel 뒤 실행할 ClientOnly 로컬 callback, 없으면 nil |
| `priority` | v1에서는 metadata only, FIFO 순서를 바꾸지 않음 |
| `timestamp` | enqueue 시 `_UtilLogic.ElapsedSeconds`, burst dedup/로그용 |
| `dedupKey` | producer가 알고 있는 semantic instance id. 비어 있으면 legacy burst key 사용 |
| `resetPolicy` | 기본 `DROP`; navigation reset 한 번을 넘어가야 하는 notice만 `KEEP_ONCE` |

`timestamp`는 저장/세션 타이머 기준으로 사용하지 않는다. world-instance lifetime 값이므로 오직 짧은 burst 비교와 진단 로그에만 쓴다.

### 3.3 상태 불변식

항상 다음을 만족한다.

1. `IsShowing == true`이면 `CurrentNotice ~= nil`이다.
2. `CurrentNotice`는 `NoticeQueue` 안에 중복으로 존재하지 않는다.
3. `NoticeQueue[1]`이 다음 표시 대상이다.
4. `NoticeQueue`의 상대 순서는 enqueue 순서다.
5. `priority`는 v1에서 dequeue 순서를 바꾸지 않는다.
6. `IsTransitioning == true` 동안 새 notice는 즉시 표시하지 않고 queue tail에 들어간다.
7. session reset은 callback을 실행하지 않는다.
8. overflow로 거절되거나 reset으로 제거된 notice의 confirm/cancel callback을 자동 실행하지 않는다.
9. callback은 authoritative game state commit 수단으로 사용하지 않는다. UI continuation/navigation 용도로 제한한다.
10. `PopupRoot.Enable=false`는 current/queue가 모두 비고 transition도 끝난 최종 idle 상태에서만 기본값이다.

---

## 4. API 설계

### 4.1 기존 `Show()` 호환 유지

기존 시그니처를 유지한다.

```text
method boolean Show(string message, string reason)
```

역할은 직접 UI를 쓰는 것이 아니라 레코드를 만들어 고급 API로 위임하는 wrapper로 바꾼다.

개념 흐름:

```text
Show(message, reason)
  -> ShowNotice({
       message = message,
       reason = reason,
       priority = 0,
       timestamp = ElapsedSeconds,
       resetPolicy = "DROP"
     })
```

이렇게 하면 HQ/maintenance의 기존 호출부는 수정 없이 큐를 사용한다.

### 4.2 고급 API `ShowNotice(table noticeIn)`

추가:

```text
method boolean ShowNotice(table noticeIn)
```

이 API가 다음 기능을 담당한다.

- notice normalize
- semantic/burst dedup
- cap 확인
- idle이면 즉시 `PresentNotice()`
- showing/transitioning이면 FIFO enqueue
- 접수 결과 boolean 반환

콜백을 `any` 메서드 파라미터로 추가하지 않고 table field로 넣는 이유는 프로젝트 `any` 파라미터 규정을 지키기 위해서다.

향후 꼭 `Show(message, reason, onConfirm)` 형태의 convenience API가 필요해지면 그때 별도 `any` 파라미터 변경으로 취급하고:

1. `Any_Parameter_Migration.md` 규정 재확인,
2. 전체 호출 사슬 확인,
3. Maker build error delta 실측

을 거친다. v1에는 필요 없다.

### 4.3 권장 내부 메서드

`NoticePopupLogic.mlua` 안에 책임을 작게 나눈다.

```text
Initialize()
NormalizeNotice(table noticeIn) -> table
BuildLegacyBurstKey(table notice) -> string
IsDuplicateNotice(table notice) -> boolean
EnqueueNotice(table notice) -> boolean
PresentNotice(table notice)
ApplyMessage(string message)
ApplyButtonMode(table notice)
HandleConfirm()
HandleCancel()
CompleteCurrent(string outcome)
FinishCurrentAndAdvance(string outcome, table completedNotice, integer generation)
AdvanceQueue()
HideRoot()
ClearQueue(string reason)
ResetSession(string nextAction)
OnEndPlay()
```

모든 UI 접근/handler/timer 메서드는 method-level `@ExecSpace("ClientOnly")`를 유지한다.

프로젝트 scripting 규칙에 따라 **신규/수정되는 모든 method body의 첫 줄에는 설명 주석**을 둔다. 현재 `Initialize`, `Hide`, `OnEndPlay`에 빠진 body-first description도 해당 파일을 수정하는 김에 정리한다.

---

## 5. FIFO 표시/소비 흐름

### 5.1 idle 상태에서 첫 notice

```text
ShowNotice(A)
  IsShowing=false
  IsTransitioning=false
  queue empty
    -> PresentNotice(A)
```

`PresentNotice(A)`:

1. entity validity 확인
2. `CurrentNotice = A`
3. `IsShowing = true`
4. `IsTransitioning = false`
5. 메시지 적용
6. single/two-button 상태 적용
7. button component enable 복구
8. `CanvasGroup.GroupAlpha = 1`
9. `PopupRoot.Enable = true`
10. `DE-UI NOTICE_POPUP_OPEN ...` 로그

### 5.2 이미 표시 중일 때

```text
ShowNotice(A)  -> A displayed
ShowNotice(B)  -> queue [B]
ShowNotice(C)  -> queue [B, C]
```

B/C 호출은 `PopupMessage.Text`를 건드리지 않는다.

### 5.3 OK/Cancel 소비

현재처럼 버튼을 `Hide()`에 직접 연결하지 않는다.

```text
OK     -> HandleConfirm()
Cancel -> HandleCancel()
```

두 handler는 공통 `CompleteCurrent(outcome)`로 들어간다.

권장 순서:

1. `IsShowing`/`CurrentNotice`/`IsTransitioning` guard
2. `IsTransitioning = true`
3. OK/Cancel input disable
4. 현재 notice와 `SessionGeneration` capture
5. 루트 `CanvasGroup.GroupAlpha = 0`
6. `TransitionGapSeconds` one-shot timer 시작
7. timer에서 current state 소비
8. 해당 callback을 `pcall()`로 실행
9. callback 중 reset이 일어났는지 generation 재확인
10. reset이 없으면 `AdvanceQueue()`

`pcall()`을 쓰는 이유는 callback 오류 하나가 queue state machine 전체를 멈춰 `IsTransitioning=true`에 고정되는 것을 막기 위해서다. 실패 시 callback error를 로그로 남기고 queue cleanup/advance는 계속한다.

### 5.4 callback re-entrancy

콜백이 다음 동작을 할 수 있다고 가정한다.

- 새 notice enqueue
- `_UIScreenStateLogic:Navigate(...)`
- 세션 reset 유발

따라서 callback 실행 중에도 `IsTransitioning=true`를 유지한다.

콜백이 새 notice를 `ShowNotice()`하면 즉시 UI를 덮어쓰지 않고 기존 waiting queue tail에 추가된다. callback이 navigation을 발생시켜 `ResetSession()`이 호출되면 `SessionGeneration`이 증가하고, 원래 completion handler는 generation mismatch를 보고 더 이상 `AdvanceQueue()`를 수행하지 않는다.

이 규칙으로 다음 재진입 버그를 막는다.

```text
Confirm A
  -> callback Navigate
     -> ResetSession clears queue
  -> old Confirm handler가 다시 B를 열어버림  X
```

### 5.5 마지막 항목

queue가 비어 있으면:

```text
CurrentNotice = nil
IsShowing = false
IsTransitioning = false
CanvasGroup.GroupAlpha = 1
PopupRoot.Enable = false
```

으로 끝낸다.

---

## 6. dedup 정책

### 6.1 단순 reason-only dedup 금지

다음은 금지한다.

```text
if pending.reason == incoming.reason then duplicate
```

이유:

`MANUAL_DUNGEON_EARTHQUAKE`는 cycle 1, cycle 2, cycle 3이 같은 reason/같은 copy를 정상적으로 재사용한다. 앞 cycle 알림이 아직 queue에 있다는 이유만으로 뒤 cycle을 제거하면 실제 게임 이벤트가 누락된다.

### 6.2 단순 message-only dedup도 금지

서로 다른 semantic event가 동일한 localized copy를 사용할 수 있다. 사용자에게 같은 문장이라고 해서 반드시 같은 사건은 아니다.

### 6.3 2단계 dedup

#### A. 명시적 semantic dedup key

producer가 instance identity를 알면 `dedupKey`를 직접 넣는다.

수동 탐험 권장값:

```text
closure:
  MANUAL_DUNGEON_CLOSURE_WARNING:<runId>

collapse active:
  MANUAL_DUNGEON_COLLAPSE_ACTIVE:<runId>

earthquake:
  MANUAL_DUNGEON_EARTHQUAKE:<runId>:<cycle>

timeout:
  MANUAL_DUNGEON_TIMEOUT:<runId>
```

명시적 `dedupKey`가 있는 경우 CurrentNotice/NoticeQueue에 같은 key가 있으면 duplicate로 처리한다. 이 경우 `ShowNotice()`는 `true`를 반환한다. 이미 같은 semantic notice가 사용자에게 도달할 예정이기 때문이다.

#### B. legacy burst dedup

기존 `Show(message, reason)`처럼 semantic key가 없는 호출은:

```text
legacyKey = reason + separator + message
```

를 만들되 **동일 key가 `BurstDedupWindowSeconds`(권장 0.25초) 안에 중복 요청된 경우만** 합친다.

이 방식은:

- 같은 request 결과가 같은 frame에 이중 전달되는 burst를 줄이고,
- 몇 초/몇 분 뒤 정상적으로 같은 copy가 다시 필요할 때는 허용한다.

### 6.4 dedup 성공의 반환값

중복을 새로 enqueue하지 않았더라도 `ShowNotice()`는 `true`를 반환한다.

이것이 `ClosureWarningPopupShown` / `EarthquakePopupCycleShown` 같은 producer-side one-shot flag와 맞는 계약이다.

---

## 7. queue cap 및 priority 정책

### 7.1 cap

```text
MaxQueueSize = 10
```

은 **waiting queue만** 센다.

- current 1개 + waiting 10개 = 최대 11개 outstanding
- `#NoticeQueue >= 10`이고 신규 notice가 duplicate도 아니면 overflow

overflow 시:

1. current notice는 절대 교체하지 않는다.
2. 기존 waiting notice를 자동 evict하지 않는다.
3. 신규 notice를 enqueue하지 않는다.
4. `ShowNotice()`는 `false` 반환
5. `DE-UI NOTICE_QUEUE_OVERFLOW` warning 로그

이 정책은 "이미 접수됐다고 반환한 알림은 사용자에게 도달한다"는 단순한 신뢰 계약을 유지한다.

### 7.2 `priority`

v1에서는 `priority`가 FIFO 순서를 바꾸지 않는다.

이유:

- 사용자의 핵심 요구가 "동시에 발생하면 큐에 쌓고 순서대로"이기 때문이다.
- 현재 `SupportRender()` 호출 순서도 실제 producer 순서를 표현하고 있다.
- priority preemption을 섞으면 queue가 사실상 priority queue가 되어 요구와 달라진다.

`priority`는 로그/향후 overflow 정책 확장을 위해 record에 보존한다. 나중에 "긴급 알림만 선점" 요구가 생기면 별도 제품 결정으로 추가한다.

---

## 8. 세션 전환 / stale queue 정책

### 8.1 중앙 hook

`UIScreenCoordinatorLogic:Route()`의 기존 reset 경로를 재사용한다.

권장 변경:

```text
ResetConflictingUiSession()
```

을:

```text
ResetConflictingUiSession(string nextAction)
```

으로 바꾸고:

```text
_UIScreenSessionResetLogic:ResetCurrent(nextAction)
```

을 호출한다.

`Route(action, payloadJson)`는 preserve 대상이 아니면:

```text
self:ResetConflictingUiSession(action)
```

을 호출한다.

이렇게 하면 notice reset 로그에도 "어떤 navigation 때문에 정리됐는지"가 남는다.

### 8.2 `UIScreenSessionResetLogic:ResetCurrent(nextAction)`

현재 screen-specific reset 전에 공용 notice reset을 호출한다.

개념:

```text
_NoticePopupLogic:ResetSession(nextAction)
```

그 뒤 기존 screen별 `ResetSession()`을 그대로 수행한다.

### 8.3 기본 `DROP`

일반 notice는 다음 화면으로 넘어갈 때 stale이므로 제거한다.

예:

- 수동 탐험 closure/collapse/earthquake notice가 아직 waiting인데 유저가 탐험을 완전히 나감
- HQ validation notice가 waiting인데 다른 화면으로 route
- maintenance notice가 waiting인데 session 교체

reset 시 callback은 실행하지 않는다.

### 8.4 `KEEP_ONCE`

다음처럼 **navigation 자체의 원인을 설명하기 위해 navigation 직전에 생성된 notice**는 한 reset을 통과해야 한다.

현재 필수 적용:

```text
MANUAL_DUNGEON_TIMEOUT
```

해당 notice record:

```text
resetPolicy = "KEEP_ONCE"
```

`ResetSession(nextAction)`은 current/queue를 필터링할 때:

- `DROP` -> 제거
- `KEEP_ONCE` -> 보존하되 policy를 `DROP`으로 바꿔 다음 reset에서는 제거

한다.

따라서 timeout notice는 `SHOW_MANUAL_SETTLEMENT` reset을 한 번 통과해 settlement 화면 위에서 확인할 수 있고, 이후 또 다른 route까지 무한히 따라다니지 않는다.

### 8.5 reset 중 current가 제거되는 경우

현재 표시 중 notice가 `DROP`이면:

1. transition timer clear
2. current 제거
3. waiting queue 필터
4. 남은 `KEEP_ONCE`가 있으면 첫 항목 표시
5. 없으면 `HideRoot()`

### 8.6 reset 중 current가 `KEEP_ONCE`인 경우

현재 notice를 계속 표시하고:

- `resetPolicy`만 `DROP`으로 consume
- waiting queue의 정책도 필터
- Canvas alpha/button state를 정상 상태로 복구

한다.

---

## 9. 버튼 / callback / UX 정책

### 9.1 single-action 기존 동작 유지

기존 `Show(message, reason)`은 Cancel을 계속 숨긴다.

`PresentNotice()`에서:

- `onCancel == nil`이면 Cancel Entity `Enable=false`
- OK는 authored y를 유지하며 x=0으로 중앙 배치

한다.

### 9.2 two-button notice

`onCancel ~= nil`이면:

- OK authored position 복구
- Cancel authored position 복구
- Cancel Entity Enable=true
- 두 ButtonComponent Enable=true

로 설정한다.

magic `-195/+195`를 매번 하드코딩하기보다 `Initialize()`에서 실제 authored `anchoredPosition`을 저장해 재사용한다.

### 9.3 transition 중 input lock

Confirm/Cancel을 받은 즉시:

- OK ButtonComponent Enable=false
- Cancel ButtonComponent Enable=false
- `IsTransitioning=true`

로 만들어 double click이 현재 item을 두 번 consume하지 못하게 한다.

다음 `PresentNotice()`에서 명시적으로 enable을 복구한다.

### 9.4 짧은 close/reopen gap

루트에 이미 `CanvasGroupComponent`가 있으므로 별도 `.ui` entity는 필요 없다.

권장 v1:

```text
confirm/cancel
  -> GroupAlpha = 0
  -> 0.08 sec SetTimerOnce
  -> current consume/callback
  -> next message/button state apply
  -> GroupAlpha = 1
```

이 방식은 같은 popup이 텍스트만 순간 교체되어 "버튼을 눌렀는데 내용만 바뀐 것처럼" 보이는 문제를 줄인다.

향후 더 부드러운 fade가 필요하면 1/60 repeating timer + `_UtilLogic.ElapsedSeconds` delta로 0.06초 out / 0.06초 in을 추가한다. 첫 패치에서는 queue correctness보다 복잡한 animation state를 우선하지 않는다.

### 9.5 sound

버튼 확인/취소에는 프로젝트 UI 기본 click SFX를 사용할 수 있다.

```text
972843e759204d3e9ad84e7d3fa94f83
```

다만 다음 notice가 열릴 때마다 별도 sound를 또 재생하면 rapid queue에서 겹칠 수 있으므로 v1 기본은 **사용자 click 1회당 1회**로 둔다.

새 notice-open 전용 sound가 제품 요구로 확정될 때만 별도 RUID/cooldown을 추가한다.

---

## 10. 파일별 정확한 변경 계획

### 10.1 `RootDesk/MyDesk/Shared/UIShell/NoticePopupLogic.mlua`

**핵심 구현 파일. 직접 수정.**

변경:

1. §3.1 queue/state properties 추가
2. `OnBeginPlay()`에서 queue state 초기화
3. `Initialize()`:
   - entity resolve
   - authored button position cache
   - OK -> `HandleConfirm`
   - Cancel -> `HandleCancel`
   - stale handler/entity 재바인드 경계도 안전하게 유지
4. `Show(message, reason)`를 compatibility wrapper로 변경
5. `ShowNotice(table noticeIn)` 추가
6. normalize/dedup/enqueue helper 추가
7. `PresentNotice()` 추가
8. `HandleConfirm()` / `HandleCancel()` 추가
9. `CompleteCurrent()` / `AdvanceQueue()` 추가
10. 기존 button handler target에서 `Hide` 제거
11. `HideRoot()` visual primitive 추가
12. `ClearQueue(reason)` 추가
13. `ResetSession(nextAction)` 추가
14. `OnEndPlay()`에서 transition timer clear + queue state clear + event disconnect
15. queue positive logs 추가

권장 로그:

```text
DE-UI NOTICE_QUEUE_ENQUEUED reason=<...> depth=<n>
DE-UI NOTICE_QUEUE_DEDUP reason=<...> key=<...>
DE-UI NOTICE_POPUP_OPEN reason=<...> depth=<n>
DE-UI NOTICE_QUEUE_ADVANCE outcome=<CONFIRM|CANCEL> next=<...> depth=<n>
DE-UI NOTICE_QUEUE_EMPTY
DE-UI NOTICE_QUEUE_OVERFLOW reason=<...> depth=10
DE-UI NOTICE_QUEUE_RESET action=<...> dropped=<n> kept=<n>
DE-UI NOTICE_CALLBACK_FAILED outcome=<...> reason=<...>
```

### 10.2 `RootDesk/MyDesk/Shared/UIShell/UIScreenCoordinatorLogic.mlua`

**직접 수정.**

변경:

- `ResetConflictingUiSession()` -> `ResetConflictingUiSession(string nextAction)`
- `Route()`에서 `self:ResetConflictingUiSession(action)` 호출
- preserve action 목록은 이번 작업에서 변경하지 않음

목적:

- 중앙 reset은 그대로 유지
- notice reset에 다음 action context 전달
- route-specific stale queue 로그 확보

### 10.3 `RootDesk/MyDesk/Shared/UIShell/UIScreenSessionResetLogic.mlua`

**직접 수정.**

변경:

```text
ResetCurrent()
```

을:

```text
ResetCurrent(string nextAction)
```

으로 변경하고 공용 reset 시작부에:

```text
_NoticePopupLogic:ResetSession(nextAction)
```

을 추가한다.

기존 screen-specific reset 분기는 그대로 유지한다.

### 10.4 `RootDesk/MyDesk/Exploration/UI/ManualExplorationMapGraphPresenterLogic.mlua`

**직접 수정.**

세 producer를 legacy `Show()`에서 semantic record 기반 `ShowNotice()`로 바꾼다.

#### closure

```text
reason    = MANUAL_DUNGEON_CLOSURE_WARNING
dedupKey = reason .. ":" .. runId
policy   = DROP
```

#### collapse active

```text
reason    = MANUAL_DUNGEON_COLLAPSE_ACTIVE
dedupKey = reason .. ":" .. runId
policy   = DROP
```

#### earthquake

```text
reason    = MANUAL_DUNGEON_EARTHQUAKE
dedupKey = reason .. ":" .. runId .. ":" .. tostring(cycle)
policy   = DROP
```

기존 one-shot flag는 그대로 유지한다.

`SupportRender()`의 earthquake-last overwrite 주석은 큐 도입 뒤 의미가 틀리므로 다음 의미로 바꾼다.

> 동일 render pass의 notice는 아래 호출 순서 그대로 FIFO admission된다.

### 10.5 `RootDesk/MyDesk/Exploration/UI/ManualExplorationMapGraphRequestPresenterLogic.mlua`

**직접 수정.**

두 `MANUAL_DUNGEON_TIMEOUT` 발송을 `ShowNotice()`로 바꾼다.

권장 record:

```text
message     = ui.manual.166
reason      = MANUAL_DUNGEON_TIMEOUT
dedupKey    = MANUAL_DUNGEON_TIMEOUT:<runId>
priority    = 0
resetPolicy = KEEP_ONCE
```

runId를 얻을 수 없을 때는 owned request/action id를 fallback semantic key로 사용한다. 단순 reason-only key로 고정하지 않는다.

이 변경은 timeout notice가 settlement navigation reset에서 사라지는 회귀를 막는 핵심이다.

### 10.6 `RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua`

**v1 직접 변경 없음이 기본안.**

확인/보존 대상:

- `ClosureWarningPopupShown`
- `ClosureWarningPopupRunId`
- `CollapseActivePopupShown`
- `CollapseActivePopupRunId`
- `EarthquakePopupCycleShown`
- `EarthquakePopupRunId`
- `ResetSession()`

이 facade는 producer-side one-shot/state owner이고, 공용 queue owner가 아니다.

구현 중 중앙 reset만으로 누락되는 direct teardown 경로가 새로 발견될 때만 `ResetSession()`에 추가 hook을 검토한다. 현재 `SupportClose()`는 `Navigate("OPEN_DUNGEON_EXPEDITION")`를 사용하므로 coordinator reset을 통과한다.

### 10.7 `ui/PopupGroup.ui`

**v1 수정 없음. 검사/회귀 대상.**

기존 요소를 그대로 재사용한다.

- PopupGroup root
- CanvasGroup
- PopupBack raycast blocker
- PopupPanel
- PopupMessage
- PopupBtnOK
- PopupBtnCancel

새 queue counter, 별도 popup clone, nested UIGroup을 만들지 않는다.

### 10.8 기존 HQ/maintenance 호출부

**v1 일괄 수정 없음.**

기존 `Show(message, reason)` wrapper를 통해 자동으로 FIFO/burst dedup/cap을 사용한다.

특정 화면에서 semantic persistent dedup이 필요하다는 실제 버그가 확인될 때만 해당 producer를 `ShowNotice()`로 승격한다.

### 10.9 향후 world notification consumer

`pendingWorldNotificationLocaleKey` client projection/consumer가 완성되는 별도 작업에서:

```text
_NoticePopupLogic:ShowNotice({
  message = localizedWorldNotice,
  reason = "WORLD_NOTIFICATION:" .. localeKey,
  dedupKey = <run/session + event/turn identity>,
  resetPolicy = "DROP"
})
```

형태로 연결한다.

queue 작업 안에서 domain projection을 새로 만들지 않는다.

---

## 11. 구현 단계별 순서

### Phase 1 — Queue core

1. `NoticePopupLogic` properties 추가
2. `Initialize()` handler target을 Confirm/Cancel handler로 변경
3. `Show()` wrapper + `ShowNotice()` 구현
4. normalize/dedup/cap 구현
5. `PresentNotice()` 구현
6. confirm/cancel -> transition -> callback -> advance 구현
7. `ClearQueue()` / `ResetSession()` 구현
8. `OnEndPlay()` timer/event cleanup 보강

완료 기준:

- A/B/C 동시 호출 후 A만 보이고 B/C는 queue에 있음
- 각 확인마다 정확히 한 개 advance
- 마지막 확인 뒤 root disabled
- double click으로 2개가 한 번에 consume되지 않음

### Phase 2 — Session reset 연결

1. Coordinator에 `nextAction` 전달
2. `UIScreenSessionResetLogic:ResetCurrent(nextAction)` 변경
3. Notice reset 연결
4. `DROP` / `KEEP_ONCE` filtering 구현
5. generation 기반 callback/reset 재진입 guard 구현

완료 기준:

- 일반 queued notice는 화면 이탈 시 제거
- timeout notice는 settlement reset 1회를 통과
- 그 다음 reset에서는 stale로 남지 않음

### Phase 3 — Manual producer semantic keys

1. closure `runId` key
2. collapse `runId` key
3. earthquake `runId + cycle` key
4. timeout `runId`/request fallback key + `KEEP_ONCE`
5. overwrite workaround comment 제거/수정

완료 기준:

- 같은 render pass의 3개 notice가 FIFO
- earthquake 서로 다른 cycle은 같은 copy여도 서로 dedup되지 않음
- 같은 cycle의 재요청은 중복 enqueue되지 않음

### Phase 4 — UX polish

1. 0.08s alpha gap
2. transition input disable
3. next item button state reset
4. two-button authored position restore
5. click SFX가 필요하면 기본 RUID 1회 적용

완료 기준:

- 다음 메시지가 즉시 텍스트만 바뀌는 느낌보다 명확히 분리됨
- OK/Cancel 연타 시 queue 순서 불변
- single-action notice에서 Cancel이 잔류하지 않음

### Phase 5 — 문서 동기화

실제 코드 구현이 완료되면 프로젝트 문서 규칙에 따라 최소 다음을 갱신한다.

- `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`
  - 공용 PopupGroup이 단일-slot overwrite가 아니라 FIFO queue라는 런타임 계약 추가
- `Docs/Architecture_Guide.md`
  - shared UIShell이 notice queue ownership/session reset을 가진다는 구조 추가

다음은 이번 변경에 직접 필요한 경우에만 수정한다.

- `Docs/StateMachine_Matrix.md`: notice queue를 명시적 UI state transition으로 문서화하는 기존 표가 있을 때
- `Docs/GameDesignDocument.md`: 제품 규칙 자체가 바뀌는 경우

데이터/에셋은 변경하지 않으므로 `DATA_EDIT_HERE.md`, `ASSET_EDIT_HERE.md` 업데이트는 기본적으로 필요 없다.

---

## 12. 정적 검증 체크리스트

### 12.1 call-site 검색

구현 직전/직후:

```text
_NoticePopupLogic:Show
_NoticePopupLogic:ShowNotice
_NoticePopupLogic:Hide
```

를 다시 검색한다.

확인:

- 버튼 handler가 더 이상 `Hide`에 직접 연결되지 않음
- 외부 `Hide` 호출이 새로 생기지 않음
- 기존 legacy caller가 모두 wrapper를 통해 동작

### 12.2 mLua 규칙

- 모든 UI-touching method에 method-level `@ExecSpace("ClientOnly")`
- 모든 신규/수정 method body 첫 줄 description comment
- timer id는 `integer`
- event connection handler는 `property any`
- undeclared `self.<field>` 없음
- callback table은 ClientOnly local flow에만 사용하며 RPC boundary로 전달하지 않음

### 12.3 UI 구조

`ui/PopupGroup.ui`를 UIBuilder로 다시 확인한다.

확인:

- entity count가 불필요하게 증가하지 않음
- root CanvasGroup 존재
- PopupBack raycast blocker 유지
- OK/Cancel authored positions 유지
- PopupMessage binding/path 유지

v1에서 `.ui` diff가 생기면 의도하지 않은 변경으로 간주하고 원인을 확인한다.

### 12.4 project diff hygiene

```text
git diff --check
git status --short
```

확인:

- 기존 작업 트리의 사용자 변경을 되돌리지 않음
- queue 패치가 무관한 data/domain/UI builder 파일을 건드리지 않음
- `.codeblock` 수동 수정 없음
- `Environment/`, `Archive/`, `.ai-bridge/` 수정 없음

---

## 13. Maker MCP 런타임 회귀 검증 절차

구현 완료 뒤 실제 런타임에서는 프로젝트 검증 규칙을 따른다.

### 13.1 공통 시작 순서

```text
stop
clear_logs
refresh
logs(kind="build")
play
```

- build error가 있으면 play 결과를 판정하지 않고 먼저 수정한다.
- build log가 비었는데 script load가 의심되면 normal log의 mlua conversion error를 확인한다.
- 각 `execute_script` 뒤에는 반드시 normal logs를 다시 읽는다.

### 13.2 정상 화면 소유권 확보

수동 탐험 회귀는 public route를 사용한다.

```text
_UIScreenStateLogic:Navigate("OPEN_MANUAL", validPayloadJson)
```

직접 `_ManualExplorationUILogic:Open()`으로 열지 않는다.

normal log에서:

```text
DE-UI OWNER layer=MODAL screen=MANUAL_DUNGEON
```

또는 동등한 실제 owner 상태를 확인한 뒤 queue 시나리오를 실행한다.

### 13.3 기본 FIFO 3개

동일 tick/짧은 구간에서 테스트 notice A/B/C를 순서대로 요청한다.

기대:

```text
A -> 즉시 open
B -> queue depth 1
C -> queue depth 2
```

화면에는 A만 보여야 한다.

OK 실제 입력 후:

```text
A confirm
B open
queue depth 1
```

다시 OK:

```text
B confirm
C open
queue depth 0
```

마지막 OK:

```text
C confirm
NOTICE_QUEUE_EMPTY
PopupRoot.Enable=false
```

문구 판정은 screenshot OCR만으로 하지 말고 `PopupMessage.Text` 값 또는 queue log와 함께 확인한다.

### 13.4 실제 manual 동시 조건

가능한 fixture/state에서 closure warning + collapse active + earthquake를 같은 render pass에 만족시킨다.

기대 순서:

```text
MANUAL_DUNGEON_CLOSURE_WARNING
MANUAL_DUNGEON_COLLAPSE_ACTIVE
MANUAL_DUNGEON_EARTHQUAKE
```

현재의 "earthquake가 마지막 write라서 앞 알림을 덮어씀" 현상이 없어야 한다.

### 13.5 earthquake cycle dedup 회귀

같은 run에서:

```text
cycle=1
cycle=2
```

가 앞 notice 확인 전에 모두 발생하는 케이스를 만든다.

기대:

- `...:<runId>:1`
- `...:<runId>:2`

두 semantic key가 모두 admission됨
- 같은 reason/message라는 이유로 cycle 2가 제거되지 않음

반대로 같은 cycle 2가 같은 snapshot/render에서 중복 발송되면 queue는 하나만 보유해야 한다.

### 13.6 burst dedup

legacy `Show()`로 같은 reason+message를 짧은 dedup window 안에 두 번 요청한다.

기대:

```text
첫 요청 -> open/enqueue
둘째 요청 -> NOTICE_QUEUE_DEDUP
queue depth 불변
둘째 Show 반환 true
```

0.25초보다 충분히 뒤에 동일 copy를 다시 요청했을 때는 정상 신규 notice가 될 수 있어야 한다.

### 13.7 cap

current 1개를 연 상태에서 waiting queue를 10개까지 채운다.

기대:

- waiting 10개까지 정상
- 11번째 waiting 요청은 `NOTICE_QUEUE_OVERFLOW`
- 기존 current/waiting 순서 불변
- overflow 요청은 false 반환
- 기존 10개 중 아무 항목도 조용히 제거되지 않음

### 13.8 session reset — ordinary notices

수동 탐험에서 current + waiting notice를 만든 뒤 non-preserved route로 이동한다.

예:

```text
_UIScreenStateLogic:Navigate("OPEN_PRODUCT_HOME", "")
```

기대:

```text
NOTICE_QUEUE_RESET action=OPEN_PRODUCT_HOME dropped=<N> kept=0
PopupRoot.Enable=false
```

기존 탐험 notice가 본부까지 따라오지 않아야 한다.

### 13.9 timeout `KEEP_ONCE`

실제 timeout settlement 흐름 또는 동등한 정상 producer 경로를 사용한다.

기대:

1. `MANUAL_DUNGEON_TIMEOUT` admission
2. `SHOW_MANUAL_SETTLEMENT` Navigate
3. session reset 발생
4. `NOTICE_QUEUE_RESET ... kept=1`
5. settlement 화면에서 timeout notice가 계속 보임
6. 이 notice의 `resetPolicy`는 내부적으로 `DROP`으로 소비됨
7. 다음 non-preserved navigation에서는 더 이상 보존되지 않음

이 시나리오가 queue reset 설계의 가장 중요한 회귀 테스트다.

### 13.10 callback + navigation 재진입

고급 test notice A의 `onConfirm`에서 public Navigate를 수행하고, B를 queue에 둔다.

기대:

- A confirm callback 실행
- navigation reset이 B를 DROP
- old confirmation completion이 reset 이후 B를 다시 열지 않음
- `SessionGeneration` mismatch로 stale advance 중단

### 13.11 callback failure

테스트 callback이 의도적으로 error를 발생시키는 개발 fixture를 사용한다.

기대:

- `NOTICE_CALLBACK_FAILED`
- `IsTransitioning`이 영구 true로 남지 않음
- queue가 다음 항목으로 진행하거나 최종 idle 상태로 종료

### 13.12 Cancel/two-button

`onCancel`이 있는 test notice를 연다.

기대:

- OK/Cancel authored 좌우 위치
- Cancel visible/enabled
- Cancel 실제 클릭 -> cancel callback 1회
- 다음 notice 정상 open
- 그 다음 legacy single-action notice에서는 Cancel이 다시 숨음

### 13.13 rapid double click

OK를 빠르게 연속 입력한다.

기대:

- transition 중 button disabled
- 하나의 click만 현재 notice를 consume
- B와 C가 한 번에 건너뛰지 않음

### 13.14 legacy HQ/maintenance 회귀

기존 `_NoticePopupLogic:Show(message, reason)` 호출을 사용하는 HQ/maintenance 시나리오 한 개 이상을 정상 route로 재현한다.

기대:

- 기존 single-button UI 유지
- callback이 없어도 정상 confirm/close
- queue state가 이전 screen에서 누수되지 않음

### 13.15 최종 positive evidence

단순 "error 없음"으로 PASS하지 않는다.

최소 다음 로그가 실제 런타임에서 모두 있어야 한다.

```text
NOTICE_QUEUE_ENQUEUED
NOTICE_POPUP_OPEN
NOTICE_QUEUE_ADVANCE
NOTICE_QUEUE_EMPTY
NOTICE_QUEUE_RESET
```

그리고 timeout 보존 시나리오의 `kept=1` positive evidence를 별도로 확보한다.

---

## 14. 수용 기준

구현 완료는 아래를 모두 만족해야 한다.

1. 같은 프레임 A/B/C 호출이 A->B->C FIFO로 표시된다.
2. B/C가 A를 덮어쓰지 않는다.
3. 현재 표시 중 notice와 waiting queue가 분리돼 있다.
4. OK/Cancel 한 번당 정확히 한 notice만 consume한다.
5. callback이 있으면 해당 callback 실행 뒤 다음 notice로 이동한다.
6. callback navigation/reset 재진입이 stale advance를 만들지 않는다.
7. callback error가 queue를 영구 transition 상태로 고정하지 않는다.
8. legacy `Show(message, reason)` caller가 수정 없이 계속 동작한다.
9. `Show()`의 true는 shown/enqueued/equivalent-pending을 의미한다.
10. semantic dedup이 earthquake의 서로 다른 cycle을 제거하지 않는다.
11. legacy same-frame burst는 dedup된다.
12. waiting queue는 10개를 넘지 않는다.
13. overflow가 current/기존 queue를 덮어쓰거나 evict하지 않는다.
14. 일반 notice는 non-preserved route reset에서 제거된다.
15. `MANUAL_DUNGEON_TIMEOUT`은 settlement reset 1회를 통과해 실제 사용자에게 보인다.
16. `KEEP_ONCE` notice가 두 번째 reset 이후 stale하게 남지 않는다.
17. single-action notice는 Cancel이 숨고 OK가 중앙에 있다.
18. two-button notice는 authored OK/Cancel 위치를 복구한다.
19. transition 중 double click이 차단된다.
20. 마지막 notice 확인 뒤 `PopupRoot.Enable=false`다.
21. `OnEndPlay`에서 event/timer가 모두 정리된다.
22. v1에서 `ui/PopupGroup.ui` clone/신규 UIGroup이 생기지 않는다.
23. mLua build error 0.
24. Maker normal log에 queue positive evidence가 존재한다.
25. 기존 사용자 작업 트리의 무관한 변경을 되돌리거나 덮어쓰지 않는다.

---

## 15. 비범위 / 별도 후속

이번 FIFO 큐 구현에 포함하지 않는다.

- `.map`/Body/physics/TileMapMode 변경
- `PopupGroup.ui` 재디자인
- `TextComponent` -> `TextGUIRendererComponent` migration
- GDD의 `PopupGroup GroupOrder 50`과 현재 UI의 26 차이 정리
- world notification server/domain projection 신규 구현
- `MANUAL_OUT_OF_SUPPLIES` 신규 domain rule/producer 구현
- priority preemption/priority queue
- persistent notice history/inbox
- toast 시스템 통합
- notice를 저장소에 영속화
- 여러 popup 인스턴스를 동시에 생성하는 구조

향후 `pendingWorldNotificationLocaleKey` consumer가 완성되면 같은 `ShowNotice()` API를 재사용한다.

---

## 16. 구현 대상 파일 요약

### 직접 수정 대상

- `RootDesk/MyDesk/Shared/UIShell/NoticePopupLogic.mlua`
- `RootDesk/MyDesk/Shared/UIShell/UIScreenCoordinatorLogic.mlua`
- `RootDesk/MyDesk/Shared/UIShell/UIScreenSessionResetLogic.mlua`
- `RootDesk/MyDesk/Exploration/UI/ManualExplorationMapGraphPresenterLogic.mlua`
- `RootDesk/MyDesk/Exploration/UI/ManualExplorationMapGraphRequestPresenterLogic.mlua`

### 검사 후 기본적으로 수정하지 않는 대상

- `RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua`
- `ui/PopupGroup.ui`
- 기존 HQ/maintenance `_NoticePopupLogic:Show(...)` 호출부

### 구현 완료 뒤 문서 동기화 대상

- `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`
- `Docs/Architecture_Guide.md`

### 런타임 검증 핵심 시나리오

- 3개 FIFO
- same-frame burst dedup
- earthquake multi-cycle identity
- cap 10
- ordinary route reset
- timeout `KEEP_ONCE`
- callback navigation re-entrancy
- cancel/two-button
- rapid double click
- legacy HQ/maintenance caller
