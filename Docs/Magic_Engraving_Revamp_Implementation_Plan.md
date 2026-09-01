# Magic Inscription (마법 각인) Revamp — Implementation & Architecture Plan

## 0. Purpose and scope

This document is the implementation plan for `mission_magic_engraving_revamp_plan.md`. It intentionally does **not** apply production `.mlua`, dataset, or `.ui` changes. The goal is to make the implementation sequence, transaction boundaries, RPC contracts, UI hierarchy, data additions, localization, abuse prevention, and verification criteria explicit enough that the follow-up implementation can be executed without reopening product decisions.

Target behavior:

- Using an engraving scroll or refining stone from the Maintenance/Storage consumables tab opens a dedicated Magic Inscription screen rather than mutating equipment immediately.
- The screen allows explicit equipment selection, explicit socket selection, option-change and value-reroll modes, repeated executions, and live material/currency refresh.
- Chaos Scroll rolls a server-owned candidate, consumes the scroll once, and then asks the user whether to keep the previous socket or apply the new candidate.
- Refining Stone defaults to an ordinary reroll that **can downgrade**. Checking downgrade protection costs an additional **10,000 Meso** and clamps the final rank to `max(oldRank, rolledRank)`.

## 1. Repository findings that drive the design

### 1.1 Existing engraving server behavior

`RootDesk/MyDesk/Inventory/PlayerInventorySupportLogic.mlua` currently owns the three relevant mutation builders.

- `BuildApplyChaosEngraving(...)` currently:
  - validates inventory version, target item/socket, lock state, and Chaos Scroll count;
  - rolls an option and a tier;
  - computes `finalRank = math.max(oldRank, newRank)`;
  - consumes the Chaos Scroll and immediately replaces the socket;
  - increments inventory `dataVersion` and records the operation.
- `BuildApplyTargetedEngraving(...)` currently changes the option and also keeps the higher of old/new tier.
- `BuildApplyEngravingRefine(...)` currently rerolls only tier/value and **always** protects against downgrade with `math.max(oldRank, newRank)`.

This means both behaviors requested by the revamp require explicit semantic changes:

1. Chaos must stop auto-protecting and stop immediately replacing the socket; the new candidate must become a pending server-owned choice.
2. Refinement must change from always-protected to unprotected-by-default, with protection controlled by an explicit request flag and an additional Meso cost.

`EnsureItemEngravingSockets(...)` already normalizes equipment to three sockets and migrates the old single-engraving shape. It should remain the canonical three-socket normalizer.

### 1.2 Existing persistence and economy boundaries

- Inventory payload is schema `2` with `growthDataVersion = 3` after the three-socket migration.
- Base currency is authored as item id `gold`, store `GOLD`, in `ResourceLedgerData.csv` and is persisted as `PlayerResourceComponent`'s `Resources.gold` scalar. User-facing text calls this currency Meso.
- `ResourceLedgerSupportLogic` already provides cross-store affordability and idempotent spending for `GOLD`, `WALLET`, and `STACKABLE` resources.
- `SkillEquipmentApplicationLogic` currently enlists Inventory + Characters for engraving mutations, but **not Resources**.

The protected refine transaction must therefore be orchestrated at the application/unit-of-work boundary, not by directly editing a resource table from `PlayerInventorySupportLogic`.

### 1.3 Existing client and request behavior

`ExpeditionMaintenanceActionControllerLogic:UseSelectedGrowthSlot(...)` currently routes `kind == "ENGRAVING"` to `DispatchEngravingMutation(...)`, which immediately calls one of the mutation RPCs. `ExpeditionMaintenanceUILogic:OpenSelectedEquipmentEngraving()` currently moves the player to the consumable-storage tab instead of opening an engraving workspace.

The current engraving bridge methods use `_GameRequestBridgeSupportLogic:DispatchMutation(...)`. That legacy path ultimately calls `ReceiveResult(...)`, so the request's `clientActionId` is **not** round-tripped to the client. The dedicated screen needs request identity so it can reject stale/out-of-order results during repeated rolls.

`SkillEquipmentApplicationLogic:Result(...)` also deliberately converts successful domain results to a fresh client snapshot and drops operation-specific fields such as `socket`, `replacedSocket`, or a Chaos candidate unless those fields are explicitly projected into the response payload.

### 1.4 Existing client-safe engraving data is insufficient for probability UI

`SkillProjectionDomainLogic` currently publishes `skillRules.schemaVersion = 5` and includes `engravingScrollOptions`, but it does not expose the full T1-T9 `probabilityBp` rules or the option-pool `chaosWeight` data needed by the new probability panel.

`EngravingRuleData.csv` is already the correct source of truth for T1-T9 probability and value columns. `EngravingOptionPoolData.csv` is already the correct source of truth for slot-specific option pools and Chaos weights. No duplicate probability table should be introduced.

### 1.5 UI architecture pressure

`ui/ExpeditionMaintenanceUI.ui` currently contains 186 entities and already owns Character, Instructor, Equipment, Growth, Storage, Special Formation, and several confirm overlays. The new engraving flow adds:

- equipment browser;
- equipment details;
- three selectable socket rows;
- action-mode overlay;
- scroll picker;
- scroll tooltip;
- tier probability/value table;
- protection checkbox/cost state;
- Chaos before/after comparison;
- repeated mutation result handling.

Embedding all of this into `ExpeditionMaintenanceUI` would increase controller coupling and make modal ownership harder to reason about. The recommended design is a **dedicated modal screen**.

## 2. Architecture decision

### 2.1 Decision: dedicated `MagicEngravingUI`, not an embedded Maintenance panel

Create a new production UI root:

- `ui/MagicEngravingUI.ui`
- `/ui/MagicEngravingUI/ScreenRoot` disabled by default

Register it as a canonical modal owner:

- screen key: `MAGIC_ENGRAVING`
- route action: `OPEN_MAGIC_ENGRAVING`
- root: `/ui/MagicEngravingUI/ScreenRoot`

Why this is preferred:

1. It keeps Maintenance's existing six-tab state machine intact.
2. It gives engraving its own request lifecycle and stale-response guard.
3. It makes the Chaos pending dialog and repeated refinement flow independent from Maintenance selection state.
4. It makes future entry points possible without coupling them to Maintenance.
5. It keeps modal ownership compatible with `UIScreenStateLogic:OpenExclusive(...)` and the existing ownership invariant checks.

The screen can visually reuse the Maintenance theme and panel assets; it does not need a different visual language.

### 2.2 Client component boundaries

Recommended scripts:

#### `RootDesk/MyDesk/Engraving/UI/MagicEngravingUILogic.mlua`
Owns only screen lifecycle and UI bindings.

Responsibilities:

- parse `Open(...)` route payload;
- resolve/bind local `GameRequestBridgeComponent`;
- subscribe to `REQUEST_RESULT` and localization events;
- own ephemeral view state;
- bind/unbind buttons and recycled/grid cells;
- request/consume a snapshot;
- delegate DTO construction and action dispatch.

#### `RootDesk/MyDesk/Engraving/Presentation/MagicEngravingPresenterLogic.mlua`
Pure client presentation/projector boundary.

Responsibilities:

- build equipment-list DTOs from the latest snapshot;
- build item detail text/icon DTO;
- build the three socket-row DTOs;
- build scroll-picker rows from owned engraving scrolls;
- build tier probability/value rows from client-safe engraving rules;
- format option/value text and units;
- apply selected/disabled/hover/checked visual state.

This logic must not send RPCs.

#### `RootDesk/MyDesk/Engraving/Presentation/MagicEngravingActionControllerLogic.mlua`
Owns client mutation intent.

Responsibilities:

- validate local preconditions before request dispatch;
- generate `clientActionId` values;
- set/clear in-flight request state;
- issue Prepare/Resolve Chaos, Targeted, and Refine requests;
- map operation names to expected screen state transitions.

This keeps the new screen from reusing `ExpeditionMaintenanceActionControllerLogic:DispatchEngravingMutation(...)`, whose current purpose is immediate Maintenance mutation.

### 2.3 State owned by the dedicated screen

`MagicEngravingUILogic` should track these fields explicitly rather than hiding state in button text or entity enable flags:

- `Snapshot`
- `EntrySource` (`MAINTENANCE_CONSUMABLES`, `MAINTENANCE_EQUIPMENT`, future sources)
- `EntryItemId` (scroll/stone selected in storage, optional)
- `EntryEngravingKind`
- `ReturnContextJson`
- `SelectedEquipmentId`
- `SelectedSocketIndex` (`0` until explicitly selected)
- `ActionMode` (`NONE`, `OPTION_CHANGE`, `REFINE`)
- `SelectedScrollItemId`
- `ProtectDowngrade`
- `VisibleOverlay` (`NONE`, `ACTION`, `SCROLL_PICKER`, `CHAOS_CHOICE`)
- `PendingChaosToken`
- `PendingChaosPreviousSocket`
- `PendingChaosCandidateSocket`
- `InFlightOperation`
- `InFlightActionId`
- `LastHandledResultSequence`
- `SelectedScrollIndex`
- `HoveredScrollIndex`

State rules:

- Equipment selection resets socket selection and closes action overlays.
- Socket selection is always explicit; no server mutation may derive a socket from "first empty/first occupied" once the dedicated screen is open.
- Changing equipment while a request is in flight is disabled.
- `SCROLL_PICKER` is a child overlay of `ACTION`, not a separate global UI group.
- A persisted Chaos pending choice takes priority over normal selection and immediately restores `CHAOS_CHOICE` after snapshot load.
- The Close button may close the screen while a Chaos choice is pending because the pending choice is persisted server-side; reopening restores it.

## 3. Server/domain design

## 3.1 Refining Stone transaction

### 3.1.1 Request contract

Change the public request from:

```text
RequestApplyEngravingRefine(itemInstanceId, socketIndex, expectedInventoryVersion, clientActionId)
```

to:

```text
RequestApplyEngravingRefine(
    itemInstanceId,
    socketIndex,
    protectDowngrade,
    expectedInventoryVersion,
    clientActionId)
```

Propagate the boolean through:

- `GameRequestBridgeCharacterLogic`
- `SkillEquipmentApplicationLogic`
- `PlayerInventoryComponent`
- `PlayerInventorySupportLogic:BuildApplyEngravingRefine`

### 3.1.2 Authoritative cost

Add an authored system rule:

```csv
ENGRAVING_PROTECTED_REFINE_GOLD_COST,10000,,true
```

in `SkillSystemRuleData.csv`.

Expose it through a named catalog helper rather than scattering `10000` literals, for example:

```text
SkillEconomyCatalogLogic:GetProtectedRefineGoldCost() -> integer
```

and publish `protectedRefineGoldCost` in the client-safe skill rule projection.

Costs:

- unchecked: `engraving_refine_stone = 1`, gold = 0
- checked: `engraving_refine_stone = 1`, gold = 10000

### 3.1.3 Transaction boundary

`SkillEquipmentApplicationLogic:ApplyEngravingRefine(...)` must enlist:

1. `PlayerInventoryComponent` / Inventory domain
2. `CharacterDataComponent` / Characters domain
3. `PlayerResourceComponent` / Resources domain

Use `ResourceLedgerSupportLogic` for the material/currency debit. Do not directly subtract from `Resources.gold` in inventory logic.

Recommended sequence inside the unit of work:

1. Validate inventory/item/socket/lock/version and that the socket is occupied.
2. Validate Refining Stone balance; retain the existing user-facing `REFINE_STONE_LOW` semantic.
3. If `protectDowngrade == true`, validate gold/Meso affordability using the ledger.
4. Roll exactly one tier on the server.
5. Compute final tier:
   - unprotected: `finalTier = rolledTier`
   - protected: `finalRank = math.max(oldRank, rolledRank)` and `finalTier = "T" .. finalRank`
6. Resolve the value for the existing option and final tier.
7. Spend the ResourceLedger cost once using an operation-derived debit id.
8. Apply the socket mutation and inventory operation receipt.
9. If the item is equipped, bump the owning character's equipment version.
10. Commit the unit of work atomically.
11. Return a fresh snapshot with an engraving result descriptor.

If any participant fails to save, the unit of work must roll all three persisted domains back so the user cannot lose a stone/Meso without receiving the reroll.

### 3.1.4 `BuildApplyEngravingRefine` responsibility

The Inventory support layer should remain inventory-domain authoritative. It may accept `protectDowngrade`, but it should **not** reach into a live `PlayerResourceComponent` itself.

Preferred refactor:

- add a non-mutating refine preflight/plan helper that validates the socket and computes old rule data;
- keep `BuildApplyEngravingRefine(...)` as the final inventory mutation using the server-rolled tier and protection decision;
- perform resource debit in `SkillEquipmentApplicationLogic` through `ResourceLedgerSupportLogic`.

If a single public `BuildApplyEngravingRefine(...)` method must be preserved for compatibility, its signature can be expanded, but the 10,000-Meso debit still belongs to the application transaction that owns Resources.

## 3.2 Chaos Scroll: two-step, server-owned pending choice

### 3.2.1 Why a persisted pending choice is required

A client-only candidate or a transient server Component property is unsafe:

- closing/reopening could lose the choice after a scroll has been consumed;
- reconnecting could lose the candidate;
- "roll, inspect, cancel, retry" could become an infinite reroll exploit;
- the client could tamper with candidate option/tier/value if it sends the candidate back.

The server must own both the candidate and the one-time right to resolve it.

### 3.2.2 Persistence shape

Use the existing Inventory payload and bump `growthDataVersion` from 3 to 4. Add an optional record such as:

```text
pendingEngravingChoice = {
  schemaVersion = 1,
  token = <server-generated operation-safe token>,
  itemInstanceId = ...,
  socketIndex = 1..3,
  prepareOperationId = ...,
  previousSocketFingerprint = ...,
  candidateSocket = {
    socketIndex = ...,
    optionType = ...,
    tier = ...,
    value = ...,
    occupied = true
  },
  createdInventoryVersion = ...
}
```

Use one outstanding pending Chaos choice per player. A second prepare request while one exists returns `CHAOS_CHOICE_PENDING`. This prevents stockpiling multiple pre-rolled candidates.

The migration for `growthDataVersion < 4` initializes the field to `nil`/empty and advances the version without changing existing sockets.

### 3.2.3 RPC 1: prepare/roll

Introduce:

```text
RequestPrepareChaosEngraving(
    itemInstanceId,
    socketIndex,
    expectedInventoryVersion,
    clientActionId)
```

Server operation name: `PrepareChaosEngraving`.

Server behavior:

1. Validate load, request id, inventory version, target equipment, lock, and socket index.
2. Reject if another pending Chaos choice exists.
3. Verify one `engraving_scroll_chaos` is owned.
4. Call `EnsureItemEngravingSockets(item)`.
5. Snapshot the current socket for comparison.
6. Roll `RollChaosOption(item.slot)`.
7. Roll `RollEngravingTier()`.
8. Resolve candidate value from the rolled option/tier.
9. **Do not** use `math.max(oldRank, rolledRank)`; the candidate is allowed to be worse because the user can keep the previous socket.
10. Consume exactly one Chaos Scroll.
11. Persist the pending record.
12. Increment inventory version and save.
13. Do **not** bump character equipment version because the equipped socket has not changed yet.
14. Return the snapshot plus sanitized pending-choice DTO.

The prepare response must include enough client-safe data to render:

- token;
- previous socket;
- candidate socket;
- item id/socket index;
- updated Chaos Scroll count.

The client never sends candidate values back to the server.

### 3.2.4 RPC 2: resolve choice

Introduce:

```text
RequestResolveChaosEngraving(
    choiceToken,
    choice,
    clientActionId)
```

where `choice` is one of:

- `KEEP_PREVIOUS`
- `APPLY_CANDIDATE`

Server operation name: `ResolveChaosEngraving`.

Server behavior:

1. Load the server-owned pending record by the single current token.
2. Validate token and choice enum.
3. Validate the target equipment/socket still matches the pending record.
4. Validate the socket fingerprint against the socket state that existed when the candidate was prepared. This protects against a conflicting mutation without rejecting unrelated inventory-version changes.
5. `KEEP_PREVIOUS`: leave the socket unchanged and clear the pending record.
6. `APPLY_CANDIDATE`: assign the stored candidate to the socket and clear the pending record.
7. Increment inventory version because the pending record is resolved in either branch.
8. Set `equipmentMutated = true` only for `APPLY_CANDIDATE`.
9. Bump Character equipment version only when `equipmentMutated == true` and the item is equipped.
10. Commit and return the fresh snapshot.

A resolve retry with the same operation id must be idempotent. A duplicate must never apply the candidate twice or consume another scroll.

### 3.2.5 Idempotency receipts

The current `appliedOps[operationId] == true` duplicate shortcut is insufficient for the prepare step because a duplicate prepare must reproduce the **same pending token/candidate**, not merely return `OK` with no result data.

Add a small engraving-specific receipt table, for example:

```text
engravingReceipts = {
  schemaVersion = 1,
  [prepareOperationId] = { kind = "CHAOS_PREPARE", token = ... },
  [resolveOperationId] = { kind = "CHAOS_RESOLVE", token = ..., choice = ... }
}
```

The prepare duplicate path can locate the still-pending token and return the same candidate. If a completed/expired receipt is encountered, return the current snapshot and a deterministic duplicate result rather than rolling again.

Receipt cleanup should follow the same bounded-retention discipline used by other inventory receipts so the payload does not grow without limit.

## 3.3 Targeted scroll behavior

Do **not** change targeted-scroll tier protection as part of this revamp unless a separate design request says otherwise.

`BuildApplyTargetedEngraving(...)` should continue to:

- validate scroll-to-slot compatibility;
- replace the option type;
- preserve the higher of current/rolled tier;
- consume exactly one selected targeted scroll.

The UX change is that the user explicitly chooses the equipment, socket, and scroll through the dedicated screen instead of `FindEngravingCandidate(...)` auto-picking a target/socket.

Legacy LOW/MID/HIGH compatibility scrolls can remain visible as owned scrolls, but their existing server path should remain clearly marked legacy. Do not let the new UI silently reinterpret their semantics.

## 4. Networking and response contract

### 4.1 Use tracked engraving mutations

For the dedicated screen, migrate these operations to a tracked request path so `clientActionId` round-trips in `REQUEST_RESULT`:

- `PrepareChaosEngraving`
- `ResolveChaosEngraving`
- `ApplyTargetedEngraving`
- `ApplyEngravingRefine`

Use `_GameRequestBridgeSupportLogic:DispatchTrackedMutation(...)` or an equivalent tracked adapter that preserves the standard snapshot payload.

Reason: repeated rerolls and popup transitions create legitimate late/out-of-order response scenarios. `MagicEngravingUILogic` must only accept a result when:

```text
envelope.clientActionId == InFlightActionId
and envelope.sequence > LastHandledResultSequence
and event.Action == InFlightOperation
```

### 4.2 Preserve the normal snapshot while adding operation metadata

The new UI needs both the fresh snapshot and engraving-specific result data. Do not replace the standard snapshot payload with an unrelated result envelope that would break existing snapshot assumptions.

Recommended successful payload shape:

```text
snapshotRoot = normal BuildClientSnapshot result
snapshotRoot.engravingResult = {
  operation = ...,
  itemInstanceId = ...,
  socketIndex = ...,
  previousSocket = ...,
  currentSocket = ...,
  candidateSocket = ...,
  pendingChoiceToken = ...,
  protectDowngrade = ...,
  rolledTier = ...,
  finalTier = ...,
  stoneBalance = ...,
  goldBalance = ...
}
```

Implementation options:

1. Add an application helper such as `ResultWithEngraving(owner, domainResult, engravingDto)` that starts from `BuildClientSnapshotJson()`, attaches the sanitized DTO, and re-encodes it.
2. Prefer a snapshot-table builder if one already exists at implementation time, to avoid an unnecessary encode/decode cycle.

The normal snapshot remains the root object so existing static-content merging and client projections keep working.

### 4.3 Request-rate catalog

`RequestRateLimitData.csv` already has entries for:

- `RequestApplyChaosEngraving`
- `RequestApplyTargetedEngraving`
- `RequestApplyEngravingRefine`

Add rate-limit rows for the new prepare/resolve RPC names and keep the current targeted/refine rows. Do not omit the new RPCs from the server security catalog.

Suggested starting policy is equivalent to the current engraving actions unless abuse/UX testing demonstrates a reason to change it.

## 5. Dedicated Magic Inscription UI specification

## 5.1 Builder strategy

Create:

- `tools/msw/builders/build_magic_engraving_ui.cjs`
- output: `ui/MagicEngravingUI.ui`

Requirements:

- use `UIBuilder`, never raw `.ui` text authoring;
- use `tools/msw/builders/lib/dungeon_explorers_theme.cjs` for the same `R`/`C` asset/color contract as Maintenance;
- if the output exists, reopen it with `UIBuilder.read(...)` so entity UUIDs stay stable between runs;
- write with `lint: true`, `strict: true`, `lint_verbose: true`;
- bind all controller properties through the UIBuilder `bind` map instead of manually copying UUID strings;
- add `MagicEngravingUI.ui` to `canonical_ui_registry.json` and to the canonical builder suite that generates production UI.

### 5.2 Main hierarchy

Recommended hierarchy, sized around the current 1920x1080 safe design:

```text
MagicEngravingUI [UIGroup]
└─ ScreenRoot [stretch, disabled]
   ├─ Dim [raycast blocker]
   └─ Window [~1680x900]
      ├─ Header
      │  ├─ TitleText                  "마법 각인"
      │  ├─ GoldIcon
      │  ├─ GoldText                   "보유 메소 123,456"
      │  └─ CloseButton
      ├─ EquipmentPane
      │  ├─ TitleText                  "장비 선택"
      │  ├─ CategoryBar (optional all/weapon/armor/accessory filter)
      │  └─ EquipmentGrid [GridView/recycler]
      │     └─ EquipmentItemTemplate [Button, disabled template]
      │        ├─ Frame
      │        ├─ Icon
      │        ├─ NameText
      │        ├─ SlotText
      │        ├─ EquippedBadge
      │        └─ SelectedBorder
      ├─ DetailPane
      │  ├─ ItemHeader
      │  │  ├─ ItemIcon
      │  │  ├─ ItemNameText
      │  │  └─ ItemSlotText
      │  ├─ ItemStatsText
      │  ├─ SocketPanel
      │  │  ├─ SocketRow1 [Button]
      │  │  │  ├─ SocketIndexText
      │  │  │  ├─ EffectText
      │  │  │  ├─ ValueText
      │  │  │  ├─ TierText
      │  │  │  └─ SelectedBorder
      │  │  ├─ SocketRow2 [same]
      │  │  └─ SocketRow3 [same]
      │  └─ ActionButtons
      │     ├─ ChangeOptionButton      "옵션 변경"
      │     └─ RefineValueButton       "수치 재설정"
      ├─ StatusText
      └─ OverlayLayer [panel, no separate UIGroup]
         ├─ ActionPanel [disabled]
         ├─ ScrollPickerPanel [disabled]
         └─ ChaosChoicePanel [disabled]
```

Equipment list rules:

- Show player-owned equipment from `snapshot.inventory.items`.
- Do not auto-apply an entry scroll to the first compatible item.
- If opened from a targeted scroll, incompatible equipment may remain visible but must be disabled/marked incompatible, or the list may default-filter to compatible slot while still offering an "all" view. The user must still select the target explicitly.
- Preserve the selected equipment across successful consecutive operations while it still exists.

### 5.3 Socket row behavior

Each socket row is a large hit target (at least the project's normal 88px button height) and owns an independent `SelectedBorder` visual.

States:

- empty: localized "빈 소켓" and neutral border;
- occupied: option label + formatted value + T-tier;
- selected: active selection RUID/border;
- locked/ineligible: disabled button visual if such a rule is added later;
- pending Chaos target: optional pending badge until choice is resolved.

On socket click:

- set `SelectedSocketIndex`;
- refresh three border states;
- enable/disable actions based on the selected socket:
  - Option Change: enabled if a compatible owned scroll can be selected; empty sockets are allowed if existing server rules allow them.
  - Reroll Value: enabled only for occupied sockets and owned Refining Stone count > 0.

## 5.4 Action panel — shared structure

`ActionPanel` is the popup opened by either main action button. Its shared top section:

```text
ActionPanel
├─ TitleText
├─ CloseButton
├─ CurrentSocketRow
│  ├─ EffectText
│  ├─ ValueText
│  └─ TierText
├─ ProbabilityPanel
│  ├─ ProbabilityTitle
│  ├─ ProbabilityScroll/List
│  │  └─ TierRowTemplate x T1..T9
│  │     ├─ TierText
│  │     ├─ ProbabilityText
│  │     └─ ValueText / ValueRangeText
│  └─ OptionPoolHintText (Chaos mode only)
├─ OptionChangeMode [panel]
└─ RefineMode [panel]
```

Probability rendering rules:

- Percentages come from `probabilityBp` and the published BP scale, not hardcoded strings.
- Refinement mode has a fixed option type, so each T1-T9 row can show the exact value that option would produce.
- Targeted-scroll mode can show exact values for the selected scroll's option type.
- Chaos mode should show tier probability plus slot-valid option-pool information. Because different option categories use different units, do not invent a misleading numeric min/max across unrelated units. Show option-selection weights separately, and show per-option tier values in the scroll/option tooltip where units remain meaningful.

## 5.5 Option Change mode

Hierarchy:

```text
OptionChangeMode
├─ SelectedScrollSlot
│  ├─ AddScrollButton [+]
│  ├─ SelectedScrollIcon
│  ├─ SelectedScrollNameText
│  ├─ SelectedScrollEffectText
│  └─ SelectedScrollCountText
└─ ChangeEffectButton              "효과 변경"
```

Behavior:

- If opened from a specific engraving scroll in Maintenance, preselect that `EntryItemId` if it is compatible with the current equipment/socket.
- If no scroll is selected, show `+` and disable `ChangeEffectButton`.
- Clicking `+` opens `ScrollPickerPanel`.
- After selecting a scroll, replace the `+` presentation with the chosen scroll icon/name/effect/count.
- Keep the Action panel open after successful targeted application and update:
  - CurrentSocketRow;
  - equipment details/power if applicable;
  - selected scroll count;
  - execute-button affordability state.
- If the selected scroll count reaches zero, keep the selected visual but disable execution and show owned count 0, or clear selection if that is clearer in playtest.

### 5.6 Scroll picker sub-popup

Hierarchy:

```text
ScrollPickerPanel
├─ Dim/Blocker within ActionPanel
├─ Header
│  ├─ TitleText                    "주문서 선택"
│  └─ CloseButton
├─ ScrollGrid [GridView/recycler]
│  └─ ScrollItemTemplate [Button]
│     ├─ Icon
│     ├─ CountText
│     ├─ NameText (optional compact)
│     ├─ SelectedBorder
│     └─ DisabledOverlay
├─ TooltipPanel [disabled until hover/focus]
│  ├─ TooltipNameText
│  └─ TooltipEffectText
└─ SelectButton                    "선택하기"
```

List content:

- show **all owned engraving scrolls**;
- Refining Stone is not a scroll-picker item;
- incompatible targeted scrolls remain visible but disabled so "all owned scrolls" remains true;
- Chaos Scroll remains selectable on any slot whose Chaos option pool exists;
- legacy LOW/MID/HIGH scrolls remain visible if still owned and supported.

Interaction:

- pointer hover/focus updates tooltip name/effect;
- click sets `SelectedScrollIndex` and selected border;
- `SelectButton` commits that local picker selection into `SelectedScrollItemId` and returns to ActionPanel;
- closing the picker without Select preserves the previously committed selected scroll.

Use the project's supported button state/focus event path during implementation; do not poll hover in `OnUpdate`.

## 5.7 Refine mode

Hierarchy:

```text
RefineMode
├─ StoneRow
│  ├─ StoneIcon
│  ├─ StoneNameText
│  └─ StoneCountText              "1 / <owned_count>"
├─ ProtectRow [Button/toggle]
│  ├─ CheckboxFrame
│  ├─ Checkmark [enabled only when checked]
│  ├─ ProtectText                 "메소 10,000 (하락 방지)"
│  └─ HelpText                    "체크 시 현재 티어 미만으로 내려가지 않습니다."
├─ CostStatusText
└─ RefineExecuteButton            "수치 재설정하기"
```

Behavior:

- Default `ProtectDowngrade = false` every time Refine mode is first opened for a new socket.
- The checkbox is local preview state only; the server receives and revalidates the boolean.
- If checked and gold < protected cost, keep the toggle visible but disable Execute and show a localized insufficient-Meso message.
- Execute sends the current boolean with the request.
- On successful result, do **not** close the panel. Refresh the current socket, stone count, Meso amount, probability/value row, and execute-button state so the player can reroll repeatedly.
- The checkbox remains in the user's current state across consecutive rolls for the same open panel unless product testing prefers resetting it.

## 5.8 Chaos before/after choice panel

When `PrepareChaosEngraving` succeeds, `ActionPanel` becomes blocked and `ChaosChoicePanel` opens.

Hierarchy:

```text
ChaosChoicePanel
├─ TitleText                     "혼돈의 각인 결과"
├─ DescriptionText
├─ PreviousCard [Button]
│  ├─ LabelText                  "기존 옵션"
│  ├─ EffectText
│  ├─ ValueText
│  ├─ TierText
│  └─ SelectedBorder
├─ CandidateCard [Button]
│  ├─ LabelText                  "새 옵션"
│  ├─ EffectText
│  ├─ ValueText
│  ├─ TierText
│  └─ SelectedBorder
├─ KeepPreviousButton            "기존 옵션 유지"
└─ ApplyCandidateButton          "새 옵션 적용"
```

The two explicit buttons are preferable to a single ambiguous Confirm because they make the one-time destructive choice clear.

The panel must never derive the candidate from client data. It renders the server response/persisted pending DTO only.

After resolve:

- close `ChaosChoicePanel`;
- keep Option Change ActionPanel open;
- refresh current socket and counts;
- if the player chose Keep Previous, the current socket remains unchanged but the consumed Chaos Scroll count stays decremented.

## 5.9 Binding/UUID manifest

New UUIDs do not exist until `MagicEngravingUI.ui` is generated. Do **not** invent UUID literals in source or this plan. The builder must inject and preserve the real entity UUIDs through its `bind` map.

Required controller bindings at minimum:

| Controller property | Type | UI entity path |
|---|---|---|
| `ScreenRoot` | `Entity` | `ScreenRoot` |
| `CloseButton` | `ButtonComponent` | `ScreenRoot/Window/Header/CloseButton` |
| `GoldText` | `TextGUIRendererComponent` | `ScreenRoot/Window/Header/GoldText` |
| `EquipmentGrid` | appropriate grid entity/component | `ScreenRoot/Window/EquipmentPane/EquipmentGrid` |
| `ItemNameText` | `TextGUIRendererComponent` | `.../DetailPane/ItemHeader/ItemNameText` |
| `ItemStatsText` | `TextGUIRendererComponent` | `.../DetailPane/ItemStatsText` |
| `SocketRow1Button` | `ButtonComponent` | `.../SocketPanel/SocketRow1` |
| `SocketRow2Button` | `ButtonComponent` | `.../SocketPanel/SocketRow2` |
| `SocketRow3Button` | `ButtonComponent` | `.../SocketPanel/SocketRow3` |
| `ChangeOptionButton` | `ButtonComponent` | `.../ActionButtons/ChangeOptionButton` |
| `RefineValueButton` | `ButtonComponent` | `.../ActionButtons/RefineValueButton` |
| `ActionPanel` | `Entity` | `.../OverlayLayer/ActionPanel` |
| `ActionCloseButton` | `ButtonComponent` | `.../ActionPanel/CloseButton` |
| `AddScrollButton` | `ButtonComponent` | `.../ActionPanel/OptionChangeMode/SelectedScrollSlot/AddScrollButton` |
| `ChangeEffectButton` | `ButtonComponent` | `.../ActionPanel/OptionChangeMode/ChangeEffectButton` |
| `ProtectToggleButton` | `ButtonComponent` | `.../ActionPanel/RefineMode/ProtectRow` |
| `ProtectCheckmark` | `Entity` | `.../ProtectRow/Checkmark` |
| `RefineExecuteButton` | `ButtonComponent` | `.../ActionPanel/RefineMode/RefineExecuteButton` |
| `ScrollPickerPanel` | `Entity` | `.../OverlayLayer/ScrollPickerPanel` |
| `ScrollPickerCloseButton` | `ButtonComponent` | `.../ScrollPickerPanel/Header/CloseButton` |
| `ScrollGrid` | appropriate grid entity/component | `.../ScrollPickerPanel/ScrollGrid` |
| `ScrollSelectButton` | `ButtonComponent` | `.../ScrollPickerPanel/SelectButton` |
| `ScrollTooltipPanel` | `Entity` | `.../ScrollPickerPanel/TooltipPanel` |
| `ChaosChoicePanel` | `Entity` | `.../OverlayLayer/ChaosChoicePanel` |
| `KeepPreviousButton` | `ButtonComponent` | `.../ChaosChoicePanel/KeepPreviousButton` |
| `ApplyCandidateButton` | `ButtonComponent` | `.../ChaosChoicePanel/ApplyCandidateButton` |
| `StatusText` | `TextGUIRendererComponent` | `ScreenRoot/Window/StatusText` |

The builder's `bind` operation is the source of the actual UUID values written into `MagicEngravingUILogic.mlua` properties. Re-running the builder must preserve those UUIDs by reopening the existing `.ui` file.

## 6. Maintenance integration

### 6.1 Consumables-tab Use button

Change the `ENGRAVING` branch in `ExpeditionMaintenanceActionControllerLogic:UseSelectedGrowthSlot(...)`.

Current behavior:

```text
ENGRAVING -> find/derive target -> DispatchEngravingMutation -> immediate server mutation
```

New behavior:

```text
ENGRAVING -> build navigation intent -> OPEN_MAGIC_ENGRAVING
```

Navigation payload example:

```text
{
  source = "MAINTENANCE_CONSUMABLES",
  entryItemId = slot.itemId,
  entryEngravingKind = slot.engravingKind,
  selectedCharacterId = selectedCharacterId,
  selectedEquipmentId = selectedItemId,
  returnTab = "GROWTH_ITEMS",
  returnStorageCategory = "CONSUMABLE"
}
```

Do not send a socket index from the Maintenance policy; socket choice now belongs to the dedicated screen.

### 6.2 Equipment-tab Engraving button

Change `ExpeditionMaintenanceUILogic:OpenSelectedEquipmentEngraving()` from "jump to Storage consumables" to navigation into the dedicated screen:

```text
source = "MAINTENANCE_EQUIPMENT"
selectedEquipmentId = self.SelectedItemId
selectedCharacterId = self.SelectedCharacterId
returnTab = "EQUIPMENT"
```

The new screen should preselect the equipment but still require an explicit socket click.

### 6.3 Growth item policy cleanup

`ExpeditionMaintenanceGrowthItemPolicyLogic` currently auto-selects target equipment and socket through `FindEngravingTargetItemId(...)` and `FindEngravingSocketIndex(...)`.

For the new Use flow:

- keep these helpers only if another legacy caller still requires them;
- `AppendGrowthEngravingSlots(...)` should produce **entry metadata** (item id, kind, slot compatibility, count) rather than an immediate mutation payload;
- do not disable an engraving item solely because no automatically derived socket exists. The dedicated screen is where equipment/socket compatibility is resolved.

After all callers are migrated, deprecate/remove `ApplyAvailableEngraving(...)` and the direct `DispatchEngravingMutation(...)` Maintenance flow to prevent an alternate path that bypasses the new UX.

## 7. Screen routing and shell integration

### 7.1 `UIScreenStateLogic`

Add to `GetModalRootMap()`:

```text
MAGIC_ENGRAVING = "/ui/MagicEngravingUI/ScreenRoot"
```

This automatically makes `HideModalRoots`, modal-count invariants, and owner focus aware of the new screen.

### 7.2 `UIScreenCoordinatorLogic`

Register:

```text
OPEN_MAGIC_ENGRAVING
```

handler:

```text
OpenExclusive("MAGIC_ENGRAVING")
MagicEngravingUILogic:Open(payloadJson)
```

Add a return action such as:

```text
RETURN_MAGIC_ENGRAVING_PARENT
```

The return payload restores Maintenance and its intended tab/category. A small `ExpeditionMaintenanceUILogic:OpenWithContext(...)` helper is cleaner than exposing internal state mutations from the coordinator.

### 7.3 Transition data

Add `OPEN_MAGIC_ENGRAVING` and the return action to `UITransitionRouteData.csv`, normally using the same `CROSS_FADE,DATA` / quick-return style as adjacent Maintenance routes.

`UIScreenFocusPolicyData.csv` needs a row only if this screen requires a special focus/dim policy beyond the default exclusive modal behavior. Do not add a redundant policy merely because the screen is new.

## 8. Client-safe rule projection

Bump `SkillProjectionDomainLogic`'s returned `skillRules.schemaVersion` from 5 to 6 and add a display-only engraving rules payload.

Recommended shape:

```text
engravingTierRules = [
  {
    tier,
    rank,
    probabilityBp,
    statFlat,
    elementAttackFlat,
    accuracyBp,
    damageReductionBp,
    elementResistBp,
    evasionBp
  }, ... T1..T9
]

engravingOptionPools = {
  WEAPON = [{ optionType, chaosWeight, targetedScrollItemId }, ...],
  ARMOR = [...],
  ACCESSORY = [...]
}

protectedRefineGoldCost = 10000
probabilityBpScale = 10000
```

This data is presentation-only. The server continues to roll and resolve authoritative values from `SkillEconomyCatalogLogic`.

Also correct/avoid relying on the current `engravingTiers` projection's `rule.amount` assumption; `EngravingRuleData.csv` contains category-specific value columns, not a single canonical `amount` column.

## 9. Localization and catalog changes

### 9.1 Existing item descriptions that must change

`LocaleCharacterData.csv` currently says:

- Chaos Scroll: lower rolls never downgrade.
- Refining Stone: lower rolls never downgrade.

Both descriptions become incorrect after this revamp.

Update:

- `ui.growthitem.engraving_scroll_chaos.desc`
  - explain that a new random option/tier is rolled and the player chooses previous vs new result.
- `ui.growthitem.engraving_refine_stone.desc`
  - explain that normal rerolls may downgrade and optional Meso protection prevents downgrade.

Keep the existing item name keys.

### 9.2 New UI locale namespace

Use `ui.engraving.*` keys and add them to the appropriate locale dataset plus `ContentLocaleKeys.csv` according to the repository's locale generation/validation workflow.

Minimum keys:

#### Main screen

- `ui.engraving.title`
- `ui.engraving.equipment_list`
- `ui.engraving.equipment_detail`
- `ui.engraving.socket_1`
- `ui.engraving.socket_2`
- `ui.engraving.socket_3`
- `ui.engraving.empty_socket`
- `ui.engraving.select_equipment`
- `ui.engraving.select_socket`
- `ui.engraving.change_option`
- `ui.engraving.refine_value`
- `ui.engraving.owned_meso`

#### Probability/action panel

- `ui.engraving.current_socket`
- `ui.engraving.probability_title`
- `ui.engraving.probability_tier`
- `ui.engraving.probability_chance`
- `ui.engraving.probability_value`
- `ui.engraving.option_pool_title`
- `ui.engraving.execute_change`
- `ui.engraving.execute_refine`

#### Scroll picker

- `ui.engraving.scroll_picker_title`
- `ui.engraving.scroll_select`
- `ui.engraving.scroll_owned`
- `ui.engraving.scroll_incompatible`
- `ui.engraving.no_scrolls`

#### Refine protection

- `ui.engraving.protect_label`
- `ui.engraving.protect_help`
- `ui.engraving.refine_stone_cost`
- `ui.engraving.protected_meso_cost`

#### Chaos choice

- `ui.engraving.chaos_result_title`
- `ui.engraving.chaos_result_desc`
- `ui.engraving.previous_option`
- `ui.engraving.new_option`
- `ui.engraving.keep_previous`
- `ui.engraving.apply_candidate`
- `ui.engraving.pending_choice_restore`

### 9.3 Error/status mapping

Prefer reusing stable domain/economy error codes where they already express the condition; map them to engraving-specific localized copy in the new presenter.

Existing codes to support:

- `LOAD_NOT_READY`
- `VERSION_CONFLICT`
- `SOCKET_INDEX_INVALID`
- `ITEM_NOT_FOUND`
- `ITEM_LOCKED`
- `ENGRAVING_SCROLL_LOW`
- `OPTION_POOL_EMPTY`
- `TARGETED_SCROLL_SLOT_MISMATCH`
- `REFINE_STONE_LOW`
- `SOCKET_EMPTY_CANNOT_REFINE`
- `GOLD_LOW` -> user-facing "메소가 부족합니다."
- `SAVE_FAILED`

New Chaos-specific codes:

- `CHAOS_CHOICE_PENDING`
- `CHAOS_CHOICE_NOT_FOUND`
- `CHAOS_CHOICE_INVALID`
- `CHAOS_CHOICE_STALE`

Do not introduce a second low-Meso domain code such as `MESO_INSUFFICIENT` unless a cross-project error-code policy requires it. `GOLD_LOW` is already the canonical resource-ledger condition; the UI can localize it as Meso insufficiency.

## 10. Detailed request/result flows

### 10.1 Open from a targeted scroll

1. Player selects the scroll in Storage > Consumables and clicks Use.
2. Maintenance navigates to `OPEN_MAGIC_ENGRAVING` with `entryItemId`.
3. Magic screen loads/uses a current snapshot.
4. Compatible equipment is highlighted/filterable; no socket is auto-selected.
5. Player selects equipment and socket.
6. Player opens Option Change; entry scroll is preselected if compatible.
7. Execute sends tracked `ApplyTargetedEngraving`.
8. Server validates, rolls, consumes one scroll, commits, and returns snapshot.
9. Client validates action id, replaces local snapshot, refreshes current socket and count, and leaves ActionPanel open.

### 10.2 Open from Chaos Scroll

1-6. Same as targeted.
7. Execute sends `PrepareChaosEngraving`.
8. Server consumes one Chaos Scroll and persists candidate/pending token, but leaves socket unchanged.
9. Client displays previous vs candidate in `ChaosChoicePanel`.
10. Player chooses Keep Previous or Apply Candidate.
11. Client sends `ResolveChaosEngraving(token, choice)`.
12. Server resolves exactly once and clears pending.
13. Client refreshes and returns to the still-open Option Change panel.

### 10.3 Unprotected refinement

1. Select occupied socket, open Refine.
2. Checkbox stays unchecked.
3. Execute sends `protectDowngrade=false`.
4. Server rolls tier and uses it directly, spends 1 stone, commits.
5. Client refreshes current socket and stone count; panel remains open.

### 10.4 Protected refinement

1. Select occupied socket, open Refine.
2. Check Meso-protection toggle.
3. Local UI previews `1 stone + 10,000 Meso`; Execute is disabled if current snapshot cannot afford it.
4. Execute sends `protectDowngrade=true`.
5. Server revalidates affordability, rolls tier, applies `max(oldRank, rolledRank)`, spends one stone + authored gold cost atomically, commits.
6. Client refreshes socket, stone count, and Meso; toggle remains checked for repeated protected rolls.

## 11. File-by-file implementation map

### Inventory/domain

#### `RootDesk/MyDesk/Inventory/PlayerInventorySupportLogic.mlua`

- `EnsureItemEngravingSockets`: keep canonical three-socket repair.
- extend refine handling for `protectDowngrade` and unprotected downgrade semantics.
- split/refactor Chaos immediate apply into prepare + resolve helpers.
- add pending-choice validation/fingerprint helpers.
- add migration support for `growthDataVersion = 4` pending/receipt fields.
- ensure duplicate prepare returns the same pending candidate, not a new roll.

#### `RootDesk/MyDesk/Inventory/PlayerInventoryComponent.mlua`

- expose prepare/resolve Chaos aggregate methods.
- extend Refine aggregate method signature.
- save `PayloadJson` whenever pending state, receipt state, material count, or socket state mutates.
- validate payload/migration remains compatible with schema 2 + new growthDataVersion.

### Application/economy

#### `RootDesk/MyDesk/Skill/Application/SkillEquipmentApplicationLogic.mlua`

- add tracked-result-friendly engraving response helper.
- Refine: enlist Inventory + Characters + Resources, debit via ResourceLedger, then apply socket and commit.
- Chaos prepare: commit inventory material/pending state without character equipment bump.
- Chaos resolve: bump character equipment version only if applying candidate.
- preserve rollback behavior on `SAVE_FAILED`.

#### `RootDesk/MyDesk/Economy/ResourceLedgerSupportLogic.mlua`

- no feature-specific code should be necessary if current `CanAfford/Spend` contract is sufficient.
- use existing ledger paths rather than adding engraving-specific direct currency mutation.

### Networking

#### `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua`

- add `RequestPrepareChaosEngraving`.
- add `RequestResolveChaosEngraving`.
- extend `RequestApplyEngravingRefine` with protection boolean.
- route new dedicated-screen engraving mutations through tracked dispatch.
- deprecate the immediate Chaos request after all callers are migrated.

#### `RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv`

- add rows for the new prepare/resolve RPCs.

### Catalog/projection

#### `RootDesk/MyDesk/Skill/Catalog/SkillEconomyCatalogLogic.mlua`

- add named helper for protected-refine gold cost.
- continue server-authoritative tier/option rolls and value resolution.

#### `RootDesk/MyDesk/Skill/Domain/SkillProjectionDomainLogic.mlua`

- bump skill rule DTO schema to 6.
- publish T1-T9 display rules, option-pool display metadata, BP scale, and protected-refine cost.

#### `RootDesk/MyDesk/Data/Catalogs/SkillSystemRuleData.csv`

- add `ENGRAVING_PROTECTED_REFINE_GOLD_COST = 10000`.

#### `EngravingRuleData.csv`, `EngravingOptionPoolData.csv`

- retain as authoritative probability/value/option sources unless balancing changes are separately requested.

#### `GrowthItemCatalogData.csv`

- no item-id changes required.
- keep icons and locale-key references; only corresponding localized descriptions change.

### Maintenance entry integration

#### `RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenanceActionControllerLogic.mlua`

- replace direct engraving mutation from consumable Use with navigation intent.
- stop auto-deriving socket for the dedicated flow.

#### `RootDesk/MyDesk/Expedition/Policy/ExpeditionMaintenanceGrowthItemPolicyLogic.mlua`

- expose engraving entry metadata without immediate target/socket selection.
- keep compatibility helpers only while old callers exist.

#### `RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua`

- equipment Engraving button navigates to the dedicated screen.
- remove old assumption that successful engraving mutation is handled inside the Maintenance screen once the direct path is gone.
- add/route return context if needed.

#### `RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenancePresenterLogic.mlua`

- little or no engraving-specific change should be required beyond Use-button/detail wording if action behavior is moved cleanly into navigation.

### UI shell

#### `RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenStateLogic.mlua`

- register `MAGIC_ENGRAVING` modal root.

#### `RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenCoordinatorLogic.mlua`

- register open/return route handlers.

#### `RootDesk/MyDesk/Data/Catalogs/UITransitionRouteData.csv`

- add open/return transitions.

### New UI/controller files

- `RootDesk/MyDesk/Engraving/UI/MagicEngravingUILogic.mlua`
- `RootDesk/MyDesk/Engraving/Presentation/MagicEngravingPresenterLogic.mlua`
- `RootDesk/MyDesk/Engraving/Presentation/MagicEngravingActionControllerLogic.mlua`
- matching `.codeblock` files generated/maintained per project conventions
- `tools/msw/builders/build_magic_engraving_ui.cjs`
- `ui/MagicEngravingUI.ui` generated only through UIBuilder
- `tools/msw/builders/canonical_ui_registry.json` production registry update

## 12. Phased implementation roadmap

### Phase 0 — contract lock and tests-first fixtures

1. Add/confirm test fixtures for equipment with:
   - empty sockets;
   - T1/T5/T9 occupied sockets;
   - weapon/armor/accessory targeted compatibility;
   - locked item;
   - equipped vs unequipped item.
2. Add data rule `ENGRAVING_PROTECTED_REFINE_GOLD_COST` and catalog accessor.
3. Extend client-safe projection schema to 6 and verify probability sum/rows.
4. Define exact operation names and result DTO fields before writing UI logic.

Exit criteria:

- 10,000 cost is authored and retrievable.
- T1-T9 probabilities and option-pool display data are available in the client snapshot.
- No production mutation behavior changed yet.

### Phase 1 — refine server transaction

1. Extend Refine signatures with `protectDowngrade`.
2. Change unprotected final tier to rolled tier.
3. Keep max-rank clamp only in protected branch.
4. Enlist Resources in the application UoW.
5. Debit stone + optional gold through ResourceLedger.
6. Add tracked result handling and result metadata.
7. Add server tests for upgrade/equal/downgrade/protected-low-roll, insufficient stone, insufficient Meso, duplicate request, and save rollback.

Exit criteria:

- unchecked can demonstrably downgrade;
- checked never downgrades;
- checked costs exactly 10,000 Meso + one stone once;
- no double charge on duplicate action id.

### Phase 2 — Chaos pending transaction

1. Add `growthDataVersion = 4` migration.
2. Add pending record + engraving receipts.
3. Implement prepare helper and aggregate/application/RPC.
4. Implement resolve helper and aggregate/application/RPC.
5. Disable/remove immediate Chaos apply path from new callers.
6. Add rate-limit entries.
7. Test reconnect/pending restore, duplicate prepare, duplicate resolve, stale token, conflicting socket mutation, Keep Previous, Apply Candidate, empty previous socket, insufficient scroll, and save rollback.

Exit criteria:

- one Chaos Scroll produces one candidate only;
- closing/reconnecting cannot reroll for free;
- candidate is never supplied by the client;
- only Apply Candidate changes equipped power/version.

### Phase 3 — dedicated UI shell and static hierarchy

1. Create `build_magic_engraving_ui.cjs` using the existing theme.
2. Generate `MagicEngravingUI.ui` with strict lint.
3. Add canonical UI registry/build-suite entry.
4. Add `MagicEngravingUILogic` bound properties via builder.
5. Register modal root and open/return transitions.
6. Implement static main layout, equipment grid, detail panel, three socket rows, ActionPanel, ScrollPicker, Refine mode, and ChaosChoice panel.

Exit criteria:

- modal ownership invariant reports exactly one enabled modal root;
- no overlapping interactive panels when overlays are closed;
- all required buttons have valid UUID-backed bindings generated by UIBuilder.

### Phase 4 — presenter and local interaction

1. Build equipment/socket DTOs from snapshot.
2. Implement selected-border visuals.
3. Implement ActionPanel modes.
4. Implement scroll list with owned counts, compatibility states, tooltip hover/focus, and selected highlight.
5. Implement probability/value rows from `skillRules.schemaVersion = 6`.
6. Implement refine checkbox and local affordability preview.
7. Add locale keys and render all user-facing text through the localization catalog.

Exit criteria:

- no hardcoded production Korean/English UI strings in controller logic;
- equipment/socket/scroll selections are deterministic and visibly highlighted;
- probability presentation matches authored catalog data.

### Phase 5 — request integration and consecutive execution

1. Wire tracked targeted/refine/Chaos prepare/resolve actions.
2. Gate every mutation with `InFlightActionId`.
3. Consume successful response snapshots directly instead of issuing an unnecessary second Load.
4. Keep ActionPanel open after targeted/refine success.
5. Open ChaosChoice after prepare and return to ActionPanel after resolve.
6. Refresh counts/Meso/current socket after every success.
7. Handle stale/out-of-order responses by ignoring nonmatching action ids.

Exit criteria:

- repeated refine presses work sequentially until materials/currency run out;
- targeted scroll count decrements live;
- Chaos choice is always explicit;
- rapid clicks cannot create concurrent duplicate mutations.

### Phase 6 — Maintenance entry/return integration

1. Consumables Use navigates to dedicated screen.
2. Equipment Engraving button navigates with selected equipment context.
3. Return restores Maintenance context/tab/category.
4. Remove/deprecate direct Maintenance engraving mutation path.
5. Remove now-dead auto target/socket assumptions where safe.

Exit criteria:

- no user-visible entry point can bypass the dedicated selection UI.

### Phase 7 — full verification

Perform static and runtime verification required by project skills and repository conventions:

- CoreVersion remains `26.7.0.0`.
- Build/lint the new UI through UIBuilder strict mode.
- Snapshot the generated UI hierarchy and verify sizes/enables/parentage.
- Run `.mlua` verification/checklist tooling required by `msw-scripting`.
- Run dataset/locale validators and verify unique locale keys.
- Run request-rate/catalog validation.
- Run `git diff --check`.
- Exercise Maker runtime tests for actual interaction behavior before claiming runtime verification.

Runtime acceptance matrix:

1. Targeted scroll, compatible item/socket, repeated applications.
2. Incompatible targeted scroll disabled and explained.
3. Chaos Scroll candidate better, worse, same-tier, and different option.
4. Chaos Keep Previous and Apply Candidate.
5. Close/reopen during pending Chaos; same candidate returns.
6. Disconnect/reconnect during pending Chaos; same candidate returns.
7. Refinement unprotected downgrade/sidegrade/upgrade.
8. Refinement protected with enough Meso.
9. Refinement protected with <10,000 Meso.
10. Last stone consumed while panel stays open -> next Execute disabled.
11. Rapid double-click/repeated network response -> only one debit/mutation.
12. Save failure -> no permanent partial debit or socket mutation.
13. Equipped item mutation updates character equipment version/power once.
14. Unequipped item mutation does not spuriously bump a character.
15. Korean/English locale change while screen is open re-renders all copy.

## 13. Non-goals / guardrails

- Do not redesign engraving tier probabilities or option pools unless separately requested.
- Do not change targeted-scroll downgrade protection in this revamp.
- Do not make the client authoritative for rolls, costs, compatibility, or candidate values.
- Do not hardcode 10,000 Meso in several UI/server files; author it once and project it.
- Do not implement new UI by raw-editing `.ui`; use UIBuilder.
- Do not create a second nested UIGroup for sub-popups; use child panels/overlay blockers inside the dedicated screen.
- Do not rely on `OnUpdate` polling for hover or result state.
- Do not keep the current untracked mutation path for a flow that can execute repeatedly from one popup.
- Do not clear/refund a pending Chaos candidate simply because the client closes the screen.

## 14. Final implementation decision summary

1. **UI**: standalone `MagicEngravingUI`, registered as an exclusive modal screen.
2. **State**: explicit client selection state + server-persisted single pending Chaos choice.
3. **Chaos**: two RPCs, Prepare consumes one scroll and persists candidate; Resolve keeps old or applies candidate exactly once.
4. **Refine**: unchecked can downgrade; checked costs one stone + authored 10,000 Meso and uses `max(oldRank, rolledRank)`.
5. **Economy**: Meso and stone spending uses ResourceLedger inside a UoW that enlists Inventory, Resources, and Characters where required.
6. **Networking**: engraving mutations used by the dedicated screen are tracked by `clientActionId`.
7. **Data**: existing engraving probability/option datasets remain source of truth; client-safe projection is expanded to render them.
8. **Maintenance**: consumable Use and equipment Engraving button become navigation entry points; direct mutation path is retired.
9. **UX**: explicit equipment/socket selection, selected borders, owned-scroll picker/tooltip, refine checkbox, Chaos comparison, and repeated action execution without closing the action panel.
10. **Safety**: no free Chaos reroll on cancel/reconnect, no double spend on duplicate requests, no partial cross-domain charge on save failure.
