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
const policySource = source("RootDesk/MyDesk/Shared/Persistence/PersistenceRuntimePolicyCatalogLogic.mlua");
const maintenanceSource = source("RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua");
const cargoSource = source("RootDesk/MyDesk/Exploration/Domain/ManualProgressionCargoSupportLogic.mlua");
const settlementSource = source("RootDesk/MyDesk/Settlement/SettlementRewardSupportLogic.mlua");
const uiSource = source("ui/ExpeditionMaintenanceUI.ui");

const requests = [
  "RequestApplyChaosEngraving",
  "RequestApplyTargetedEngraving",
  "RequestApplyEngravingRefine",
];
for (const request of requests) {
  assert(rateRows.some((row) => row.functionName === request), `RATE_LIMIT_ROW_MISSING:${request}`);
  assert(policySource.includes(`functionName == "${request}"`), `RUNTIME_POLICY_MAPPING_MISSING:${request}`);
}
for (const operation of ["ApplyChaosEngraving", "ApplyTargetedEngraving", "ApplyEngravingRefine"]) {
  assert(maintenanceSource.includes(`operation == "${operation}"`), `MAINTENANCE_RESPONSE_REFRESH_MISSING:${operation}`);
}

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
