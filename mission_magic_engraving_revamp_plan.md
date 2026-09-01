# Mission: Magic Inscription (마법 각인) Revamp & UI Overhaul Plan

## 1. Original User Request
> "마법 각인에서 혼돈 주문서의 경우 사용했을때 이전 옵션과 새 옵션중에 뭘로 픽스할지 고르는 ui가 나와야해 그리고 정제석의 경우 사용할때 체크박스가 하나 있고 해당 체크박스를 선택하지 않은채로 돌리면 기존 확률대로 수치가 재설정되지만, 체크박스를 체크하고 돌리면 메소가 10000개 드는 대신 이전 수치보다 낮은 수치가 나오지 않게 보호되게끔 기획단위,코드단위에서 수정하고 ui를 만들어줘, 주문서나 정제석을 소비아이템탭에서 사용하기를 누르면 마법각인 ui화면이 나오고 거기서 장비 목록들이 나오고 장비를 선택할 수 있어 그리고 장비가 선택되면 옆에쪽에 장비의 세부능력치가 나오고 그 아래쪽에 소켓3개가 세로로 3줄로 나와야해 그리고 그 중에 한 줄을 누르면 해당 줄이 테두리로 하이라이트 되고 그 아래에 옵션 변경, 수치 재설정 두개의 버튼이 가로로 나열되어 있고 둘 중 하나의 버튼을 누르면 다음 팝업 ui가 떠, 그 ui엔 아까 선택했던 소켓의 효과와 수치가 한줄로 적혀있고 그 아래에 확률 관련해서 정보가 나열되어있고, 그 아래에 효과 변경의 경우 +라고 적힌 버튼하나가 있고 그걸 누르면 현재 보유한 주문서들 목록이 전부 나열되어있는 팝업 ui가 나오고 주문서 위에 마우스를 올리면 무슨 주문서인지 이름과 효과가 적혀있어 그리고 해당 주문서를 누르면 주문서에 테두리로 하이라이트가 되고 아래쪽 버튼에 선택하기 버튼을 누르면 아까 +자리에 선택한 주문서 이미지가 그려지고 옆에 무슨 주문서인지와 효과가 써져있어, 그 아래에 이제 효과변경 버튼이 있어, 수치 재설정의 경우 + 버튼 자리에 정제석 이미지와 1/보유개수 이런식으로 적혀 있고 그 아래에 메소 10000이 적혀있는 체크박스 하나가 있고 그 아래에 수치 재설정하기 버튼이 있어야해 여기까지가 ui디자인 설명이고 맨 아래에 효과변경 혹은 수치 재설정 버튼을 누르면 ui 상단에 적혀있던 소켓의 효과나 수치가 변경돼, 이 화면에서 연달아서 버튼을 누를 수 있는 구조야"

---

## 2. Core Functional Requirements & Specifications

### A. Chaos Scroll (혼돈 주문서) Mechanics
1. **Option Choice UI (이전 옵션 vs 새 옵션 선택)**:
   - When a Chaos Scroll (`engraving_scroll_chaos`) is applied to a socket, the server generates a new rolled option/tier/value.
   - The UI presents a comparison choice between **[Current/Previous Option]** and **[New Rolled Option]**.
   - The player selects which option to keep/fix, and confirming applies that choice to the socket.

### B. Refining Stone (정제석) Mechanics & Downgrade Protection
1. **Checkbox for Downgrade Protection**:
   - When rerolling socket values using a Refining Stone (`engraving_refine_stone`), a checkbox for "Meso 10,000" protection is provided.
2. **Unchecked State (Default)**:
   - Costs only 1 Refining Stone (0 Meso).
   - The socket tier/value is rerolled freely based on standard probability distribution (can upgrade, stay equal, or downgrade).
3. **Checked State (Protected)**:
   - Costs 1 Refining Stone + **10,000 Meso**.
   - Guarantees anti-downgrade protection (`newRank = math.max(oldRank, rolledRank)`).
   - Validates that player has at least 10,000 Meso before allowing execution.

### C. Dedicated Magic Inscription UI Layout & Flow
1. **Entry Point**:
   - In the Consumables tab of the storage/maintenance/inventory screen, clicking "Use" (사용하기) on an Engraving Scroll or Refining Stone opens the dedicated Magic Inscription UI.
2. **Main Magic Inscription View**:
   - **Equipment List**: Displays eligible player equipment items for selection.
   - **Selected Equipment Details**: Displays item name, icon, and detailed stats beside the list.
   - **3 Socket Rows**: Positioned below the equipment stats in 3 vertical rows.
   - **Socket Selection**: Clicking a socket row highlights it with a visual border.
   - **Action Buttons**: Two horizontal buttons below the socket list:
     - **[옵션 변경 (Change Option)]**
     - **[수치 재설정 (Reroll Value)]**
3. **Action Detail / Execution Popup**:
   - Opens upon clicking either [옵션 변경] or [수치 재설정].
   - **Top Row**: Shows the currently selected socket's effect name and value in one line.
   - **Probability Info**: Displays the tier probability breakdown and tier value ranges.
   - **Option Change Mode ([옵션 변경])**:
     - Displays a `[+]` button.
     - Clicking `[+]` opens a Scroll Selection sub-popup listing all owned engraving scrolls.
     - Hovering over a scroll displays its name and effect description.
     - Clicking a scroll highlights it; clicking [선택하기 (Select)] sets the selected scroll into the slot, displaying its icon, name, and effect description next to it.
     - Below that is the **[효과변경 (Change Effect)]** execute button.
   - **Value Reroll Mode ([수치 재설정])**:
     - Displays the Refining Stone icon + quantity text (`1 / <owned_count>`).
     - Below that is a checkbox: `[v] 메소 10,000 (하락 방지)`.
     - Below that is the **[수치 재설정하기 (Reroll Value)]** execute button.
4. **Consecutive Execution**:
   - Pressing [효과변경] or [수치 재설정하기] updates the top socket effect/value immediately.
   - The player can press the button repeatedly without closing or resetting the popup, consuming materials sequentially as long as inventory permits.

---

## 3. Key Codebase Files & Existing Architecture

1. **Inventory & Data Storage Domain**:
   - `RootDesk/MyDesk/Inventory/PlayerInventorySupportLogic.mlua`:
     - `BuildApplyChaosEngraving`, `BuildApplyTargetedEngraving`, `BuildApplyEngravingRefine`, `EnsureItemEngravingSockets`.
   - `RootDesk/MyDesk/Inventory/PlayerInventoryComponent.mlua`:
     - Server RPC handlers and state synchronization.
   - `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua`:
     - Client request bridges (`RequestApplyChaosEngraving`, `RequestApplyTargetedEngraving`, `RequestApplyEngravingRefine`, etc.).

2. **Catalog & Economy**:
   - `RootDesk/MyDesk/Skill/Catalog/SkillEconomyCatalogLogic.mlua`:
     - `GetEngravingRule`, `RollEngravingTier`, `RollChaosOption`, `ResolveValue`, `ResolveTargetedScroll`.
   - `RootDesk/MyDesk/Data/Catalogs/EngravingRuleData.csv`: Tier ranks, weights, values.
   - `RootDesk/MyDesk/Data/Catalogs/EngravingOptionPoolData.csv`: Stat pools per slot.
   - `RootDesk/MyDesk/Data/Catalogs/GrowthItemCatalogData.csv`: Scroll and stone items.

3. **UI Presentation & Maintenance Controllers**:
   - `RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenanceActionControllerLogic.mlua`:
     - `UseSelectedGrowthSlot`, `DispatchEngravingMutation`, `ApplyAvailableEngraving`.
   - `RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenancePresenterLogic.mlua`.
   - `RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua`.
   - `RootDesk/MyDesk/Expedition/Policy/ExpeditionMaintenanceGrowthItemPolicyLogic.mlua`.
   - `tools/msw/builders/build_expedition_maintenance_ui.cjs` (or new UI builder if standalone UI).

---

## 4. Expected Output from Planning Mode

Please provide a structured, detailed implementation and architectural plan:
1. **Architecture & Component Boundaries**:
   - Should Magic Inscription be an embedded modal/panel within `ExpeditionMaintenanceUI` or a dedicated UI popup group?
   - How state management (selected item, selected socket, chosen scroll, protect checkbox, consecutive rolls, chaos pending choice) should be tracked cleanly.
2. **Server-Client Protocol & RPC Contract**:
   - Changes to `BuildApplyEngravingRefine` for `protectDowngrade` flag and 10,000 Meso deduction.
   - Protocol for Chaos Scroll: Two-step transaction (Roll -> Pending Result -> Select Keep Previous vs Apply New) vs immediate response with client confirmation RPC.
3. **UI/UX & Hierarchy Specifications**:
   - Complete layout tree for the Equipment selection, 3 Socket rows, Option Change / Refine modal, Scroll Picker sub-popup, and Chaos choice dialog.
   - Button UUID bindings and visual states (border highlights, tooltips, counters, checkboxes).
4. **Data & Localization**:
   - Required locale entries for UI labels, tooltips, probability descriptions, error codes (`MESO_INSUFFICIENT`, etc.).
5. **Step-by-Step Implementation Roadmap**:
   - Concrete, phased task list from data catalogs and server RPCs to UI builders, presenter logic, and client controllers.
