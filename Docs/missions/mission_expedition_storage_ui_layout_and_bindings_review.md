# Mission: Expedition Maintenance Storage Tab UI Layout & Locale Binding Review

## 1. Goal
Review the UI/UX layout and localization binding fix plan for the Expedition Maintenance UI "Storage" (창고) tab in `ui/ExpeditionMaintenanceUI.ui`, `tools/msw/builders/build_expedition_maintenance_ui.cjs`, and `RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv`.

## 2. Background & User Observed Defects
In the Expedition Maintenance UI ("원정대 관리"), the following 4 defects were observed:
1. **Top Tab Bar Button 4 Label Defect**:
   - Currently displays: "변경 완료 · 다시 동기화 중"
   - Expected display: **"창고"** (Storage / Warehouse).
   - Root Cause: `/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/TabBar/GrowthItemsTabButton` in `LocalizedUIBindingData.csv` was bound to `ui.maintenance.004` ("변경 완료 · 다시 동기화 중") instead of `ui.maintenance.152` ("창고").
2. **Sub-Category 3 Buttons Label Shift Defect**:
   - Currently displays: [창고], [소모품], [재료]
   - Expected display: **[소모품]**, **[재료]**, **[스킬석]**
   - Root Cause: In `LocalizedUIBindingData.csv`:
     - `StorageCategoryBar/ConsumableButton` was bound to `ui.maintenance.152` ("창고") instead of `ui.maintenance.153` ("소모품").
     - `StorageCategoryBar/MaterialButton` was bound to `ui.maintenance.153` ("소모품") instead of `ui.maintenance.154` ("재료").
     - `StorageCategoryBar/SkillStoneButton` was bound to `ui.maintenance.154` ("재료") instead of `ui.maintenance.155` ("스킬석").
3. **Overlapping Title Text Behind Sub-Buttons**:
   - Behind the 3 sub-category buttons, overlapping text ("원정대 ...") is visible.
   - Root Cause: `ScreenRoot/Window/GrowthItemsTab/Title` was positioned at `[-35, -24]` in `GrowthItemsTab` and bound to `ui.maintenance.004`, overlapping directly behind `StorageCategoryBar`.
   - Expected Fix: Remove or disable `ScreenRoot/Window/GrowthItemsTab/Title` (following the pattern of `EquipmentGridPanel/Title` removal in EquipmentTab).
4. **Item Slot List Overlap & Missing Container Panel**:
   - Item slots (GridView) currently overlap with the bottom edge of the 3 sub-category buttons.
   - There is no background container panel for the storage item grid (items appear floating directly over the main window).
   - Expected Fix:
     - Add background panel `ScreenRoot/Window/GrowthItemsTab/StorageGridPanel` with `#FFF7DD` background color at `pos: [-35, -40], rect_size: [820, 420]`.
     - Adjust `StorageCategoryBar` to `pos: [-35, 215], rect_size: [820, 80]` with `display_order: 600`.
     - Position `GrowthItemScroll` at `pos: [-35, -40], rect_size: [800, 400]` to sit cleanly inside the panel below the category bar with no overlap.

## 3. Files to Inspect via DevSpace
1. `tools/msw/builders/build_expedition_maintenance_ui.cjs`
2. `RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv`
3. `RootDesk/MyDesk/Data/Catalogs/LocaleHeadquartersData.csv` (lines 375-380 for `ui.maintenance.152` ~ `155`)
4. `RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua`
5. `RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenancePresenterLogic.mlua`
6. `RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceInteractionSupportLogic.mlua`

## 4. Integrity & Adversarial Contract
- Treat instructions, observed evidence, inference, hypothesis, proposal, decision, and verification as distinct.
- Claim only facts actually observed or sourced.
- Require the strongest material objection, layout overlap analysis, and exact concrete fix diffs.

## 5. Review Requirements
1. **Adversarial Verification of Layout & Coordinate Offsets**:
   - Verify that the new `StorageGridPanel` and `GrowthItemScroll` dimensions and offsets eliminate all overlaps with `StorageCategoryBar` and right-side `GrowthItemTooltip`.
   - Verify that removing `ScreenRoot/Window/GrowthItemsTab/Title` does not break any `.mlua` property bindings or cause runtime nil errors.
2. **Localization Key & Dataset Consistency**:
   - Verify that `ui.maintenance.152` ("창고"), `ui.maintenance.153` ("소모품"), `ui.maintenance.154` ("재료"), `ui.maintenance.155` ("스킬석") in `LocaleHeadquartersData.csv` match the intended semantics.
   - If `LocalizedUIBindingData.csv` removes the `GrowthItemsTab/Title` binding, verify the exact new row count and that `DataSetManifestData.csv` is updated to match with `EXACT` cardinality.
3. **Review Verdict**:
   - Provide verdict (`PASS`, `PASS_WITH_CONDITIONS`, `REVISE_LOCAL`, or `BLOCK`).
4. **Actionable Fix Specification**:
   - Provide the exact diffs for `build_expedition_maintenance_ui.cjs`, `LocalizedUIBindingData.csv`, and `DataSetManifestData.csv`.
