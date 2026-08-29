# Mission: Skill Slot Promotion Unlock, Active Slot Restrictions, and Character Detail Skill Bar Planning

## Objective
Plan the end-to-end refactoring and implementation for:
1. Shifting skill slot unlocks from level-based to **Promotion-based progression** (Base/0-promo = 1 slot, 1st = 2 slots, 2nd = 3 slots, 3rd = 4 slots, 4th = 5 slots).
2. Restricting **Active skills** to **Slot 1 (Base)** and **Slot 3 (2nd Promotion)** only. Slots 2, 4, and 5 are designated as **Passive skill slots**.
3. Visual differentiation between **Active-capable slots (Slots 1 & 3)** and **Passive-only slots (Slots 2, 4 & 5)** in both `SkillChoiceUI` and character info panels (distinct box color / sprite style).
4. Adding a **5-slot horizontal Skill Bar** in the right-side Member Detail Panel of `ExpeditionMaintenanceUI` (underneath the stats display), styled with rectangular skill boxes showing skill names, slot types (Active vs Passive styling), empty states, and lock states.

## Background & Architecture Context
- **Workspace**: MapleStory Worlds (MSW) with mLua scripts, `.model`, `.ui`, `.userdataset` / `.csv`.
- **Key Files**:
  - `RootDesk/MyDesk/Data/Catalogs/SkillSlotUnlockData.csv`: Authored slot unlock thresholds. Currently has `minLevel,slotCount,enabled`. Needs to be aligned with promotion ranks (0..4).
  - `RootDesk/MyDesk/Skill/Catalog/SkillGrowthRuleCatalogLogic.mlua`: Parses slot unlock data, exposes `GetUnlockedSlotCount(promotion)`.
  - `RootDesk/MyDesk/Skill/Policy/SkillLoadoutPolicyLogic.mlua`: `CanPlaceSkill`, `ValidateLoadout`, enforcing slot unlock and active slot constraints (Slot 1 & 3 for Active).
  - `RootDesk/MyDesk/Skill/Domain/SkillProjectionDomainLogic.mlua`: `BuildClientRuleSnapshot`, projecting slot unlock rules and slot kinds to client.
  - `RootDesk/MyDesk/Skill/UI/SkillChoiceUILogic.mlua`: Slot rendering, color/sprite distinction between Active (1, 3) and Passive (2, 4, 5), preflight checks before equip.
  - `tools/msw/builders/build_skill_choice_ui.cjs` & `ui/SkillChoiceUI.ui`: Skill choice slot button layouts and styling.
  - `tools/msw/builders/build_expedition_maintenance_ui.cjs` & `ui/ExpeditionMaintenanceUI.ui`: Maintenance UI layout, adding the 5-slot horizontal skill display below `CharacterStatsText`.
  - `RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua`: Rendering character details, populating the 5 skill slot boxes with active/passive styling.
  - `RootDesk/MyDesk/Character/Domain/CharacterDomainLogic.mlua`, `Facility/GrowthLogic.mlua`, `Facility/Domain/GrowthChoiceLogic.mlua`: Passing character promotion to `GetUnlockedSlotCount`.

## Planning Requirements
Please provide a comprehensive architectural plan covering:
1. **Data Model & Schema Evolution**:
   - Evolution of `SkillSlotUnlockData.csv` (schema, column names, values for promotion ranks 0..4).
   - Manifest updates (`DataSetManifestData.csv`) and integrity validation rules.
2. **Domain & Policy Logic Updates**:
   - `SkillGrowthRuleCatalogLogic`: Migration from `level` to `promotion` in `GetUnlockedSlotCount(promotion)`.
   - `SkillLoadoutPolicyLogic`: Active skill placement rules (`slot1` and `slot3` only) and passive skill placement rules. Clear error codes (e.g., `ACTIVE_SLOT_RESTRICTED`).
   - Call site migrations across `CharacterDomainLogic`, `GrowthLogic`, `GrowthChoiceLogic`, etc.
3. **UI/UX & Visual Styling**:
   - Active vs Passive slot styling specification in `SkillChoiceUI` (button background colors/RUIDs, label tags `[액티브]` / `[패시브]`).
   - `ExpeditionMaintenanceUI` DetailPanel layout refactoring: exact positioning, dimensions, hierarchy for the 5 horizontal skill slot boxes under stats.
   - Active vs Passive vs Empty vs Locked state styling for the 5-slot bar in `ExpeditionMaintenanceUILogic`.
4. **Client-Server Contract & Projection Snapshot**:
   - `SkillProjectionDomainLogic.mlua` snapshot payload enrichment with slot kind definitions (`activeSlots = {1, 3}`, `passiveSlots = {2, 4, 5}`).
   - Localization keys for slot types and restriction error/alert messages.
5. **Step-by-Step Implementation Roadmap & Verification Checklist**:
   - Ordered task breakdown from schema to domain policy, UI builders, UI logic, and runtime MCP verification.
