# Mission: Character Promotion Popup UI with Level Requirement & Material Validation

## 1. Original User Request
> "캐릭터 승급하기 눌렀을때 지금은 10레벨이 아니면 아예 무반응인데 10레벨이 아니어도 팝업 ui가 나오게해 이 떄 팝업 ui에 승급 조건(레벨)과 승급 재료들이 나오고 이것들중 하나라도 모자라면 승급 확인 버튼이 안눌리게끔 구현해"

---

## 2. Problem Statement & Current Status
1. **Current Issue**:
   - In `ExpeditionMaintenanceActionControllerLogic.mlua:OpenPromotionAction()`, when `plan.mode == "LEVEL_REQUIRED"`, the logic simply sets `view.StatusText.Text` at the bottom of the screen and returns early, never opening `PromotionConfirmPopup`.
   - As a result, when a character is below Lv.10 (e.g. Lv.4), clicking the "승급하기" button gives no popup response.
2. **Desired Behavior**:
   - Clicking "승급하기" should ALWAYS open the `PromotionConfirmPopup` dialog even when the character is below the required promotion level (e.g., below Lv.10).
   - The popup must clearly present:
     1. **Promotion Requirement: Character Level** (e.g. Current Level vs Required Level `Lv.4 / Lv.10` or `4 / 10`).
     2. **Promotion Costs: Gold/Meso and Material Items** (e.g. Owned vs Required amounts).
     3. **Deficiency Highlighting**: Any insufficient level or material should be highlighted in Red (`#FF4444` / `Color(1, 0.2666667, 0.2666667, 1)`).
   - **Confirm Button State**:
     - If ANY requirement is unmet (Level < Required Level OR any cost material/gold is insufficient), the `PromotionConfirmButton` must be inactive/disabled (`Enable = false` / unclickable).
     - Only when ALL conditions are met (Level >= Required Level AND all costs are sufficient), the `PromotionConfirmButton` is enabled (`Enable = true`).
     - If requirements are unmet, `PromotionStatusText` displays a clear guidance message (e.g., "승급 조건(레벨 또는 재료)을 만족하지 못했습니다.").

---

## 3. Key Codebase Files for DevSpace Context
1. **UI Presentation & Controller**:
   - `RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenanceActionControllerLogic.mlua`:
     - `OpenPromotionAction(view)`: Handles popup invocation.
     - `BuildPromotionPlan(snapshot, character)`: Calculates promotion requirements (level, gold, materials) and determines feasibility.
     - `ConfirmPromotionAction(view)`: Executes promotion job request.
   - `RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenancePresenterLogic.mlua`:
     - `ApplyPromotionPlan(plan, viewIn)`: Populates UI labels, rows, colors, status text, and sets `PromotionConfirmButton.Enable`.
   - `RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua`:
     - Holds references to `PromotionConfirmPopup`, `PromotionConfirmButton`, `PromotionCancelButton`, `PromotionCostRow1..6`, `PromotionStatusText`, etc.
   - `tools/msw/builders/build_expedition_maintenance_ui.cjs`:
     - UI layout and hierarchy builder for `ui/ExpeditionMaintenanceUI.ui`.

2. **Data & Catalogs**:
   - `RootDesk/MyDesk/Data/Catalogs/PromotionProgressionData.csv`: Promotion progression multipliers and rules.
   - `RootDesk/MyDesk/Data/Catalogs/LifecycleJobData.csv`: Lifecycle promotion jobs (`PROMOTE_0` ~ `PROMOTE_3`), material costs, gold costs.
   - `RootDesk/MyDesk/Data/Catalogs/LocaleHeadquartersData.csv`: UI copy for promotion titles, requirements, and status messages (`ui.maintenance.158` ~ `ui.maintenance.165`, `ui.facility.*`).

---

## 4. Expected Output from Planning Mode
Please formulate a comprehensive, robust architectural and implementation plan detailing:
1. **Plan Architecture**: How `BuildPromotionPlan` and `ApplyPromotionPlan` should be structured to support unified level + item cost requirements.
2. **DTO & Contract Schema**: Exactly how `plan` table fields (e.g., `isLevelSufficient`, `currentLevel`, `requiredLevel`, `canPromote`, `costs` / `requirements`) should be defined.
3. **Presenter & UI Formatting**:
   - How the Level requirement row should be presented (as Row 1 or a dedicated requirement item).
   - How sufficient vs insufficient color formatting should be applied across level and cost items.
   - Confirm button enable/disable and popup status message logic.
4. **Action Controller Flow**:
   - Updating `OpenPromotionAction` and `ConfirmPromotionAction` to ensure the popup opens for `LEVEL_REQUIRED` but blocks confirmation if ineligible.
5. **Localization & Data Integrity**:
   - Locale keys needed in `LocaleHeadquartersData.csv` (or reusing existing keys).
   - Dataset row count verification and manifest synchronization.
6. **Step-by-Step Implementation & Verification Sequence**:
   - Ordered list of files to edit, builders to run, and Maker MCP runtime tests to perform.
