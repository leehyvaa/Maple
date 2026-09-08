"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { readCsv } = require("./builders/dataset_generation_support.cjs");

const ROOT = path.resolve(__dirname, "../..");
const DATA = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const failures = [];
const assert = (condition, message) => { if (!condition) failures.push(message); };
const source = (relativePath) => fs.readFileSync(path.join(ROOT, relativePath), "utf8");

const rateRows = readCsv(path.join(DATA, "RequestRateLimitData.csv")).rows;
const manifestRows = readCsv(path.join(DATA, "DataSetManifestData.csv")).rows;
const transitionRows = readCsv(path.join(DATA, "UITransitionRouteData.csv")).rows;
const bindingRows = readCsv(path.join(DATA, "LocalizedUIBindingData.csv")).rows;

const policySource = source("RootDesk/MyDesk/Shared/Persistence/PersistenceRuntimePolicyCatalogLogic.mlua");
const maintenanceSource = source("RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua");
const cargoSource = source("RootDesk/MyDesk/Exploration/Domain/ManualProgressionCargoSupportLogic.mlua");
const settlementSource = source("RootDesk/MyDesk/Settlement/SettlementRewardSupportLogic.mlua");
const uiSource = source("ui/ExpeditionMaintenanceUI.ui");
const engravingUiSource = source("RootDesk/MyDesk/Engraving/MagicEngravingUILogic.mlua");

// Rate limit manifest cardinality check
const rateLimitManifest = manifestRows.find((row) => row.dataSetName === "RequestRateLimitData");
assert(rateLimitManifest != null, "MANIFEST_REQUEST_RATE_LIMIT_ROW_MISSING");
if (rateLimitManifest != null) {
  assert(
    Number(rateLimitManifest.minRows) === rateRows.length,
    `MANIFEST_CARDINALITY_MISMATCH:manifest=${rateLimitManifest.minRows},actual=${rateRows.length}`
  );
}

// UI Transition Route manifest cardinality and route registration check
const transitionManifest = manifestRows.find((row) => row.dataSetName === "UITransitionRouteData");
assert(transitionManifest != null, "MANIFEST_TRANSITION_ROUTE_ROW_MISSING");
if (transitionManifest != null) {
  assert(
    Number(transitionManifest.minRows) === transitionRows.length,
    `MANIFEST_TRANSITION_CARDINALITY_MISMATCH:manifest=${transitionManifest.minRows},actual=${transitionRows.length}`
  );
}
assert(transitionRows.some((row) => row.action === "OPEN_MAGIC_ENGRAVING"), "TRANSITION_ROUTE_OPEN_MAGIC_ENGRAVING_MISSING");
assert(transitionRows.some((row) => row.action === "RETURN_MAGIC_ENGRAVING_PARENT"), "TRANSITION_ROUTE_RETURN_MAGIC_ENGRAVING_MISSING");

// Localized UI Binding manifest cardinality check
const bindingManifest = manifestRows.find((row) => row.dataSetName === "LocalizedUIBindingData");
assert(bindingManifest != null, "MANIFEST_LOCALIZED_BINDING_ROW_MISSING");
if (bindingManifest != null) {
  if (bindingManifest.cardinalityMode === "EXACT") {
    assert(
      Number(bindingManifest.minRows) === bindingRows.length,
      `MANIFEST_BINDING_CARDINALITY_MISMATCH:manifest=${bindingManifest.minRows},actual=${bindingRows.length}`
    );
  } else {
    assert(
      bindingRows.length >= Number(bindingManifest.minRows),
      `MANIFEST_BINDING_CARDINALITY_BELOW_MINIMUM:manifest=${bindingManifest.minRows},actual=${bindingRows.length}`
    );
  }
}

const requests = [
  "RequestApplyChaosEngraving",
  "RequestApplyTargetedEngraving",
  "RequestApplyEngravingRefine",
  "RequestPrepareChaosEngraving",
  "RequestResolveChaosEngraving",
];
for (const request of requests) {
  assert(rateRows.some((row) => row.functionName === request), `RATE_LIMIT_ROW_MISSING:${request}`);
  assert(rateRows.some((row) => row.functionName === request && row.logicName === "GameRequestBridgeCharacterLogic")
    && policySource.includes('data:GetCell(row, "logicName")'), `RUNTIME_POLICY_MAPPING_MISSING:${request}`);
}

assert(engravingUiSource.includes('@EventSender("LocalPlayer")'), "ENGRAVING_UI_EVENT_SENDER_MISSING");
assert(!engravingUiSource.includes(":Subscribe("), "ENGRAVING_UI_FORBIDDEN_SUBSCRIBE_METHOD");

const shopRows = readCsv(path.join(DATA, "ShopProductData.csv")).rows.filter((row) => row.enabled === "true");
assert(shopRows.some((row) => row.grantItemId === "engraving_scroll_chaos"), "SHOP_CHAOS_SCROLL_MISSING");
assert(shopRows.some((row) => row.grantItemId === "engraving_refine_stone"), "SHOP_REFINE_STONE_MISSING");
assert(!shopRows.some((row) => row.grantItemId.startsWith("engraving_scroll_")
  && row.grantItemId !== "engraving_scroll_chaos"), "SHOP_TARGETED_SCROLL_FORBIDDEN");

const monsters = readCsv(path.join(DATA, "MonsterFullData.csv")).rows;
const drops = readCsv(path.join(DATA, "MonsterDropData.csv")).rows;
const engravingDrops = drops.filter((row) => row.entryId.startsWith("engraving_"));
const targeted = engravingDrops.filter((row) => row.entryId === "engraving_targeted");
const chaos = engravingDrops.filter((row) => row.entryId === "engraving_chaos");
const refine = engravingDrops.filter((row) => row.entryId === "engraving_refine");
assert(targeted.length === monsters.length, `TARGETED_DROP_COVERAGE:${targeted.length}/${monsters.length}`);
assert(chaos.length === monsters.length, `CHAOS_DROP_COVERAGE:${chaos.length}/${monsters.length}`);
assert(new Set(targeted.map((row) => row.itemTemplateId)).size === 37, "TARGETED_DROP_TYPE_COVERAGE_NOT_37");
assert(refine.length === monsters.filter((row) => row.monsterKind !== "NORMAL").length,
  "REFINE_DROP_ELITE_BOSS_COVERAGE_MISMATCH");
assert(engravingDrops.every((row) => row.itemKind === "CONSUMABLE"), "ENGRAVING_DROP_KIND_NOT_CONSUMABLE");

assert(cargoSource.includes('item.kind == "CONSUMABLE"'), "CARRIED_CONSUMABLE_SUPPORT_MISSING");
assert(settlementSource.includes('reward.kind == "CONSUMABLE"'), "SETTLEMENT_CONSUMABLE_GRANT_MISSING");
assert(uiSource.includes("EngravingButton"), "EQUIPMENT_ENGRAVING_BUTTON_MISSING");
assert(maintenanceSource.includes("OpenSelectedEquipmentEngraving"), "EQUIPMENT_ENGRAVING_ROUTE_MISSING");

// Magic Engraving UI Layout & Flow Audits
const magicUiJson = JSON.parse(source("ui/MagicEngravingUI.ui"));
const magicEntities = (magicUiJson.ContentProto && magicUiJson.ContentProto.Entities) || [];
const findEntityByPath = (targetPath) => magicEntities.find((e) => {
  const js = typeof e.jsonString === "string" ? JSON.parse(e.jsonString) : e.jsonString;
  return js && js.path === targetPath;
});

// 1. GridView check
const gridEntity = findEntityByPath("/ui/MagicEngravingUI/ScreenRoot/Window/EquipmentPanel/EquipmentGrid");
assert(gridEntity != null, "MAGIC_ENGRAVING_EQUIPMENT_GRID_VIEW_MISSING");
if (gridEntity != null) {
  const js = typeof gridEntity.jsonString === "string" ? JSON.parse(gridEntity.jsonString) : gridEntity.jsonString;
  const gridComp = (js["@components"] || []).find((c) => c["@type"] === "MOD.Core.GridViewComponent");
  assert(gridComp != null, "MAGIC_ENGRAVING_GRID_VIEW_COMPONENT_MISSING");
  if (gridComp != null) {
    assert(gridComp.FixedCount === 4, `GRID_FIXED_COUNT_NOT_4:${gridComp.FixedCount}`);
    assert(gridComp.FixedType === 0, `GRID_FIXED_TYPE_NOT_0:${gridComp.FixedType}`);
    assert(gridComp.UseScroll === true, `GRID_USE_SCROLL_NOT_TRUE:${gridComp.UseScroll}`);
  }
}

// 2. Legacy static slots removed check
const legacySlot1 = findEntityByPath("/ui/MagicEngravingUI/ScreenRoot/Window/EquipmentPanel/ListContainer/Slot1");
assert(legacySlot1 == null, "MAGIC_ENGRAVING_LEGACY_STATIC_SLOTS_REMAIN");

// 3. Panel Dimensions check
const equipPanel = findEntityByPath("/ui/MagicEngravingUI/ScreenRoot/Window/EquipmentPanel");
assert(equipPanel != null, "MAGIC_ENGRAVING_EQUIPMENT_PANEL_MISSING");
if (equipPanel != null) {
  const js = typeof equipPanel.jsonString === "string" ? JSON.parse(equipPanel.jsonString) : equipPanel.jsonString;
  const transform = (js["@components"] || []).find((c) => c["@type"] === "MOD.Core.UITransformComponent");
  assert(transform && transform.RectSize && transform.RectSize.x === 648, `EQUIPMENT_PANEL_WIDTH_NOT_648:${transform?.RectSize?.x}`);
}

const detailPanel = findEntityByPath("/ui/MagicEngravingUI/ScreenRoot/Window/DetailPanel");
assert(detailPanel != null, "MAGIC_ENGRAVING_DETAIL_PANEL_MISSING");
if (detailPanel != null) {
  const js = typeof detailPanel.jsonString === "string" ? JSON.parse(detailPanel.jsonString) : detailPanel.jsonString;
  const transform = (js["@components"] || []).find((c) => c["@type"] === "MOD.Core.UITransformComponent");
  assert(transform && transform.RectSize && transform.RectSize.x === 704, `DETAIL_PANEL_WIDTH_NOT_704:${transform?.RectSize?.x}`);
}

const actionPanel = findEntityByPath("/ui/MagicEngravingUI/ScreenRoot/Window/ActionPanel");
assert(actionPanel != null, "MAGIC_ENGRAVING_ACTION_PANEL_MISSING");
if (actionPanel != null) {
  const js = typeof actionPanel.jsonString === "string" ? JSON.parse(actionPanel.jsonString) : actionPanel.jsonString;
  const transform = (js["@components"] || []).find((c) => c["@type"] === "MOD.Core.UITransformComponent");
  assert(transform && transform.RectSize && transform.RectSize.x === 704, `ACTION_PANEL_WIDTH_NOT_704:${transform?.RectSize?.x}`);
}

// 4. MLua Flow logic check: Open must not immediately enter CHANGE or REFINE mode
const openMethodMatch = engravingUiSource.match(/method\s+void\s+Open\(table\s+payload\)([\s\S]*?)end\n/);
assert(openMethodMatch != null, "ENGRAVING_OPEN_METHOD_MISSING");
if (openMethodMatch != null) {
  const openBody = openMethodMatch[1];
  assert(openBody.includes('self.ActionViewMode = ""'), "ENGRAVING_OPEN_MUST_RESET_ACTION_VIEW_MODE");
  assert(!openBody.includes('self.ActionViewMode = "CHANGE"'), "ENGRAVING_OPEN_FORBIDDEN_DIRECT_CHANGE_MODE");
  assert(!openBody.includes('self.ActionViewMode = "REFINE"'), "ENGRAVING_OPEN_FORBIDDEN_DIRECT_REFINE_MODE");
}
assert(engravingUiSource.includes('self.ActionViewMode = "CHANGE"'), "ENGRAVING_CHANGE_MODE_ASSIGNMENT_MISSING");
assert(engravingUiSource.includes('self.ActionViewMode = "REFINE"'), "ENGRAVING_REFINE_MODE_ASSIGNMENT_MISSING");

const result = {
  ok: failures.length === 0,
  requests: requests.length,
  rateLimitRows: rateRows.length,
  manifestRateLimitMinRows: rateLimitManifest ? Number(rateLimitManifest.minRows) : 0,
  transitionRoutes: transitionRows.length,
  manifestTransitionMinRows: transitionManifest ? Number(transitionManifest.minRows) : 0,
  localizedBindings: bindingRows.length,
  manifestBindingMinRows: bindingManifest ? Number(bindingManifest.minRows) : 0,
  shopProducts: shopRows.filter((row) => row.productId.startsWith("CASH_ENGRAVING")).length,
  dropRows: engravingDrops.length,
  targetedRows: targeted.length,
  targetedTypes: new Set(targeted.map((row) => row.itemTemplateId)).size,
  chaosRows: chaos.length,
  refineRows: refine.length,
  failures,
};
console.log(JSON.stringify(result, null, 2));
if (!result.ok) process.exitCode = 1;
