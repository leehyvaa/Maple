"use strict";

const path = require("node:path");
const {
  invariant,
  readCsv,
  serializeCsv,
  existingTextFormat,
  parseGenerationArgs,
  finalizeOutputs,
} = require("./dataset_generation_support.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const DATA_DIR = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const mode = parseGenerationArgs(process.argv.slice(2), { rootDir: ROOT, liveDir: DATA_DIR });

function table(name) {
  return readCsv(path.join(DATA_DIR, `${name}.csv`));
}

function output(name, source, rows) {
  const target = path.join(DATA_DIR, `${name}.csv`);
  return serializeCsv(source.headers, rows, existingTextFormat(target));
}

function dropChances(monster) {
  if (monster.monsterKind === "NORMAL") return { targeted: 20, chaos: 50, refine: 0 };
  if (monster.monsterKind === "ELITE") return { targeted: 150, chaos: 300, refine: 50 };
  const gradeOrder = Number(monster.sourceGradeOrder);
  if (gradeOrder >= 4) return { targeted: 1200, chaos: 1750, refine: 750 };
  if (gradeOrder === 3) return { targeted: 800, chaos: 1200, refine: 400 };
  if (gradeOrder === 2) return { targeted: 650, chaos: 1000, refine: 300 };
  return { targeted: 500, chaos: 800, refine: 200 };
}

const monsters = table("MonsterFullData");
const optionPool = table("EngravingOptionPoolData");
const monsterDrops = table("MonsterDropData");
const shop = table("ShopProductData");
const manifest = table("DataSetManifestData");
const localeEconomy = table("LocaleEconomyData");
const contentLocaleKeys = table("ContentLocaleKeys");

const targetedScrollIds = optionPool.rows
  .filter((row) => row.enabled === "true" && row.targetedScrollItemId !== "")
  .sort((left, right) => Number(left.sortOrder) - Number(right.sortOrder))
  .map((row) => row.targetedScrollItemId);
invariant(targetedScrollIds.length === 37, `expected 37 targeted engraving scrolls; got ${targetedScrollIds.length}`);
invariant(monsters.rows.length >= targetedScrollIds.length,
  "monster catalog must be large enough to distribute every targeted scroll");

const generatedDrops = [];
// Dimensional invaders and dimensional bosses keep only their fragment/crystal contract rows
// (same "ordinary" rule as tools/msw/lib/engraving_drop_contract.cjs).
const ordinaryMonsters = monsters.rows.filter((row) => row.dropTableId !== "dt_dimensional_invasion"
  && !row.monsterId.startsWith("boss_dimensional_"));
for (const [index, monster] of ordinaryMonsters.entries()) {
  const chance = dropChances(monster);
  const common = {
    monsterId: monster.monsterId,
    dropContext: "BASE",
    itemKind: "CONSUMABLE",
    minQuantity: "1",
    maxQuantity: "1",
    minGradeOrder: "1",
  };
  generatedDrops.push({
    ...common,
    entryId: "engraving_targeted",
    itemTemplateId: targetedScrollIds[index % targetedScrollIds.length],
    chanceBp: String(chance.targeted),
  });
  generatedDrops.push({
    ...common,
    entryId: "engraving_chaos",
    itemTemplateId: "engraving_scroll_chaos",
    chanceBp: String(chance.chaos),
  });
  if (chance.refine > 0) {
    generatedDrops.push({
      ...common,
      entryId: "engraving_refine",
      itemTemplateId: "engraving_refine_stone",
      chanceBp: String(chance.refine),
    });
  }
}

const keptDrops = monsterDrops.rows.filter((row) => !row.entryId.startsWith("engraving_"));
const nextDrops = [...keptDrops, ...generatedDrops];
const dropKeys = new Set();
for (const row of nextDrops) {
  const key = `${row.monsterId}|${row.dropContext}|${row.entryId}`;
  invariant(!dropKeys.has(key), `duplicate monster drop key ${key}`);
  dropKeys.add(key);
}
invariant(new Set(generatedDrops.filter((row) => row.entryId === "engraving_targeted")
  .map((row) => row.itemTemplateId)).size === 37, "not every targeted engraving scroll is distributed");

const productIds = new Set(["CASH_ENGRAVING_CHAOS", "CASH_ENGRAVING_REFINE"]);
const nextShop = shop.rows.filter((row) => !productIds.has(row.productId));
nextShop.push({
  productId: "CASH_ENGRAVING_CHAOS", category: "CASH", sortOrder: "46",
  displayName: "혼돈 마법각인 주문서", description: "선택한 장비의 각인 슬롯에 무작위 옵션을 부여합니다.",
  currencyKey: "dimension_crystal", currencyLabel: "차원 결정", price: "5", grantKind: "ITEM",
  grantItemId: "engraving_scroll_chaos", cosmeticId: "", quantity: "1", maxOrderQuantity: "10",
  grantDurationMs: "0", enabled: "true", grantLabel: "혼돈 마법각인 주문서 1개",
});
nextShop.push({
  productId: "CASH_ENGRAVING_REFINE", category: "CASH", sortOrder: "47",
  displayName: "마법각인 정제석", description: "선택한 각인 옵션을 유지한 채 등급 상승을 시도합니다.",
  currencyKey: "dimension_crystal", currencyLabel: "차원 결정", price: "6", grantKind: "ITEM",
  grantItemId: "engraving_refine_stone", cosmeticId: "", quantity: "1", maxOrderQuantity: "5",
  grantDurationMs: "0", enabled: "true", grantLabel: "마법각인 정제석 1개",
});
nextShop.sort((left, right) => left.category.localeCompare(right.category)
  || Number(left.sortOrder) - Number(right.sortOrder) || left.productId.localeCompare(right.productId));
invariant(!nextShop.some((row) => row.grantItemId.startsWith("engraving_scroll_")
  && row.grantItemId !== "engraving_scroll_chaos"), "targeted engraving scrolls must not be sold in the shop");

const nextManifest = manifest.rows.map((row) => row.dataSetName === "MonsterDropData"
  ? { ...row, minRows: String(nextDrops.length) }
  : row);

const localeRows = [
  ["shop.product.cash_engraving_chaos.name", "SHOP_PRODUCT_CASH_ENGRAVING_CHAOS_NAME", "혼돈 마법각인 주문서", "Chaos Magic Engraving Scroll"],
  ["shop.product.cash_engraving_chaos.description", "SHOP_PRODUCT_CASH_ENGRAVING_CHAOS_DESCRIPTION", "선택한 장비의 각인 슬롯에 무작위 옵션을 부여합니다.", "Engraves a random slot-valid option onto the selected equipment."],
  ["shop.product.cash_engraving_chaos.grant", "SHOP_PRODUCT_CASH_ENGRAVING_CHAOS_GRANT", "혼돈 마법각인 주문서 1개", "Chaos Magic Engraving Scroll x1"],
  ["shop.product.cash_engraving_refine.name", "SHOP_PRODUCT_CASH_ENGRAVING_REFINE_NAME", "마법각인 정제석", "Magic Engraving Refining Stone"],
  ["shop.product.cash_engraving_refine.description", "SHOP_PRODUCT_CASH_ENGRAVING_REFINE_DESCRIPTION", "선택한 각인 옵션을 유지한 채 등급 상승을 시도합니다.", "Attempts to raise the tier while preserving the selected engraving option."],
  ["shop.product.cash_engraving_refine.grant", "SHOP_PRODUCT_CASH_ENGRAVING_REFINE_GRANT", "마법각인 정제석 1개", "Magic Engraving Refining Stone x1"],
  ["shop.wallet.engraving_scroll_chaos", "SHOP_WALLET_ENGRAVING_SCROLL_CHAOS", "혼돈 마법각인 주문서", "Chaos Magic Engraving Scrolls"],
  ["shop.wallet.engraving_refine_stone", "SHOP_WALLET_ENGRAVING_REFINE_STONE", "마법각인 정제석", "Magic Engraving Refining Stones"],
].map(([Key, Source, ko, en]) => ({ Key, Source, Note: "ShopProductData localization key", ko, en }));
const managedLocaleKeys = new Set(localeRows.map((row) => row.Key));
const nextLocaleEconomy = [...localeEconomy.rows.filter((row) => !managedLocaleKeys.has(row.Key)), ...localeRows]
  .sort((left, right) => left.Key.localeCompare(right.Key));
const nextContentLocaleKeys = [...new Set([
  ...contentLocaleKeys.rows.map((row) => row.localeKey),
  ...managedLocaleKeys,
])].sort((left, right) => left.localeCompare(right, "en")).map((localeKey) => ({ localeKey }));

const outputs = new Map([
  ["MonsterDropData.csv", output("MonsterDropData", monsterDrops, nextDrops)],
  ["ShopProductData.csv", output("ShopProductData", shop, nextShop)],
  ["DataSetManifestData.csv", output("DataSetManifestData", manifest, nextManifest)],
  ["LocaleEconomyData.csv", output("LocaleEconomyData", localeEconomy, nextLocaleEconomy)],
  ["ContentLocaleKeys.csv", output("ContentLocaleKeys", contentLocaleKeys, nextContentLocaleKeys)],
]);
const result = finalizeOutputs({ liveDir: DATA_DIR, outputs, mode, label: "magic-engraving-distribution" });
console.log(JSON.stringify({
  ok: true,
  ...result,
  monsterCount: monsters.rows.length,
  generatedDropRows: generatedDrops.length,
  totalDropRows: nextDrops.length,
  targetedScrollTypes: targetedScrollIds.length,
  shopProducts: nextShop.filter((row) => productIds.has(row.productId)).length,
}, null, 2));
