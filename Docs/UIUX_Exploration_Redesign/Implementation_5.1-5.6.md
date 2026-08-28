# 탐험 UI/UX 5.1~5.6 구현 기록

> 작업일: 2026-08-20
> 기준 문서: `Exploration_UIUX_Redesign_Plan.md` 5.1~5.6
> 범위: `탐험하기` 이후 소대·던전·대원·방식 선택, 자동 탐험, 수동 노드맵

## 구현 요약

### 5.1 소대 현황

- 세 소대를 `소대 번호/대원 3명 → 상태·편성·CP → 관리`의 동일한 가로 행으로 다시 배치했다.
- 각 대원은 별도 `AvatarGUIRendererComponent`와 `CostumeManagerComponent`를 가진 실제 UI 엔티티로 표시하며, 이름도 독립 텍스트로 렌더링한다. 화면용 합성 이미지는 사용하지 않았다.
- 중앙 정보 패널은 상태, 편성 인원, 소대 합산 CP를 분리해 긴 단일 버튼 문구와 저대비 문제를 제거했다.
- 행 전체는 기존 소대 선택/이어하기 입력을 유지하고, 우측 `관리`는 기존 편성 진입 동작을 유지한다.
- 수동·자동 탐험이나 작업 잠금 중에도 `관리`의 배치 위치는 유지하되 `ButtonComponent.Enable`만 끈다.
- 소대 avatar는 기존 roster appearance 프리로드가 완료된 뒤 9개 프리뷰에 적용하고, 준비 전에는 숨겨 기본 avatar가 번쩍이는 현상을 막는다.

#### 5.1.1 `관리` 소대 편성 — 2026-08-24

- `OPEN_SQUAD_FORMATION`의 대상 소대 ID로 저장된 편성을 불러와 하단 `선택 소대`의 1·2·3번 슬롯에 사전 선택한다.
- 중앙은 흰 카드 3개 대신 전신 avatar가 두 줄의 무대 위에 서는 5×2·10명 단위 페이지로 바꿨다. 이전/다음 페이지와 우측 avatar·능력치 상세를 유지하고, 이름·레벨·CP·선택/잠금 상태는 이름판 아래 독립 텍스트로 표시한다.
- 후보를 누르면 첫 빈 슬롯에 배치하고, 후보 또는 하단 선택 슬롯을 다시 누르면 해제한다. 3명 상태의 네 번째 선택은 자동 교체하지 않고 해제 안내를 표시한다.
- 중상, 수동·자동 탐험, 시설 작업, 레벨업 대기 잠금은 기존 dispatch 선택 정책과 같은 문구를 사용한다. 대상 소대 자체가 탐험 중이면 전체 편성 입력과 저장을 잠근다.
- 0명은 세 빈 자리와 `보유 대원이 없습니다`, `스카우트로 이동`을 표시한다. 1~2명은 부족 인원과 스카우트 경로를 표시하고 저장을 비활성화한다.
- 정확히 3명일 때만 기존 서버 권위 `RequestSetSquad`를 호출한다. 제출 중에는 모든 입력을 잠그며 성공 시 소대 현황으로 돌아가 최신 snapshot을 표시한다. 버전 충돌은 오류 확인 후 최신 snapshot을 다시 불러온다.
- `ExpeditionPresentationUI.ui`의 실제 panel/text/button/avatar 엔티티와 기존 forest sprite를 조합했으며 합성 UI 이미지는 사용하지 않았다. 하단 선택 소대는 페이지 이동과 관계없이 고정되고, 모바일 전용 접이식 상세 변형은 후속 범위다.

#### 5.1.1 `관리` 진입 라우팅 보정 — 2026-08-24

- 기존에는 `UIScreenCoordinatorLogic`이 `ForceBase("SQUAD")`만 수행하고, 별도 navigation event observer가 `OpenSquadFormation`을 호출했다. 두 subscriber의 실행 순서에 따라 편성 초기화가 이전 `DUNGEON_EXPEDITION` 모달 상태에서 차단될 수 있었다.
- `OPEN_SQUAD_FORMATION` handler가 `ForceBase("SQUAD") → OpenSquadFormation(payload)`을 순서대로 한 번 수행하도록 소유권을 통합했다.
- `ExpeditionCombatSessionOrchestratorLogic`의 중복 `OPEN_SQUAD_FORMATION` 분기를 제거해 `탐험하기 → 관리`가 항상 새 5×2 편성 UI와 하단 선택 소대로 이어지게 했다.

#### 5.1.1 최신 snapshot 단일 초기화 — 2026-08-25

- `OpenSquadFormation`이 `LOADING`을 먼저 활성화한 뒤 `SQUAD` 화면을 적용하도록 순서를 고쳤다.
- `SupportSetScreen`은 로딩 중에는 보관 중인 이전 `SnapshotJson`으로 편성 후보와 avatar를 초기화하지 않는다. 최신 `Load` 응답이 `SnapshotJson`을 교체하고 `CONTENT`로 전환한 뒤 편성 presenter를 직접 한 번만 초기화한다. 응답 처리에서 화면 라우팅을 다시 요청하지 않는다.
- 소대 현황의 `관리`와 `{0}소대` 제목은 `ui.dispatch.091`, `ui.dispatch.092`로 현지화했으며, 참조가 사라진 `ui.dispatch.013`은 로케일 카탈로그와 키 목록에서 함께 제거했다.

검증:

- 로케일 카탈로그 회귀 검사와 Phase 10 데이터 감사는 각각 통과했으며, 로케일 키와 `ContentLocaleKeys`는 2,151개로 일치한다. 전체 현지화 감사에 남은 실패는 이번 범위 밖 `ManualExplorationActivityPresenterLogic` 한 파일이다.
- Maker refresh 후 build Error는 0건이다. 기존 Warning 9건은 `AppendAuthoredMonsterDrops`, `ParseUnlockArgument`, `JsonString`에 남아 있으며 이번 변경 메서드와 겹치지 않는다.
- `_UIScreenStateLogic:Navigate("OPEN_DUNGEON_EXPEDITION", "")` 후 `_UIScreenStateLogic:Navigate("OPEN_SQUAD_FORMATION", "{\"squadId\":\"squad-02\"}")` 경로로 검증했다. 최종 소유권은 `layer=BASE screen=SQUAD`, `FormationInitialized=true`, loading/error overlay는 모두 false였다.
- 한 번의 진입에서 `FORMATION_INITIALIZE_DEFERRED` 1회 뒤 `FORMATION_INITIALIZED` 1회만 발생했다. 최신 snapshot의 roster 12명과 저장된 선택 3명을 사용했고 avatar appearance preload도 성공했으며 런타임 Error는 0건이었다.

> 2026-08-25 정정: 당시 현지화 감사의 남은 실패였던 `ManualExplorationActivityPresenterLogic` 사건 문구는 `LocaleAdventureData`의 `ui.manual.*`로 이관했고, 이후 `audit_localization.cjs`는 통과한다. 키 수는 그 이후 카탈로그 추가로 늘어났다. 위 2,151개와 실패 1건은 2026-08-25 편성 작업 시점의 기록이다.

#### 5.1.1 편성 화면 재배치와 액션 버튼 복구 — 2026-08-24

- 기존 `SquadBackButton`과 `SquadConfirmButton`은 엔티티와 입력 바인딩이 있었지만 표시 순서가 각각 4·5로 배경 `Window`의 23보다 낮아 실화면에서 완전히 가려졌다.
- 후보 영역을 5×2·10명 구조 안에서 압축하고, 우측 상세를 `제목 → avatar → 이름·CP → 상태 → 능력치` 순서로 다시 배치했다. 선택 소대 3칸과 상태 문구는 그 아래 독립 영역으로 분리했다.
- 1차 보정에서는 UUID와 기존 입력 바인딩을 유지한 `뒤로` 330×88, `편성 완료` 460×88 버튼을 화면 루트 하단에 고정하고 표시 순서를 각각 24·25로 올렸다. 이후 실화면 재현에서 이 방식이 충분하지 않아 아래 Window 내부 이동으로 대체했다.
- 보유 대원 0명 화면도 후보 영역과 같은 높이에 맞춰 빈 실루엣, 안내, `스카우트로 이동`이 선택 소대나 액션 버튼과 겹치지 않게 다시 배치했다.
- `ui.expedition.065`, `ui.expedition.066`의 한국어/영문 문구를 각각 `편성 완료`/`Complete Formation`, `뒤로`/`Back`으로 정리했다.

#### 5.1.1 액션 버튼 Window 내부 이동 — 2026-08-24

- 루트 형제 버튼의 표시 순서를 높이는 1차 보정 뒤에도 Maker 실화면에서 두 버튼이 보이지 않는 문제가 재현됐다.
- `SquadScreen/SquadBackButton`, `SquadScreen/SquadConfirmButton`을 제거하고 `SquadScreen/Window/ActionBar/BackButton`, `SquadScreen/Window/ActionBar/ConfirmButton`으로 다시 생성한다.
- 새 버튼 UUID를 `ExpeditionPresentationUILogic`과 `ExpeditionPresentationUIViewBindingLogic`에 주입하고, presenter의 텍스트·활성화 경로와 `LocalizedUIBindingData`를 새 경로로 함께 갱신한다.
- `ConfirmButton`은 기존 `OnSquadConfirm → SupportOnSquadConfirm → RequestSetSquad` 저장 흐름을, `BackButton`은 기존 `OnSquadBack → OPEN_DUNGEON_EXPEDITION` 복귀 흐름을 그대로 사용한다.

### 5.2 던전 선택

- 던전 카드를 누르는 즉시 다음 단계로 넘어가던 동작을 `선택 → 상세 확인 → 선택완료`로 변경했다.
- 선택한 카드에 별도 marker를 표시하고, 테마·노드 수·권장 전투력·예상 시간·현재 소대 전투력·환경 요약을 하단에 보여 준다.
- 기존 `ConfirmMembersButton`을 던전과 대원 단계가 함께 쓰는 확인 버튼으로 재사용해 버튼 경로와 UUID 계약을 유지했다.
- 등급 버튼은 `SelectedGrade`, 던전 버튼은 `SelectedDungeon.dungeonId`를 기준으로 매번 선택 색상을 다시 계산한다. 따라서 각 그룹에서 실제 선택된 버튼 하나만 강조된다.
- `.ui`에 저장되어 있던 하급·첫 번째 던전의 어두운 전용 배경 RUID와 정적 어두운 글자색을 제거하고, 7개 버튼의 기본 배경 RUID·배경색·글자색을 중립 상태로 통일한다.
- 버튼의 엔진 포커스 선택 상태는 유지 강조에 사용하지 않으며, hover·pressed 피드백과 게임의 단일 선택 상태를 분리한다.
- 하급의 초록 이끼 숲·붉은 재 동굴·잊힌 석문 유적은 `PresentationAssetData`의 `DUNGEON` 행에서 background RUID를 조회하고 현재 맵 `BackgroundComponent`의 template 배경으로 적용한다.
- 탐험 선택 화면은 맵 루트 또는 직계 `Background` 자식에서 컴포넌트를 찾고, 최초 적용 직전에 현재 배경 타입과 타입별 원본 값을 한 번 캡처한다. 현재 타입이 `Template`이 아니어도 선택 배경을 적용하며, 등급 변경·미지정 던전 선택·화면 종료에서 타입별 API로 원래 상태를 복원한다.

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
- `ui/ExpeditionPresentationUI.ui`
- `RootDesk/MyDesk/Expedition/UI/ExpeditionPresentationUILogic.mlua`
- `RootDesk/MyDesk/Expedition/Presentation/ExpeditionPresentationSupportLogic.mlua`
- `RootDesk/MyDesk/Expedition/Presentation/ExpeditionFormationPresenterLogic.mlua`
- `RootDesk/MyDesk/Expedition/Presentation/ExpeditionCombatSessionOrchestratorLogic.mlua`
- `RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenCoordinatorLogic.mlua`
- `RootDesk/MyDesk/Expedition/UI/Policy/ExpeditionDispatchSelectionPolicyLogic.mlua`
- `RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv`
- `RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv`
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

### 5.1 소대 행 재배치 재검증

- UIBuilder strict write와 `ui_lint`를 125개 엔티티 기준으로 통과했다.
- `audit_ui_qa`에서 `ExpeditionDispatchUI`의 실패, 경고, 작은 글자, 의심 alpha가 모두 0건이다.
- Maker refresh 후 build error 0건, 변경 메서드 diagnostic 0건을 확인했다. 프로젝트 전체의 기존 warning 9건은 이번 변경 메서드와 겹치지 않는다.
- `_UIScreenStateLogic:Navigate("OPEN_DUNGEON_EXPEDITION", "{}")`로 소대 현황을 열어 실제 대원 avatar 3명, 이름, 상태, 편성 인원, CP, 고정 `관리` 버튼과 상·하단 문구의 대비를 스크린샷으로 확인했다.
- 런타임 로그에서 `DE-DISPATCH SQUAD_OVERVIEW_READY previews=9`, `DE-DISPATCH ROSTER_AVATAR_READY count=3`을 확인했고 Error/Warning은 0건이었다.
- 당시 첫 소대 `관리` 입력에서 `OPEN_SQUAD_FORMATION` 이벤트 전환까지만 확인했으며, 새 `SquadScreen` 소유권과 데이터 초기화의 순서는 분리 검증하지 못했다. 이후 실제 화면 불일치 제보를 기준으로 라우팅 경쟁 상태를 보정했다.

### 5.1.1 관리 편성 정적 검증

- UIBuilder strict write를 199개 전체 엔티티, 편성 화면 하위 123개 엔티티 기준으로 통과했다.
- `ui_lint` 오류는 0건이다. 편성 화면에서 남은 경고 2건은 입력 요소가 아닌 전체 Window 배경의 PC 상단 예약영역 교차이며, 텍스트·카드·버튼 겹침과 24px 미만 텍스트는 0건이다.
- `audit_localization`에서 이번 변경의 미등록 키·누락 경로·고아 정적 문구를 모두 제거했다. 전체 감사에는 이번 범위 밖 기존 코드 하드코드 3건이 남아 있다.
- `audit_release`의 편성 presenter, presentation support/UI 클래스 예산과 `LocalizedUIBindingData` 행 수 계약을 통과했다. 전체 감사 종료 코드는 기존 프로젝트 부채 때문에 1이다.
- 이 세션에는 Maker runtime MCP가 연결되어 있지 않아 `Navigate("OPEN_SQUAD_FORMATION", payload)` 실화면·입력 재검증은 수행하지 못했다.
- 라우팅 보정 후 정적 검색에서 `OpenSquadFormation`의 navigation 호출자는 `UIScreenCoordinatorLogic` 한 곳만 남았고, `git diff --check`를 통과했다.
- 프로젝트 전체 `audit_release`는 실행했으나 기존 아키텍처·현지화·데이터 감사 부채 때문에 종료 코드 1이다. 라우팅 보정 자체는 화면 엔티티나 localization key를 늘리지 않았으며, 이후 편성 화면 재배치와 두 버튼 문구 변경은 아래 별도 검증에 기록했다.

### 5.1.1 편성 화면 재배치 정적 검증

- UIBuilder strict write를 200개 전체 엔티티 기준으로 통과했다. 루트 형제 버튼 2개를 제거하고 `Window/ActionBar`와 그 자식 버튼 2개를 추가했으며, 두 번째 후보 행과 페이지 표식을 조정해 액션 바 위 콘텐츠 겹침을 없앴다.
- `ui_lint`는 대상 편성 화면에서 버튼·텍스트 겹침과 작은 입력 영역을 보고하지 않았다. 편성 `Window`의 PC 상단 예약영역 경고 2건은 전체 화면 배경에 대한 기존 경고다.
- `audit_ui_qa`에서 `ExpeditionPresentationUI`의 작은 글자와 의심 alpha는 0건이며 대상 UI 실패도 0건이다. 전체 감사는 다른 화면의 기존 항목 때문에 종료 코드 1이다.
- 새 `뒤로` UUID `c7d5f377-b331-4bd8-8785-15e8ce8fb98d`와 `편성 완료` UUID `19e87742-9f05-43df-ba2b-2e80f6187e5f`가 UI facade·view binding과 일치하는지 확인했다. 두 버튼은 `Window/ActionBar`의 실제 자식이며 높이 88px이다.
- 정적 assertion으로 이전 루트 경로가 제거됐고 presenter·현지화 바인딩이 새 경로만 참조함을 확인했다. 저장은 `OnSquadConfirm → SupportOnSquadConfirm → RequestSetSquad`, 뒤로 가기는 `OnSquadBack → OPEN_DUNGEON_EXPEDITION` 흐름을 사용한다.
- `audit_localization`에서 변경한 두 키와 UI binding은 정상이며, 전체 감사에 남은 실패 3건은 이번 범위 밖 기존 `.mlua` 하드코드다.
- 현재 세션에는 Maker runtime MCP가 연결되어 있지 않아 실제 `탐험하기 → 관리` 클릭 화면과 버튼 입력은 재검증하지 못했다.

### 5.2 선택 강조 상태 정적 검증

- `ExpeditionDispatchUI`를 UIBuilder로 다시 열어 등급 4개와 던전 3개 버튼의 기본 배경 RUID·배경색·글자색이 모두 같은 중립 상태이고 `Selectable=false`인지 assertion으로 확인했다.
- UIBuilder strict write와 `ui_lint`를 125개 엔티티 기준으로 통과했다. 대상 UI는 `audit_ui_qa`에서 작은 글자와 의심 alpha가 0건이며 실패 목록에도 포함되지 않았다.
- `ExpeditionDispatchUILogic` 정적 assertion으로 4개 등급 비교, `SelectedDungeon.dungeonId` 비교, 선택 marker와 버튼 색상의 동일 boolean 사용, 포커스 선택 분리를 확인했다.
- `git diff --check`를 통과했다. 전체 `audit_ui_qa`와 `audit_localization`의 종료 코드 1은 다른 UI의 기존 항목과 기존 `.mlua` 하드코드 3건 때문이다.
- 현재 세션에는 Maker runtime MCP가 연결되어 있지 않아 `탐험하기 → 소대 선택 → 상급 → 두 번째 던전` 실제 클릭 화면과 `DE-DISPATCH GRADE_VISUAL`·`DE-DISPATCH DUNGEON_VISUAL` 로그는 확인하지 못했다.

### 5.2.1 하급 던전 선택 배경 정적 검증 — 2026-08-26

- 계정 소유 리소스 메타데이터에서 세 RUID가 모두 `background` 타입임을 확인했으며, 각각 초록 이끼 숲·붉은 재 동굴·잊힌 석문 유적의 `SELECT_BACKGROUND` 행으로 한 번씩만 등록했다.
- 정적 assertion으로 `PresentationAssetData → PresentationAssetCatalogLogic:FindRuid → BackgroundComponent:ChangeBackgroundByTemplateRUID` 호출을 확인했다. 최초 구현의 원본 template 전용 캡처 조건은 실제 비템플릿 맵에서 적용까지 차단했으므로 제거하고, 타입별 원본 상태 캡처·복구로 교체한다. 실행 로직에는 세 RUID를 하드코딩하지 않는다.
- 소대 단계 복귀, 등급 변경, 미지정 던전, 화면 닫기·세션 초기화·수동/자동 탐험 전환에서 원래 배경으로 복구하도록 확인했다.
- `ui_lint` 오류는 `ExpeditionDispatchUI`와 `ExpeditionPresentationUI` 모두 0건이고 `git diff --check`를 통과했다. `any`/self-injection 지표는 변경 전후 모두 0건으로 동일하다.
- 프로젝트 전체 `audit_ui_qa`, `audit_localization`, `audit_release`는 실행했으나 다른 화면의 기존 UI QA 항목, 기존 한글 하드코딩 3건, 기존 아키텍처·데이터 부채 때문에 종료 코드 1이다. 이번 대상 `ExpeditionDispatchUI`는 작은 글자·의심 alpha 0건이며 실패 목록에 포함되지 않았다.
- 현재 세션에는 Maker runtime MCP가 연결되어 있지 않아 `탐험하기 → 캐릭터 → 하급 → 던전 선택` 실제 클릭 화면과 `DE-DISPATCH BACKGROUND_APPLIED`·`BACKGROUND_RESTORED` 로그는 재검증하지 못했다.

### 5.2.2 배경 컴포넌트 해석 및 비템플릿 대응 — 2026-08-26

- 기존 `BACKGROUND_CAPTURE_SKIPPED reason=NON_TEMPLATE`는 컴포넌트 없음·비템플릿·빈 RUID를 한 조건으로 묶어 실제 원인을 구분하지 못했다. `map01` 정적 구조에서 `BackgroundComponent`가 맵 루트가 아닌 `/maps/map01/Background` 자식에 있음을 확인했다.
- 배경 탐색을 `현재 맵 루트 → 직계 Background 자식` 순서로 수행한다. 캡처 실패 조건은 두 위치 모두 컴포넌트가 없는 경우로만 제한하고, 현재 타입·Template RUID·SolidColor·Web URL·gradient 색상/비율을 상태 스냅샷으로 보존한다.
- 선택 배경은 현재 타입과 무관하게 적용한다. 복구는 원본 타입이 `Template/SolidColor/Web/Gradient`이면 대응 `ChangeBackgroundBy*` API를 사용하고, 공개 복구 API가 없는 `Sprite/Unknown`은 보존된 원본 Template RUID 폴백과 진단 로그를 사용한다.
- `map01` 정적 assertion에서 `/maps/map01/Background`, `Type=1`, 원본 Template RUID `60741c3333334297b9f211939e02a4fc`를 확인했고, mLua 메서드 추출·배경 해석/적용/복구 계약·`git diff --check`를 통과했다.
- 전체 `audit_localization`과 `audit_release`의 종료 코드 1은 기존 한글 하드코딩 3건과 기존 아키텍처·데이터 부채 때문이다. 이번 수정은 새 현지화 키·UI 엔티티·RUID 리터럴을 추가하지 않았다.
- 현재 세션에는 Maker runtime MCP가 연결되어 있지 않아 수정 후 실제 클릭 재검증은 수행하지 못했다. 성공 시 `BACKGROUND_CAPTURED`, `BACKGROUND_APPLIED`, 이탈 시 `BACKGROUND_RESTORED` 로그가 순서대로 기록되어야 한다.
