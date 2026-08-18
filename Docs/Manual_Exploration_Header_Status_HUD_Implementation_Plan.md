# Manual Exploration Header Status HUD Implementation Plan

## 1. 목적과 최종 결론

이 문서는 `ui/ManualExplorationUI.ui`의 수동 탐험 화면에서 `CommandPanel`에 밀집되어 있던 보급품, 기동력, 던전 폐쇄 잔여 시간, 탈출 포트 개방 상태를 상단 HUD로 분리하고, 중복 HP 및 장문의 게이지 문자열을 제거하기 위한 상세 구현 계획이다.

이번 작업의 최종 구조는 다음과 같이 고정한다.

1. 새 HUD 컨테이너 `ScreenRoot/Window/HeaderStatus`는 **`Window`의 자식**으로 둔다.
   - 이유: 수동 탐험의 `Window`가 조우 접근 연출 등에서 `Enable=false`가 될 때 새 HUD도 자연스럽게 함께 사라져 화면 소유권을 따로 복제하지 않는다.
   - `Window` 상단은 화면 상단보다 40px 아래이고, `PartyStatusHudUI`의 플레이어 초상화 HUD 상단은 화면 상단보다 24px 아래이므로 두 HUD의 상단 Y 차이는 **16px**뿐이다.
2. `HeaderStatus`는 `top-right`, `pos:[-300, 0]`, `pivot:[1,1]`, `rect_size:[420,128]`로 배치한다.
   - 화면 좌표 기준 영역은 `x=200..620`, `y=372..500`이다.
   - MSW PC 상단 우측 예약 영역의 시작선인 화면 우측 약 220px 구간보다 충분히 왼쪽이다.
3. 1행은 132x52 칩 세 개를 12px 간격으로 둔다.
   - 보급품: MSW 공식 고기 아이콘 `8f60ea094565421192284c7b364382d5`
   - 기동력: MSW 공식 날개 신발/헤이스트 아이콘 `8d9f209bbfe14892ba1fa25e88fa446e`
   - 폐쇄 시계: MSW 공식 시계 아이콘 `d90898f3f65541f6ab9a24806eb166a5`
4. `PortStatusBadge`는 시계 칩 아래에 우측 정렬한다.
   - `HeaderStatus` 기준 `top-right`, `pos:[0,-64]`, `pivot:[1,1]`, `rect_size:[320,64]`
   - 화면 좌표 기준 `x=300..620`, `y=372..436`
   - 닫힘 상태는 갈색/중립색, 개방 상태는 초록색 하이라이트로 전환한다.
5. 기존 `CloseButton`은 `Window` 기준 `top-right`, `pos:[-200,-62]`로 우측 이동한다.
   - 화면 좌표 기준 `x=632..720`, `y=350..438`
   - `PortStatusBadge`와 12px 수평 간격을 확보하고, PC 상단 우측 예약 영역보다 20px 이상 왼쪽에 유지한다.
6. `CommandPanel/GaugeText`는 UI 트리와 바인딩에서 제거한다.
   - `BuildHeader().gauge`는 요청대로 `""`를 반환해 구형 DTO 의미를 더 이상 표시하지 않음을 명시한다.
   - HP%, action gauge, 탈진, 시야, 패배/약탈 진단 문자열을 새 상단 칩에 다시 몰아넣지 않는다.
7. `StatusText`는 제거하지 않는다.
   - 현재 로딩, 요청 오류, 이동 차단 사유, 자동 재생 진행률 등 여러 경로가 직접 쓰는 **운영 피드백 표면**이므로 유지한다.
   - 정기 `BuildHeader` 렌더에서는 현재 노드/행동 정도만 남긴 간결한 상태문으로 축소하고, 폐쇄/보급/기동/포트 정보는 제거한다.
8. 수동 탐험 중 `pendingEncounter.kind == "SQUAD"`이면 `HeaderStatus`를 일시 숨긴다.
   - `PartyStatusHudUI`의 `RivalPartyRoot`가 같은 조건에서 화면 우측 상단 `[-240,-24]`에 활성화되므로 두 HUD가 겹치는 것을 방지한다.
   - 조우 해제 후 다음 `SupportRender()`에서 즉시 다시 표시한다.
9. UI 바인딩은 `build_manual_exploration_ui.cjs`의 `b.write(..., {bind})`와 `generate_priority1_view_bindings.cjs`를 통해 재생성한다. 생성된 `ManualExplorationUIViewBindingLogic.mlua`를 수작업 소스로 취급하지 않는다.
10. 이 변경은 화면 UI/프레젠테이션만 다루며 `.map`, Body/physics, TileMapMode를 변경하지 않는다. 따라서 map-mode별 플랫폼 규칙은 이번 구현 범위에 적용되지 않는다.

---

## 2. 현재 구조에서 확인한 사실

### 2.1 `ManualExplorationUI` 실제 좌표

`tools/msw/builders/build_manual_exploration_ui.cjs`와 현재 `ui/ManualExplorationUI.ui`를 UIBuilder로 확인한 기준이다.

| 요소 | 부모 | 앵커/위치 | 크기 | 화면 기준 주요 영역 |
|---|---|---|---:|---|
| `ScreenRoot` | UIGroup | stretch | 1920x1080 | 전체 화면 |
| `Window` | `ScreenRoot` | center `[0,0]` | 1840x1000 | x `-920..920`, y `-500..500` |
| `MapPanel` | `Window` | center `[-245,-45]` | 1320x790 | x `-905..415`, top y `350` |
| `CommandPanel` | `Window` | center `[650,-45]` | 430x790 | x `435..865`, top y `350` |
| `ThemeBadge` | `Window` | top-center `[0,-54]` | 420x58 | x `-210..210`, y `388..446` |
| `CloseButton` 현재 | `Window` | top-right `[-290,-62]` | 88x88 | x `542..630`, y `350..438` |

`Window` 위쪽에는 화면 y `350..500`의 150px 상단 띠가 있고, 새 HUD를 이 띠 안에서 해결하면 `MapPanel`/`CommandPanel` 본문을 침범하지 않는다.

### 2.2 `PartyStatusHudUI` 실제 좌표와 충돌 조건

`PartyStatusHudPresentationRuleData.csv`의 현재 값은 다음과 같다.

- `HUD_TOP_INSET=24`
- `HUD_LEFT_INSET=24`
- `HUD_RIGHT_INSET=240`
- 플레이어/라이벌 루트 크기 `492x204`

현재 UIBuilder 결과:

- `PlayerPartyRoot`: 화면 `x=-936..-444`, `y=312..516`
- `RivalPartyRoot`: 화면 `x=228..720`, `y=312..516`

`PartyStatusHudUILogic:PresentManual()`은 `PartyStatusHudViewPolicyLogic:BuildManualPresentDto()`의 `rivalVisible`을 따라 `RivalPartyRoot`를 켠다. 현재 `rivalVisible` 조건은 `party.pendingEncounter.kind == "SQUAD"`이고 `rivalHud`가 존재하는 경우다.

따라서 새 수동 탐험 HUD를 단순히 화면 `top-right [-240,-24]`에 고정하면 SQUAD 조우 시 `RivalPartyRoot`와 겹친다. 새 `HeaderStatus`는 `Window` 자식으로 두되, `BuildHeader`/Presenter가 동일한 SQUAD 조건에서 루트를 숨기는 정책을 가져야 한다.

### 2.3 현재 헤더 데이터 파이프라인

현재 호출 순서는 다음과 같다.

```text
ManualExplorationMapGraphPresenterLogic:SupportRender()
  -> ManualExplorationMapViewPolicyLogic:BuildHeader(run, manual, dungeonName)
  -> ManualExplorationMapPresenterLogic:ApplyHeader(header, TitleText, StatusText, GaugeText)
  -> 나머지 map/context/rival/encounter 렌더
  -> PartyStatusHudUILogic:PresentManual(party)
```

`BuildHeader()`는 이미 다음 호환 계산을 가지고 있다.

- 폐쇄 v2: `collapseTick - elapsedTicks`
- 폐쇄 legacy: `collapseTurn - turn`
- 포트 v2: `portOpenTick - elapsedTicks`
- 포트 legacy: `portOpenTurn - turn`

이 계산식을 새 HUD에서도 그대로 단일 소스로 사용하고, UI에서 별도로 카운트다운을 재계산하지 않는다.

### 2.4 `StatusText`와 `GaugeText`의 실제 사용 차이

`GaugeText`는 현재 다음 두 곳에서만 사용된다.

- `ManualExplorationUILogic.mlua`의 UUID-backed property
- `ManualExplorationMapGraphPresenterLogic -> ApplyHeader()`

반면 `StatusText`는 다음과 같은 여러 경로에서 직접 쓰인다.

- no-data/loading 상태
- 이동 차단/요청 결과 상태
- 자동 재생 진행률
- request poll 상태/복구 메시지

따라서 `GaugeText`는 안전하게 제거 가능하지만 `StatusText`는 남겨야 한다.

### 2.5 바인딩 생성 파이프라인

현재 `ManualExplorationUILogic.mlua`의 UUID-backed property를 기준으로:

1. `build_manual_exploration_ui.cjs`의 `b.write(..., { bind: ... })`가 UI entity UUID를 property 기본값에 주입한다.
2. `tools/msw/generate_priority1_view_bindings.cjs`가 `property <Type> <Name> = "<36-char UUID>"` 형식을 스캔한다.
3. `ManualExplorationUIViewBindingLogic.mlua`를 canonical UUID 기반 어댑터로 재생성한다.

UIBuilder의 binding injector는 빈 문자열 기본값도 선언으로 인식하므로, 신규 property는 최초 구현 시 `= ""`로 선언하고 UI 빌더를 먼저 실행하면 된다. 그 다음 generator가 실제 36자리 UUID를 읽는다.

현재 생성 어댑터는 `count=71`이다. 이 계획대로 `GaugeText` 1개를 제거하고 `HeaderStatusRoot + 4 text` 5개를 추가하면, **현재 베이스라인에서는 생성 count=75**가 된다. 동시 변경이 들어오면 절대 숫자보다 property 집합 일치 여부를 우선 검증한다.

---

## 3. 신규 UI 트리 및 정확한 배치 명세

### 3.1 권장 트리

```text
ScreenRoot
└─ Window
   ├─ ThemeBadge
   ├─ HeaderStatus                         Entity, displayOrder 950
   │  ├─ SupplyChip                       132x52
   │  │  ├─ Icon                          meat RUID
   │  │  └─ Value                         HeaderSupplyText
   │  ├─ MobilityChip                     132x52
   │  │  ├─ Icon                          winged-shoe RUID
   │  │  └─ Value                         HeaderMobilityText
   │  ├─ ClosureChip                      132x52
   │  │  ├─ Icon                          clock RUID
   │  │  └─ Value                         HeaderClosureText
   │  └─ PortStatusBadge                  320x64, Sprite + Text on same entity
   │                                      HeaderPortText
   ├─ CloseButton                         displayOrder 1000
   ├─ MapPanel
   └─ CommandPanel
      ├─ StatusText                       유지, 간소화
      ├─ RivalSummaryText                 유지
      ├─ LegendText                       유지
      ├─ Action1Button / Action2Button    유지
      ├─ InventoryButton                  유지
      └─ EscapeButton                     유지
```

`GaugeText`는 트리에서 제거한다.

### 3.2 `HeaderStatus` 루트

```text
anchor: top-right
pivot: [1, 1]
pos: [-300, 0]
rect_size: [420, 128]
display_order: 950
enable: true
```

화면 좌표 환산:

- `Window` top-right = `(920, 500)`
- `HeaderStatus` top-right = `(620, 500)`
- `HeaderStatus` left = `620 - 420 = 200`
- `HeaderStatus` bottom = `500 - 128 = 372`

즉 화면 기준 `x=200..620`, `y=372..500`이다.

플레이어 초상화 HUD의 top y는 516이므로 새 HUD는 16px 아래다. `Window` 내부에 완전히 들어가면서도 요청한 “좌측 상단 초상화와 비슷한 Y 라인”을 만족하는 최소 오프셋이다.

### 3.3 1행 칩

공통 크기:

```text
rect_size: [132, 52]
anchor: top-left
pivot: [0, 1]
```

| 칩 | `HeaderStatus` 로컬 pos | 화면 x | 화면 y |
|---|---:|---:|---:|
| `SupplyChip` | `[0,0]` | `200..332` | `448..500` |
| `MobilityChip` | `[144,0]` | `344..476` | `448..500` |
| `ClosureChip` | `[288,0]` | `488..620` | `448..500` |

칩 간격은 12px이다.

각 칩 권장 내부 구조:

- 배경: `b.panel`, 짙은 갈색/검정 계열, alpha 약 0.88, `raycast:false`
- 아이콘:
  - `anchor:"middle-left"`
  - `pos:[10,0]`
  - `rect_size:[40,40]`
  - `raycast:false`
- 값 텍스트:
  - `anchor:"middle-right"`
  - `pos:[-8,0]`
  - `rect_size:[74,44]`
  - 26px bold, Maple, BestFit true, min size 20 이상
  - 밝은 크림색 + 기존 UI와 동일한 어두운 outline 사용

보급품은 정보 손실을 막기 위해 `현재/최대`를 기본안으로 한다. 예: `12/30`.

기동력은 정수 값만 표시한다. 예: `14`.

폐쇄는 현재 clock schema에 맞는 단위를 붙인다.

- v2: `63틱`
- legacy v1: `8행동`

### 3.4 `PortStatusBadge`

`PortStatusBadge`는 `b.sprite(..., { text: ... })` 패턴으로 **SpriteGUIRenderer + TextGUIRenderer를 같은 entity에 둔다**. 이 구조는 `HeaderPortText.Entity.SpriteGUIRendererComponent`로 배경색을 바꿀 수 있어 별도 badge Entity binding이 필요 없다.

```text
anchor: top-right
pivot: [1, 1]
pos: [0, -64]
rect_size: [320, 64]
display_order: 951
```

화면 기준:

- right = 620
- left = 300
- top = 436
- bottom = 372

문구:

- 닫힘 v2: `탈출포트 개방까지 24틱`
- 닫힘 legacy: `탈출포트 개방까지 3행동`
- 개방: `휴식 노드를 찾아 탈출할 수 있습니다!`

스타일:

- 닫힘: 기존 탐험 UI의 갈색 계열 중립색
- 개방: 명확한 초록색 하이라이트
- 텍스트: 22px bold, BestFit true, min 18px
- open copy가 한 줄에서 너무 길면 폭을 더 늘리는 대신 `휴식 노드를 찾아\n탈출할 수 있습니다!`처럼 2행을 허용한다. 320x64 안에서 min 18px 이하로 줄이지 않는다.

### 3.5 `ThemeBadge`, `CloseButton`, panel과의 충돌 계산

`ThemeBadge` 화면 영역은 `x=-210..210`, `y=388..446`이다.

- `HeaderStatus` 1행은 y `448..500`이므로 ThemeBadge와 2px 수직 간격이 있다.
- `PortStatusBadge`는 x `300..620`이므로 ThemeBadge와 수평으로 분리된다.

`CloseButton`은 다음으로 이동한다.

```text
anchor: top-right
pivot: [1,1]
pos: [-200,-62]
rect_size: [88,88]
```

화면 영역:

- x `632..720`
- y `350..438`

따라서:

- `PortStatusBadge` right 620 ↔ `CloseButton` left 632: **12px gap**
- Header 1행 right 620 ↔ Close left 632: **12px gap**
- `CommandPanel` top y 350 ↔ Port badge bottom y 372: **22px gap**
- PC top-right reserved zone는 화면 우측 약 220px, 즉 x 약 740 이상이므로 CloseButton right 720도 예약 영역 밖이다.

이 배치는 Header/Theme/Close/CommandPanel을 모두 기존 1840x1000 Window 상단 띠 안에서 해결한다.

### 3.6 SQUAD 조우 충돌 정책

`PartyStatusHudUI/RivalPartyRoot`는 화면 `x=228..720`, `y=312..516`을 차지한다. 새 Header와 직접 겹친다.

따라서 `BuildHeader()`가 다음 semantic flag를 반환한다.

```text
headerStatusVisible = not (
  party.pendingEncounter ~= nil
  and party.pendingEncounter.kind == "SQUAD"
)
```

`ApplyHeader()`는 `HeaderStatusRoot.Enable = header.headerStatusVisible`로 적용한다.

이렇게 하면:

1. 평상시: 상단 상태 HUD 표시
2. SQUAD 조우 발생: 경쟁 소대 초상화가 우선, Header 숨김
3. 조우 해소: 다음 Render에서 Header 즉시 복구

이 정책은 `PartyStatusHudViewPolicyLogic:BuildManualPresentDto()`의 실제 rival-visible 조건과 맞춰 유지한다. 향후 `rivalVisible` 조건이 변경되면 두 정책을 함께 검토한다.

---

## 4. `build_manual_exploration_ui.cjs` 변경 계획

대상:

- `tools/msw/builders/build_manual_exploration_ui.cjs`

### 4.1 RUID 상수 추가

`R` 테이블에 아래 세 항목을 추가한다.

```text
supply:       8f60ea094565421192284c7b364382d5
mobility:     8d9f209bbfe14892ba1fa25e88fa446e
closureClock: d90898f3f65541f6ab9a24806eb166a5
```

아이콘은 SpriteGUIRenderer에만 사용하고 배경/레이아웃은 기존 `panel`, `paper`, 색상 토큰을 사용한다.

### 4.2 HeaderStatus 생성

`ThemeBadge` 생성 뒤, `MapPanel`/`CommandPanel` 본문보다 높은 display order로 `HeaderStatus`를 만든다.

권장 순서:

1. `HeaderStatus` empty/container
2. 세 chip panel
3. 각 icon sprite
4. 각 value text
5. `PortStatusBadge` sprite + integrated text
6. `CloseButton` 위치 patch

UIGroup을 중첩하지 않는다. `HeaderStatus`는 `b.empty`, 칩은 `b.panel`/`b.sprite`로 구성한다.

### 4.3 `GaugeText` 제거

기존:

```text
ScreenRoot/Window/CommandPanel/GaugeText
```

를 제거한다.

Builder가 기존 `.ui`를 `UIBuilder.read()`로 읽으므로, 반복 실행 안전성을 위해 다음 의미의 방어 코드를 둔다.

```text
if (b.find(".../GaugeText")) b.remove(".../GaugeText")
```

그리고 `b.write(... bind.props)`에서 `GaugeText` 항목도 제거한다.

### 4.4 `StatusText` 간소화

`StatusText`는 유지하되, 정기 header status와 transient request/status 메시지를 읽기 쉽게 한다.

권장 authored layout:

```text
anchor: top-center
pos: [0,-48]
rect_size: [370,72]
font size: 26
BestFit: true
min size: 20+
```

정기 BuildHeader status는 `현재 <node> · 행동 <n>` 수준으로 줄인다. 로딩/오류/자동재생 문구가 들어올 때도 같은 박스가 충분히 읽히는지 Maker에서 확인한다.

### 4.5 CommandPanel 남은 정보 재배치

`GaugeText` 제거 후 상단 여백을 회수한다.

권장 1차 좌표:

- `RivalSummaryText`: top-center `pos:[0,-138]`, 기존 크기 유지
- `LegendText`: top-center `pos:[0,-210]`, 기존 크기 유지
- `Action1Button` / `Action2Button`: 우선 기존 위치 유지
- `InventoryButton`, `EscapeButton`: 기존 bottom 배치 유지

목표는 통계 텍스트를 다시 채우는 것이 아니라, 경쟁 소대 요약/범례/행동 버튼만 남는 단순한 명령 패널로 만드는 것이다.

### 4.6 binding map

`b.write(..., { bind: { props: ... }})`에 다음을 추가한다.

```text
HeaderStatusRoot   -> ScreenRoot/Window/HeaderStatus
HeaderSupplyText   -> ScreenRoot/Window/HeaderStatus/SupplyChip/Value
HeaderMobilityText -> ScreenRoot/Window/HeaderStatus/MobilityChip/Value
HeaderClosureText  -> ScreenRoot/Window/HeaderStatus/ClosureChip/Value
HeaderPortText     -> ScreenRoot/Window/HeaderStatus/PortStatusBadge
```

`GaugeText`는 제거한다.

### 4.7 Builder lint 기준

`b.write()`는 현재 `lint:true`, `strict:true`, `lint_verbose:true`이므로 그대로 유지한다.

특히 다음 lint가 없어야 한다.

- `L005`: parent overflow
- `L012`: desktop reserved-zone collision
- `L025`: orphan parent
- `L029`: nested UIGroup
- `L030`: root-level text-over-box 구조 경고

새 Header는 `Window` 안에 완전히 들어가므로 L005 회피가 가능하고, right edge가 620/720이므로 top-right reserved zone과도 분리된다.

---

## 5. `ManualExplorationUILogic.mlua` property 및 바인딩 계획

대상:

- `RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua`

### 5.1 신규 property

`StatusText` 주변에 다음 property를 선언한다.

```text
property Entity HeaderStatusRoot = ""
property TextGUIRendererComponent HeaderSupplyText = ""
property TextGUIRendererComponent HeaderMobilityText = ""
property TextGUIRendererComponent HeaderClosureText = ""
property TextGUIRendererComponent HeaderPortText = ""
```

빈 문자열은 최초 builder injection을 위한 placeholder다. `build_manual_exploration_ui.cjs` 실행 후 실제 UUID가 자동 주입된다.

### 5.2 제거 property

```text
property TextGUIRendererComponent GaugeText = "..."
```

를 제거한다.

`GaugeText`의 다른 런타임 직접 사용처가 없다는 것을 현재 grep 기준으로 확인했다.

### 5.3 실행 공간

신규 UI 갱신 메서드를 facade에 추가할 필요는 없다. 기존 `SupportRender -> ApplyHeader` 경로에서 처리하면 된다.

추가 메서드가 생긴다면 UI entity를 만지는 모든 메서드는 기존 규칙대로 method-level `@ExecSpace("ClientOnly")`를 붙인다. script-level annotation으로 대체하지 않는다.

### 5.4 `StatusText` 보존 이유

다음 경로가 계속 `StatusText.Text`를 직접 갱신하므로 property/entity를 제거하지 않는다.

- `ManualExplorationMapGraphPresenterLogic`
- `ManualExplorationMapGraphRequestPresenterLogic`
- `ManualExplorationRequestPollSupportLogic`
- `ManualExplorationUILogic` 자동재생/이동 차단 경로

이번 작업은 “정보 패널 통계 제거”이지 “상태/오류 피드백 표면 삭제”가 아니다.

---

## 6. ViewBinding 생성 파이프라인 연동 계획

대상:

- `RootDesk/MyDesk/Shared/UIShell/Bindings/ManualExplorationUIViewBindingLogic.mlua`
- `tools/msw/generate_priority1_view_bindings.cjs`

### 6.1 생성 순서

구현 순서를 반드시 다음처럼 한다.

1. `ManualExplorationUILogic.mlua`에 신규 property 5개를 `= ""`로 먼저 선언한다.
2. `GaugeText` property를 제거한다.
3. `build_manual_exploration_ui.cjs`의 UI tree와 bind map을 수정한다.
4. `node tools/msw/builders/build_manual_exploration_ui.cjs`를 실행한다.
   - UI entity 생성
   - 신규 property에 실제 UUID 주입
   - strict `ui_lint`
5. `node tools/msw/generate_priority1_view_bindings.cjs`를 실행한다.
   - 36-char UUID-backed property를 스캔
   - `ManualExplorationUIViewBindingLogic.mlua` 재생성
6. 생성된 binder에서 신규 5개 assignment 및 `GaugeText` 부재를 확인한다.

이 순서를 거꾸로 하면 generator가 `= ""` property를 UUID-backed binding으로 인식하지 못한다.

### 6.2 `generate_priority1_view_bindings.cjs` 자체 수정 여부

현재 generator는 `ManualExplorationUILogic.mlua`를 TARGETS에 이미 포함하고, UUID-backed property를 일반적으로 수집한다. 신규 property 이름을 하드코딩할 필요가 없다.

따라서 **generator 알고리즘 변경은 원칙적으로 필요 없다.** 구현 시 해야 할 일은:

- 기존 TARGET entry 유지 확인
- 새 UUID property가 자동 탐지되는지 검증
- 생성 어댑터 결과가 기대와 다를 때만 generator 수정 검토

미션에서 요구한 “generator 연동”은 새 이름을 generator에 수동 목록으로 추가하는 것이 아니라, 이 자동 스캔 계약을 깨지 않고 실제 결과를 재생성/검증하는 것이다.

### 6.3 생성 어댑터 기대 형태

현재 베이스라인 71 bindings에서:

- `GaugeText` -1
- `HeaderStatusRoot` +1
- `HeaderSupplyText` +1
- `HeaderMobilityText` +1
- `HeaderClosureText` +1
- `HeaderPortText` +1

=> 현재 단독 변경 기준 **75 bindings**.

각 text binding은 `_EntityService:GetEntity("uuid").TextGUIRendererComponent`, root는 `_EntityService:GetEntity("uuid")` 형태여야 한다.

생성된 `ManualExplorationUIViewBindingLogic.mlua`는 결과물로 확인하되 직접 손으로 UUID를 유지보수하지 않는다.

### 6.4 full Priority-1 suite

단일 builder 검증 뒤 최종적으로:

```text
node tools/msw/builders/build_priority1_ui_suite.cjs
```

를 실행한다.

이 suite는:

- `build_manual_exploration_ui.cjs`
- 공통 Priority-1 finalizer
- `generate_priority1_view_bindings.cjs`
- 기존 entity UUID identity guard

를 한 흐름으로 검증한다.

신규 entity는 새 UUID를 받되, 기존 경로의 UUID는 변하지 않아야 한다.

---

## 7. `ManualExplorationMapViewPolicyLogic:BuildHeader` 데이터 계획

대상:

- `RootDesk/MyDesk/Exploration/Presentation/ManualExplorationMapViewPolicyLogic.mlua`

### 7.1 계산 원칙

기존 authority/fallback을 그대로 유지한다.

폐쇄:

```text
isTickClock = closureClockVersion == 2 or collapseTick > 0
remainingClosure =
  tick mode   -> max(0, collapseTick - elapsedTicks)
  legacy mode -> max(0, collapseTurn - turn)
```

포트:

```text
isTickPort = portClockVersion == 2 or portOpenTick > 0
portRemaining =
  tick mode   -> max(0, portOpenTick - elapsedTicks)
  legacy mode -> max(0, portOpenTurn - turn)
```

UI가 별도 timer를 만들거나 `elapsedTicks`를 추정하지 않는다.

### 7.2 신규 반환 필드

기존 `party`, `currentNodeType`, `dungeonName`, `title`, `status`, `moves`는 유지한다.

아래 값을 추가한다.

```text
supply
maxSupply
mobility
remainingClosure
closureClockUnit = "TICK" | "ACTION"
portRemaining
portClockUnit = "TICK" | "ACTION"
portOpen
headerStatusVisible
headerSupplyText
headerMobilityText
headerClosureText
headerPortText
gauge = ""
```

`headerStatusVisible`는 SQUAD pending encounter에서 false다.

### 7.3 문자열 정책

#### Supply

```text
headerSupplyText = tostring(party.supply or 0)
  .. "/" .. tostring(party.maxSupply or 0)
```

용량 정보를 기존 GaugeText 제거와 함께 잃지 않도록 current/max를 유지한다.

#### Mobility

```text
headerMobilityText = tostring(party.mobility or 0)
```

#### Closure

- v2: `<N>틱`
- legacy: `<N>행동`

현재 코드처럼 legacy 값을 무조건 “틱”으로 오표기하지 않는다.

#### Port

- `portRemaining > 0`
  - v2: `탈출포트 개방까지 <N>틱`
  - legacy: `탈출포트 개방까지 <N>행동`
- `portRemaining == 0`
  - `휴식 노드를 찾아 탈출할 수 있습니다!`

### 7.4 기존 status 축소

기존 `status`에는 다음이 한 줄로 섞여 있다.

- dungeonName
- current node
- action/turn
- closure label + remaining
- graphId

새 구조에서는:

- dungeonName: `ThemeBadge`가 이미 표시
- closure: 새 clock chip으로 이동
- graphId: 플레이어용 상단 상태에서 제거

따라서 정기 status는 다음 수준으로 축소한다.

```text
현재 <nodeId> · 행동 <turn>
```

정확한 문구는 기존 `ui.manual.036`, `ui.manual.037` 조합을 재사용하거나, 필요 시 명시적인 짧은 locale key를 추가한다.

### 7.5 `gauge` 완전 비우기

기존 gauge에 있던 아래 항목을 더 이상 조합하지 않는다.

- HP%
- supply/maxSupply
- mobility
- actionGauge
- exhaustionCount
- port countdown/open
- link risk reveal flag
- fog vision radius
- combat defeat count/detail
- injury detail
- plunder detail

요청대로:

```text
gauge = ""
```

만 반환한다.

이 정보 중 HP는 `PartyStatusHudUI` 각 초상화 아래 HP bar가 소유한다. 나머지 상세 진단을 이번 HeaderStatus에 재삽입하지 않는다. 이후 제품 요구가 생기면 별도 tooltip/상세 패널로 설계한다.

---

## 8. Localization 계획

동적 사용자 문구는 `_PresentationCopyCatalogLogic`를 통해 구성한다.

현재 `ContentLocaleKeys.csv`의 `ui.manual.*`는 `169`까지 사용 중이므로, 이 베이스라인에서는 다음 빈 키부터 배정할 수 있다.

권장:

| Key | KO | EN | 용도 |
|---|---|---|---|
| `ui.manual.170` | `탈출포트 개방까지 ` | `Escape port opens in ` | port countdown prefix |
| `ui.manual.171` | `휴식 노드를 찾아 탈출할 수 있습니다!` | `Find a rest node to escape!` | port open guidance |
| `ui.manual.172` | `행동` | ` actions` | legacy clock suffix |

v2 tick suffix는 현재 `ui.manual.038`의 `틱` / ` ticks`를 재사용할 수 있다.

`ui.manual.044~046`은 기존 장문 gauge 조합에서 빠지더라도 같은 작업에서 즉시 삭제하지 않는다. 다른 문서/legacy 소비자를 먼저 확인한 뒤 별도 정리 대상으로 둔다.

변경 대상:

- `RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv`
- `RootDesk/MyDesk/Data/Catalogs/ContentLocaleKeys.csv`

검증:

```text
node tools/msw/audit_localization.cjs
```

missing/orphan key가 0이어야 한다.

---

## 9. `ManualExplorationMapPresenterLogic:ApplyHeader` 변경 계획

대상:

- `RootDesk/MyDesk/Exploration/Presentation/ManualExplorationMapPresenterLogic.mlua`

### 9.1 시그니처

기존 `gaugeTextIn`을 제거하고 새 view component들을 전달한다.

개념적 시그니처:

```text
ApplyHeader(
  header,
  titleTextIn,
  statusTextIn,
  headerStatusRootIn,
  headerSupplyTextIn,
  headerMobilityTextIn,
  headerClosureTextIn,
  headerPortTextIn
)
```

모든 UI write는 기존대로 `@ExecSpace("ClientOnly")` 메서드 안에서 수행한다.

### 9.2 적용 순서

1. `header == nil`이면 return
2. `TitleText`와 `StatusText` 기존 계약 적용
3. `HeaderStatusRoot.Enable = header.headerStatusVisible ~= false`
4. 새 텍스트 네 개 갱신
5. `HeaderPortText.Entity.SpriteGUIRendererComponent`의 색상 분기

색상 예시:

- closed: 짙은 갈색/호박색 계열
- open: 초록 계열

정확한 RGBA는 UI builder의 authored default와 같은 값을 presenter에서 복구 가능하도록 한 곳에 상수화하거나 presentation catalog color로 승격한다. 열림→닫힘 상태 전환이 가능한 legacy/replay 경로를 고려해 **open일 때만 green을 쓰고 끝내지 말고, false일 때 closed color도 매 렌더 재적용**한다.

### 9.3 nil 방어

ViewBinding이 정상이라면 nil이 아니어야 하지만, 기존 스타일에 맞춰 `isvalid()`를 사용해 UI teardown/reload 경계에서 안전하게 처리한다.

특히 `HeaderPortText.Entity`와 `SpriteGUIRendererComponent` 접근 전에 validity를 확인한다.

---

## 10. `ManualExplorationMapGraphPresenterLogic:SupportRender` 변경 계획

대상:

- `RootDesk/MyDesk/Exploration/UI/ManualExplorationMapGraphPresenterLogic.mlua`

현재:

```text
BuildHeader(...)
ApplyHeader(header, TitleText, StatusText, GaugeText)
```

변경:

```text
BuildHeader(...)
ApplyHeader(
  header,
  view.TitleText,
  view.StatusText,
  view.HeaderStatusRoot,
  view.HeaderSupplyText,
  view.HeaderMobilityText,
  view.HeaderClosureText,
  view.HeaderPortText
)
```

`SupportRender()`는 이미:

- server projection 수신 후 호출
- localization 변경 시 `Render()` 재호출
- request/poll 결과 반영 후 재호출

되는 단일 갱신 지점이므로 별도 1/60 timer나 UI-side countdown timer를 추가하지 않는다.

`HeaderStatus`는 authority 값이 변할 때 기존 render cadence로 갱신된다.

SQUAD 조우에서는 `headerStatusVisible=false`가 적용되고, 같은 render 끝에서 `PartyStatusHudUILogic:PresentManual(party)`가 `RivalPartyRoot`를 표시한다.

---

## 11. 정보 소유권 정리

변경 후 화면 정보 소유권을 명확히 한다.

| 정보 | 최종 표시 위치 | 비고 |
|---|---|---|
| 개별 캐릭터 HP | `PartyStatusHudUI` portrait 하단 | CommandPanel에서 제거 |
| 보급품 | `HeaderStatus/SupplyChip` | current/max |
| 기동력 | `HeaderStatus/MobilityChip` | 정수 |
| 던전 폐쇄 잔여 시간 | `HeaderStatus/ClosureChip` | tick/legacy unit 정확히 구분 |
| 탈출 포트 개방 | `PortStatusBadge` | 개방 시 green + 안내 문구 |
| 던전명 | `ThemeBadge` | 중복 status에서 제거 |
| 현재 노드/행동 번호 | `CommandPanel/StatusText` | 짧은 상태문 + transient feedback |
| 라이벌 요약 | `CommandPanel/RivalSummaryText` | 유지 |
| 범례 | `CommandPanel/LegendText` | 유지 |
| 상세 HP/게이지/탈진/시야/패배 진단 | 기본 화면에서 제거 | 필요 시 별도 상세 UI로 설계 |

---

## 12. 구현 단계별 순서

### Phase 1 — UI facade/builder 준비

1. `ManualExplorationUILogic.mlua`
   - 신규 5 properties를 `= ""`로 선언
   - `GaugeText` property 제거
2. `build_manual_exploration_ui.cjs`
   - 공식 RUID 3개 추가
   - `HeaderStatus`, 세 chip, `PortStatusBadge` 생성
   - `GaugeText` 제거
   - `StatusText`/Rival/Legend 위치 조정
   - `CloseButton pos[-200,-62]` patch
   - bind map에 신규 5 properties 추가, Gauge 제거

Phase 1 완료 기준:

- builder binding preflight가 신규 property를 모두 찾음
- 기존 UUID identity를 불필요하게 바꾸지 않음
- `ui_lint` error 0

### Phase 2 — UI build 및 ViewBinding 생성

1. `node tools/msw/builders/build_manual_exploration_ui.cjs`
2. `ManualExplorationUILogic.mlua`에 실제 UUID 주입 확인
3. `node tools/msw/generate_priority1_view_bindings.cjs`
4. 생성된 `ManualExplorationUIViewBindingLogic.mlua` 확인

Phase 2 완료 기준:

- 신규 5 property가 generated binder에 존재
- GaugeText binding 없음
- 현재 단독 베이스라인에서는 `count=75`
- nil binding 로그/컴파일 오류 없음

### Phase 3 — ViewPolicy 데이터 정리

`ManualExplorationMapViewPolicyLogic:BuildHeader`에서:

1. 기존 tick/legacy fallback 유지
2. supply/maxSupply, mobility raw 값 확보
3. closure/port unit 명시
4. four header texts 생성
5. `portOpen` boolean 생성
6. `headerStatusVisible` 생성
7. `status`를 current node/action 중심으로 축소
8. `gauge=""`
9. 기존 장문 defeat/fog/actionGauge 조합 제거

Phase 3 완료 기준:

- v2와 legacy 단위 오표기 없음
- HP%가 header DTO 문자열에 다시 등장하지 않음
- port open copy가 요구 문구와 일치

### Phase 4 — Presenter 연결

1. `ManualExplorationMapPresenterLogic:ApplyHeader` 시그니처/적용 로직 갱신
2. `ManualExplorationMapGraphPresenterLogic:SupportRender` 호출 갱신
3. port badge closed/open color 양방향 적용
4. SQUAD encounter에서 HeaderStatus 숨김
5. localization change의 기존 `Render()` 경로 확인

Phase 4 완료 기준:

- 정상 render에서 four texts가 모두 갱신
- SQUAD pending 동안 rival HUD와 겹치지 않음
- encounter 해제 후 HeaderStatus 복구

### Phase 5 — localization/catalog

1. `ui.manual.170~172` 또는 당시 다음 free key 추가
2. `LocaleAdventureData.csv` KO/EN 추가
3. `ContentLocaleKeys.csv` 동기화
4. `audit_localization.cjs` 통과

동시 작업으로 key 번호가 선점됐다면 “170 고정”을 우선하지 말고 **당시 실제 next-free key**를 배정한다.

### Phase 6 — full suite/static/runtime 검증

아래 13~14장의 체크리스트를 모두 수행한다.

---

## 13. 정적 검증 체크리스트

### 13.1 UI builder 단독

```text
node tools/msw/builders/build_manual_exploration_ui.cjs
```

기대:

- exit 0
- `ui_lint` errors 0
- binding injection 성공

### 13.2 explicit UI lint

```text
node .agents/skills/msw-ui-system/scripts/ui_lint.cjs ui/ManualExplorationUI.ui --severity warning
```

확인:

- error 0
- Header 관련 `L005`, `L012`, `L025`, `L029`, `L030` 없음
- 132x52 칩 및 320x64 badge가 부모 범위를 벗어나지 않음

### 13.3 ViewBinding generator

```text
node tools/msw/generate_priority1_view_bindings.cjs
```

확인:

- `ManualExplorationUIViewBindingLogic` 생성 성공
- 신규 binding 5개 존재
- GaugeText 없음

### 13.4 Priority-1 full UI suite

```text
node tools/msw/builders/build_priority1_ui_suite.cjs
```

확인:

- canonical builders 전부 성공
- UUID identity guard 성공
- reference boundary guard 성공
- finalizer 이후에도 HeaderStatus tree/좌표가 유지됨

### 13.5 localization

```text
node tools/msw/audit_localization.cjs
```

확인:

- missing key 0
- orphan key 0
- KO/EN route 정상

### 13.6 canonical dungeon content audit

미션 요구대로 실행한다.

```text
node tools/msw/audit_canonical_dungeon_content.cjs
```

기대:

```text
"ok": true
"failures": []
```

UI 작업이지만 closure/port projection copy를 건드리므로 기존 dungeon content 불변성이 같이 유지되는지 확인한다.

### 13.7 diff hygiene

```text
git diff --check
git status --short
```

확인:

- whitespace 오류 없음
- `.ai-bridge/`, Archive, 무관한 UI/데이터 파일 변경 없음
- generated binder와 canonical UI output은 의도된 변경만 존재

---

## 14. Maker MCP 런타임 검증 체크리스트

구현 완료 후 실제 Maker 런타임에서는 프로젝트 규칙에 따라 **뷰의 `Open()`을 직접 부르지 않고** public navigation route를 사용한다.

### 14.1 refresh/build

1. 수정된 `.mlua`, `.ui`, locale data를 MCP refresh로 반영한다.
2. build가 끝나면 `logs(kind="build")`를 확인한다.
3. compile/build error가 하나라도 있으면 런타임 판정을 진행하지 않는다.

### 14.2 정상 수동 탐험 진입

정상 payload를 준비한 뒤:

```text
_UIScreenStateLogic:Navigate("OPEN_MANUAL", payloadJson)
```

으로 진입한다.

직후 normal log에서 다음 소유권을 확인한다.

```text
CurrentLayer = MODAL
CurrentScreen = MANUAL_DUNGEON
```

로그 기준으로는 `DE-UI OWNER layer=MODAL screen=MANUAL_DUNGEON`이 기대된다.

각 `execute_script` 뒤에는 반드시 normal logs를 다시 읽어 실행 성공을 확인한다.

### 14.3 기본 HUD 시각/값 검증

SQUAD pending이 없는 상태에서:

- 플레이어 초상화 top y 약 516
- HeaderStatus top y 약 500
- 두 상단 라인이 체감상 같은 높이로 보임
- Supply/Mobility/Clock 아이콘이 지정 RUID로 표시
- 보급 current/max 값 정확
- mobility 값 정확
- closure remaining이 `collapseTick-elapsedTicks`와 일치
- port countdown이 `portOpenTick-elapsedTicks`와 일치
- CommandPanel에 HP%, supply, mobility, closure, port 장문 문자열이 더 이상 없음
- 개별 HP는 PartyStatusHud 초상화 아래에서 계속 보임

작은 텍스트 수치는 screenshot OCR/육안 판독으로 판정하지 말고 component property 또는 계산 로그와 대조한다. Screenshot은 배치/겹침/가독성 판정에 사용한다.

### 14.4 PC reserved zone/CloseButton 검증

- Header right edge가 화면 x 약 620
- CloseButton right edge가 약 720
- PC top-right system UI reserved area와 겹치지 않음
- Port badge와 CloseButton 사이 수평 간격이 유지됨
- CloseButton이 CommandPanel top 경계보다 아래로 침범하지 않음

### 14.5 port closed/open 상태 전환

#### closed

- `portRemaining > 0`
- `탈출포트 개방까지 N틱` 표시
- badge closed 색상

#### open

- `portRemaining == 0`
- `휴식 노드를 찾아 탈출할 수 있습니다!` 표시
- badge가 초록색으로 즉시 전환

가능하면 같은 session에서 경계를 통과해 **closed -> open** 색/문구 양방향 적용을 검증한다.

### 14.6 legacy clock 검증

legacy fixture/run을 사용할 수 있는 경우:

- closure v1은 `N행동`
- port v1은 `N행동`
- legacy 값에 `틱`을 붙이지 않음

신규 v2 run에서는 항상 tick 단위여야 한다.

### 14.7 SQUAD 조우 충돌 검증

`party.pendingEncounter.kind == "SQUAD"`가 되는 정상 흐름을 만든다.

기대:

1. `PartyStatusHudUI/RivalPartyRoot.Enable == true`
2. `ManualExplorationUI/.../HeaderStatus.Enable == false`
3. 우측 상단에 경쟁 소대 초상화와 status chip이 겹치지 않음
4. 조우 해제 후 `HeaderStatus.Enable == true`
5. 복구 후 supply/mobility/closure/port 값이 최신 상태

### 14.8 activity/event/encounter scene ownership

`HeaderStatus`가 `Window` 자식이므로 map window를 끄는 연출에서는 자동으로 숨는다.

확인:

- squad approach에서 `Window.Enable=false`일 때 Header가 잔류하지 않음
- map 복귀 후 Header가 다시 보임
- EventRoot/ActivityRoot/EncounterRoot의 display order와 충돌하지 않음

### 14.9 localization 전환

화면이 열린 상태에서 locale을 KO ↔ EN으로 전환한다.

기대:

- 기존 `OnLocalizationChanged -> Render()`로 port/closure text 즉시 갱신
- 132x52 값 칩은 숫자 중심이라 clipping 없음
- 320x64 port badge EN copy가 min 18px 아래로 내려가지 않음

### 14.10 입력 검증 주의

이 작업의 핵심은 display이므로 엔진 UI 버튼을 `mouse_input`으로 억지 클릭하지 않는다. Close/행동 버튼 기존 회귀가 필요하면 프로젝트가 제공하는 정상 route/action 경로로 검증한다.

---

## 15. 수용 기준

구현은 아래를 모두 만족해야 완료로 본다.

1. 수동 탐험 기본 화면 우측 상단에 보급/기동/폐쇄 칩이 명확하게 보인다.
2. Header top이 플레이어 portrait HUD top과 16px 이내 차이다.
3. 새 HUD와 PC 상단 우측 reserved zone이 겹치지 않는다.
4. `PortStatusBadge`와 `CloseButton`이 겹치지 않는다.
5. `ThemeBadge`, MapPanel, CommandPanel과 새 HUD가 겹치지 않는다.
6. 보급품 아이콘 RUID가 `8f60ea094565421192284c7b364382d5`다.
7. 기동력 아이콘 RUID가 `8d9f209bbfe14892ba1fa25e88fa446e`다.
8. 폐쇄 시계 아이콘 RUID가 `d90898f3f65541f6ab9a24806eb166a5`다.
9. supply current/max, mobility, closure remaining, port remaining이 server-projected state와 일치한다.
10. port open 전/후 문구와 badge 색상이 분기된다.
11. `CommandPanel/GaugeText`가 제거되고 HP%가 CommandPanel에 남지 않는다.
12. `StatusText`는 요청/오류/자동재생 피드백에 계속 정상 동작한다.
13. SQUAD rival HUD가 나타날 때 HeaderStatus가 숨고, 조우 후 복구된다.
14. 신규 five UI properties가 `ManualExplorationUILogic`과 generated ViewBinding 모두에서 유효하다.
15. `ui_lint` error 0.
16. `audit_localization.cjs` pass.
17. `audit_canonical_dungeon_content.cjs`에서 `ok:true`.
18. Priority-1 full UI suite의 UUID identity guard가 pass.
19. Maker build log에 신규 compile/runtime binding error가 없다.
20. `MODAL / MANUAL_DUNGEON` 소유권이 확인된 정상 route에서 런타임 검증이 수행된다.

---

## 16. 비범위 및 후속 고려

이번 작업에서 하지 않는다.

- `run.elapsedTicks`, `collapseTick`, `portOpenTick`의 domain 규칙 변경
- 보급/기동 수치 자체의 balance 변경
- PartyStatusHud의 HP 산식 변경
- RivalPartyRoot 좌표 변경
- 지도 node/edge 구조 변경
- `.map`/Body/physics/TileMapMode 변경
- 제거되는 actionGauge/exhaustion/fog/defeat 상세 정보를 다른 새 패널로 재설계

후속 UX 요구가 생길 경우, 숨긴 상세 정보는 HeaderStatus를 다시 비대하게 만드는 대신 별도 tooltip/상세 drawer로 제공한다.

---

## 17. 구현 대상 파일 요약

직접 수정 대상:

- `tools/msw/builders/build_manual_exploration_ui.cjs`
- `RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua`
- `RootDesk/MyDesk/Exploration/Presentation/ManualExplorationMapViewPolicyLogic.mlua`
- `RootDesk/MyDesk/Exploration/Presentation/ManualExplorationMapPresenterLogic.mlua`
- `RootDesk/MyDesk/Exploration/UI/ManualExplorationMapGraphPresenterLogic.mlua`
- `RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv`
- `RootDesk/MyDesk/Data/Catalogs/ContentLocaleKeys.csv`

생성/동기화 결과물:

- `ui/ManualExplorationUI.ui`
- `RootDesk/MyDesk/Shared/UIShell/Bindings/ManualExplorationUIViewBindingLogic.mlua`

재생성/검증 도구:

- `tools/msw/generate_priority1_view_bindings.cjs`
- `tools/msw/builders/build_priority1_ui_suite.cjs`
- `.agents/skills/msw-ui-system/scripts/ui_lint.cjs`
- `tools/msw/audit_localization.cjs`
- `tools/msw/audit_canonical_dungeon_content.cjs`

`generate_priority1_view_bindings.cjs`는 현재 generic UUID scanner로 충분하므로, 결과 확인은 필요하지만 알고리즘 자체 수정은 기본 계획에 포함하지 않는다.
