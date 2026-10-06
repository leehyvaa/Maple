"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { shopCopyFailures } = require("../../lib/shop_locale_contract.cjs");
const { evaluateLocaleRoutes } = require("../../lib/locale_partition_contract.cjs");

test("starter package validates both availability states and source name", () => {
  const product = { productId: "CASH_STARTER_WEAPON", displayName: "Pioneer" };
  const rows = new Map(["name", "description_available", "description_purchased", "grant"]
    .map(field => [`ui.shop.starter.${field}`, { ko: field === "name" ? "Pioneer" : field }]));
  assert.deepEqual(shopCopyFailures(product, rows), []);
  rows.delete("ui.shop.starter.description_purchased");
  assert.deepEqual(shopCopyFailures(product, rows), ["LOCALE_SHOP_PRODUCT_KEY_MISSING:CASH_STARTER_WEAPON:description_purchased"]);
  rows.set("ui.shop.starter.name", { ko: "Wrong" });
  assert(shopCopyFailures(product, rows).includes("LOCALE_KO_SOURCE_MISMATCH:ShopProductData.csv:CASH_STARTER_WEAPON"));
});

test("ordinary products still require their product namespace", () => {
  const product = { productId: "CASH_OTHER", displayName: "Other" };
  const rows = new Map(["name", "description", "grant"].map(field => [`shop.product.cash_other.${field}`, { ko: "Other" }]));
  assert.deepEqual(shopCopyFailures(product, rows), []);
  rows.delete("shop.product.cash_other.grant");
  assert.deepEqual(shopCopyFailures(product, rows), ["LOCALE_SHOP_PRODUCT_KEY_MISSING:CASH_OTHER:grant"]);
});

test("support Discord copy belongs to operations without opening unrelated prefixes", () => {
  const entry = (key, datasetName) => ({ key, datasetName, csvLabel: "fixture.csv", rowNumber: 2 });
  assert.deepEqual(evaluateLocaleRoutes([entry("support.discord.incident_time", "LocaleOperationsData")]).diagnostics, []);
  assert(evaluateLocaleRoutes([entry("support.discord.incident_time", "LocaleCoreExperienceData")]).diagnostics.some(x => x.startsWith("LOCALE_ROUTE_WRONG_FILE:")));
  assert(evaluateLocaleRoutes([entry("support.unknown", "LocaleOperationsData")]).diagnostics.some(x => x.startsWith("LOCALE_ROUTE_UNOWNED:")));
});

test("recruitment copy has one character owner", () => {
  const entry = datasetName => ({ key: "ui.recruit.contract.title", datasetName, csvLabel: "fixture.csv", rowNumber: 2 });
  assert.deepEqual(evaluateLocaleRoutes([entry("LocaleCharacterData")]).diagnostics, []);
  assert(evaluateLocaleRoutes([entry("LocaleOperationsData")]).diagnostics.some(x => x.startsWith("LOCALE_ROUTE_WRONG_FILE:")));
});

test("skill stone use rules and short league tiers have explicit owners", () => {
  const entry = (key, datasetName) => ({ key, datasetName, csvLabel: "fixture.csv", rowNumber: 2 });
  assert.deepEqual(evaluateLocaleRoutes([
    entry("ui.skillstone.use_notice", "LocaleCharacterData"),
    entry("league_tier_short.bronze", "LocaleHeadquartersData"),
    entry("ui.warehouse.dialog.awakening_limit", "LocaleAdventureData"),
  ]).diagnostics, []);
  assert(evaluateLocaleRoutes([entry("ui.warehouse.dialog.awakening_limit", "LocaleCharacterData")])
    .diagnostics.some(x => x.startsWith("LOCALE_ROUTE_WRONG_FILE:")));
});
