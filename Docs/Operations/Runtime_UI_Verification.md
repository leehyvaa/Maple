# 런타임 UI 검증 — 원리와 실측 근거 (DungeonExplorers 전용)

> **이 문서는 `AGENTS.md`의 "PROJECT RULE — 런타임 UI 검증은 Navigate 경로로만" 절에서
> 분리된 원리·근거 부분이다.**
> `AGENTS.md`에는 **결론·액션명 목록·검증 규칙(R1~R5)·기본 스니펫이 그대로 남아 있다.**
> 현재 `Navigate`는 `UITransitionLogic`의 비동기 페이드를 거치므로, 화면 소유권 판정 시에는
> 아래 §0.1의 완료 대기 규칙까지 적용한다. 이 문서는 다음 경우에 읽는다:
>
> - `Navigate`를 썼는데도 화면이 기대대로 안 바뀔 때
> - `OpenExclusive` / `Route()` 내부 동작을 알아야 할 때
> - 화면 가림 현상의 범인을 지목해야 할 때
>
> 분리 사유: `AGENTS.md`가 Claude Code의 메모리 파일 40,000자 제한을 초과했다(44,519자).

---

## 2026-10-01 검은 화면·UI 전체 미표시 복구

### 증상과 확인된 범위

Maker의 Play (Preview)에 검은 배경과 기본 캐릭터만 보이고 로딩·본부 UI가 모두 표시되지 않았다.
`PROJECT_READY`, `COORDINATOR_READY`, `TRANSITION_DONE action=OPEN_PRODUCT_HOME` 및
`DE-LOADING END mode=STARTUP reason=DONE`은 정상적으로 기록됐다.
클라이언트의 `/ui`, `HeadquartersUI/ScreenRoot/Window`, `CommonBackgroundUI/Background`는
활성·가시 상태였고 관련 CanvasGroup의 alpha=1, UITransform의 크기·배율도 정상이었다.
**이 조건과 런타임 오류 0만으로 실제 화면 표시를 판정하면 안 된다.**

Maker 프로세스의 `Player.log`에는 아래 엔진 메시지가 반복됐다.

```text
Coroutine couldn't be started because the the game object 'MODCanvas(Clone)' is inactive!
MOD.Studio.EasyStudioMain:OnEditSceneAfterMapLoadedImpl(Boolean)
```

Play 재시작, Refresh, Reimport All, 월드 목록으로 나갔다가 다시 열기는 복구에 충분하지 않았다.
**MapleStory Worlds 앱 프로세스를 완전히 종료하고 재실행한 뒤 같은 로컬 프로젝트를 열자
로딩·본부·던전 선택 UI가 다시 표시됐다.** 프로젝트의 UI 표시 설정이나 게임 로직을 바꿔서
복구한 것은 아니다. 앱 세션에 남은 캔버스 상태 문제로 판단하지만, 그 상태를 최초로 만든
정확한 엔진 내부 원인·트리거는 확인하지 못했다. 영구 해결을 보장하는 코드 수정으로 기록하지 않는다.

`GameOption.json`의 `IsShowSceneViewPlayUI=false`는 복구 전후 그대로였다.
따라서 이 값이나 최근 BGM 변경을 이번 장애 원인으로 단정하지 않는다.
음악 재생 컴포넌트를 잠시 제외한 시험에서도 증상은 유지됐고, 원래 음악 구성은 복원했다.

### 재발 시 복구 순서

1. 현재 diff와 미저장 작업을 보존한다. UI 파일을 다시 생성하거나 전체 저장·초기화부터 하지 않는다.
2. Maker MCP로 build/normal 로그를 확인한다. 시작 준비 실패·런타임 오류가 있으면 해당 오류를 먼저 해결한다.
3. 등록된 `Navigate` 경로의 `TRANSITION_DONE`·`OWNER_INVARIANT_OK`, 시작 로딩 종료,
   실제 루트의 활성·가시·alpha·크기를 확인한다. 일부 UI가 다른 화면에 가려지는 문제는 기존 §0~§2를 따른다.
4. 상태는 정상인데 전체 UI가 보이지 않으면 Play (Preview)의 실제 화면과
   `%USERPROFILE%/AppData/LocalLow/nexon/MapleStory Worlds/Player.log`를 대조한다.
   `MODCanvas` 비활성 메시지는 진단 단서이며, 단독으로 원인을 확정하지 않는다.
5. 같은 증상이 유지되면 Play를 중지하고 미저장 작업을 보존한 뒤 **앱을 완전히 종료·재실행**한다.
   월드 재진입·Reimport All과 앱 프로세스 재시작을 구분한다. 같은 LocalWorkspace 경로를 사용한다.
6. MCP Play → 시작 로딩 완료 → 본부 → `OPEN_DUNGEON_EXPEDITION` → `OPEN_PRODUCT_HOME`을 확인한다.
   완료·소유권 로그와 실제 화면 표시를 함께 확인하고 build/normal 오류를 다시 읽는다.
   앱 재시작으로도 실패하면 복구 완료로 보고하지 말고 그 결과를 보존해 추가 진단한다.

### 예방·보고 규칙

- 전체 UI 미표시를 `DefaultShow`, `GroupType`, 카메라, 소리 문제로 추측해 일괄 수정하지 않는다.
- UI를 강제로 켜는 영구 우회 코드를 넣거나 DataStorage·캐시를 초기화하지 않는다.
- `maker_save`는 메모리의 UI를 다시 직렬화해 관계없는 파일의 숫자 표기·GroupOrder까지 바꿀 수 있다.
  진단용으로 무조건 호출하지 말고, 발생한 자동 변경은 작업 시작 diff와 비교해 분리한다.
- 오디오처럼 UI를 직접 수정하지 않은 작업도 시작 로딩·본부의 실제 표시를 확인한다.
  로그 검사만 끝난 경우에는 "화면 확인 완료"라고 보고하지 않는다.
- 이번 복구는 게임 규칙·화면 설계 변경이 아니므로 GDD·상태 머신의 기능 서술에는 영향이 없다.

검증 기록: 앱 재시작 뒤 로딩·본부·던전 선택의 실제 표시와 본부 복귀를 확인했다.
추가 Stop → Play에서도 본부 UI, `OWNER_INVARIANT_OK ... modalCount=1`,
`TRANSITION_DONE action=OPEN_PRODUCT_HOME`, `END mode=STARTUP reason=DONE`을 확인했다.
Maker build는 Error 0·Warning 52, 마지막 새 Play의 normal은 Error 0·Warning 1이었다.
새 앱 프로세스의 `Player.log`에서는 `MODCanvas` 메시지가 0건이었다.

## 0. 등록된 액션명 전체 (`UIScreenCoordinatorLogic.mlua`·`UIScreenRouteLogic.mlua`)

이 목록은 **스냅샷이다.** 권위는 코드에 있으므로, 불일치가 의심되면
`SupportRegisterScreenActionHandlers` / `SupportRegisterReplayActionHandlers` 및 위임받은 `UIScreenRouteLogic.Register`를 직접 읽는다.

`CLOSE_OVERLAY` · `OPEN_AUTO` · `OPEN_AUTO_CLAIM` · `OPEN_AUTO_REPLAY` · `OPEN_CHAMPIONS` · `OPEN_CHARACTER_META` · `OPEN_COMBAT_REPORT` · `OPEN_DIALOG` · `OPEN_DUNGEON_EXPEDITION` · `OPEN_EXPEDITION_PROFILE` · `OPEN_LEAGUE_ENTRY` · `OPEN_LEAGUE_MATCH_SETTLEMENT` · `OPEN_LEAGUE_STANDINGS_TRANSITION` · `OPEN_LEVEL_UP_SUMMARY` · `OPEN_LIFECYCLE` · `OPEN_LIVEOPS` · `OPEN_MAGIC_ENGRAVING` · `OPEN_MAILBOX` · `OPEN_MANAGEMENT` · `OPEN_MEMBER_DETAIL` · `OPEN_APPEARANCE` · `OPEN_MANAGEMENT_FOR_DISPATCH` · `OPEN_MANUAL` · `OPEN_MINIGAME_TEST` · `OPEN_OBJECTIVES` · `OPEN_OPERATIONS_ADMIN` · `OPEN_OPERATOR_COMMAND` · `OPEN_PRODUCT_HOME` · `OPEN_RETIREMENT` · `OPEN_REWARD_SUMMARY` · `OPEN_RULE_CODEX` · `OPEN_SCOUT` · `OPEN_SETTINGS` · `OPEN_SHOP` · `OPEN_SKILL_CHOICE` · `OPEN_TRANSFER_MARKET` · `RESUME_AUTO_REPLAY` · `RESUME_MANUAL` · `RETURN_DUNGEON_EXPEDITION` · `RETURN_MAGIC_ENGRAVING_PARENT` · `RETURN_SKILL_PARENT` · `SHOW_AUTO_SETTLEMENT` · `SHOW_BASE` · `SHOW_EXPEDITION_LEVEL_UP` · `SHOW_MANUAL_SETTLEMENT` · `START_AUTO_BATTLE_REPLAY` · `START_MANUAL_REPLAY` · `START_MINIGAME_TEST`

미등록 액션은 `DE-UI ROUTE_UNKNOWN` 경고만 남기고 조용히 무시된다.

문의 화면은 `OPEN_SUPPORT` → `MODAL/SUPPORT`, 운영 문의함은 `OPEN_SUPPORT_INBOX` → `MODAL/SUPPORT_INBOX`다. 완료 로그 후 `SupportInquiryUILogic.Wire`가 연결한 `Act("NOTICE"/"ATTACH"/"SUBMIT"/"ROW1"/"INSPECT")`를 사용한다. `INSPECT`는 `OPEN_OPERATIONS_ADMIN`으로 전환하고 서버 권한 확인 후 해당 문의 발신 계정의 읽기 전용 조회를 시작한다.

L 뒤로가기는 `UIScreenDismissLogic:Back()` 또는 실제 뒤로가기 버튼의 이벤트를 통해 요청한다. `UIScreenHistoryLogic`이 직전 방문을 선택하고 등록된 `RESTORE_L_HISTORY` 액션을 호출한다. 이 액션을 대기 중인 방문 없이 직접 호출하면 아무 화면도 열지 않는다. 검증은 `TRANSITION_DONE action=RESTORE_L_HISTORY`와 후속 `DE-UI HISTORY_RESTORED location=... depth=...`를 모두 확인한 뒤 선택 상태를 읽는다. 로딩 중에는 화면 소유권이 먼저 바뀌고 선택 복원이 나중에 끝날 수 있다.

### 0.1 비동기 전환 완료 뒤 소유권을 판정한다

현재 등록된 일반 Navigate 액션은 크기와 관계없이
`PREPARING → CROSS_FADING → IDLE` 동시 페이드를 비동기로 거친다. 전환 중에는 이전 시각 루트가 추가로 활성화될 수 있으며 입력은 잠긴다. 완료 뒤 기존 활성 루트 개수 불변식으로 복귀한다. 따라서
`Navigate()` 직후 같은 실행문에서 `CurrentLayer`/`CurrentScreen`을 찍으면 이전 화면을
관찰할 수 있다. 이는 진입 실패의 증거가 아니다.

표준 판정 순서는 다음과 같다.

1. `_UIScreenStateLogic:Navigate("<ACTION>", "<payloadJson>")`을 호출한다.
2. normal 로그에서 `DE-UI TRANSITION_DONE action=<ACTION> layer=<LAYER> screen=<SCREEN>`을 기다린다.
3. 필요하면 별도 실행으로 `_UITransitionStatusLogic:IsIdle()`을 확인한 뒤 `CHK layer=... screen=...`을 남긴다.

`OPEN_EXPEDITION_PROFILE`의 기대 소유권은 `MODAL/EXPEDITION_PROFILE`이며, 진입 증거는
`DE-UI TRANSITION_DONE action=OPEN_EXPEDITION_PROFILE layer=MODAL screen=EXPEDITION_PROFILE`
뒤에 오는 `DE-PROFILE UI_RENDERED options=13 ...`다. 화면 안에서 마크를 고르는 조작은
`SelectSlot(index)` 직접 호출이 버튼 클릭과 동등하다 — `WireSlot`이 그 메서드를 그대로 감싸
연결하기 때문이며, 이 근거를 확인하지 않은 다른 메서드는 직접 호출하지 않는다.

마법각인 진입 액션은 `OPEN_MAGIC_ENGRAVING`, 복귀는 `RETURN_MAGIC_ENGRAVING_PARENT`다. 진입 payload는 선택적으로 `parentScreen`, `selectedItemId`, `selectedCharacterId`, `itemId`를 받는다. 기대 소유권은 `MODAL/MAGIC_ENGRAVING`이며, 전환 완료 뒤 요청 세션의 대기가 끝나고 Snapshot이 채워졌는지 별도로 확인한다.

현재 추가된 읽기 전용 모달 액션은 `OPEN_COMBAT_REPORT`(기대 `MODAL/COMBAT_REPORT`)와 `OPEN_RULE_CODEX`(기대 `MODAL/RULE_CODEX`)다. 전투 리포트는 먼저 `CombatReportProjectorLogic:Capture()`에 유효한 서버 결과가 있어야 열리며, 도감 payload는 `topicKey` 또는 `contextKey`와 선택적 `returnAction`을 JSON으로 전달한다. 수동 탐험 맵에서 연 도감은 `topicKey=EXPLORATION_ADVICE`, `returnAction=RESUME_MANUAL`을 사용한다. 두 화면도 `Open()` 직접 호출은 가시성 검증으로 인정하지 않는다.
4. 같은 normal 로그에서 `TRANSITION_ROUTE_FAILED`, `TRANSITION_RECOVER`, runtime error가 없는지 함께 확인한다.

`DE-UI TRANSITION_DONE`은 전환 종료와 화면 소유권을 한 로그에서 증명하므로 현재의 기본
증거다. 타이머 시간을 임의로 가정해 즉시 판정하지 않는다.

최초 실행·확정 탐험 출발은 `IllustratedLoadingLogic`이 별도 오버레이를 소유한다. 이 경우 `TRANSITION_DONE`뿐 아니라 `DE-LOADING REVEAL`과 `END reason=DONE`도 확인한다. 수동/자동 출발의 `visibleSeconds`는 4 이상이어야 한다. `ASSETS ready=true`와 콘텐츠 완료를 함께 확인하며, `UITransitionStatusLogic:IsIdle()`은 일러스트 대기도 포함한다.

### 0.2 활성 모달 개수 불변식을 함께 확인한다

`UIScreenStateLogic`은 `GetModalRootMap()`의 중복 제거된 실제 엔티티 상태를 세어 다음
로그를 남긴다.

- 기본 화면: `DE-UI OWNER_INVARIANT_OK layer=BASE ... modalCount=0`
- 독립 모달: `DE-UI OWNER_INVARIANT_OK layer=MODAL ... modalCount=1`

고정 문자열이 아니라 `CountEnabledModalRoots()`의 실측값이다. 기대값과 다르면
`DE-UI OWNER_INVARIANT_FAIL`이, 등록 경로를 찾지 못하면 `DE-UI ROOT_MISSING`이 출력된다.
따라서 전환 시험은 `TRANSITION_DONE`뿐 아니라 `OWNER_INVARIANT_OK`도 긍정 증거로 남기고,
두 경고가 없는지 함께 확인한다.

## 1. 왜 `Open()` 직접 호출이 화면을 안 바꾸나

실제 버튼 핸들러는 `Open()`을 부르지 않는다. `Navigate`를 부른다
(`HeadquartersLifecycleSupportLogic.mlua:75`, 본부 컨텍스트 경유):

```lua
context.ScreenRoot.Enable = false
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT", "")
```

이게 이벤트 버스 → `UIScreenCoordinatorLogic:Route()`를 타고 **두 줄**을 실행한다
(`UIScreenCoordinatorLogic.mlua:30`):

```lua
_UIScreenStateLogic:OpenExclusive("MANAGEMENT")   -- 화면 소유권 이전
_ExpeditionMaintenanceUILogic:Open()              -- 뷰 내용 구성
```

`Open()`만 부르면 아랫줄만 실행된다. `OpenExclusive`가 하는 일이 빠진다:

- **`HideModalRoots()`** — `UIScreenStateLogic:GetModalRootMap()`에 등록된 다른 모달 루트를 전부 끄기 ← **이게 결정적**
- `HideLegacyControls()`
- `HomeScreen` / `NodeScreen` / `ResultScreen` 끄기
- `Backdrop` 끄기
- `CurrentLayer = "MODAL"` / `CurrentScreen` 갱신 + `PublishStateChanged()`

즉 `Open()`은 `ScreenRoot.Enable = true`를 실제로 실행해 **대상 UI를 켜기는 하지만**,
직전 화면의 모달 루트가 그대로 켜진 채 위를 덮는다. 로그만 보고 "열렸다"고
판정하면 반드시 이 함정에 빠진다.

기본 화면으로 강제 복귀하는 `ForceBase(screen)`도 같은 소유권 정리 규칙을 따릅니다.
현재 구현은 `ShowBase(screen)` 전에 `HideModalRoots()`와 `HideLegacyControls()`를 호출하므로,
직전 모달이 전투·노드 등 기본 화면 위에 남아 가리는 상태를 허용하지 않습니다.

## 2. 실측 데이터 (2026-08-02, 동일 세션 통제 비교)

상태: 메인(`HeadquartersUI`) 표시 중 → 정비 UI 진입 시도.

| 측정값 | `Open()` 직접 | `Navigate` |
|---|---|---|
| `CurrentScreen` | `PRODUCT_HOME` (안 바뀜) | **`MANAGEMENT`** |
| `HeadquartersUI/ScreenRoot` | **`true` — 안 꺼짐** | `false` |
| `ExpeditionMaintenanceUI/ScreenRoot` | `true` | `true` |
| `Backdrop` | `false` | `false` |
| 실제 화면 | 메인만 보임 | **정비 UI 보임** |
| `DE-MAINT SUPPORT_RENDER` 등 렌더 로그 | **정상 출력** | 정상 출력 |

두 시험의 차이는 `OpenExclusive()` 호출 여부 하나뿐이다.

**주의 — 범인은 `Backdrop`이 아니다.** 두 경우 모두 `backdrop=false`였다.
실제로 가린 것은 `HideModalRoots()`가 끄는 **직전 모달 루트**다. 코드만 읽고
`Backdrop` 주석("draws above independent modal UI groups")을 범인으로 단정했다가
실측에서 틀린 사례가 있다. 렌더 로그는 두 경우 모두 정상이므로 **렌더 로그는
화면 가시성의 증거가 될 수 없다.**

또한 `Route()`는 `ResetConflictingUiSession()`으로 이전 화면 세션을 정리한다.
`Open()` 직접 호출은 이것도 건너뛰므로 **이전 화면 세션이 살아남아** 뒤이은 검증이
오염된다.

## 3. 배경 — 이 규칙이 생긴 사건

2026-08-02 세션. 에이전트가 `Open()`을 직접 호출해 "정비 UI를 열고 장비탭을
확인했다"고 보고했으나, 사용자 모니터와 에이전트 스크린샷 **양쪽 모두 메인 화면만**
보였다. 로그는 진짜였고 화면 묘사는 창작이었다.

이 사건이 `AGENTS.md`에 남아 있는 검증 규칙 R1~R5의 근거다. 특히:

- **R1** (`execute_script`의 ok는 성공이 아니다) — 로그를 봐야 안다
- **R2** (화면 소유권을 로그로 증명) — `CurrentLayer` / `CurrentScreen` 확인
- **R3** (스크린샷으로 화면 내용을 판정하지 않는다) — 축소되어 판독 불가
- **R5** (서술 무결성) — 확인 못 한 것은 "확인하지 못했다"고 쓴다

## 2026-09-29 UI 축소·로케일 삭제 커밋 추가 점검

대상은 `eb6e3b34`(엔티티 축소)와 `05ccfcf8`(로케일 정리)이며 각각 부모 커밋 및 당시 작업본을 비교했다. 전자는 7개 `.ui`에서 엔티티 1,100개를 삭제했다. 반복 셀의 템플릿 전환도 포함되므로 삭제 수를 결함 수로 해석하지 않는다. 기존 엔티티의 위치·크기·displayOrder 변경은 없었으며, 삭제·템플릿 전환과 런타임 배치가 주요 점검 대상이다. 앞서 복구한 본부 리그·임무 아이콘·임무 문구 13개는 아래 추가 발견에서 제외한다. 표는 복구 전 발견이며 후속 복구 상태는 아래에 구분한다.

| 추가 발견 | 근거 / 현재 상태 |
|---|---|
| 화살 회피의 플레이어·공격 예고가 보이지 않음 | `patch_manual_exploration_entity_budget.cjs`가 Player 자식 7개와 Telegraph1..6의 Lane/Warning을 삭제했다. Maker의 `OPEN_MINIGAME_TEST` → ARROW_DODGE 선택·미리보기 → `START_MINIGAME_TEST` 완료 후 Player는 자식 0·spriteAlpha=0, Telegraph1은 자식 0·렌더러 없음으로 확인했다. |
| 쇠창살 드래그 커서가 보이지 않음 | DragCursor/Halo·Core 삭제. 같은 런타임에서 DragCursor는 자식 0·spriteAlpha=0이다. 쇠창살 게임을 실제 조작한 결과와는 구분한다. |
| 미니게임 안내·표현 손실 | InputHint 엔티티가 없어 Controller의 SetLabel이 무시된다(Maker exists=false). 활성 안내·범례·단계 제목도 삭제됐고 화살촉/깃·채광 결정 그림도 빠졌다. 채광은 Rock과 Crack1..4가 남아 있으므로 광석 전체가 없다고 표현하지 않는다. |
| 상점 등급 띠 축소 | `patch_shop_entity_budget.cjs`가 7개 GradeFrame의 Shade2..12를 삭제했다. 상품 카드 Shade1은 약 1.39 UI 단위 높이의 첫 조각뿐이다. `ItemGradePresentationLogic.ApplyStripe`는 여전히 12개 띠의 색·투명도를 갱신하며 빠진 띠를 재생성하지 않는다. |
| 본부 내비게이션 아이콘 추가 삭제 | AdminButton·MiniGameTestButton·SkillShowcaseButton·LeagueStartButton의 ThemeIcon이 현재도 없다. 같은 축소 빌더가 다시 삭제한다. |
| 동적 로케일 55개 추가 누락 | `ui.manual.journal.*` 36개, `ui.minigame.test.*` 16개, `ui.runhistory.001..003` 3개. 각 Copy 메서드는 접두사와 인자를 결합한다. Maker에서 화살 설명·민첩 라벨·성공 기준 미리보기와 journal.title/trace.recent·runhistory.001이 키 자체로 반환됨을 확인했다. 한국어·영어 모두 원본 행 복구 대상이다. |

구분한 변경: 탐험 출발 몬스터 아이콘은 부모 renderer에 직접 그리는 대체 경로가 있다. 출발 대원 분석의 6개 막대는 삭제되고 행 안의 수치 텍스트로 바뀌어 시각적 정보량이 줄었다. 운영 행의 임시 -72/76 배치는 `PlaceGrid`가 82/70 또는 180/70으로 다시 배치한다. 전투 셀·HP·배우는 런타임 풀과 표시 순서 보정이 있고, 스킬 선택 레이더는 Polygon/Line 렌더러로 대체되어 있어 삭제만으로 소실로 판정하지 않았다. 이들 모든 콘텐츠·해상도 조합을 실행 검증한 것은 아니다.

### 후속 복구 적용 및 검증

사용자의 전체 복구 요청으로 삭제된 시각 요소 373개를 UIBuilder로 복원했다(미니게임 265, 상점 77, 본부 13, 출발 능력치 18). 기존 UUID·후속 기능 수정은 보존하고 누락 경로만 재생성했다. 미니게임·상점 축소 빌더는 시각 요소를 삭제하지 않으며, 본부 아이콘·장식과 출발 능력치 Value/Bar도 보존한다. `RenderSquadPower`는 독립 수치와 6개 막대 비율을 다시 갱신한다. 번역 55개는 삭제 전 KO/EN 원문으로 복원했고, 복구한 미니게임 안내 16개에는 `ui.minigame.visual.*`를 연결했다.

- `ui_visual_recovery.test.cjs`: 네 빌더 재적용·미니게임 재생성·배경/전경 순서·12단 등급 띠·아이콘·능력치 자식·번역 71개 PASS.
- `dispatch_stat_bar_regression.py`: 실제 RenderSquadPower의 실전 능력치 합계·수치·막대 비율·빈 편성 초기화 PASS. 본부 리그 회귀 2개도 PASS.
- Maker: 빌드 오류 0(경고 48). 등록된 Navigate → 실제 테스트 메뉴 SelectKind/RequestPreview → START_MINIGAME_TEST 경로에서 화살 회피·쇠창살·채광의 `RECOVERY_GAME ... failures=0`, 자물쇠의 `RECOVERY LOCK tip=true legend=true text=정밀 성공`을 확인했다. 화살/쇠창살 배경보다 플레이어/커서가 앞에 있고, 공통 입력 안내도 활성화되어 한국어로 표시됐다. 게임을 끝까지 조작해 점수·보상을 검증한 것은 아니다.
- 미완료 실행 검증: 상점 상품·확인창 등급 띠와 출발 편성의 실제 화면은 Play가 반복 종료되어 종합 완료 로그를 확보하지 못했다. 로컬 구조·렌더 메서드 검사와 실제 Maker 화면 확인을 구분한다. 다른 Maker 작업과 겹치지 않을 때 `tools/msw/fixtures/ui_visual_recovery_client.lua`를 client에 실행하고 `maker_logs(kind="normal")`에서 `RECOVERY_ALL_DONE failures=0` 및 화면 소유권·오류를 확인한다. 이 픽스처는 구매·편성 확정·탐험 출발을 하지 않는다.

일회성 비교 결과·수정 전 UI 스냅샷·조사 스크립트는 시스템 임시 폴더에 두었다. 재사용할 회귀 테스트와 Maker 입력만 `tools/msw/tests/` 및 `tools/msw/fixtures/`에 보관한다.

## 치료소·미니게임 진입과 종료 확인 (2026-09-14)

| 목적 | Navigate 액션 | 완료 후 소유권 |
|---|---|---|
| 치료소 | OPEN_LIFECYCLE | MODAL/LIFECYCLE (기존 화면 키 유지, OpenMode=ALL) |
| 스카우트 | OPEN_SCOUT | MODAL/SCOUT (OpenMode=SCOUT) |
| 미니게임 설정 | OPEN_MINIGAME_TEST | MODAL/MINIGAME_TEST (Maker 전용) |
| 미니게임 실행 | START_MINIGAME_TEST | MODAL/MINIGAME_TEST_RUN (유효 미리보기 필요) |

치료소의 슬롯 선택·업그레이드·취소 팝업은 FacilityManagementUI 내부 FacilityDialog이며 별도 Navigate 액션이 없다. FacilityClinicUILogic.Bind가 연결한 SlotAction·OpenUpgrade·CancelSlot·Confirm 경로를 확인한 뒤 내부 조작을 수행한다. X·바깥·ESC로 이 팝업을 닫아도 치료소 또는 스카우트 소유권은 유지된다. 소유권 로그와 실제 대원·작업·재료 상태를 각각 확인한다.

### 탐험 기록 버튼 검증

`OPEN_DUNGEON_EXPEDITION` 전환 완료 후 `ExpeditionDispatchUI/ScreenRoot/Window/HistoryButton`의 ButtonClickEvent를 전달한다. `OPEN_RUN_HISTORY` 전환 완료 및 `CurrentScreen=PRODUCT_HOME`, `CurrentProductSection=REPORT`를 확인하고 GetRunHistory 응답 후 내용 상태를 확인한다. 메인 HOME에는 기존 HistoryButton 엔티티가 없다.

- OPEN_WAREHOUSE: MANAGEMENT 소유권으로 통합 창고(EQUIPMENT/GROWTH_ITEMS)를 연다. WarehousePresentationLogic.SelectCategory는 6개 분류 버튼과 동일한 내부 조작 경로다. OPEN_MANAGEMENT는 CHARACTER로 복귀한다.


### 정비 상세 경로 (2026-09-15)

`Navigate("OPEN_MEMBER_DETAIL", JSONEncode({characterId=id, tab="OVERVIEW"}))`는 `MODAL/MEMBER_DETAIL`, `Navigate("OPEN_APPEARANCE", id)`는 `MODAL/APPEARANCE` 완료 로그를 기다린다. 기존 `OPEN_CHARACTER_META`의 완료 화면도 이제 `MEMBER_DETAIL`(기록 탭)이다. 갤러리 `SelectTab("INSTRUCTOR")`, 상세 `SelectDetailTab`, 외모 부위 버튼은 등록된 실제 콜백을 확인한 뒤 사용한다. 외모 저장·교관 배정·장비 분해의 서버 명령은 레이아웃 확인만을 위해 실행하지 않는다.

#### 2026-09-15 입력·목록·복귀 회귀 검증

**검증 범위 정정**: 아래 최초 검증의 ButtonClickEvent 전달은 콜백 검증이며 물리 클릭·입력 가림 해결의 증거가 아니다. `FINAL_TAB_*`도 콜백이 끝난 상태만 관찰했으므로 중간 프레임의 구 패널 노출·검은 깜빡임을 배제하지 못했다.

**후속 계층 수정 검증**:

- `OPEN_MANAGEMENT` 완료 전 `DE-MAINT STAGED detail=false legacyRail=false gallery=true`가 남는다. `EntityEnabledInHierarchyChangedEvent`를 연결한 뒤 진입·캐릭터/교관 왕복을 관찰했으며 구 CharacterRail·InstructorTab이 활성화되는 이벤트는 없었다.
- 상세 GROWTH/RECORD/OVERVIEW를 두 차례 순환했다. 모든 `VERIFY_DETAIL`에서 `dimOrderStable=true gallery=true appearanceRoot=false`였고, 전환 중 Gallery/DetailDim을 끄는 활성화 이벤트도 없었다.
- 외모의 구 Left/Center/Right는 비활성, 새 AvatarPreview의 부모는 AppearanceLayout이며 활성 상태였다. 10개 부위 버튼의 활성·Button.Enable·RaycastTarget을 확인했고, 활성 AppearanceLayout 하위의 비버튼 스프라이트 중 입력을 차단하는 것은 `VERIFY_DECORATIVE_BLOCKERS=0`이었다.
- 외모 → 상세 → 갤러리는 `RESTORE_L_HISTORY` 완료와 `HISTORY_RESTORED`로 확인했다. 뒤로가기 버튼 순서 보정 후 새 실행에서도 `FINAL_APPEARANCE backAbove=true oldLeft=false oldCenter=false oldRight=false`, FACE 페이지 응답과 완료 로그를 확인했다.
- Maker 빌드 오류 0(경고 16), 후속 실행 로그 오류 0. 스크린샷은 화면 전체 구성과 가림 확인에 사용했다. 실제 마우스 클릭의 입력 전달은 Maker 도구 제약으로 검증하지 못했으며 콜백·컴포넌트 상태 확인과 구분한다.

- 부위 버튼 `Part0..9` → `SelectCategory`, 카드 `Cards/Card1..12` → `SelectOption`, 좌우 버튼 → `ChangePage` 연결을 확인하고 ButtonClickEvent로 검증했다. 10개 부위 모두 활성 버튼과 일치하는 서버 페이지 응답을 확인했다.
- `FINAL_PAGE_UNCHANGED true`: 페이지 이동은 선택 외모를 변경하지 않았다. 얼굴 카드 선택은 요청/서버 계산/미리보기 적용 모두 인덱스 14로 일치했다.
- 전체 초기화 직후 이전 미리보기 응답은 `APPEARANCE_PREVIEW_DROPPED`로 무시됐으며 저장된 헤어 인덱스·실제 CostumeManager RUID가 일치했다.
- 갤러리 → 외모 변경 → 취소는 MANAGEMENT로, 상세 RECORD → 외모 변경 → 취소는 MEMBER_DETAIL/RECORD로, 이후 뒤로가기는 MANAGEMENT로 복원됐다. `TRANSITION_DONE`과 `HISTORY_RESTORED`를 함께 확인했다.
- 캐릭터/교관 버튼 왕복 시 `FINAL_TAB_I legacy=false`, `FINAL_TAB_C legacy=false portraits=12`를 두 차례 확인했다. 갱신할 필요 없는 GridView Refresh와 아바타 재적용을 제거했다.
- 최종 Maker 빌드 오류 0, 기존 경고 16; 초기화한 실행 로그의 오류 0. 외모 카드 화면·갤러리 스크린샷을 확인했다. 변경권 사용·구매·교관 배정의 저장 거래는 실행하지 않았다.
- 코드 리뷰에서 클릭 가림, 가상화 셀 재사용, 복귀 상태, 요청 소유권·정수 경계·페이지 상한·늦은 응답·캐시 무효화·초기화 취소를 점검했다. `audit_security_hardening.cjs`의 신규 페이지 RPC 항목은 해결됐지만 기존 `Exploration/Testing/MiniGameTestUILogic.Calculate`의 RPC 정책 및 전체 RPC 수 불일치 때문에 전역 검사는 실패 상태다.

### 레거시 독립 소대 편성 제거 검증 (2026-09-29)

- `SquadScreen` 하위 78개 엔티티와 전용 presenter·진입 함수·액션·방문 기록 등록을 제거했다. 현재 편성은 `OPEN_DUNGEON_EXPEDITION`의 대원 선택 단계를 사용한다.
- Maker에서 `rootAbsent=true`, `actionAbsent=true`, `directOpenAbsent=true`, `retiredPresenterAbsent=true`를 확인했다. 옛 액션은 `ROUTE_UNKNOWN`, `SHOW_BASE`에 옛 화면 키를 넘기는 우회 호출은 `BASE_SCREEN_UNKNOWN`으로 거부됐으며 `MODAL/PRODUCT_HOME`, `homeEnabled=true`, `modalCount=1`이 유지됐다.
- 현행 탐험 화면은 `TRANSITION_DONE action=OPEN_DUNGEON_EXPEDITION layer=MODAL screen=DUNGEON_EXPEDITION` 및 `ENTRY step=DUNGEON`으로 확인했다. 회귀 테스트 `dispatch_entry_boundary_regression.py` 3건 통과, Maker 빌드 오류 0·경고 48, 해당 최종 실행 로그 오류 0.
- 전체 `audit_ui_motion_input.cjs`는 별도 `PartyStatusHudUI`의 입력 차단 8건 때문에 실패 상태다. 삭제 대상 UI의 검사 실패는 없다.

### 정비·던전 선택 배치 보정 검증

OPEN_MANAGEMENT 완료 후 탭 TouchArea와 필터의 월드 좌표 간격은 12.2505로 양수였다. OPEN_DUNGEON_EXPEDITION 완료 후 안내문과 첫 행 간격은 45.5719로 양수, 일반 행은 이름과 지형·권장 전투력만 표시했다. MUTATION 선택에서 비개방 1·2·5번은 Button.Enable=false, 비개방 요일만 표시, 이름 빈 문자열·요약 비활성, SelectDungeon 호출 뒤 선택 불변이었다. 회색 표면 RUID는 d3c485285afd4d8b9b2c0cbbfd8bd88c였다. 개방 DUN_MUT_SNOW 선택 후 난이도 편집은 active=true·inside=true, 설명과의 간격 8.8204였다. 설명의 엔진 계산 높이 98.13이 확보한 108 안에 들어가 fits=true를 확인했다. 최종 Maker 빌드 오류 0(경고 48), 해당 새 실행 로그 오류 0. 물리 마우스 입력과 스크린샷 육안 검사는 수행하지 않았다. dispatch_closed_day_regression.py는 비개방/개방/일반 행 재사용·클릭 거부·초기 nil 목록을 검증한다.
