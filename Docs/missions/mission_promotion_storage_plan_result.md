# Expedition Maintenance Storage / Material Inventory / Promotion Implementation Plan

> **부분 supersede (기록 보존)** — 이 계획의 `InventoryStackableData.csv` / `WalletCurrencyData.csv` 관련 절(§3.3, 매니페스트 하한, 실행 순서 4번, 파일 목록)은 두 표가 `ResourceLedgerData.csv` 하나로 통합·삭제되면서 무효입니다. 현행 절차는 `RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md`가 정본입니다. 본문은 당시 판단의 기록이므로 소급 수정하지 않습니다.
>
> Source mission: `Docs/missions/mission_promotion_storage_plan.md`
>
> Mode: **planning only**. This document is the implementation artifact; no gameplay/UI/data implementation is performed by this mission.
>
> Verified workspace: `C:\DungeonExplorers`
>
> Verified CoreVersion: `26.7.0.0`

## 0. Executive decisions

1. **Keep the existing internal main-tab route `GROWTH_ITEMS` for compatibility, but change its player-facing name to `창고`.** Renaming the route/entity IDs is unnecessary and would create avoidable regression risk in existing tab wiring, GridView reuse, and serialized UI paths.
2. Add a client state `StorageCategory` with exactly three values: `CONSUMABLE`, `MATERIAL`, `SKILL_STONE`. Default to `CONSUMABLE` whenever the maintenance screen is initialized.
3. Keep the existing virtualized `GrowthItemScroll` / `GridViewComponent`, selection cache, tooltip, and tile renderer. Replace the current hard-coded “owned growth items only” DTO build with a **catalog-driven storage DTO** filtered by `StorageCategory`.
4. Add `storageCategory` and `quantitySource` to `GrowthItemCatalogData.csv` so category/source decisions are authored data rather than string-prefix conditionals scattered through UI code.
5. Normalize dungeon and gathering materials into `PlayerInventoryComponent.data.stackables`. The current settlement path stores authored `MATERIAL` rewards as individual `inventory.items` instances; this must be corrected for the warehouse and promotion costs to share one authoritative balance.
6. Use **tier-specific material IDs for Intermediate and Upper dungeon drops**. Keep the existing `MAT_*_ESSENCE` IDs as Lower-tier canonical materials, then add `_MID` and `_UP` variants. This is required because the same monster IDs are reused across multiple dungeon grades; if promotion recipes consume only the existing un-tiered IDs, a player could farm a Lower dungeon forever to pay an Upper-tier promotion.
7. Add a dedicated `goldCost` column to `LifecycleJobData.csv`. Gold is not a wallet key in this codebase: it is `PlayerResourceComponent.data.gold` and projects to `snapshot.gold`. `cost1..cost5` remain available for the five themed material IDs.
8. Expand promotion cap from 3 to 4 by adding `promotion=4` to `PromotionProgressionData.csv`. `PROMOTE_3` alone is insufficient because `CharacterLifecycleCatalogLogic` currently derives `maxPromotion` from the highest enabled progression row and `FacilityScoutPolicyLogic` only projects rules `0 .. maxPromotion-1`.
9. Promotion start/cancel must be atomic across **PendingJobs + Resources + Inventory**. Add generic multi-stackable spend/refund helpers and include `PlayerInventoryComponent` in both start and cancel UnitOfWork boundaries.
10. Add a **dedicated promotion popup**. Do not continue reusing `CharacterTab/ReleaseConfirm`; the current reuse couples release and promotion state, text, enablement, and result handling.

---

## 1. Verified current-state findings and consequences

| Area | Verified current state | Consequence for implementation |
| --- | --- | --- |
| Maintenance storage UI | `GrowthItemsTab` already contains a virtualized `GrowthItemScroll`, one slot template, tooltip, and `UseActionButton`. | Reuse the existing grid and tooltip; only add a category bar and generalize the DTO. |
| Equipment precedent | Equipment has a three-button category bar (`Weapon`, `Armor`, `Accessory`) and uses `SetSelectionVisual`. | Mirror this interaction/style for `소모품 / 재료 / 스킬석`. |
| Promotion UI | `OpenPromotionAction()` writes promotion copy into `ReleaseConfirm`; `SupportConfirmRelease()` checks `ConfirmPromotionAction()` first. | Split promotion into its own popup/state so release behavior remains independent. |
| Client balances | Snapshot contains `snapshot.gold`, `snapshot.wallet`, and `snapshot.inventory.stackables`. | Promotion popup does not need a new read API; it can render current balances directly. |
| Current promotion afford check | `BuildPromotionPlan()` assumes every `rule.costs` entry is in `snapshot.wallet`. | Replace with typed ownership lookup: gold, wallet, or stackable. |
| Lifecycle start | `FacilityJobApplicationLogic:StartLifecycleJob()` UnitOfWork includes PendingJobs + Resources only. | Add Inventory to the transaction when stackable costs are possible. |
| Lifecycle debit | `PendingJobSupportLogic:SupportStartLifecycleJob()` sends all `costSnapshot` entries to `SpendWalletOnce`. | Split cost bundles by authoritative catalog and debit gold/wallet/stackables separately. |
| Lifecycle cancel | `SupportCancelLifecycleJob()` refunds the entire flat cost map with `AddWalletOnce`. | Split refund by resource type and refund stackables + gold symmetrically. |
| Inventory stackables | `InventoryStackableData.csv` currently registers only 24 rows (skill fragments, awakening stones, engraving scrolls). | Register promotion/gathering materials before using them as stackable foreign keys. |
| Material settlement | `SettlementRewardSupportLogic:SupportGrantInventoryData()` stacks Skill Stones, but all other non-equipment rewards become `inventory.items` instances. | Add explicit `MATERIAL/GATHERING_MATERIAL` stackable grant branch and legacy-item migration. |
| Monster material drops | Existing `BASE/theme_material` rows use five `MAT_*_ESSENCE` IDs and `minGradeOrder=1`. | Existing IDs become Lower materials; add grade-gated Mid/Up rows. |
| Drop loader | `DungeonContentRepositoryLoaderLogic` rejects `BASE` rows unless `minGradeOrder==1`. | Relax the restriction for authored grade-gated BASE material entries. |
| Drop runtime | `ManualProgressionCargoSupportLogic:AppendAuthoredMonsterDrops()` already checks `entry.minGradeOrder <= dungeonGradeOrder`. | No new runtime tier lookup is required after loader validation is relaxed. |
| Promotion cap | `PromotionProgressionData.csv` has enabled rows 0..3; therefore `maxPromotion=3`. | Add row 4 so 3→4 can exist. |
| Presentation catalog | `GrowthItemCatalogData.csv` already has item name/icon/description rows, a `skill_stone.` PREFIX row, and `luminous_bloom_*`. | Extend the same catalog with storage classification and dungeon-material rows. |
| Localization | Maintenance strings are in `LocaleHeadquartersData.csv`; growth-item strings are actually in `LocaleCharacterData.csv` and registered in `ContentLocaleKeys.csv`. | Put UI copy in Headquarters, item names/descriptions in Character, and register new item keys. |

---

## 2. Target architecture and responsibility boundaries

### 2.1 Client flow

```text
ExpeditionMaintenanceUILogic
  └─ state: CurrentTab="GROWTH_ITEMS", StorageCategory="CONSUMABLE"
     ├─ LifecycleSupport: button wiring / popup lifecycle
     ├─ InteractionSupport: storage subtab selection + GridView virtualization
     ├─ GrowthItemPolicy: build filtered storage DTO + item action metadata
     ├─ Presenter: tiles / tooltip / subtab visuals / promotion popup rows
     └─ ActionController: promotion plan DTO + request dispatch
```

Rules:
- UI `.mlua` methods that access UI components remain `@ExecSpace("ClientOnly")`.
- `Enable` controls panel visibility. Do not introduce a `Visible` convention.
- Disable the promotion confirmation interaction with `ButtonComponent.Enable = false`; keep the button entity visible so the player understands why promotion is blocked.
- Server remains authoritative. Client `canAfford` is presentation only.

### 2.2 Server flow

```text
LifecycleJobData
  -> CharacterProgressionRepositoryLogic
  -> FacilityPromotionCatalogLogic / FacilityLogic
  -> FacilityJobApplicationLogic (UnitOfWork: PendingJobs + Resources + Inventory)
  -> PendingJobComponent
  -> PendingJobSupportLogic
       ├─ PlayerResourceComponent: SpendGoldOnce / SpendWalletOnce
       └─ PlayerInventoryComponent: SpendStackablesOnce
```

Cancellation uses the exact reverse boundary:

```text
CancelLifecycleJob
  -> FacilityLogic: typed refund snapshot calculation
  -> AddGoldOnce / AddWalletOnce / AddStackablesOnce
  -> same UnitOfWork rollback/commit boundary
```

### 2.3 Inventory/drop flow

```text
DungeonMonsterPoolData + MonsterDropData
  -> DungeonContentRepositoryLoaderLogic
  -> ManualProgressionCargoSupportLogic (minGradeOrder gate)
  -> SettlementRewardSupportLogic
  -> PlayerInventoryComponent.data.stackables[materialId]
  -> PlayerClientSnapshotProjectorLogic
  -> snapshot.inventory.stackables
  -> Storage UI / Promotion popup
```

---

## 3. Exact data/catalog plan

## 3.1 `LifecycleJobData.csv`

### Target schema

Current:

```csv
ruleId,jobKind,promotion,durationMs,refundRate,cost1Id,cost1Amount,cost2Id,cost2Amount,cost3Id,cost3Amount,cost4Id,cost4Amount,cost5Id,cost5Amount
```

Target:

```csv
ruleId,jobKind,promotion,durationMs,refundRate,goldCost,cost1Id,cost1Amount,cost2Id,cost2Amount,cost3Id,cost3Amount,cost4Id,cost4Amount,cost5Id,cost5Amount
```

`goldCost` rules:
- integer `>= 0`;
- defaults to `0` for non-gold jobs;
- parsed into `LifecycleJobs[id].goldCost`;
- snapshotted into each created lifecycle job as `goldCostSnapshot`.

### Promotion rows

Use the five theme slots in a stable order: Forest, Ruins, Snow, Lava, Underwater.

```csv
PROMOTE_0,PROMOTE,0,0,0.0,5000,,,,,,,,,,
PROMOTE_1,PROMOTE,1,86400000,0.9,20000,MAT_FOREST_ESSENCE,10,MAT_RUINS_ESSENCE,10,MAT_SNOW_ESSENCE,10,MAT_LAVA_ESSENCE,10,MAT_UNDERWATER_ESSENCE,10
PROMOTE_2,PROMOTE,2,259200000,0.9,50000,MAT_FOREST_ESSENCE_MID,15,MAT_RUINS_ESSENCE_MID,15,MAT_SNOW_ESSENCE_MID,15,MAT_LAVA_ESSENCE_MID,15,MAT_UNDERWATER_ESSENCE_MID,15
PROMOTE_3,PROMOTE,3,604800000,0.9,120000,MAT_FOREST_ESSENCE_UP,20,MAT_RUINS_ESSENCE_UP,20,MAT_SNOW_ESSENCE_UP,20,MAT_LAVA_ESSENCE_UP,20,MAT_UNDERWATER_ESSENCE_UP,20
```

Balance rationale:
- gold strictly increases `5,000 < 20,000 < 50,000 < 120,000`;
- 1st promotion is gold-only;
- 2nd requires only Lower material IDs;
- 3rd requires Mid-only IDs;
- 4th requires Up-only IDs;
- each material tier also increases quantity `10 -> 15 -> 20`.

Preserve existing durations for `PROMOTE_0..2`; add seven days for `PROMOTE_3` as the next progression step. Preserve `refundRate=0.9` for timed promotion jobs.

### Existing non-promotion rows

Add `goldCost=0` to every existing row (`SCOUT`, `HEAL_*`, `RETIRE`, `PROMOTION_ACCELERATOR`) and preserve their existing cost IDs/amounts unchanged.

### Loader changes

`CharacterProgressionRepositoryLogic:LoadLifecycleFacilityCatalog()`:
- parse `goldCost` with `tonumber`;
- require integer/non-negative;
- retain `cost1..cost5` loop;
- write `{ ..., goldCost = goldCost, costs = costs }`.

`FacilityScoutPolicyLogic:BuildClientScoutRuleSnapshot()`:

```lua
byPromotion[promotion] = {
    durationMs = rule.durationMs,
    goldCost = rule.goldCost or 0,
    costs = CopyJsonSafe(rule.costs or {})
}
```

Do not put `gold` into `costs`; the two persistence domains are intentionally different in the existing model.

---

## 3.2 `PromotionProgressionData.csv`

Current highest enabled promotion is 3. Add promotion 4:

```csv
promotion,requiredExpMultiplierBp,enabled
0,10000,true
1,14000,true
2,18000,true
3,23000,true
4,29000,true
```

`29000` continues the increasing required-EXP curve and, more importantly, makes `CharacterLifecycleCatalogLogic:GetMaxPromotion()` return 4. `FacilityScoutPolicyLogic` will then project `PROMOTE_0..PROMOTE_3`.

Do not add `PROMOTE_4`; promotion 4 is the cap.

---

## 3.3 `InventoryStackableData.csv`

Keep existing rows 1..24. Append these authoritative stackable definitions:

```csv
25,MAT_FOREST_ESSENCE,DUNGEON_MATERIAL,0,true,Lower Forest promotion material
26,MAT_RUINS_ESSENCE,DUNGEON_MATERIAL,0,true,Lower Ruins promotion material
27,MAT_SNOW_ESSENCE,DUNGEON_MATERIAL,0,true,Lower Snow promotion material
28,MAT_LAVA_ESSENCE,DUNGEON_MATERIAL,0,true,Lower Lava promotion material
29,MAT_UNDERWATER_ESSENCE,DUNGEON_MATERIAL,0,true,Lower Underwater promotion material
30,MAT_HIDDEN_SEAL_FRAGMENT,DUNGEON_MATERIAL,0,true,Hidden-boss seal material
31,MAT_FOREST_ESSENCE_MID,DUNGEON_MATERIAL,0,true,Intermediate Forest promotion material
32,MAT_RUINS_ESSENCE_MID,DUNGEON_MATERIAL,0,true,Intermediate Ruins promotion material
33,MAT_SNOW_ESSENCE_MID,DUNGEON_MATERIAL,0,true,Intermediate Snow promotion material
34,MAT_LAVA_ESSENCE_MID,DUNGEON_MATERIAL,0,true,Intermediate Lava promotion material
35,MAT_UNDERWATER_ESSENCE_MID,DUNGEON_MATERIAL,0,true,Intermediate Underwater promotion material
36,MAT_FOREST_ESSENCE_UP,DUNGEON_MATERIAL,0,true,Upper Forest promotion material
37,MAT_RUINS_ESSENCE_UP,DUNGEON_MATERIAL,0,true,Upper Ruins promotion material
38,MAT_SNOW_ESSENCE_UP,DUNGEON_MATERIAL,0,true,Upper Snow promotion material
39,MAT_LAVA_ESSENCE_UP,DUNGEON_MATERIAL,0,true,Upper Lava promotion material
40,MAT_UNDERWATER_ESSENCE_UP,DUNGEON_MATERIAL,0,true,Upper Underwater promotion material
41,luminous_bloom_forest,GATHERING_MATERIAL,0,true,Forest gathering material
42,luminous_bloom_lava,GATHERING_MATERIAL,0,true,Lava gathering material
43,luminous_bloom_snow,GATHERING_MATERIAL,0,true,Snow gathering material
44,luminous_bloom_ruins,GATHERING_MATERIAL,0,true,Ruins gathering material
45,luminous_bloom_underwater,GATHERING_MATERIAL,0,true,Underwater gathering material
```

Notes:
- `InventoryOperationCatalogLogic:LoadStackables()` accepts any non-empty category, so no enum parser change is necessary for these category strings.
- Skill Stones remain dynamic `skill_stone.<skillId>` stackable keys and are normalized by existing skill-stone migration logic; do not author one InventoryStackable row per skill.
- `minor_remedy` and `major_remedy` stay in their current wallet persistence domain for backward compatibility. The warehouse presentation will still classify them as consumables via `quantitySource=WALLET`.

---

## 3.4 `GrowthItemCatalogData.csv`

### Target schema

Current:

```csv
sortOrder,itemId,matchMode,kind,titleKey,descriptionKey,iconImageRuid,enabled,maintainerNote
```

Target:

```csv
sortOrder,itemId,matchMode,kind,storageCategory,quantitySource,titleKey,descriptionKey,iconImageRuid,enabled,maintainerNote
```

Allowed `storageCategory`:
- `CONSUMABLE`
- `MATERIAL`
- `SKILL_STONE`
- `NONE` (fallback only)

Allowed `quantitySource`:
- `STACKABLE`
- `WALLET`

`GrowthItemCatalogLogic:ReadRow()` must project both new fields and `IsRowValid()` must reject unknown values.

### Existing row classification

Apply these deterministic mappings to current rows:

| Existing kind | storageCategory | quantitySource |
| --- | --- | --- |
| `FRAGMENT` | `MATERIAL` | `STACKABLE` |
| `AWAKENING` | `CONSUMABLE` | `STACKABLE` |
| `ENGRAVING` | `CONSUMABLE` | `STACKABLE` |
| `REMEDY` | `CONSUMABLE` | `WALLET` |
| `SKILL_STONE` prefix | `SKILL_STONE` | `STACKABLE` |
| `GATHERING_MATERIAL` | `MATERIAL` | `STACKABLE` |
| `FALLBACK` | `NONE` | `STACKABLE` |

### New dungeon-material rows

Use the existing valid generic gathering-material icon RUID `8702fd9a5b8d4165b768e7814493aeb1` initially so every row passes the plain-RUID validation. Dedicated art can replace these RUIDs later without changing logic.

Recommended material sort block:

```csv
28,MAT_FOREST_ESSENCE,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_forest_essence.name,ui.growthitem.mat_forest_essence.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Lower Forest promotion material
29,MAT_RUINS_ESSENCE,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_ruins_essence.name,ui.growthitem.mat_ruins_essence.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Lower Ruins promotion material
30,MAT_SNOW_ESSENCE,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_snow_essence.name,ui.growthitem.mat_snow_essence.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Lower Snow promotion material
31,MAT_LAVA_ESSENCE,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_lava_essence.name,ui.growthitem.mat_lava_essence.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Lower Lava promotion material
32,MAT_UNDERWATER_ESSENCE,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_underwater_essence.name,ui.growthitem.mat_underwater_essence.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Lower Underwater promotion material
33,MAT_FOREST_ESSENCE_MID,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_forest_essence_mid.name,ui.growthitem.mat_forest_essence_mid.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Intermediate Forest promotion material
34,MAT_RUINS_ESSENCE_MID,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_ruins_essence_mid.name,ui.growthitem.mat_ruins_essence_mid.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Intermediate Ruins promotion material
35,MAT_SNOW_ESSENCE_MID,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_snow_essence_mid.name,ui.growthitem.mat_snow_essence_mid.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Intermediate Snow promotion material
36,MAT_LAVA_ESSENCE_MID,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_lava_essence_mid.name,ui.growthitem.mat_lava_essence_mid.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Intermediate Lava promotion material
37,MAT_UNDERWATER_ESSENCE_MID,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_underwater_essence_mid.name,ui.growthitem.mat_underwater_essence_mid.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Intermediate Underwater promotion material
38,MAT_FOREST_ESSENCE_UP,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_forest_essence_up.name,ui.growthitem.mat_forest_essence_up.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Upper Forest promotion material
39,MAT_RUINS_ESSENCE_UP,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_ruins_essence_up.name,ui.growthitem.mat_ruins_essence_up.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Upper Ruins promotion material
40,MAT_SNOW_ESSENCE_UP,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_snow_essence_up.name,ui.growthitem.mat_snow_essence_up.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Upper Snow promotion material
41,MAT_LAVA_ESSENCE_UP,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_lava_essence_up.name,ui.growthitem.mat_lava_essence_up.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Upper Lava promotion material
42,MAT_UNDERWATER_ESSENCE_UP,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_underwater_essence_up.name,ui.growthitem.mat_underwater_essence_up.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Upper Underwater promotion material
43,MAT_HIDDEN_SEAL_FRAGMENT,EXACT,DUNGEON_MATERIAL,MATERIAL,STACKABLE,ui.growthitem.mat_hidden_seal_fragment.name,ui.growthitem.mat_hidden_seal_fragment.desc,8702fd9a5b8d4165b768e7814493aeb1,true,Hidden boss seal material
```

Move existing `luminous_bloom_*` rows to sort orders `44..48` without changing IDs/keys/RUID. Move the fallback row to sort order `49` and set `storageCategory=NONE,quantitySource=STACKABLE`.

Result: storage filters are driven by catalog metadata; the fallback can still provide generic display copy but will not silently expose unknown stackables in a category.

---

## 3.5 `MonsterDropData.csv` tier-material transformation

There are currently **61** `BASE,theme_material` rows. Keep all 61 existing rows unchanged as the Lower-tier source.

For every existing row matching:

```text
dropContext=BASE
entryId=theme_material
itemKind=MATERIAL
```

append exactly two rows while preserving `monsterId`, `chanceBp`, `minQuantity`, and `maxQuantity`:

1. `entryId=theme_material_mid`, mapped `_MID` item ID, `minGradeOrder=2`.
2. `entryId=theme_material_up`, mapped `_UP` item ID, `minGradeOrder=3`.

Theme mapping:

| Existing item | Mid item | Up item |
| --- | --- | --- |
| `MAT_FOREST_ESSENCE` | `MAT_FOREST_ESSENCE_MID` | `MAT_FOREST_ESSENCE_UP` |
| `MAT_RUINS_ESSENCE` | `MAT_RUINS_ESSENCE_MID` | `MAT_RUINS_ESSENCE_UP` |
| `MAT_SNOW_ESSENCE` | `MAT_SNOW_ESSENCE_MID` | `MAT_SNOW_ESSENCE_UP` |
| `MAT_LAVA_ESSENCE` | `MAT_LAVA_ESSENCE_MID` | `MAT_LAVA_ESSENCE_UP` |
| `MAT_UNDERWATER_ESSENCE` | `MAT_UNDERWATER_ESSENCE_MID` | `MAT_UNDERWATER_ESSENCE_UP` |

Example for `mon_slime`:

```csv
mon_slime,BASE,theme_material,MAT_FOREST_ESSENCE,MATERIAL,3500,1,1,1
mon_slime,BASE,theme_material_mid,MAT_FOREST_ESSENCE_MID,MATERIAL,3500,1,1,2
mon_slime,BASE,theme_material_up,MAT_FOREST_ESSENCE_UP,MATERIAL,3500,1,1,3
```

This uses the already implemented runtime gate `entry.minGradeOrder <= dungeonGradeOrder`:
- Lower dungeon: Lower material only.
- Intermediate dungeon: Lower + Mid material rows are eligible; never Up.
- Upper dungeon: Lower + Mid + Up are eligible.

This is acceptable progression behavior because higher-tier content may continue to provide lower-tier materials, but lower-tier content can never supply Mid/Up promotion material.

### Loader change

In `DungeonContentRepositoryLoaderLogic` remove the hard-coded validation:

```lua
(dropContext == "BASE" and minGradeOrder ~= 1)
```

Replace it with a content rule:
- `BASE` allows `minGradeOrder 1..4`;
- keep existing integer bounds and duplicate key checks;
- keep all Skill Stone validation unchanged.

Update the comment that currently says BASE rows “never gate”.

No `DungeonCatalogData.csv` or `DungeonMonsterPoolData.csv` row changes are required: the requested 5 Lower + 5 Intermediate + 5 Upper dungeon IDs and grade orders are already authored correctly.

---

## 3.6 Settlement -> stackable material persistence

### `SettlementRewardSupportLogic:SupportGrantInventoryData()`

Add a branch before the generic item-instance branch:

```text
if reward.kind == MATERIAL or GATHERING_MATERIAL:
    require InventoryOperationCatalog.ContainsStackable(reward.templateId)
    data.stackables[reward.templateId] += quantity
    do not consume equipment inventory capacity
```

Return an explicit `stackableCount`/`materialCount` metric for logs/tests.

Do not change the existing Skill Stone dynamic-stack branch.

### Legacy material-item migration

Use the existing `PlayerInventoryComponent:MigrateToCurrent()` / `PlayerInventorySupportLogic:BuildMigrateToCurrent()` hook.

Add `growthDataVersion=2` migration:
1. Ensure current default stackables are merged first.
2. Iterate `data.items`.
3. For each item with `kind == "MATERIAL"` or `kind == "GATHERING_MATERIAL"` whose `templateId` is registered by `InventoryOperationCatalogLogic:ContainsStackable()`:
   - add `max(1, item.quantity or 1)` to `data.stackables[templateId]`;
   - remove that item instance;
   - count converted rows/quantity.
4. Set `growthDataVersion=2`.
5. Increment `dataVersion` once for the migration batch.
6. Log one aggregate migration line, not one per item.

This guarantees existing developer/player saves do not lose previously dropped material instances.

---

## 3.7 Localization

### `LocaleHeadquartersData.csv` — maintenance/storage/promotion UI

Append stable new keys after the current maintenance range:

| Key | Source | ko | en |
| --- | --- | --- | --- |
| `ui.maintenance.152` | `UI_MAINTENANCE_152` | 창고 | Storage |
| `ui.maintenance.153` | `UI_MAINTENANCE_153` | 소모품 | Consumables |
| `ui.maintenance.154` | `UI_MAINTENANCE_154` | 재료 | Materials |
| `ui.maintenance.155` | `UI_MAINTENANCE_155` | 스킬석 | Skill Stones |
| `ui.maintenance.156` | `UI_MAINTENANCE_156` | 보유한 아이템이 없습니다. | No owned items. |
| `ui.maintenance.157` | `UI_MAINTENANCE_157` | 승급 확인 | Confirm Promotion |
| `ui.maintenance.158` | `UI_MAINTENANCE_158` | 필요 재료 | Required Materials |
| `ui.maintenance.159` | `UI_MAINTENANCE_159` | 메소 | Meso |
| `ui.maintenance.160` | `UI_MAINTENANCE_160` | 보유 | Owned |
| `ui.maintenance.161` | `UI_MAINTENANCE_161` | 필요 | Required |
| `ui.maintenance.162` | `UI_MAINTENANCE_162` | 승급하기 | Promote |
| `ui.maintenance.163` | `UI_MAINTENANCE_163` | 취소 | Cancel |
| `ui.maintenance.164` | `UI_MAINTENANCE_164` | 재료 또는 메소가 부족합니다. | Not enough materials or Meso. |
| `ui.maintenance.165` | `UI_MAINTENANCE_165` | 최대 레벨에서 승급할 수 있습니다. | Promotion requires max level. |
| `ui.maintenance.166` | `UI_MAINTENANCE_166` | 최종 승급 단계입니다. | This is the final promotion tier. |

Use localized strings in initialization/rendering rather than baking Korean labels into `.ui` text.

### `LocaleCharacterData.csv` — item names/descriptions

Add name/description keys for all 16 dungeon material IDs:

Lower names:
- `ui.growthitem.mat_forest_essence.name` → `숲의 정수`
- `ui.growthitem.mat_ruins_essence.name` → `유적의 정수`
- `ui.growthitem.mat_snow_essence.name` → `설원의 정수`
- `ui.growthitem.mat_lava_essence.name` → `용암의 정수`
- `ui.growthitem.mat_underwater_essence.name` → `심해의 정수`

Intermediate names:
- same five stems with `_mid` keys → `중급 숲의 정수`, `중급 유적의 정수`, `중급 설원의 정수`, `중급 용암의 정수`, `중급 심해의 정수`.

Upper names:
- same five stems with `_up` keys → `상급 숲의 정수`, `상급 유적의 정수`, `상급 설원의 정수`, `상급 용암의 정수`, `상급 심해의 정수`.

Hidden:
- `ui.growthitem.mat_hidden_seal_fragment.name` → `숨겨진 봉인의 파편`.

Descriptions should explicitly identify their source tier and purpose, e.g.:
- Lower: `하급 던전의 몬스터에게서 얻는 승급 재료입니다.`
- Mid: `중급 던전의 몬스터에게서 얻는 3차 승급 재료입니다.`
- Up: `상급 던전의 몬스터에게서 얻는 4차 승급 재료입니다.`
- Hidden seal: `히든 보스에게서 얻는 특수 재료입니다.`

Add matching English text and matching `Source` identifiers such as `UI_GROWTHITEM_MAT_FOREST_ESSENCE_NAME` / `_DESC`.

### `ContentLocaleKeys.csv`

Register every new `ui.maintenance.*` and `ui.growthitem.*` key if the content-locale registry requires it for validation. Existing growth-item keys are already registered there; new item keys must follow the same pattern.

---

## 3.8 Presentation color data

Prefer data-driven color rather than hard-coded `Color(...)` in presenter code.

Add to `ExpeditionPresentationColorData.csv`:

```csv
MAINTENANCE_INSUFFICIENT_TEXT,1,0.2666667,0.2666667,1,true,Promotion cost text when owned amount is below required amount
```

This is `#FF4444`.

For sufficient requirements, reuse existing `MAINTENANCE_AVAILABLE_TEXT` unless design wants pure white. Do not rely on rich-text `<color>` tags; color the owned/required `TextGUIRendererComponent.FontColor` directly.

---

## 3.9 Dataset manifest / authoring metadata

Because the manifest uses `MINIMUM`, adding rows does not technically require exact-count edits, but update minimum floors as part of the same data change so future accidental row loss is detectable:

- `InventoryStackableData`: `24 -> 45`.
- `LifecycleJobData`: `8 -> 9` after `PROMOTE_3`.
- `PromotionProgressionData`: `4 -> 5`.
- `GrowthItemCatalogData`: current minimum `28` -> target minimum `49`.
- `MonsterDropData`: `147 -> 269` if all 61 BASE theme rows receive Mid + Up duplicates (`+122`).

If any CSV header changes, apply the repository’s UserDataSet authoring protocol and keep the existing `.userdataset` metadata/CoreVersion intact. The current `LifecycleJobData.userdataset` is metadata-only and does not enumerate columns, but it must still remain a valid UserDataSet asset.

---

## 4. UI hierarchy and layout plan

## 4.1 Main tab: `창고`

Keep the existing entity names/paths:
- `TabBar/GrowthItemsTabButton`
- `GrowthItemsTab`

Change only player-facing copy to `ui.maintenance.152` (`창고`). This avoids changing all current property bindings and `CurrentTab == "GROWTH_ITEMS"` logic.

## 4.2 Storage category bar

Under `GrowthItemsTab`, add:

```text
GrowthItemsTab
├─ Title                         (copy: 창고)
├─ StorageCategoryBar
│  ├─ ConsumableButton           (소모품)
│  ├─ MaterialButton             (재료)
│  └─ SkillStoneButton           (스킬석)
├─ GrowthItemScroll              (existing GridView)
├─ StorageEmptyText              (new, disabled by default)
└─ GrowthItemTooltip             (existing)
   ├─ NameText
   ├─ IconBox
   ├─ DescText
   └─ UseActionButton
```

Layout at the existing 1920×1080 design resolution:
- category bar: centered above the existing 820px-wide item grid;
- 3 buttons: `180 x 72`, horizontal gap `16`; total width `572`;
- move the GridView down enough to preserve at least `16px` vertical gap below category bar;
- do not shrink tile size unless validation proves the current panel height cannot contain both; preserving existing 140x140 tiles is preferred.

Visual style:
- reuse `UI.SELECTION.ACTIVE` / `UI.SELECTION.INACTIVE` sprite RUIDs;
- reuse `ExpeditionMaintenancePresenterLogic:SetSelectionVisual()`;
- selected text uses `MAINTENANCE_SELECTED_TEXT`;
- unselected uses `MAINTENANCE_AVAILABLE_TEXT`.

Material behavior:
- tooltip remains visible and shows icon/name/description/count context;
- hide `UseActionButton.Entity` for `MATERIAL` category because materials are not directly consumable;
- for `CONSUMABLE` / `SKILL_STONE`, show the button and set `UseActionButton.Enable = slot.usable`.

Empty state:
- if filtered `dto.slots` is empty, disable tooltip, enable `StorageEmptyText`, keep grid total count 0.

## 4.3 Dedicated promotion popup

Add a sibling popup under `CharacterTab` named `PromotionConfirmPopup`; do **not** reuse `ReleaseConfirm`.

Recommended hierarchy:

```text
CharacterTab
└─ PromotionConfirmPopup                  760 x 650, Enable=false
   ├─ TitleText                            "승급 확인"
   ├─ CharacterSummary
   │  ├─ CharacterNameText
   │  ├─ LevelText                        "Lv. Max"
   │  └─ TransitionText                   "승급 1차 → 2차"
   ├─ RequirementTitleText                "필요 재료"
   ├─ RequirementRows
   │  ├─ CostRow1
   │  │  ├─ Icon
   │  │  ├─ NameText
   │  │  └─ CountText                     "보유 3 / 필요 10"
   │  ├─ CostRow2
   │  ├─ CostRow3
   │  ├─ CostRow4
   │  ├─ CostRow5
   │  └─ CostRow6                          gold + up to five materials
   ├─ StatusText                           shortage/notice text
   ├─ PromoteConfirmButton                 visible always
   └─ PromotionCancelButton
```

Layout rules:
- up to six fixed rows are sufficient because `goldCost` is dedicated and `cost1..cost5` holds five materials;
- each row roughly `620 x 56`; icon `40 x 40`; name left aligned; owned/required right aligned;
- gold row uses a Meso/gold presentation icon if one already exists in `PresentationAssetCatalog`; otherwise use text-only until a validated RUID is selected;
- insufficient row `CountText.FontColor = MAINTENANCE_INSUFFICIENT_TEXT`;
- sufficient row uses `MAINTENANCE_AVAILABLE_TEXT`;
- `PromotionConfirmButton.ButtonComponent.Enable = dto.canAfford`;
- when disabled, keep the button entity visible and apply a disabled text/frame style rather than hiding it;
- cancellation is always enabled unless a request is already in flight.

Popup state must be independent from release:
- new `PendingPromotionAction` / `PendingPromotionJobId` state;
- `PendingReleaseVersion` and `PendingCharacterAction` remain release-only or are renamed/split cleanly during refactor.

---

## 5. Client script changes

## 5.1 `ExpeditionMaintenanceUILogic.mlua`

Add properties for:
- `StorageCategoryBar` entities/buttons;
- `StorageEmptyText`;
- `PromotionConfirmPopup`;
- popup title/character/transition/status texts;
- six promotion cost row roots/icons/name/count renderers;
- promotion confirm/cancel buttons.

Add state:

```text
StorageCategory = "CONSUMABLE"
SelectedStorageItemId = ""
PromotionPlanDto = nil
PendingPromotionAction = ""
```

Keep `SelectedGrowthSlotIndex` and `GrowthSlotDtos` for the existing GridView implementation.

Add façade methods:
- `SelectStorageCategory(category)` -> InteractionSupport.
- `OpenPromotionPopup(plan)` / `ClosePromotionPopup()` -> Lifecycle/Presenter support.
- `ConfirmPromotion()` separate from `ConfirmRelease()`.

`BuildGrowthItemsPresenterView()` should include `emptyText` and category buttons if the presenter owns their visual state.

## 5.2 `ExpeditionMaintenanceLifecycleSupportLogic.mlua`

Initialization:
- set `view.StorageCategory = "CONSUMABLE"`;
- localize main tab/category button labels;
- set `PromotionConfirmPopup.Enable=false`;
- stop copying promotion prompt strings from `ReleaseTitleText/ReleaseQuoteText`.

Wiring:
- add three storage category button handlers;
- add promotion confirm/cancel handlers;
- keep release confirm/cancel handlers release-only.

Promotion action result handling:
- Start/Claim/Accelerate remains routed through existing bridge operations;
- on failed Start, re-enable promotion confirm if popup remains actionable and refresh the plan from latest snapshot;
- on success, close promotion popup before/when request is sent, refresh cached snapshot after mutation, and preserve existing auto-claim for zero-duration promotions.

## 5.3 `ExpeditionMaintenanceInteractionSupportLogic.mlua`

Add `SupportSelectStorageCategory(sessionKey, category)`:
1. validate category against the three constants;
2. no-op if unchanged unless forced refresh;
3. set state;
4. reset `SelectedGrowthSlotIndex=1` and selected item ID;
5. apply selection visuals to the three buttons;
6. call `RenderGrowthItems()`.

Reuse the current `GrowthItemGridView`, layout comparison, cache, visible-tile update, and click binding logic.

When category changes, force a full `GridView` configuration if the slot identity/layout changes; only use in-place update when `itemId/kind` sequence and count are unchanged.

## 5.4 `ExpeditionMaintenanceGrowthItemPolicyLogic.mlua`

Refactor the current hand-assembled `BuildGrowthItemView()` into two conceptual stages:

### Stage A — build action descriptors

Preserve all existing rules for:
- fragments/exchange;
- awakening stones;
- engraving scrolls;
- remedies;
- skill stones.

Build an `itemId -> action descriptor` map containing `usable`, `disabledReason`, `actionPayload`, and optional extra detail.

### Stage B — enumerate account storage

1. Get one `_GrowthItemCatalogLogic:GetSnapshot()` per build.
2. Iterate `snapshot.inventory.stackables`, excluding `schemaVersion` and zero/negative balances.
3. Resolve each item through GrowthItemCatalog.
4. Exclude catalog entries with `storageCategory=NONE`.
5. Include only items whose `entry.storageCategory == view.StorageCategory`.
6. Read count from stackables.
7. For wallet-backed catalog rows (`quantitySource=WALLET`, currently remedies), enumerate exact catalog entries and read from `snapshot.wallet`.
8. Merge matching action descriptor; if none exists, material/default slot is `usable=false` with no action.
9. Decorate `name/icon/detail/sortOrder` from catalog.
10. Sort by `sortOrder`, then `itemId`.

This makes Materials and Skill Stones discoverable from actual owned balances rather than from hard-coded option lists.

For material slots, add detail suffix explaining they are promotion/gathering materials, but do not fabricate a Use action.

## 5.5 `GrowthItemCatalogLogic.mlua`

Extend entry shape with:
- `storageCategory`
- `quantitySource`

Add helpers usable by UI policy:
- `ItemStorageCategory(snapshot, itemId)`
- `ItemQuantitySource(snapshot, itemId)`
- optionally `GetExactEntries(snapshot)` if the policy needs to enumerate wallet-backed exact rows without exposing internal mutable tables.

Continue to resolve exact -> longest prefix -> fallback.

## 5.6 `ExpeditionMaintenancePresenterLogic.mlua`

Storage:
- add `ApplyStorageCategorySelection(view, category)` using existing `SetSelectionVisual()`;
- update `ApplyGrowthItemDetailCard()` so action-button entity visibility depends on `slot.hasAction`, while component enablement depends on `slot.usable`;
- toggle `StorageEmptyText` from DTO emptiness.

Promotion:
- add `ApplyPromotionPlan(dto, popupView)`;
- populate only the number of active rows and disable unused row entities;
- render `owned / required` values;
- color insufficient rows red using `ResolveColor("MAINTENANCE_INSUFFICIENT_TEXT")`;
- set confirm `ButtonComponent.Enable` from `dto.canAfford`;
- never put data mutation in presenter methods.

## 5.7 `ExpeditionMaintenanceActionControllerLogic.mlua`

Replace the current plain-text promotion `body` construction with a structured plan DTO.

Recommended DTO:

```text
{
  mode = START | CLAIM | RUNNING | LEVEL_REQUIRED | PROMOTION_MAX | INVALID,
  characterId,
  characterName,
  level,
  fromPromotion,
  toPromotion,
  durationMs,
  requirements = [
    { source="GOLD", itemId="gold", name="메소", iconRuid="", owned=..., required=..., enough=... },
    { source="STACKABLE", itemId="MAT_...", name=..., iconRuid=..., owned=..., required=..., enough=... }
  ],
  canAfford,
  jobId
}
```

Ownership rules:
- GOLD -> `snapshot.gold`.
- STACKABLE -> `snapshot.inventory.stackables[itemId]`.
- WALLET -> `snapshot.wallet[itemId]` if a future lifecycle rule uses a wallet resource.

`OpenPromotionAction()`:
- RUNNING + acceleration stays current behavior;
- CLAIM can remain one-click or use a small “claim ready” plan, but must not use the release popup;
- START opens dedicated popup with full requirement DTO;
- LEVEL_REQUIRED / PROMOTION_MAX show dedicated popup notice/status without enabling a paid start action.

`ConfirmPromotionAction()` must only read promotion-specific state and close `PromotionConfirmPopup`, never `ReleaseConfirm`.

---

## 6. Server/domain changes

## 6.1 `FacilityPromotionCatalogLogic.mlua`

`GetPromotionRule()` may continue returning the lifecycle job row, but add validation/helper behavior so promotion rules guarantee:
- `goldCost >= 0`;
- `costs` IDs are valid registered wallet or stackable resources;
- for `PROMOTE_1..3`, authored material IDs resolve as stackables;
- no ambiguous ID exists in both wallet and stackable catalogs.

A helper such as `SplitPromotionCosts(rule)` can return `{ walletCosts, stackableCosts, goldCost }` for server callers/tests.

## 6.2 `FacilityJobDomainLogic.mlua`

When creating a job, preserve:

```text
costSnapshot = rule.costs
goldCostSnapshot = rule.goldCost or 0
```

Cancellation:
- calculate existing percentage refund over `costSnapshot` unchanged;
- calculate `goldRefundSnapshot = floor(goldCostSnapshot * refundRate)`;
- return both without assuming a persistence domain.

Update state normalization so old saved jobs get `goldCostSnapshot=0` and `goldRefundSnapshot=0` defaults.

## 6.3 `FacilityJobApplicationLogic.mlua`

### Start

Add:

```text
inventory = owner:GetComponent("script.PlayerInventoryComponent")
```

UnitOfWork domains:
- PendingJobs
- Resources
- Inventory

Pass inventory to `PendingJobComponent:StartLifecycleJob()`.

### Cancel

Use the same three-domain UnitOfWork and pass inventory to `CancelLifecycleJob()` so material refund and pending-state cancellation commit/rollback together.

Do not change promotion acceleration transaction unless its cost model itself changes; the accelerator currently remains wallet-only.

## 6.4 `PendingJobComponent.mlua`

Extend `StartLifecycleJob` and `CancelLifecycleJob` compatibility boundaries to accept inventory handle and forward it to support logic.

Because these signatures use MSW component handles, keep their current `any` parameter convention as permitted by `Docs/Operations/Any_Parameter_Migration.md`; do not perform unrelated `any` cleanup in this feature.

Update all internal callers, including retirement paths, so non-stackable jobs can pass `nil` or a real inventory handle without behavior change.

## 6.5 `PendingJobSupportLogic.mlua`

### Start cost split and spend order

1. Let `FacilityLogic:StartJob()` validate state and create the tentative job.
2. Split `result.job.costSnapshot` by authoritative registry:
   - if `InventoryOperationCatalogLogic:ContainsStackable(id)` -> stackable cost;
   - else if `ResourceEconomyCatalogLogic:GetWalletDefinition(id) != nil` -> wallet cost;
   - else fail `LIFECYCLE_COST_ID_INVALID`.
3. Preflight balances for gold, wallet, and stackables before mutation where possible.
4. Debit within the same UnitOfWork:
   - `SpendGoldOnce("lifecycle-gold-cost:" .. clientActionId, goldCostSnapshot)`;
   - `SpendWalletOnce("lifecycle-wallet-cost:" .. clientActionId, walletCosts)`;
   - `SpendStackablesOnce("lifecycle-stackable-cost:" .. clientActionId, stackableCosts)`.
5. If any debit fails, return failure and allow UnitOfWork rollback to restore every aggregate; also remove tentative in-memory lifecycle job state as the current code already does for wallet failure.
6. Persist pending payload only after all debits succeed.

### Cancel refund

Split the flat item refund map by the same catalog rule and call:
- `AddGoldOnce("lifecycle-gold-refund:" .. clientActionId, goldRefundSnapshot)`;
- `AddWalletOnce("lifecycle-wallet-refund:" .. clientActionId, walletRefunds)`;
- `AddStackablesOnce("lifecycle-stackable-refund:" .. clientActionId, stackableRefunds)`.

Return failure on any refund failure so the UnitOfWork rolls back cancellation state and all resource domains together.

## 6.6 `PlayerInventoryComponent.mlua` / `PlayerInventorySupportLogic.mlua`

Add generic authoritative helpers analogous to wallet methods:

```text
SpendStackablesOnce(operationId, costs)
AddStackablesOnce(operationId, amounts)
```

Contract:
- require loaded `data.stackables`;
- operation ID required and idempotent through `data.appliedOps`;
- ignore `schemaVersion` member;
- require every ID to be registered by `InventoryOperationCatalogLogic:ContainsStackable()`;
- all amounts integer and non-negative;
- Spend prevalidates **all** balances before subtracting any;
- mutate all entries in one pass;
- increment `dataVersion` once;
- set `lastActionId`;
- update `PayloadJson` once;
- error codes distinguish invalid ID (`STACKABLE_ID_INVALID`) and shortage (`STACKABLE_LOW_<id>`).

Also implement the `growthDataVersion=2` legacy material-instance migration described in section 3.6.

## 6.7 `SettlementRewardSupportLogic.mlua`

Before generic item-instance creation:
- branch `MATERIAL` and `GATHERING_MATERIAL` to `data.stackables`;
- validate foreign key through `InventoryOperationCatalogLogic`;
- do not increment `neededSlots` for material stackables;
- preserve Skill Stone behavior.

This is required for the drop -> warehouse -> promotion loop to be end-to-end functional.

## 6.8 `DungeonContentRepositoryLoaderLogic.mlua`

Permit BASE `minGradeOrder > 1` and update the outdated comment.

Keep:
- row integer bounds;
- monster existence;
- context validity;
- unique `(monsterId,dropContext,entryId)` key;
- skill-stone canonical ID validation.

---

## 7. Styling and interaction conventions

1. **Insufficient**: `#FF4444`, data-driven as `MAINTENANCE_INSUFFICIENT_TEXT`.
2. **Sufficient**: reuse `MAINTENANCE_AVAILABLE_TEXT` unless UX chooses a dedicated green/white state later.
3. **Selected storage tab**: existing active selection frame + selected text color.
4. **Confirm disabled**: visible button, `ButtonComponent.Enable=false`, disabled visual/text treatment; never hide the button when only affordability blocks it.
5. **Material tooltip**: no Use button. Description and owned quantity remain visible.
6. **Client/server race**: popup state may be stale; server rejection must display current failure status and refresh snapshot. Never trust client `canAfford`.
7. **Modal separation**: Release popup and Promotion popup cannot share mutable state or confirmation handlers.

---

## 8. Ordered implementation roadmap

### Phase 1 — Authoritative data model
1. Add `goldCost` header/value to `LifecycleJobData.csv`.
2. Replace `PROMOTE_0..2` costs and add `PROMOTE_3` exactly as section 3.1.
3. Add `promotion=4` row to `PromotionProgressionData.csv`.
4. Add 21 material stackable rows to `InventoryStackableData.csv`.
5. Extend `GrowthItemCatalogData.csv` schema and classify all existing rows.
6. Add exact Lower/Mid/Up/hidden material catalog rows and move fallback last.
7. Add localization and color rows.
8. Update manifest minimums.

### Phase 2 — Drop and persistence normalization
9. Relax BASE grade-gate validation in `DungeonContentRepositoryLoaderLogic`.
10. Duplicate each of the 61 BASE theme-material rows into Mid/Up grade-gated variants.
11. Change settlement inventory grant so `MATERIAL/GATHERING_MATERIAL` become stackables.
12. Add legacy material-instance -> stackable migration.
13. Add inventory multi-stackable spend/refund helpers.

### Phase 3 — Promotion authority
14. Parse/project `goldCost` through `CharacterProgressionRepositoryLogic` and `FacilityScoutPolicyLogic`.
15. Preserve `goldCostSnapshot` in `FacilityJobDomainLogic` and calculate cancellation gold refund.
16. Add Inventory to Start/Cancel lifecycle UnitOfWork boundaries.
17. Extend `PendingJobComponent` and support signatures.
18. Split and atomically debit/refund gold, wallet, and stackable costs.
19. Add server-side validation for unknown/ambiguous lifecycle cost IDs.

### Phase 4 — Warehouse UI
20. Use UIBuilder to add the 3-button `StorageCategoryBar` and empty-state text to the existing GrowthItems panel.
21. Change player-facing GrowthItems tab/title copy to `창고` while preserving internal route/entity names.
22. Add category properties/state and handlers.
23. Refactor growth-item policy to generic catalog-driven storage enumeration.
24. Preserve existing GridView virtualization and action descriptors.
25. Update presenter tooltip/action visibility and category selection visuals.

### Phase 5 — Promotion popup UI
26. Use UIBuilder to add `PromotionConfirmPopup` with six requirement rows.
27. Add UILogic properties and independent promotion state.
28. Change ActionController to build structured promotion requirement DTO.
29. Add presenter rendering, red shortage state, and confirm disablement.
30. Separate promotion confirmation from release confirmation completely.
31. Preserve running-promotion acceleration and zero-duration auto-claim behavior.

### Phase 6 — Static validation + runtime playtest
32. Run UIBuilder validation and project data validators.
33. Run script static checks required by the scripting checklist.
34. Run server catalog/fixture tests.
35. Run Maker runtime verification through the normal management-screen navigation action.
36. Verify persistence/reload and cancellation/refund cases.

---

## 9. Verification and playtest checklist

## 9.1 Static/data verification

- `Environment/config` remains CoreVersion `26.7.0.0`.
- No `DE-DATA ... INVALID` / `DE-ASSET ... INVALID` startup logs.
- `InventoryOperationCatalogLogic` reports the increased stackable count.
- GrowthItemCatalog loads every new exact row and fallback remains present.
- `PromotionProgressionData` is continuous 0..4.
- Facility client rule snapshot contains `maxPromotion=4` and `byPromotion["0".."3"]`.
- `LifecycleJobData` every row has valid non-negative `goldCost`.
- Every promotion material cost resolves to a registered stackable.
- Every new `GrowthItemCatalogData` title/description key exists in locale registry/data.
- `MonsterDropData` duplicate key validator passes with `theme_material`, `theme_material_mid`, `theme_material_up` unique per monster/context.

## 9.2 UI authoring verification

Use UIBuilder only for `.ui` inspection/mutation.

After changes:
- load `ui/ExpeditionMaintenanceUI.ui` through `UIBuilder.load()`;
- verify required entities/components exist;
- run builder validation;
- save only after validation passes.

Verify at 1920×1080:
- three storage buttons do not overlap grid/title/tooltip;
- popup stays within screen bounds;
- all six cost rows fit without text collision;
- Korean and English labels fit or truncate intentionally.

## 9.3 Runtime screen entry

Open through normal flow, not by directly calling the screen object:

```lua
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT", "")
```

Wait for:

```text
DE-UI TRANSITION_DONE action=OPEN_MANAGEMENT layer=MODAL screen=MANAGEMENT
```

Then inspect CurrentLayer/CurrentScreen if needed.

## 9.4 Warehouse behavior

1. Open `창고`; default category is `소모품`.
2. `소모품` shows owned awakening stones, engraving scrolls, remedies, etc., but **not Skill Stones**.
3. `재료` shows skill fragments, dungeon materials, hidden seal fragments, and `luminous_bloom_*`; zero-count rows are absent.
4. `스킬석` shows every owned dynamic `skill_stone.*` key.
5. Category switching preserves no stale selection/icon/tooltip from the previous category.
6. Material tooltip has no Use action.
7. Consumable/Skill Stone actions retain all current server-side usability checks.
8. Empty category shows localized empty state and no stale tooltip.

## 9.5 Dungeon tier drops

For at least one dungeon of each theme/grade, then broaden to all 15 required dungeon IDs:

- Lower: can receive base `MAT_*_ESSENCE`; never `_MID` or `_UP`.
- Intermediate: can receive `_MID`; never `_UP`.
- Upper: can receive `_UP`.
- material reward is added to `inventory.stackables`, not `inventory.items`.
- quantities persist after reload.
- acquired count immediately appears in `창고 > 재료` after snapshot refresh.

Also verify hidden seal fragment and luminous bloom stackable conversion.

## 9.6 Promotion popup affordability matrix

### 0 -> 1
- Gold 4,999: gold count red, Promote disabled.
- Gold 5,000: sufficient, Promote enabled.
- Confirm deducts exactly 5,000 gold and promotion becomes 1.

### 1 -> 2
- Gold 20,000 + all five Lower materials 10 each: enabled.
- Set any one material to 9: that row red and Promote disabled.
- Set gold to 19,999: gold row red and Promote disabled.
- Successful start deducts exactly 20,000 + 10 of each Lower material.

### 2 -> 3
- Requires only five `_MID` IDs, 15 each + 50,000 gold.
- Lower materials cannot substitute.

### 3 -> 4
- Requires only five `_UP` IDs, 20 each + 120,000 gold.
- After claim, promotion=4 and button reports final/max tier; no `PROMOTE_4` request exists.

## 9.7 Server race / idempotency

1. Open popup with sufficient resources.
2. Mutate server inventory before confirm so one item becomes insufficient.
3. Confirm must fail server-side without partial gold/material debit.
4. Retry same client action ID must not double-spend.
5. Retry a successful request must not create a second job or second debit.
6. Snapshot refresh must show authoritative post-result balances.

## 9.8 Cancel/refund

For timed promotions (`PROMOTE_1..3`):
- cancel once -> 90% floor refund for gold and every material according to job snapshot;
- cancel retry -> no second refund;
- force a refund-domain failure in fixture -> PendingJob cancellation and all resource changes roll back together.

`PROMOTE_0` remains zero-duration and auto-claims; it should not expose an ordinary timed cancel window.

## 9.9 Regression coverage

- Release popup still performs only release quote/confirmation.
- Equipment category bar still works.
- Existing Growth Policy tab works.
- Existing Skill Stone / Fragment / Engraving / Awakening / Remedy actions work.
- Promotion acceleration ticket flow remains wallet-only and functional.
- Retirement and healing lifecycle jobs preserve their current wallet cost/refund behavior.
- Existing saves with material item instances migrate once, then remain stable on subsequent loads.

---

## 10. Recommended automated fixtures/tests

Add or extend deterministic fixtures for:

1. `PromotionCatalogFixture`: promotion rows 0..3 exist, cap 4, gold monotonic, material tier IDs correct.
2. `LifecycleMixedCostFixture`: successful mixed gold+stackable spend, shortage rejection, idempotent retry, rollback.
3. `LifecycleMixedRefundFixture`: 90% typed refund and idempotent cancel.
4. `InventoryMaterialMigrationFixture`: legacy `MATERIAL/GATHERING_MATERIAL` instances aggregate into stackables exactly once.
5. `MonsterDropTierFixture`: gradeOrder 1 rejects Mid/Up; gradeOrder 2 admits Mid only; gradeOrder 3 admits Up.
6. `StoragePolicyFixture`: the same synthetic snapshot yields correct `CONSUMABLE/MATERIAL/SKILL_STONE` partitions and no duplicate item IDs.
7. `PromotionPresenterFixture`: insufficient rows receive insufficient style and confirm is disabled.

Assertions should inspect DTO/data, not only logs.

---

## 11. Files expected to change during implementation

### UI asset
- `ui/ExpeditionMaintenanceUI.ui`

### Client UI / presentation / policy
- `RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua`
- `RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceLifecycleSupportLogic.mlua`
- `RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceInteractionSupportLogic.mlua`
- `RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenancePresenterLogic.mlua`
- `RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenanceActionControllerLogic.mlua`
- `RootDesk/MyDesk/Expedition/Policy/ExpeditionMaintenanceGrowthItemPolicyLogic.mlua`
- `RootDesk/MyDesk/Shared/Presentation/Catalog/GrowthItemCatalogLogic.mlua`

### Promotion / lifecycle authority
- `RootDesk/MyDesk/Character/Catalog/CharacterProgressionRepositoryLogic.mlua`
- `RootDesk/MyDesk/Character/Catalog/CharacterLifecycleCatalogLogic.mlua` only if additional validation/normalization is needed; cap behavior itself is data-driven.
- `RootDesk/MyDesk/Facility/Catalog/FacilityPromotionCatalogLogic.mlua`
- `RootDesk/MyDesk/Facility/Policy/FacilityScoutPolicyLogic.mlua`
- `RootDesk/MyDesk/Facility/Domain/FacilityJobDomainLogic.mlua`
- `RootDesk/MyDesk/Facility/Application/FacilityJobApplicationLogic.mlua`
- `RootDesk/MyDesk/Exploration/State/PendingJobComponent.mlua`
- `RootDesk/MyDesk/Exploration/State/PendingJobSupportLogic.mlua`

### Inventory / rewards / drops
- `RootDesk/MyDesk/Inventory/PlayerInventoryComponent.mlua`
- `RootDesk/MyDesk/Inventory/PlayerInventorySupportLogic.mlua`
- `RootDesk/MyDesk/Settlement/SettlementRewardSupportLogic.mlua`
- `RootDesk/MyDesk/Exploration/Catalog/DungeonContentRepositoryLoaderLogic.mlua`

### Data
- `RootDesk/MyDesk/Data/Catalogs/LifecycleJobData.csv`
- `RootDesk/MyDesk/Data/Catalogs/PromotionProgressionData.csv`
- `RootDesk/MyDesk/Data/Catalogs/InventoryStackableData.csv`
- `RootDesk/MyDesk/Data/Catalogs/GrowthItemCatalogData.csv`
- `RootDesk/MyDesk/Data/Catalogs/MonsterDropData.csv`
- `RootDesk/MyDesk/Data/Catalogs/LocaleHeadquartersData.csv`
- `RootDesk/MyDesk/Data/Catalogs/LocaleCharacterData.csv`
- `RootDesk/MyDesk/Data/Catalogs/ContentLocaleKeys.csv`
- `RootDesk/MyDesk/Data/Catalogs/ExpeditionPresentationColorData.csv`
- `RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv`

`DungeonCatalogData.csv` and `DungeonMonsterPoolData.csv` are verification inputs, not planned edits, because the required Lower/Intermediate/Upper dungeon IDs and monster pools already exist.

---

## 12. Definition of done

The feature is complete only when all of these are true:

- the visible maintenance tab is `창고` and contains working `소모품 / 재료 / 스킬석` subtabs;
- dungeon/gathering materials are stored as stackable balances and survive reload;
- Lower/Mid/Up dungeons provide grade-appropriate promotion material IDs;
- 0→1, 1→2, 2→3, and 3→4 promotion recipes use the specified gold/material progression;
- promotion=4 is reachable and is the cap;
- promotion popup renders target transition, every required resource, owned/required counts, shortage red state, and disabled confirmation correctly;
- server start and cancel paths atomically debit/refund gold + stackables with idempotency;
- release confirmation is no longer shared with promotion;
- existing consumable, Skill Stone, equipment, retirement, healing, and acceleration behavior has no regression;
- static validation, data validation, UIBuilder validation, normal navigation runtime verification, and persistence playtests all pass.
