# Mission: Mana Stone Settlement Animation, Reusable UI Motion Architecture & Tiered Drop Plan

## 1. Original User Request
> "지금 던전내에서 얻는 마나수정?(이름이 기억이 안나네) 이건 던전 끝나고 정산창에서 얘네들만 사라지면서 돈으로 바뀌는 연출이 필요해 즉 정산창에서 이 아이템들만 사라지면서 결산창 아래쪽에 획득 메소라고 적힌 부분에 0이라고 처음엔 적어놨다가 저 아이템들이 1초마다 하나씩 사라지면서 그 자리에 메소모양 아이콘이 생겨나고 떠오르듯 살짝 위로 이동하면서 사라지고 전부 다 사라지고 나면 아래쪽에 0메소 적힌게 숫자가 1의자리부터 촤르륵 올라가면서 해당 던전에서 얻은 마석을 다 판매한듯한 느낌을 줘 그리고 다 결산된 메소를 마지막엔 화면 우측상단에 내 플레이어 보유 메소나 차원결정이 적힌 hud가 배경으로 있어야 하고 결산창에 적혀있던 메소가 메소아이콘(동전 아이콘)들 여러개로 변하고  hud의 메소창 자리로 날아가듯 이동하면서 hud의 보유메소가 1의자리부터 촤르륵 올라가는 연출이 필요해 , 하급마석은100 메소, 중급은 1000메소, 상급은 1만메소 이렇게, 그리고 몬스터가 마석드롭할때 매우 낮은 확률로 자신의 등급보다 높은 마석을 드롭하게 해, 이 때 저 ui애니메이션들에 대해 각각 모듈화를해서 이곳에서만 쓰는게 아니라 다른곳에서도 활용할 수 있게 구조를 짜야해 즉, 아이템들이 하나씩 사라지는것, 사라질때 동전모양 아이콘이 생겨나고 떠오르듯 살짝 위로 이동하면서 사라지는것, 아이콘 여러개가 생겨나고 촤르륵하면서 다른쪽으로 이동하고 도착지에 도착하면 모여드는듯한 느낌과 함께 사라지는거 (이 때 아이콘 몇개를 생성할지도 컴포넌트에서 숫자만 바꾸면 바로 적용되게끔), 보유 숫자에서 1의자리부터 숫자가 촤르륵 올라가는 연출 이런것들 말이야"

---

## 2. Context & Codebase Inventory

### A. Existing Resource & Economy Definitions
1. **Mana Stones**:
   - `low_mana_stone` (하급 마나석, RUID: `UI.REWARD_ITEM.LOW_MANA_STONE` / `6ccb123e971d4f97842413d25851e0b9`)
   - `mid_mana_stone` (중급 마나석, RUID: `UI.REWARD_ITEM.MID_MANA_STONE` / `f56ebf7743954625bfa17c7fa9fa186d`)
   - `high_mana_stone` (상급 마나석, RUID: `UI.REWARD_ITEM.HIGH_MANA_STONE` / `86d1bf10a112443ba9df4249a2a912bb`)
2. **Exchange Rates**:
   - 하급 마나석 (`low_mana_stone`): 100 Meso
   - 중급 마나석 (`mid_mana_stone`): 1,000 Meso
   - 상급 마나석 (`high_mana_stone`): 10,000 Meso
3. **Meso / Currency Presentation**:
   - Coin icon RUID: `UI.COMMON.GOLD_ICON` / `UI.RESOURCE.GOLD` or canonical sprite asset.
   - Player currency HUD: `RootDesk/MyDesk/Shared/Presentation/ResourceHudPresentationLogic.mlua`, displayed on top-right in `ExpeditionPresentationUI.ui` (`SafeArea/HomeScreen/GoldPanel/GoldText`) and `HeadquartersUI.ui` (`ResourceHudText`).

### B. Reward Settlement & Drops
1. **Reward Summary UI**:
   - `ui/RewardSummaryUI.ui`: ScreenRoot -> Window -> Title, Subtitle, ScrollViewport (Content/ItemTemplate), ConfirmButton, CombatReportButton.
   - `RootDesk/MyDesk/Exploration/UI/RewardSummaryUILogic.mlua`:
     - Renders rows of recovered resources (`RESOURCE_ITEM`).
     - Manages open, item cell binding (`UpdateRewardCell`), and confirm (`Confirm`).
2. **Monster Drop System**:
   - `RootDesk/MyDesk/Exploration/Domain/ManualRewardSummaryDomainLogic.mlua`:
     - `SplitBattleResourceUnits(totalUnits)` allocates weights across `low_mana_stone`, `mid_mana_stone`, `high_mana_stone`.
     - `BuildBattleResourceBundle(effectiveRewardBp, weeklyBonusApplied)` generates battle item drop bundles.
   - `RootDesk/MyDesk/Exploration/Domain/ManualExplorationNodeDomainLogic.mlua`:
     - Invoked upon node battle victory (`pending.encounterKind == "MONSTER" | "NORMAL" | "ELITE"`).

---

## 3. Core Requirements & Architecture Plan

### Requirement 1: Tiered Monster Drop Rate (상위 등급 마석 저확률 드롭)
- In monster battle reward calculations (`ManualRewardSummaryDomainLogic.mlua` / `ExplorationRuleData.csv`), implement grade-aware roll logic.
- When rolling drops for a monster of a given tier (or normal battle), provide a small configurable chance (e.g. 3% ~ 5%) for the drop to upgrade to the next tier (`low` -> `mid`, `mid` -> `high`).
- Keep calculations deterministic and testable through domain unit tests.

### Requirement 2: Reusable Modular UI Motion Architecture (모듈화 UI 애니메이션 구조)
Design separate, decoupled presentation/motion modules rather than coupling animation logic into `RewardSummaryUILogic`:
1. **`UISequentialItemConsumer` (순차적 아이템 소멸 시퀀서)**:
   - Iterates through a target list of UI entities or data entries.
   - Consumes matching items one by one with a configurable step interval (default: 1.0s).
   - Fires callbacks: `onItemConsumeStart(item, index)`, `onItemConsumed(item, index)`, `onAllConsumed()`.
2. **`UIFloatingIconFx` (동전 생성 및 부유 소멸 연출)**:
   - Spawns a floating icon at an anchor position or specified UI element's screen coordinates.
   - Smoothly tweens position slightly upward (Y offset) while fading out alpha, then removes the spawned entity.
3. **`UIFlyingProjectileEmitter` (다중 아이콘 궤적 비행 및 집결 연출)**:
   - Emits N particle icons (e.g. coin icons) from a source UI position towards a target UI position (top-right HUD).
   - Number of emitted icons is an easily configurable property/parameter.
   - Staggers launch timing and applies curved/arc interpolation.
   - Upon arriving at the target, displays a converging/clustering absorption effect and triggers arrival callbacks.
4. **`UIRollingNumberTicker` (1의 자리부터 촤르륵 올라가는 숫자 카운터)**:
   - Smooth numeric interpolation / slot-counter roll-up from `startValue` to `endValue`.
   - Formats numbers with localized commas and optional unit string.
   - Configurable duration and easing.

### Requirement 3: Settlement Window ("정산창") Sequence
1. **Initial Display**:
   - Display "획득 메소: 0" at the bottom of the reward window.
   - Show obtained items in the scroll view.
2. **Phase 1 - Mana Stone Conversion**:
   - Filter out mana stone items (`low_mana_stone`, `mid_mana_stone`, `high_mana_stone`). Other items remain intact.
   - At 1.0s intervals, sequentially remove each mana stone.
   - At each removed item's spot, play `UIFloatingIconFx` (coin icon spawns, floats up, fades out).
3. **Phase 2 - Acquired Meso Rolling Ticker**:
   - Once all mana stones are dissolved, compute the total converted meso.
   - "획득 메소" text rolls up from 0 to the total converted amount using `UIRollingNumberTicker`.
4. **Phase 3 - Meso Flying to Top-Right HUD**:
   - Ensure the player's top-right HUD (`ResourceHudPresentationLogic` / `GoldText`) is visible in the background.
   - From the "획득 메소" position, emit multiple coin icons toward the HUD's meso display using `UIFlyingProjectileEmitter`.
   - On arrival, HUD player meso rolls up from previous balance to new balance via `UIRollingNumberTicker`.

---

## 4. Deliverable Requirements for GPT Plan Mode
Please provide a comprehensive, production-grade architectural and implementation plan covering:
1. **Module Hierarchy & Interface Design**: Exact script names, method signatures, properties, and component responsibilities for the 4 reusable UI animation modules.
2. **UI Hierarchy & Layout Updates**: Necessary `.ui` modifications (e.g. in `RewardSummaryUI.ui` and HUD) using `UIBuilder` or schema-safe scripts.
3. **Domain & Policy Updates**: Drop calculation formulas and exchange rate tables in server domain scripts and catalogs.
4. **Step-by-Step Implementation Sequence & Verification Gates**: Concrete task sequence for authoring scripts, updating UI, running unit tests, and verifying in Maker MCP play mode.
