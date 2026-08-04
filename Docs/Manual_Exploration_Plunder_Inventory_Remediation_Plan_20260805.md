# 수동 탐험 인벤토리 · 라이벌 약탈 · 결산 UI 개선계획서

- 작성일: 2026-08-05
- 대상 변경: 미커밋 작업트리 (24 files, +3314/-2087) — HEAD `0ceee72` "전투 후 결산 UI 추가" 이후
- 성격: **진단 + 개선계획 전용 문서. 본 조사 중 프로젝트 코드/UI/데이터는 한 줄도 수정하지 않았다.**
- 검증 기준선: `git worktree`로 HEAD를 `.builder-work/head-audit`에 별도 체크아웃하여 동일 감사 도구를 양쪽에서 실행한 **실측 델타 비교**

---

## 0. 요약 (Executive Summary)

사용자가 요청한 3개 기능(① 수동탐험 인벤토리 UI, ② 라이벌 전투 약탈, ③ 약탈 후 결산 UI)은
**도메인 로직은 대체로 완성되어 있으나, 표현(Presentation) 계층의 결선(binding/routing)이 끊겨 있어
런타임에서 기능이 도달 불가**한 상태다.

보고된 에러(`STATIC_BIND_FAILED key=MANUAL.EVENT`)는 **증상 중 하나일 뿐**이며,
동일한 근본 원인(`.ui` 재생성 시 UUID 신규 발급 ↔ `bind.props` 미등재)으로 인해
**조우 연출 경로에서는 nil 접근 크래시**가 대기 중이다.

### 심각도 분류

| # | 결함 | 심각도 | 사용자 체감 |
|:-:|---|:-:|---|
| D1 | 스테일 엔티티 UUID 5개 (`.ui`에 대상 없음) | **P0 크래시** | 조우 연출 진입 시 에러, 이벤트 이펙트 미표시 |
| D2 | 인벤토리 Support 메서드 오라우팅 2곳 | **P0** | 세션 리셋/종료 시 인벤토리 정리 실패 |
| D3 | GridView 필수 필드 미설정 | **P1** | 인벤토리 스크롤/여백 이상, 셀 렌더 불안정 |
| D4 | `display_order` 미적용 (2200 의도 → 4 실측) | **P1** | 인벤토리가 Title(900) 아래로 가려짐 |
| D5 | `recoveredResources` v1/v2 충돌 → **자원 무음 소실** | **P0 데이터 손실** | 이벤트로 모은 자원이 사라짐 |
| D6 | 약탈/결산이 수동 경로 전용 (Auto·후퇴 미적용) | **P2 범위** | 자동 탐험·후퇴 시 약탈 없음 |
| D7 | 신규 아키텍처 게이트 실패 (순환 의존 등) | **P1 부채** | `audit_release` 실패 → 릴리스 차단 |
| D8 | `COMBAT_REGRESSION_FAILED` (SourcePin 스테일) | **P1 절차** | 전투 회귀 게이트 실패 |

### 조사 중 철회한 오탐 (중요)

세션 전반부에 결함으로 기록했다가 **실측으로 반증된 항목**이다. 후속 작업자가 이 항목들을
"미해결 결함"으로 재착수하지 않도록 명시적으로 남긴다.

| 철회 항목 | 초기 판정 | 실측 결과 |
|---|---|---|
| `ItemTemplate` 하위 `Icon`/`Label`/`Quantity` 부재 | 자식 엔티티 전무 → `GetChildByName` 전부 실패 | **오탐.** 3개 자식 모두 존재 (`Icon` 72x72, `Label` 140x42, `Quantity` 120x42). 컴포넌트 목록만 보고 자식 없음으로 오판했음 |
| `ValidateSummaryContract` → `ValidateSummaryV2Contract` 이름 변경으로 호출 깨짐 | `ManualRewardSummaryHandoffLogic:20` nil 호출 | **오탐.** `ValidateSummaryContract`(200행)가 `schemaVersion`으로 V2(124행)/V3(183행)를 분기하는 디스패처로 정상 존재 |

---

## 1. D1 — 스테일 엔티티 UUID 5개 (P0, 보고된 에러의 직접 원인)

### 1.1 증상

```
DE-EFFECT STATIC_BIND_FAILED key=MANUAL.EVENT
  PresentationEffectPlayerLogic.ApplyStaticEffect:17
  ManualExplorationRequestPollSupportLogic.SupportOnBeginPlay:156
  ManualExplorationUILogic.OnBeginPlay:260
DE-MANUAL EVENT_EFFECT_BIND_FAILED
  ManualExplorationRequestPollSupportLogic.SupportOnBeginPlay:157
```

### 1.2 근본 원인

`ManualExplorationUILogic.mlua`가 선언한 5개 `property Entity`의 UUID가
**현재 `ui/ManualExplorationUI.ui`에 존재하지 않는다.**

| mlua 라인 | 프로퍼티 | 선언 UUID | 현재 `.ui` | HEAD `.ui` |
|:-:|---|---|:-:|:-:|
| 85 | `EncounterRival1` | `66522cea-5c55-4fdd-871c-0449fe4de03b` | ❌ 0건 | ❌ 0건 |
| 87 | `EncounterRival2` | `9528ec5f-21c2-4448-abca-7b3b1f33fc39` | ❌ 0건 | ❌ 0건 |
| 89 | `EncounterRival3` | `4b3abbd3-fb6d-40cd-aabc-5e018fef3d94` | ❌ 0건 | ❌ 0건 |
| 91 | `EncounterSlash` | `071b22b2-b601-42da-807d-40f58750e33b` | ❌ 0건 | ❌ 0건 |
| 133 | `EventEffectEntity` | `ebbeacb7-63ef-46ac-a579-3d21315f0ef0` | ❌ 0건 | ✅ **1건** |

**두 갈래의 서로 다른 원인이 섞여 있다. 처방도 달라야 한다.**

#### (a) `EventEffectEntity` — 이번 변경으로 **회귀(regression)**

HEAD `.ui` 16935행에 실재했다:

```
"id": "ebbeacb7-63ef-46ac-a579-3d21315f0ef0",
"path": "/ui/ManualExplorationUI/ScreenRoot/EventRoot/Window/EventFx",
"componentNames": "MOD.Core.UITransformComponent,MOD.Core.SpriteGUIRendererComponent",
```

엔티티 자체는 지금도 존재한다(`ScreenRoot/EventRoot/Window/EventFx`, SPR, displayOrder 2).
그러나 빌더 재실행으로 `.ui`가 전량 재생성되며 **id가 `9ab5ec73-35ee-4bdd-b3e7-ee3733600eec`로 신규 발급**되었고,
빌더의 `bind.props`(`build_manual_exploration_ui.cjs:192~`)에 `EventEffectEntity` 키가 **없어서**
`injectBindings`가 mlua 프로퍼티를 갱신하지 못했다.

→ `RestartStaticEffect(self.EventEffectEntity, "MANUAL.EVENT")`(mlua:865)가 `isvalid` 실패
→ `STATIC_BIND_FAILED` → `EVENT_EFFECT_BIND_FAILED`. **경고 로그로 안전하게 처리된다.**

#### (b) `EncounterRival1~3` / `EncounterSlash` — HEAD부터의 **선재 부채, 그리고 P0 크래시 대기**

HEAD `.ui`에도 **처음부터 없었다**. 현재 `EncounterRoot` 실측 구성은
`Dim / Window / Window:{Title, Body, AttackButton, CooperateButton, RetreatButton}` 뿐이며
라이벌 아바타/베기 이펙트 엔티티는 어디에도 없다.

**여기서 D1이 단순 경고에서 크래시로 승격된다.** 사용부에 `isvalid` 가드가 비대칭이다.

| 사용 지점 | 가드 | 결과 |
|---|:-:|---|
| `ManualExplorationRequestPollSupportLogic:317-321` | ✅ `if isvalid(actor) then` | 안전 (조용히 skip) |
| `ManualExplorationEncounterScenePresenterLogic:54` `facadeView.EncounterSlash.Enable = false` | ❌ **없음** | **nil 인덱싱 에러** |
| `ManualExplorationEncounterScenePresenterLogic:108-116` `actor.Enable = true` (rivals 순회) | ❌ **없음** | **nil 인덱싱 에러** |

즉 **요청 기능 ②(라이벌 전투)의 조우 연출(`SupportStartSquadApproachAnimation`)에 진입하는 순간
스크립트가 죽는다.** 현재 보고된 로그에 이 에러가 없는 것은 아직 라이벌 조우 연출까지
도달하지 못했기 때문일 뿐이며, 안심할 근거가 아니다.

### 1.3 처방

**Step 1 — 빌더에 누락 엔티티 신설** (`tools/msw/builders/build_manual_exploration_ui.cjs`)

`EncounterRoot/Window` 아래에 라이벌 3인 아바타 + 베기 이펙트를 추가한다.
아군 3인(`GatherGuardian/GatherScout/GatherMage`)이 이미 `avatar()` 헬퍼로 생성되므로 동일 패턴을 따른다.

```js
// EncounterRoot/Window 아래, display_order는 버튼(2~4)보다 낮게 배치
avatar("ScreenRoot/EncounterRoot/Window/Rival1", LOOK.guardian, {enable:false, display_order:...});
avatar("ScreenRoot/EncounterRoot/Window/Rival2", LOOK.scout,    {enable:false, display_order:...});
avatar("ScreenRoot/EncounterRoot/Window/Rival3", LOOK.mage,     {enable:false, display_order:...});
b.sprite("ScreenRoot/EncounterRoot/Window/Slash", {image_ruid:..., enable:false, raycast:false, display_order:...});
```

> 주의: `SupportStartSquadApproachAnimation`은 `actor.AvatarGUIRendererComponent.FlipX`와
> `PlayAvatarAction(actor, "walk1", ...)`을 호출한다. 따라서 라이벌 3인은 **반드시 `avatar()`**
> (AvatarGUIRenderer + CostumeManager)로 만들어야 한다. `sprite()`로 만들면 컴포넌트가 없어 다시 죽는다.
> `EncounterSlash`는 `Enable` 토글만 쓰므로 `sprite()`로 충분하다.

**Step 2 — `bind.props`에 5개 키 등재** (같은 파일 192행 블록)

```js
EventEffectEntity:"ScreenRoot/EventRoot/Window/EventFx",
EncounterRival1:"ScreenRoot/EncounterRoot/Window/Rival1",
EncounterRival2:"ScreenRoot/EncounterRoot/Window/Rival2",
EncounterRival3:"ScreenRoot/EncounterRoot/Window/Rival3",
EncounterSlash:"ScreenRoot/EncounterRoot/Window/Slash",
```

**Step 3 — 빌더 재실행 → `injectBindings`가 mlua UUID 자동 갱신 → Maker Refresh**

**Step 4 — 방어적 가드 추가** (`ManualExplorationEncounterScenePresenterLogic`)

54행/108-116행에 `isvalid` 가드를 넣어, 향후 `.ui` 재생성으로 다시 결선이 끊겨도
크래시가 아니라 경고로 degrade 되게 한다. `RequestPollSupportLogic:317`이 이미 올바른 선례다.

### 1.4 재발 방지 (가장 중요)

이 결함의 본질은 개별 UUID가 아니라 **"빌더가 `.ui`를 재생성하면 UUID가 바뀌는데,
`bind.props`에 등재되지 않은 프로퍼티는 조용히 스테일화된다"**는 구조적 함정이다.

**`bind.props` 전수 정합성 검사를 CI 게이트로 승격할 것을 권고한다.**
`.mlua`의 모든 `property Entity|*Component X = "<uuid>"`에 대해 해당 UUID가
짝 `.ui`에 존재하는지 검사하는 감사 스크립트를 `tools/msw/`에 신설한다.

현재 동일 유형의 **선재 미해결 바인딩이 프로젝트 전역에 21건** 존재한다(참고용, 본 계획 범위 외):

| 파일 | 미해결 건수 |
|---|:-:|
| `ManualExplorationUILogic` | 5 (본 계획 D1 대상) |
| `ExpeditionMaintenanceUILogic` | 7 |
| `TransferMarketUILogic` | 6 |
| `RunHistoryPresenterLogic` | 3 |

---

## 2. D2 — 인벤토리 Support 메서드 오라우팅 (P0)

### 2.1 사실 관계

인벤토리 Support 7종은 **전부 `ManualExplorationProjectionPolicyLogic`에 정의**되어 있다.

| 메서드 | 정의 위치 |
|---|---|
| `SupportClearInventoryGrid(string)` | `ManualExplorationProjectionPolicyLogic:5` |
| `SupportApplyInventoryCell(any, Entity, table)` | `:23` |
| `SupportWireInventoryGrid(any)` | `:48` |
| `SupportRefreshInventory(string)` | `:71` |
| `SupportSelectInventoryResource(string, string)` | `:89` |
| `SupportOpenInventory(string)` | `:104` |
| `SupportCloseInventory(string)` | `:115` |

그런다 `ManualExplorationRequestPollSupportLogic`의 **2곳만** 잘못된 수신자를 지목한다.

| 라인 | 현재 코드 | 문제 |
|:-:|---|---|
| 375 | `_ManualExplorationMapGraphPresenterLogic:SupportCloseInventory(sessionKey)` | MapGraphPresenter에 정의 **0건** |
| 411 | `_ManualExplorationMapGraphPresenterLogic:SupportClearInventoryGrid(sessionKey)` | MapGraphPresenter에 정의 **0건** |

나즜지 호출부는 모두 정상적으로 `_ManualExplorationProjectionPolicyLogic`을 지목한다
(`ManualExplorationUILogic:907, 912, 917, 922, 964`).

### 2.2 영향

- 375행은 `SupportResetSession` 내부 — **다른 화면이 수동탐험을 인계할 때 인벤토리가 닫힐 않는다.**
- 411행은 `SupportOnEndPlay` 내부 — **화면 종료 시 GridView 셀 핸들러가 해제되지 않는다.**
  → `ButtonClickEvent` 연결이 누적되어 재진입 시 중복 발화 / 해제된 엔티티 참조 위험.

### 2.3 처방

두 줄의 수신자를 `_ManualExplorationProjectionPolicyLogic`으로 정정한다.

### 2.4 부수 발견 — 이중 view 레지스트리

`ManualExplorationUILogic:263-264`가 **동일 view를 두 Logic에 이중 등록**한다.

```lua
_ManualExplorationRequestPollSupportLogic:RegisterView("default", self)
_ManualExplorationMapGraphPresenterLogic:RegisterView("default", self)
```

두 `GetRegisteredView` 구현은 완전히 동일하나 반환 타입만 다를다
(`MapGraphPresenter:14` → `any`, `RequestPollSupport:14` → `ManualExplorationUILogic`).
`ProjectionPolicyLogic`은 `MapGraphPresenter` 족에서 view를 꼼다.

이 이중성이 D2 같은 오라우팅을 유발하는 토양이다. 다만 **D2 수정과 레지스트리 통합을
같은 커밋에 섞지 말 것을 권고한다** — 통합은 별도 리팽터링 항목으로 분리한다(§7 추정 항목 4).

---

## 3. D3 — GridView 필수 필드 미설정 (P1)

### 3.1 사실 관계

`ui/ManualExplorationUI.ui`의 `InventoryRoot/Grid` GridViewComponent 실측 필드는 **6개뿐**이다.

```json
{ "CellSize": {"x":250,"y":118}, "FixedCount": 2, "FixedType": 0,
  "Spacing": {"x":16,"y":16}, "UseScroll": true, "@type": "MOD.Core.GridViewComponent" }
```

반문 레퓍러스(`ui/ExpeditionMaintenanceUI.ui`, 정상 동작 중인 GridView 2개)의 필드 집합:

```
CellSize, FixedCount, FixedType, HorizontalScrollBarDirection, Padding,
ScrollBarBackgroundColor, ScrollBarBackgroundImageRUID, ScrollBarHandleColor,
ScrollBarHandleImageRUID, ScrollBarThickness, ScrollBarVisible, Spacing,
TotalCount, UseScroll, VerticalScrollBarDirection, Enable
```

→ **누락: `Padding`, `TotalCount`, `ScrollBar*`(4종), `Horizontal/VerticalScrollBarDirection`, `Enable`.**
특히 `UseScroll:true`인데 `ScrollBarVisible`/`ScrollBarThickness`가 없다.

### 3.2 원인

빌더가 정귘 헬퍼를 쓰지 않고 원시 `addComponent`를 호출한다.
`MOD.Core.GridViewComponent`를 이렇게 다루는 곳은 프로젝트 전체에서 **이 한 줄뿐**이다.

```js
// build_manual_exploration_ui.cjs:95
b.addComponent("ScreenRoot/Window/InventoryRoot/Grid","MOD.Core.GridViewComponent",
  {CellSize:{x:250,y:118},FixedCount:2,FixedType:0,Spacing:{x:16,y:16},UseScroll:true});
```

UIBuilder에는 정귘 헬퍼 `gridView(name, options)`(`msw_ui_builder.cjs:1602`)가 존재하며
`total_count / cell_size / fixed_count / fixed_type / spacing / padding / use_scroll /
scroll_bar_visible / scroll_bar_thickness`를 모듕 지원한다. **미사용이 결함 원인이다.**

### 3.3 처방

94-95행의 `panel()` + `addComponent()` 조합을 `b.gridView(...)` 단일 호출로 교진한다.
`TotalCount`는 런타임이 소유하므로(§3.4) 빌더에서는 `0`으로 초기화한다.

### 3.4 런타임 족은 정상 — 수정 불필요

`ManualExplorationProjectionPolicyLogic:SupportRefreshInventory`(71-87행)는
`runtime-patterns.md §5` 표준 패턴을 정확히 따른다.

```lua
self:SupportClearInventoryGrid(sessionKey)       -- 핸들러 해제 + TotalCount 0
...
self:SupportWireInventoryGrid(view)              -- ItemEntity + OnRefresh/OnClear
view.InventoryGridView.TotalCount = #view.InventoryRows
view.InventoryGridView:Refresh(true, true)
```

`ItemEntity` 지정(`:51`)도 레퓍러스(`ExpeditionMaintenanceInteractionSupportLogic:193, 262`)와 동일하다.
`OnRefresh`/`OnClear`의 0-based index를 `[index + 1]`로 보정하는 부분도 정확하다.

---

## 4. D4 — `display_order` 미적용 (P1)

### 4.1 실측 대보 의도

| 엔티티 | 빌더 의도 | `.ui` 실측 | 일치 |
|---|:-:|:-:|:-:|
| `InventoryRoot` | 2200 | **4** | ❌ |
| `InventoryRoot/Title` | 2202 | **0** | ❌ |
| `InventoryRoot/Grid` | 2202 | **2** | ❌ |
| `InventoryRoot/ItemTemplate` | 2203 | **3** | ❌ |
| `InventoryRoot/DetailText` | 2203 | **4** | ❌ |
| `InventoryRoot/CloseButton` | 2210 | **2210** | ✅ |

형제 노드: `MapPanel 2`, `CommandPanel 3`, **`Title 900`**, `CloseButton 1000`.
→ `InventoryRoot`가 4이므로 **Title(900)·CloseButton(1000)이 인벤토리 위에 그려진다.**

### 4.2 원인 — 빌더의 기존값 보존 정책

`msw_ui_builder.cjs:_add()`는 **기존 엔티티를 갱신할 때 displayOrder를 보존**한다.

```js
// :1256-1259
if (idx >= 0) {
  eid = this.entities[idx].id;
  existingJs = this.entities[idx].jsonString;
  displayOrder = existingJs.displayOrder;   // ← 기존값 유지, options.display_order 무시
```

신규 생성 시에만 `_nextDisplayOrder(parentPath)`(부모별 0,1,2… 순차 카운터)를 쓴다.
`display_order` 옵션이 실제 반영되는 유일한 경로는 `patch()`(`:1334`)다.

`CloseButton`만 맞은 이유는 명확하다 — **189-190행에 `b.patch(...)`가 별도로 있기 때문이다.**

```js
b.patch("ScreenRoot/Window/InventoryRoot/CloseButton",{display_order:2210});
b.patch("ScreenRoot/Window/InventoryRoot/CloseButton/Icon",{display_order:2211});
```

즉 `panel()`/`text()`/`button()`/`sprite()`에 넘긴 `display_order`는 **처음부터 무효 인자었다.**
Title(900)·CloseButton(1000)이 맞는 것도 186-188행의 `patch()` 땝분이며, 같은 함정의 방증이다.

### 4.3 처방

`InventoryRoot` 및 그 자식 5개에 대해 `b.patch(path, {display_order: N})`를 명시 추가한다
(기존 186-190행 블록에 이어서). 권고 Z-order:

| 엔티티 | display_order |
|---|:-:|
| `InventoryRoot` | 2200 |
| `InventoryRoot/Grid` | 2201 |
| `InventoryRoot/ItemTemplate` | 2202 |
| `InventoryRoot/DetailText` | 2203 |
| `InventoryRoot/Title` | 2205 |
| `InventoryRoot/CloseButton` | 2210 (기존) |

> **부수 위험**: 이 함정은 인벤토리에 국한되지 않는다. 빌더 전반에서
> `panel/text/sprite/button`에 `display_order`를 넘기는 모든 호출(수여 건)이
> **신규 생성 시에만 우연히 맞고, 재생성 시 무효**다.
> `_add()` 경로에서도 `options.display_order`를 존중하도록 빌더를 고치는 것이
> 근본 해법이나, **이는 공용 스킵 스크립트(`.agents/skills/`) 수정이므로
> 별도 승인 후 진행할 것을 권고한다.** 본 계획은 `patch()` 우회로 한정한다.

---

## 5. D5 — `recoveredResources` v1/v2 충돌 → **자원 무음 소실** (P0)

### 5.1 두 개의 스키마가 공존한다

**정본(v2)** — `ManualRewardSummaryDomainLogic:CreateRecoveredResources`(256행):

```lua
return { schemaVersion = 2, low_mana_stone = 0, mid_mana_stone = 0, high_mana_stone = 0,
    low_ore = 0, high_ore = 0, rare_resource = 0 }
```

**레거시(v1)** — `DungeonEventLogic:AddRecovered`(148-151행)가 직접 생성한다:

```lua
if party.recoveredResources == nil then
    party.recoveredResources = { schemaVersion = 1 }
end
party.recoveredResources[resourceId] = math.max(0, (party.recoveredResources[resourceId] or 0) + amount)
```

### 5.2 소실 메쪽니즘 (검증 실패보다 심각)

`EnsureRecoveredResources`(263-273행)는 v2가 아니면 **맵을 0으로 채운 새 테이밍로 교셈한다.**

```lua
if type(party.recoveredResources) ~= "table" or party.recoveredResources.schemaVersion ~= 2 then
    party.recoveredResources = self:CreateRecoveredResources()   -- ← 기존 수량 전량 폐기
end
```

따라서 다음 순서가 성립하면 **이벤트로 모은 자원이 조용히 전부 사라진다.**

```
1. DungeonEventLogic:AddRecovered  → v1 맵 생성 + 자원 누적
2. (이후 아무 v2 경로 진입)         → AddRecoveredResources → EnsureRecoveredResources
3. schemaVersion 1 ≠ 2             → CreateRecoveredResources()로 교셈
4. 1단계에서 모은 수량 = 0          ← 에러도 경고도 없음
```

`EnsureRecoveredResources`는 `AddRecoveredResources`(276행) 내부에서만 호출되므로
**독립적인 마이그레이션 진입점이 없다.**

`AddRecoveredResources` 호출부: `ManualExplorationActivityDomainLogic:267`,
`ManualExplorationBossDomainLogic:31, 301`, `ManualExplorationNodeDomainLogic:211`.

추가로 `DungeonEventLogic:236-240`은 v1 맵에서 자원을 **차감**(`AddRecovered(party, id, 0 - loss)`)하는데,
`AddRecoveredResources`는 양수만 반영하므로(`if quantity > 0`) 두 경로의 부호 관약도 어긋난다.

### 5.3 약탈 검증 실패로도 표면화된다

`ManualExplorationActivityDomainLogic:453-454`가 `recoveredResources.schemaVersion ~= 2`를
`RIVAL_PLUNDER_CARGO_INVALID`로 거부한다. → **v1 파티는 약탈 자시가 불가.**
`BuildInitialPartyState`(`ManualExplorationRunDomainLogic:137~`)만 v2로 초기화하며,
라이벌/NPC 파티는 `sourceKind = "GENERATED"`(`ManualExplorationRunDomainLogic:46`,
`AsyncSnapshotLogic:92, 253`) 경로로 생성되어 v2 보장이 확인되지 않았다(§11 잔여 검증).

### 5.4 처방

1. **`DungeonEventLogic:AddRecovered`의 v1 생성 제거** — `_ManualRewardSummaryDomainLogic:EnsureRecoveredResources(party)`를
   호출해 정본 v2 맵을 받은 뒤 그 위에서 증감한다. 차감 경로(236-240)는 부호를 유지해야 하므로
   `EnsureRecoveredResources` 반환 맵을 직접 조작하거나, 부호를 허용하는 전용 API를 신설한다.
2. **마이그레이션 게이트를 파티 로드 지점으로 승격** — `EnsureRecoveredResources`를
   `AddRecoveredResources` 내부 호출에서 떼어내, 파티 상태를 읽는 진입점(런 로드/스랩샷 복원)에서
   1회 호출한다. 이때 **v1 맵의 기존 수량을 v2 6종 키로 이관**해야 한다(현쟄는 폐기).
   `MaterializeLegacyRecoveredResources`가 이미 존재하므로 이 함수의 재사용 가능성을 먼지 검토한다.
3. **라이벌/NPC 파티 생성 경로에 v2 보장 추가** (§11 검증 후 확정).

> 이 항목은 **데이터 소실**이므로 D1/D2와 함깘 최우선으로 처리한다.
> 단, 마이그레이션 로직 변경은 기존 생성 데이터에 영향을 주므로
> `maker_reset_data_storage` 없이도 안전한지 별도 검증이 필요하다.

---

## 6. D6 — 약탈/결산이 수동 경로 전용 (P2, 범위 확장)

### 6.1 정상 동작이 확인된 수동 경로

| 단계 | 구현 위치 |
|---|---|
| 약탈 정책/계획 수립 | `ManualExplorationEncounterDomainLogic`: `EnsureRivalPlunderPolicy`, `EnsureRivalPlunderBattleKey`, plunder plan (`loser.recoveredResources` 참조 334-335행) |
| 원자적 이전 | `ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(winner, loser, plan)` (483-501행, algorithm `manual-rival-plunder-v1`) |
| 승자 판정 + 후보 발행 | `PlayerRunStateSupportLogic:SupportApplyRivalReplayOutcome`(544행~), `SupportHandleManualCombatReplay:478`에서 호출 |
| 랜덤 분배 | `DeterministicRandomLogic:WeightedIndexV1(seed, salt, weights)` |
| 룰 검증 | `ExplorationRuleCatalogLoaderSupportLogic:ValidateManualPlunderRules` (basis-point 범위) — `MANUAL_PLUNDER_SUPPLY_BP=10000`, `MANUAL_PLUNDER_ITEM_BP=5000` |
| 결산 커밋 게이트 | `ManualExplorationApplicationLogic:168~225` — `commitPerformed and commitSucceeded`일 때만 `FinalizeCandidate` |
| 결산 화면 진입 | `Navigate("OPEN_REWARD_SUMMARY", json)` — `ExpeditionCombatSessionOrchestratorLogic:217`, `ManualExplorationMapGraphRequestPresenterLogic:173` |
| 화면 라우팅 | `UIScreenCoordinatorLogic:171` — `Prepare` 실패 → `RecoverRewardSummaryFailure("PREPARE")`, `OpenExclusive("REWARD_SUMMARY")` → `OpenPrepared()` 실패 → `("OPEN")` |

> **결산이 커밋 성공에만 의지하는 것은 정상 설계다.** 생장 실패 시 요약을 발행하지 않아
> 화면과 영속 상태가 어긋나지 않는다. 개선 대상이 아니다.
>
> `ui/RewardSummaryUI.ui`(14 엔티티)의 `RowTemplate/{Icon,Label,Quantity}` 구조도 정상 확인.

### 6.2 미적용 경로 2개

#### (a) 자동 탐험 라이벌 전투

`AutoExplorationEncounterLogic`(~60-90행): `BuildRivalCombatEncounter` → `_HeadlessCombatLogic:RunBattle`
→ 승리 시 `knowledge`/`resourceScore` 보상, 패배 시 `supply` 감소 + HP delta.
**plunder plan / `recoveredResources` 이전 / `rewardSummaryCandidate` 발행이 전무하다.**

#### (b) 후푐 경로

`ManualExplorationCommandDomainLogic:ApplyEncounterRetreatLogic`(5행) + `ChooseEncounterRetreatNode`(21행):
trace 증가 + supply 차감 + `lastNodeId` 우선 복귀. **약탈/결산 처리 없음.**
→ 사용자 요청 ③("피약탈 후 결산 UI")에서 **후푐로 전투를 벗어난 경우 결산이 누락**된다.

### 6.3 처방

두 경로에 plunder plan 적용 + `rewardSummaryCandidate` 발행을 추가한다.
단 (a)는 헤드리스(무연출) 경로이므로 결산 UI 대신 **자동 탐험 트레이스**
(`AppendAutoTrace(... "AUTO_RIVAL_BATTLE" ...)`, UI 문자열 `ui.auto.015`)에 약탈 결과를
기록하는 방식이 적젖한지 기획 판단이 필요하다. **구현 전 사용자 확인 권고.**

### 6.4 피약탈(LOSS) 행 발행 경로 — 검증 필요

`ManualRewardSummaryDomainLogic:CaptureParty`(374행)는 `recoveredResources`+`knowledge`+`supply`만 캡잡하고,
`BuildCandidate(sourceKind, beforeParty, afterParty)`(388행)는 **양수 delta만** 후보로 만들다.
피약탈은 음수 delta이므로 schema-v3 전용 경로(`BuildPlunderCandidate` + `ValidatePlunderRows`,
GAIN/LOSS 부호 행, 순서 있는 6자원 + 선택적 SUPPLY 말미)를 타야 한다.
이 연결이 실제로 완성되었는지는 §11에서 확인해야 한다.

---

## 7. D7 — 신규 아키텍처 게이트 실패 (P1)

`node tools/msw/audit_release.cjs`를 **작업트리와 HEAD(별도 worktree)에서 각각 실행**한 실측 델타다.

### 7.1 이번 변경으로 **새로 생긴** 실패

| 실패 항목 | HEAD | 작업트리 |
|---|:-:|:-:|
| `MUTUAL_DEPENDENCY: ManualExplorationCommandDomainLogic ↔ ManualExplorationEncounterDomainLogic` | 없음 | **신규** |
| `DEPENDENCY_SCC: ManualExplorationCommandDomainLogic → ManualExplorationEncounterDomainLogic` | 없음 | **신규** |
| `SELF_INJECTION_PARAM_BUDGET:1:limit=0` | 없음 | **신규** |
| `SELF_INJECTION_WRITE_BUDGET:4:limit=0` | 없음 | **신규** |
| `SELF_INJECTION_ANY_WRITE_BUDGET:4:limit=0` | 없음 | **신규** |
| `ROLE_DEPENDENCY:POLICY→PRESENTATION: ManualExplorationProjectionPolicyLogic → ManualExplorationMapGraphPresenterLogic` | 없음 | **신규** |
| `CLASS_LINE_BUDGET: ManualExplorationEncounterDomainLogic:609/600` | 없음 | **신규** |
| `COMBAT_REGRESSION_FAILED` | 없음 | **신규** (§8 별도) |

### 7.2 악화된 기존 실패 / 해소된 항목

| 항목 | HEAD | 작업트리 |
|---|:-:|:-:|
| `CLASS_LINE_BUDGET: ManualExplorationUILogic` | 931/900 | **978**/900 |
| `CLASS_METHOD_BUDGET: ManualExplorationUILogic` | 82/80 | **86**/80 |
| `METHOD_LINE_BUDGET: MapGraphPresenter:SupportRender` | 85 | (해소됨 ✅) |

### 7.3 순환 의존의 원인 — 이동이 오힐려 순환을 만들었다

`ApplyEncounterRetreat`를 `EncounterDomainLogic`에서 `CommandDomainLogic`으로 옜긴 것이 원인이다.

- HEAD: `EncounterDomainLogic:249` `method void ApplyEncounterRetreat(table run, table partyIn, boolean wasEntrant)` — 자기 클래스 내부 메서드
- 현재: `CommandDomainLogic:5` `ApplyEncounterRetreatLogic(table run, table partyIn, table encounterLogic)`
  ← `EncounterDomainLogic:241`이 `_ManualExplorationCommandDomainLogic:ApplyEncounterRetreatLogic(run, partyIn, self)`로 호출

`EncounterDomain → CommandDomain` 간선이 새로 생겨 기존 `CommandDomain → EncounterDomain`과 순환을 이룬다.
클래스 라인 예산(609/600)을 맞추려는 이동이 더 밀진 아키텍처 위반을 낳았다.

### 7.4 `SELF_INJECTION_PARAM_BUDGET`의 정체 — 죽은 파라밌터

`ApplyEncounterRetreatLogic`의 세 번째 파라밌터 `encounterLogic`은
`grep` 결과 **본문에서 단 한 번도 사용되지 않는다**(선언 라인 5가 유일한 등장).
호출부가 `self`를 넘기지만 수신 족이 쓰지 않는다. 즉 self-injection 위반을 만들면서
기능적 이득이 전혀 없다.

또한 `wasEntrant` 파라밌터가 이동 중 소실되어 로그가 짧아졌다:

- HEAD: `RETREAT_SUCCESS party=... node=... entrant=<bool>`
- 현재: `RETREAT_SUCCESS party=... node=...`

호출부 `EncounterDomainLogic:185, 187`이 진입자 여부를 구분해 넘기던 정보다.
후푐 진단 정보가 줄었으므로 복구를 권고한다.

### 7.5 처방

1. **`ApplyEncounterRetreat`를 `EncounterDomainLogic`으로 원복**하여 순환·self-injection·죽은 파라밌터를
   한 번에 제거한다. `wasEntrant`도 함께 복구한다.
2. `EncounterDomainLogic`의 라인 예산(609/600)은 **다른 방식**으로 해소한다 —
   순환을 만들지 않는 방향(예: 순수 계산부를 신규 Policy/Support로 추출)을 택한다.
3. `ManualExplorationUILogic`(978/900, 86/80)은 인벤토리 파사드 메서드(`:907~922`)를
   기존 Support Logic으로 위임 이관해 감축한다.
4. `ROLE_DEPENDENCY:POLICY→PRESENTATION`은 §2.4의 이중 레지스트리와 같은 묿이다.
   `ProjectionPolicyLogic`이 view를 `MapGraphPresenter`에서 꼼는 대신
   **호출자가 view를 주입**하도록 바꾸면 역방향 의존이 사라진다.
5. `SELF_INJECTION_WRITE_BUDGET:4` / `ANY_WRITE:4`는 게이트 자질 파서
   (`tools/msw/lib/audit_mlua_extract.cjs`의 `countSelfInjectionWrites`)로 위치를 특정한 뒤 처리한다.
   **자작 정기식으로 세지 말 것** — 프로젝트 귀정에 기록된 기왝의 오판 사례가 있다.

> `AUGMENTED_*` 경고와 `PRESENTATION_COPY_ORPHAN` 5건, `ExpeditionMaintenanceInteractionSupportLogic`(761/650),
> `UIScreenCoordinatorLogic`(271/250), `ExpeditionReplayCue↔Spawn` 순환은 **HEAD에도 있던 선재 부채**로
> 본 계획 범위 외다.

---

## 8. D8 — `COMBAT_REGRESSION_FAILED` (P1, 절차)

### 8.1 실패 내용

```
SOURCE_PIN_PROPERTY_STALE
RUNTIME_LOG_STALE:EXPECTED_METADATA
RUNTIME_LOG_STALE:CURRENT_METADATA
```

### 8.2 원인 — 수치 회귀가 아니라 메타데이터 갱신 누락

`computeSourcePin()`(`combat_regression.cjs:94`)의 해슬 대상 파일 목록에
**`ManualExplorationEncounterDomainLogic.mlua`가 포함**되어 있다(98행).
약탈 로직이 이 파일에 추가되었으므로 SourcePin이 필연적으로 변한다.

| 항목 | 값 |
|---|---|
| 기록된 핌 (`CombatDeterminismFixtureLogic:4`) | `d37be987ad89de5aaf31407281b3fed3931283af0b4ed1a42dd9c4e8cb773655` |
| 재계산한 실제 핌 | **`d15e4d90e95582d572949b9ea076b446922b335129d9f582cd24f8a999a8afc8`** |
| `tools/msw/fixtures/combat_expected_fingerprints.json` | 구 핌 |
| `tools/msw/fixtures/combat_determinism_runtime.log:4` META | 구 핌 |

**전투 지문 6종은 HEAD와 완전히 일치한다** (`MIXED_ATTRIBUTES`, `TEMP_REDUCTION`, `BOSS`,
`MANY_UNITS`, `RIVAL`, `ZERO_HP_ENTRY` 전부 동일). → **전투 수치 회귀는 없다.**

### 8.3 처방 (순서 준수)

1. `CombatDeterminismFixtureLogic:4`의 `SourcePin`을 새 핌으로 갱신
2. `combat_expected_fingerprints.json`의 `sourcePin` + `reason`/`updatedAt` 갱신
3. **Maker에서 실제로 픽스처를 재실행**하여 `DE-COMBAT-FIXTURE META ...` 로그를 새로 수획하고
   `combat_determinism_runtime.log`를 교새 (`CUE_BUDGET_EXHAUSTED`/`dropped>0` 부재 확인)
4. `node tools/msw/combat_regression.cjs` → `failures: []` 확인

> 3번은 **실기 실행이 필수**다. 로그 파일을 손으로 편집해 핌만 바꾸는 것은
> 게이트를 방해하는 행위이므로 금지한다.

---

## 9. 정상 확인 항목 (수정 불필요)

조사 결과 **문제가 없음이 확인된** 항목이다. 중복 착수를 방기 위해 기록한다.

| 항목 | 확인 내용 |
|---|---|
| 인벤토리 view 프로퍼티 4개 | `InventoryRoot`/`InventoryGridView`/`InventoryItemTemplate`/`InventoryDetailText` 모두 `.ui`에 1:1 존재 |
| `ItemTemplate` 자식 3개 | `Icon`(72x72)·`Label`(140x42)·`Quantity`(120x42) 존재 → `GetChildByName` 정상 |
| `ValidateSummaryContract` | 200행 디스패치가 v2(124)/v3(183)로 정상 분기 |
| GridView 런타임 패턴 | `TotalCount` → `OnRefresh`/`OnClear` → `Refresh(true,true)` 표준 준수 |
| 결산 커밋 게이트 | 생장 성공 시에만 `FinalizeCandidate` — 의도된 설계 |
| 인벤토리 커밋드 미노출 | `GetCommandAllowList`(35행)에 인벤토리 없음 = 클라 전용 처리, 정상 |
| 로컔라이즈 정합성 | `audit_localization.cjs` → `ok:true`, `uiBindings 599` ↔ 매니페스트 `599` EXACT 일치 |
| UI QA | `audit_ui_qa.cjs` → `ok:true` (SMALL_TEXT 경고는 대부분 선재) |
| 전투 수치 | 지문 6종 HEAD와 동일 |

---

## 10. 실행 순서 권고

### Wave 1 — 기능 도달성 회복 (P0)

1. **D1** 빌더에 라이벌3+베기 엔티티 신설 → `bind.props` 5키 등재 → 재실행 → Maker Refresh
2. **D1-4** `EncounterScenePresenterLogic:54, 108-116`에 `isvalid` 가드 추가
3. **D2** `RequestPollSupportLogic:375, 411` 수신자 정정
4. **D5** `DungeonEventLogic` v1 생성 제거 + 마이그레이션 게이트 (기존 생장 데이터 영향 검증 동반)

### Wave 2 — 표시 품질 (P1)

5. **D3** `gridView()` 헬퍼로 교진
6. **D4** `InventoryRoot` 계열 6개 `patch(display_order)` 추가

### Wave 3 — 게이트 복구 (P1)

7. **D7-1** `ApplyEncounterRetreat` 원복(+`wasEntrant`) → 순환/self-injection/죽은 파라밌터 동시 제거
8. **D7-2~5** 라인 예산 재해소, `ROLE_DEPENDENCY` 정리
9. **D8** SourcePin 3종 갱신 + **Maker 실기 픽스처 재실행**

### Wave 4 — 범위 확장 (P2, 기획 확인 후)

10. **D6** Auto·후푐 경로 plunder + 결산 — §6.3 기획 판단 선행

### 검증 게이트 (각 Wave 종료 시)

```
node tools/msw/audit_ui_qa.cjs
node tools/msw/audit_localization.cjs
node tools/msw/combat_regression.cjs
node tools/msw/audit_release.cjs
maker_refresh_workspace → maker_logs(kind="build")   # Error 델타 0 확인
```

**런타임 검증은 반드시 `_UIScreenStateLogic:Navigate(...)` 경로로 수행한다.**
`Open()` 직접 호출은 `OpenExclusive`의 `HideModalRoots()`를 건너뛰어 화면이 바뀌지 않으면서
렌더 로그는 정상 출력되는 함정이 있다(프로젝트 귀정 기록). 진입 직후 소유권을 로그로 증명한다:

```lua
_UIScreenStateLogic:Navigate("OPEN_DUNGEON_EXPEDITION", "")
log("CHK layer=" .. tostring(_UIScreenStateLogic.CurrentLayer)
 .. " screen=" .. tostring(_UIScreenStateLogic.CurrentScreen))
```

---

## 11. 잔여 미검증 항목 (다음 세션 착수점)

정직하게 남긴다. **아래는 확인하지 못했다.**

1. **NPC/라이벌 파티의 `recoveredResources` v2 보장 여부**
   `ManualExplorationSimulationDomainLogic:37, 59`의
   `SupportAdvanceNpcPartyStep(run, npc, partyId, graphSchemaVersion, runRuleVersion, runRulesVersion)`가
   NPC 파티에 v2 맵을 보장하는지 미확인. §5.3의 `RIVAL_PLUNDER_CARGO_INVALID` 실제 발생 여부가 여기 달렸다.
2. **피약탈 LOSS 행의 실제 발행 경로** (§6.4)
   `BuildPlunderCandidate`가 `SupportApplyRivalReplayOutcome`에서 패자 족으로도 호출되는지,
   아니면 승자 족만 후보를 만드는지 미확인.
3. **`MaterializeLegacyRecoveredResources`의 재사용 가능성** (§5.4-2)
   함수 존재는 확인했으나 시그니처/의미로은 미확인.
4. **`SELF_INJECTION_WRITE_BUDGET:4`의 정확한 4개 위치**
   게이트 파서로 특정해야 한다(자작 정기식 금지).
5. **Maker 실기 런타임 검증 전무**
   본 조사는 정적 분석 + 감사 도구 실행만 수행했다. 인벤토리 UI가 실제로 화면에 뜨는지,
   약탈이 실제로 수치를 없기는지, 결산 UI가 열리는지는 **한 번도 실행해 보지 않았다.**
   Wave 1 완료 후 반드시 실기 검증이 필요하다.

---

## 부록 A — 조사 산출물 정리 필요

본 조사 중 생성한 **작업용 임시무**다. 프로젝트 소스가 아니므로 정리 대상이다.

| 경로 | 용도 |
|---|---|
| `.builder-work/head-audit/` | HEAD 대조용 `git worktree` (제거: `git worktree remove .builder-work/head-audit`) |
| `.builder-work/pin.cjs` | SourcePin 재계산 스크립트 (§8.2 실측용) |

## 부록 B — 조사에 사용한 명령

```bash
# HEAD 대조 워크트리
git worktree add .builder-work/head-audit HEAD --detach

# 양족에서 동일 감사 실행 후 failures 배열 바교
node tools/msw/audit_release.cjs
node tools/msw/combat_regression.cjs
node tools/msw/audit_ui_qa.cjs
node tools/msw/audit_localization.cjs

# UUID ↔ .ui 정합성 (D1)
grep -n 'property Entity' RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua
grep -c '<uuid>' ui/ManualExplorationUI.ui

# .ui 실측 (ContentProto.Entities 경로 주의)
node -e "const j=require('fs').readFileSync('ui/ManualExplorationUI.ui','utf8');
         for(const e of JSON.parse(j).ContentProto.Entities) console.log(e.jsonString.displayOrder, e.path)"
```
