"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { stripMluaForScan, collectMethodBlocks } = require("./lib/audit_mlua_extract.cjs");

const ROOT = process.env.MSW_AUDIT_ROOT
  ? path.resolve(process.env.MSW_AUDIT_ROOT)
  : path.resolve(__dirname, "../..");
const failures = [];
const read = (relative) => fs.readFileSync(path.join(ROOT, relative), "utf8").replace(/^\uFEFF/, "");
const fail = (message) => failures.push(message);

function methodBody(text, methodName) {
  const block = collectMethodBlocks(text).find((entry) => entry.name === methodName);
  return block ? text.split(/\r?\n/).slice(block.bodyStart, block.end + 1).join("\n") : "";
}

function readCsv(relative) {
  const lines = read(relative).split(/\r?\n/).filter(Boolean);
  const headers = lines[0].split(",");
  return lines.slice(1).map((line) => {
    const cells = line.split(",");
    return Object.fromEntries(headers.map((header, index) => [header, cells[index] || ""]));
  });
}

try {
  const adapterPath = "RootDesk/MyDesk/Season/Integration/WorldShopEntitlementAdapterLogic.mlua";
  const adapter = read(adapterPath);
  const begin = methodBody(adapter, "OnBeginPlay");
  const purchase = methodBody(adapter, "ProcessPurchase");
  if (!/WorldShopService:SetProcessPurchaseCallback\s*\(\s*self\.ProcessPurchase\s*\)/.test(begin)) {
    fail("WorldShop callback is not registered by the entitlement adapter");
  }
  for (const pattern of [
    /GetUserEntityByUserId/,
    /CommerceApplicationLogic:ApplyWorldShopCrystalPurchase\s*\(\s*owner\s*,/,
    /LogStorageService:LogPurchaseInfo/,
  ]) if (!pattern.test(purchase)) fail(`WorldShop purchase contract missing: ${pattern}`);

  if (/GetProductAndWait|WorldShopProductStatus/.test(purchase)) fail("paid fulfillment must not depend on current sale status");
  const retainedCatalog = read("RootDesk/MyDesk/Season/Catalog/MonetizationCatalogLogic.mlua");
  if (!/enabled == "true" or currencyKey == "world_coin"/.test(retainedCatalog)
    || !retainedCatalog.includes('paidShopProductById[product.worldProductId] = product')) fail("disabled paid SKU fulfillment definition lost");
  const shopUi = read("RootDesk/MyDesk/Season/UI/ShopUILogic.mlua");
  const purchaseSelected = methodBody(shopUi, "PurchaseSelected");
  if (!/product\.currencyKey\s*==\s*"world_coin"[\s\S]*WorldShopService:PromptPurchase\s*\(\s*product\.worldProductId\s*\)/.test(purchaseSelected)) {
    fail("Dimension Crystal charge UI does not enter WorldShopService.PromptPurchase");
  }
  if (!/product\.currencyKey\s*~=\s*"world_coin"\s*and\s*bridge\s*==\s*nil/.test(purchaseSelected)) {
    fail("Dimension Crystal charge prompt is still coupled to the internal request bridge");
  }

  const application = read("RootDesk/MyDesk/Season/Application/CommerceApplicationLogic.mlua");
  const applyCrystal = methodBody(application, "ApplyWorldShopCrystalPurchaseAndWait");
  if (!/if\s+not\s+committed\.ok[\s\S]*result\.ok\s*=\s*false[\s\S]*SAVE_FAILED/.test(applyCrystal)) {
    fail("Dimension Crystal receipt grant does not fail closed when persistence commit fails");
  }

  const commerce = read("RootDesk/MyDesk/Season/Domain/CommerceEntitlementDomainLogic.mlua");
  const internalPurchase = methodBody(commerce, "PurchaseShopProductState");
  if (!/product\.currencyKey\s*==\s*"world_coin"[\s\S]*WORLD_SHOP_REQUIRED/.test(internalPurchase)) {
    fail("internal wallet purchase RPC can grant paid crystal packages without WorldShop");
  }
  const crystalDomain = read("RootDesk/MyDesk/Season/Domain/WorldShopCrystalDomainLogic.mlua");
  const receiptGrant = methodBody(crystalDomain, "ApplyPurchaseState");
  for (const pattern of [
    /PaidCrystalLedgerLogic:AddReceipt/, /paidCrystalLedger/, /FindPaidShopProduct/,
    /product\.grantItemId\s*~=\s*"dimension_crystal"/,
    /firstPurchaseBonus\s+and\s+baseQuantity\s*\*\s*2\s+or\s+baseQuantity/,
    /resourceData\.wallet\.dimension_crystal/,
  ]) if (!pattern.test(receiptGrant)) fail(`Dimension Crystal receipt rule missing: ${pattern}`);

  const ledger = read("RootDesk/MyDesk/Season/Domain/PaidCrystalLedgerLogic.mlua");
  const migration = methodBody(ledger, "MigrateCore");
  for (const pattern of [/worldshop-crystal:/, /worldshop-first:/, /legacyReceipts/, /ValidateReceipt/]) {
    if (!pattern.test(migration)) fail(`legacy paid receipt preservation missing: ${pattern}`);
  }
  if (/appliedOps\s*\[/.test(receiptGrant)) fail("new paid receipts still enter the bounded resource operation ledger");
  if (!/paidReceipt\s*=\s*result\.receipt/.test(applyCrystal)) fail("purchase does not enlist its permanent receipt");
  const saves = read("RootDesk/MyDesk/Shared/Persistence/PlayerSaveCoordinatorComponent.mlua");
  const atomic = methodBody(saves, "WriteAtomicKeysAndWait");
  for (const pattern of [/values\[receiptKey\]\s*=\s*rawReceipt/,
    /_LiveOpsJournalStorageLogic:Write\s*\(\s*self\.Entity\s*,\s*values\s*,\s*journal\s*,\s*reason\s*\)/,
    /ContainsEveryKey\(successKeys, committedKeys\)/, /BlockUnsafeSaves/]) {
    if (!pattern.test(atomic)) fail(`atomic paid receipt persistence missing: ${pattern}`);
  }
  const journalStorage = read("RootDesk/MyDesk/LiveOps/Storage/LiveOpsJournalStorageLogic.mlua");
  const journalWrite = methodBody(journalStorage, "Write");
  for (const pattern of [/tagged\[DataStorageKeyInfo\(key/, /TransactSetByInfoAndWait\(tagged\)/,
    /saved\[i\]\.Key/]) {
    if (!pattern.test(journalWrite)) fail(`journal-backed atomic persistence missing: ${pattern}`);
  }
  const manager = read("RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua");
  const bootstrap = methodBody(manager, "RunBootstrapMigrationStages");
  if (bootstrap.indexOf("MigrateCore") > bootstrap.indexOf("MigrateDomainPayloads")) fail("receipt migration follows resource eviction");
  if (bootstrap.indexOf("HydrateDomains") < 0 || bootstrap.indexOf("HydrateDomains") > bootstrap.indexOf("CommitBootstrapWrites")) {
    fail("bootstrap writes precede semantic validation");
  }
  const domains = readCsv("RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv");
  for (const domain of domains) {
    if (!["PRESERVE", "SELECTIVE", "RESET", "DRAIN", "REVIEW"].includes(domain.lifecyclePolicy)) {
      fail(`missing explicit lifecycle policy: ${domain.domainKey}`);
    }
  }

  const products = readCsv("RootDesk/MyDesk/Data/Catalogs/ShopProductData.csv");
  const chargeProducts = products.filter((row) => row.category === "CHARGE");
  if (chargeProducts.length !== 6) fail(`expected 6 retained Dimension Crystal charge packages, found ${chargeProducts.length}`);
  const expectedChargeTiers = [
    ["1BFMEVQ54", 2, 100, 0],
    ["DCW2GCWB3", 8, 400, 0],
    ["RNVS9ZA2E", 35, 1600, 8.5714285714],
    ["BGA2UUQ8N", 82, 3600, 12.1951219512],
    ["3CXXH0I1H", 125, 5200, 16.8],
    ["GX06MGNN4", 250, 10000, 20],
  ];
  for (let index = 0; index < expectedChargeTiers.length; index += 1) {
    const [productId, quantity, price, discount] = expectedChargeTiers[index];
    const product = chargeProducts.find((row) => row.productId === productId);
    if (!product || Number(product.quantity) !== quantity || Number(product.price) !== price) {
      fail(`Dimension Crystal tier drift: ${productId}`);
      continue;
    }
    const actualDiscount = 100 - (Number(product.price) / (Number(product.quantity) * 50) * 100);
    if (Math.abs(actualDiscount - discount) > 0.0001) {
      fail(`Dimension Crystal discount drift: ${productId}:${actualDiscount}`);
    }
  }
  for (const product of chargeProducts) {
    // `grantKind=WALLET` + `walletKey` became `grantKind=ITEM` + `grantItemId` when the shop stopped
    // naming a store: a product now names a ledger id and the ledger decides where it lands.
    if (product.currencyKey !== "world_coin" || product.grantKind !== "ITEM"
      || product.grantItemId !== "dimension_crystal" || product.maxOrderQuantity !== "1") {
      fail(`invalid Dimension Crystal charge package contract: ${product.productId}`);
    }
  }
  const crystalShopProducts = products.filter((row) => row.category === "CASH" && row.grantKind !== "MONTHLY" && row.enabled === "true");
  if (crystalShopProducts.length === 0) fail("no enabled Dimension Crystal shop products found");
  for (const product of crystalShopProducts) {
    if (product.currencyKey !== "dimension_crystal") {
      fail(`shop product does not use Dimension Crystals: ${product.productId}`);
    }
  }

  const worldConfig = JSON.parse(read("Global/WorldConfig.config"));
  const configText = JSON.stringify(worldConfig);
  if (!/"PlayerEntityAuthorityCheck":true/.test(configText)) {
    fail("WorldConfig.PlayerEntityAuthorityCheck must be true for WorldShop");
  }
} catch (error) {
  fail(error.message);
}

const result = { ok: failures.length === 0, failures };
console.log(JSON.stringify(result, null, 2));
if (!result.ok) process.exitCode = 1;
