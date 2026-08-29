# Mission: Comprehensive Code and Architecture Review for Session Changes

## Scope of Review
Perform a thorough, expert-level code, UI, data schema, and lifecycle review across all files modified in this session:
1. **Character Promotion UX & Validation**:
   - `build_expedition_maintenance_ui.cjs`, `ExpeditionMaintenanceUILogic.mlua`, `ExpeditionMaintenancePresenterLogic.mlua`, `ExpeditionMaintenanceInteractionSupportLogic.mlua`, `FacilityPromotionCatalogLogic.mlua`, `FacilityJobDomainLogic.mlua`.
   - Checks: Requirement display (Level 10 + Gold + Dungeon materials), preflight blocking, UI binding validity, error handling.
2. **Storage Subtabs & Inventory UI**:
   - Warehouse tab (`창고`) with 3 subtabs (`소모품`, `재료`, `스킬석`), category filter, item grid, layout spacing, overlapping text removal.
3. **Skill Choice UI & Replacement Confirmation Modal**:
   - `build_skill_choice_ui.cjs`, `ui/SkillChoiceUI.ui`, `SkillChoiceUILogic.mlua`, `SkillProjectionDomainLogic.mlua`.
   - Layout geometry (elimination of text/button overlaps), `SkillConfirmPopup` modal flow (confirm / cancel), active skill count / limit checks, `OnSkillChoiceRequestResult` error handling.
4. **Data Catalogs, Manifest & Locales**:
   - `DataSetManifestData.csv`, `LocalizedUIBindingData.csv`, `LocaleCharacterData.csv`, `LocaleHeadquartersData.csv`, `ContentLocaleKeys.csv`.
   - Row count consistency, primary key correctness, localization key resolution.

## Review Objectives
1. Identify any potential runtime bugs, edge-case unhandled states, nil-dereferences, or memory/event leaks.
2. Verify that UI bindings, event listeners, and entity lifecycles (`OnBeginPlay`, `OnEndPlay`) are completely symmetric and clean.
3. Verify client/server authority boundaries and data security.
4. Propose concrete, drop-in remediation code for every identified issue.
