# Mission: Expedition Maintenance Storage Sub-tabs, Material Inventory, and Character Promotion System

> **부분 supersede (기록 보존)** — 이 문서가 지시하는 `InventoryStackableData.csv`는 삭제되었습니다. 계수 자원 등록처는 `ResourceLedgerData.csv` 하나이며(`store` = 물리 저장 위치, `category` = 의미 태그), 절차는 `RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md`가 정본입니다. 본문은 당시 판단의 기록이므로 소급 수정하지 않습니다.

## 1. User Request (Original Requirement)
> "정비하기 탭에서 아이템쪽에 소모품 말고 재료 아이템도 인벤토리에 보여야해, 기존 소모품 탭을 창고 라는 탭으로 바꾸고 그 안에 지금 장비 탭이 무기,방어구,장신구 이렇게 세부탭으로 구분되는것처럼 소모품(스킬석을 제외한 사용가능한 모든 소모품),재료,스킬석 이렇게 세부탭으로 관리하게 해 지금 그리고 던전에서 얻는 재료 아이템은 캐릭터 승급할때 사용되게 해 승급하기 누르면 ui팝업이 뜨면서 필요 재료와 메소가 뜨고 그 아래에 필요량이 적히고 보유량이 적으면 빨간색으로 글씨가 표시되는등 일반적인 게임들의 ui연출 관례를 따라서 해. 1차 승급은 메소(골드)만 있으면 되고, 2차 승급은 하급던전에서 나오는 몬스터에게서 드랍되는 재료가 필요하고, 3차 승급은 중급던전, 4차 승급은 상급던전에서 나오는 몬스터에게서 드랍되는 재료들이 승급재료로 필요, 이 때 1차~4차 승급 전부 메소(골드)도 필요하고 4차로 갈수록 메소가 더 많이 필요해"

---

## 2. Requirements Breakdown

### A. Maintenance "창고" (Storage/Warehouse) Tab & 3 Sub-tabs
1. **Rename Tab**: Change the existing "소모품" (Growth Items) tab in Expedition Maintenance (`ExpeditionMaintenanceUI`) to "창고" (Storage/Warehouse).
2. **Add 3 Sub-tabs (세부탭)** similar to how the Equipment tab has `[무기, 방어구, 장신구]`:
   - **소모품 (Consumables)**: All usable consumable items except Skill Stones (e.g. Awakening Stones `awakening_stone_*`, Engraving Scrolls `engraving_scroll_*`, Injury Remedies `minor_remedy`, `major_remedy`, etc.).
   - **재료 (Materials)**: All dungeon drop materials & gathering materials (e.g. `MAT_FOREST_ESSENCE`, `MAT_LAVA_ESSENCE`, `MAT_SNOW_ESSENCE`, `MAT_RUINS_ESSENCE`, `MAT_UNDERWATER_ESSENCE`, `MAT_HIDDEN_SEAL_FRAGMENT`, `luminous_bloom_*`, etc.).
   - **스킬석 (Skill Stones)**: All skill stone items (`skill_stone.*`).
3. **Inventory & Tooltip Integration**: Selecting each sub-tab filters the grid/list slots to display the corresponding category of stackable items, updating the tooltip and usable actions accordingly.

### B. Dungeon Material Drops & Tier Progression
1. **Dungeon Tiers in Codebase**:
   - Lower Dungeons (`LOWER` / 하급던전): `DUN_LOW_FOREST`, `DUN_LOW_RUINS`, `DUN_LOW_SNOW`, `DUN_LOW_LAVA`, `DUN_LOW_UNDERWATER`.
   - Intermediate Dungeons (`INTERMEDIATE` / 중급던전): `DUN_MID_FOREST`, `DUN_MID_RUINS`, `DUN_MID_SNOW`, `DUN_MID_LAVA`, `DUN_MID_UNDERWATER`.
   - Upper Dungeons (`UPPER` / 상급던전): `DUN_UP_FOREST`, `DUN_UP_RUINS`, `DUN_UP_SNOW`, `DUN_UP_LAVA`, `DUN_UP_UNDERWATER`.
2. **Drop Materials**:
   - Verify/configure monster drops in `MonsterDropData.csv` so that lower, intermediate, and upper dungeons drop their appropriate tier materials.
   - Ensure stackables and catalog entries exist in `InventoryStackableData.csv` and `GrowthItemCatalogData.csv`.

### C. Character Promotion System & Cost Requirements
1. **Tiered Promotion Costs**:
   - **1차 승급 (0 -> 1)**: Meso (Gold) only (e.g., 5,000 Meso).
   - **2차 승급 (1 -> 2)**: Lower Dungeon materials (하급 던전 재료, e.g. `MAT_FOREST_ESSENCE` 10개 등) + Meso (e.g., 20,000 Meso).
   - **3차 승급 (2 -> 3)**: Intermediate Dungeon materials (중급 던전 재료) + Meso (e.g., 50,000 Meso).
   - **4차 승급 (3 -> 4)**: Upper Dungeon materials (상급 던전 재료) + Meso (e.g., 120,000 Meso).
   - Meso cost scales progressively higher with each tier (1차 < 2차 < 3차 < 4차).
2. **Authoritative Promotion Job / Service Configuration**:
   - Update `LifecycleJobData.csv` (rows `PROMOTE_0`, `PROMOTE_1`, `PROMOTE_2`, `PROMOTE_3`) or promotion rules to support 4 tiers of promotion with the exact material item IDs and gold costs.
   - Ensure `FacilityPromotionCatalogLogic`, `FacilityJobApplicationLogic`, and `PendingJobComponent` properly validate and deduct both stackable inventory materials and wallet gold.

### D. Promotion UI Popup & Visual Presentation
1. **Promotion Popup**: When the user clicks the "승급하기" (Promote) button for a character:
   - A dedicated promotion confirmation popup displays:
     - Target Character info & Promotion tier transition (e.g., Lv.Max, 승급 1차 → 2차).
     - Required Material(s) list and required Meso (Gold).
     - Under each requirement, displays Owned Count / Required Count (e.g. `보유 3 / 10`, `보유 15,000 / 20,000 메소`).
     - **Deficiency Highlighting**: If owned < required, highlight the text in **Red** (e.g., `<color=#FF4444>3</color> / 10` or standard game UI red text convention).
     - Confirm / Promote button is disabled if any requirement is not met, enabled if all requirements are met.

---

## 3. Key Codebase References for DevSpace Inspection

1. **UI & Presentation**:
   - `ui/ExpeditionMaintenanceUI.ui`: Main maintenance screen UI hierarchy.
   - `RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua`: Main UI facade and property bindings.
   - `RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceLifecycleSupportLogic.mlua`: UI initialization, button wiring, tab switching.
   - `RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceInteractionSupportLogic.mlua`: Sub-tab click handling and tab state visual updates.
   - `RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenancePresenterLogic.mlua`: DTO rendering for tabs, items, and character stats.
   - `RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenanceActionControllerLogic.mlua`: Promotion plan construction, action dispatching (`OpenPromotionAction`, `ConfirmPromotionAction`, `BuildPromotionPlan`).
   - `RootDesk/MyDesk/Expedition/Policy/ExpeditionMaintenanceGrowthItemPolicyLogic.mlua`: Growth items filtering, categorization, and usage rules.

2. **Catalogs & Data**:
   - `RootDesk/MyDesk/Data/Catalogs/LifecycleJobData.csv`: Lifecycle job definitions (`PROMOTE_0`, `PROMOTE_1`, `PROMOTE_2`, etc., costs, durations).
   - `RootDesk/MyDesk/Data/Catalogs/PromotionProgressionData.csv`: Promotion progression levels and exp multipliers.
   - `RootDesk/MyDesk/Data/Catalogs/InventoryStackableData.csv`: Registered stackable items, categories, defaults.
   - `RootDesk/MyDesk/Data/Catalogs/GrowthItemCatalogData.csv`: Growth items and materials catalog with icons, categories, titles.
   - `RootDesk/MyDesk/Data/Catalogs/MonsterDropData.csv`: Monster drop definitions by monster and dropContext.
   - `RootDesk/MyDesk/Data/Catalogs/DungeonCatalogData.csv`: Dungeon grades (`LOWER`, `INTERMEDIATE`, `UPPER`, `HIGHEST`).
   - `RootDesk/MyDesk/Data/Catalogs/DungeonMonsterPoolData.csv`: Monster pools per dungeon ID.
   - `RootDesk/MyDesk/Data/Catalogs/LocaleHeadquartersData.csv`: Localization strings for UI maintenance, facilities, and items.

3. **Domain & Server Logic**:
   - `RootDesk/MyDesk/Facility/Catalog/FacilityPromotionCatalogLogic.mlua`: Promotion rule lookup from lifecycle jobs.
   - `RootDesk/MyDesk/Facility/Application/FacilityJobApplicationLogic.mlua`: Server application service for lifecycle jobs.
   - `RootDesk/MyDesk/Character/Catalog/CharacterLifecycleCatalogLogic.mlua`: Lifecycle rules, promotion catalog loading.
   - `RootDesk/MyDesk/Character/Domain/CharacterDomainLogic.mlua` & `CharacterDataComponent.mlua`: Character state and promotion tracking.
   - `RootDesk/MyDesk/Inventory/PlayerInventoryComponent.mlua`: Inventory stackable storage and transaction methods.

---

## 4. Expected Output from Planning Mode
Please formulate a comprehensive, rigorous, and complete step-by-step implementation plan that covers:
1. **Architectural & Design Overview**: Clean separation between UI, presentation, domain policies, and data catalogs.
2. **Data & Catalog Modifications**: Exact CSV schema and row additions/modifications for `LifecycleJobData.csv`, `InventoryStackableData.csv`, `GrowthItemCatalogData.csv`, `PromotionProgressionData.csv`, and localization files.
3. **UI Hierarchy & Visual Layout**: Specification of the "창고" tab and the 3 sub-tabs (`소모품`, `재료`, `스킬석`), button layout, slot grid, and promotion confirmation popup layout.
4. **Script & Logic Changes**: Specific changes to `.mlua` files across UI (`ExpeditionMaintenanceUILogic`, `InteractionSupportLogic`, `LifecycleSupportLogic`), Presentation (`PresenterLogic`, `ActionControllerLogic`), Policy (`GrowthItemPolicyLogic`), and Server Domain/Application.
5. **Color & Styling Convention**: Standard MapleStory Worlds UI formatting for insufficient vs sufficient resources (`<color=#FF4444>` vs `<color=#FFFFFF>` or equivalent).
6. **Step-by-Step Implementation Sequence**: Concrete ordered roadmap that can be executed directly.
7. **Verification & Testing Strategy**: Maker MCP / playtest verification checklist to ensure zero regressions.
