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
  assert(policySource.includes(`functionName == "${request}"`), `RUNTIME_POLICY_MAPPING_MISSING:${request}`);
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
