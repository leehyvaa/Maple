const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { loadLocaleCatalog, localeFormatFailures } = require("./lib/locale_catalog.cjs");
const { evaluateLocaleRoutes } = require("./lib/locale_partition_contract.cjs");
const { shopCopyFailures } = require("./lib/shop_locale_contract.cjs");
const { textContractFailures } = require("./lib/ui_localization_contract.cjs");

const root = path.resolve(__dirname, "..", "..");
const catalogRoot = path.join(root, "RootDesk", "MyDesk", "Data", "Catalogs");
const failures = [];

function parseCsv(text) {
  const rows = [];
  let row = [];
  let field = "";
  let quoted = false;
  for (let index = 0; index < text.length; index += 1) {
    const character = text[index];
    if (quoted) {
      if (character === "\"" && text[index + 1] === "\"") {
        field += "\"";
        index += 1;
      } else if (character === "\"") {
        quoted = false;
      } else {
        field += character;
      }
    } else if (character === "\"") {
      quoted = true;
    } else if (character === ",") {
      row.push(field);
      field = "";
    } else if (character === "\n") {
      row.push(field.replace(/\r$/, ""));
      rows.push(row);
      row = [];
      field = "";
    } else {
      field += character;
    }
  }
  if (field.length > 0 || row.length > 0) {
    row.push(field.replace(/\r$/, ""));
    rows.push(row);
  }
  if (rows[0]?.[0]) rows[0][0] = rows[0][0].replace(/^\uFEFF/, "");
  return rows;
}

function readCsv(name) {
  return parseCsv(fs.readFileSync(path.join(catalogRoot, name), "utf8"));
}

function objects(rows) {
  const header = rows[0] || [];
  return rows.slice(1).filter((row) => row.some((cell) => cell !== ""))
    .map((row) => Object.fromEntries(header.map((column, index) => [column, row[index] || ""])));
}

const localeCatalog = loadLocaleCatalog(catalogRoot, { rootDir: root });
failures.push(...localeCatalog.diagnostics);
const localeRoutes = evaluateLocaleRoutes(localeCatalog.entries, undefined, {
  datasetNames: localeCatalog.datasets.map((dataset) => dataset.datasetName),
});
failures.push(...localeRoutes.diagnostics);
const localeRows = localeCatalog.rows;
const languageRows = objects(readCsv("LanguageOptionData.csv"))
  .filter((row) => row.enabled.toLowerCase() === "true");
const bindingRows = objects(readCsv("LocalizedUIBindingData.csv"));
const shopRows = objects(readCsv("ShopProductData.csv"))
  .filter((row) => row.enabled.toLowerCase() === "true");
const deterministicContentCatalogs = [
  { file: "DungeonCatalogData.csv", namespace: "dungeon", id: "dungeonId" },
  { file: "ExplorationWeeklyModifierData.csv", namespace: "modifier", id: "modifierId" },
  { file: "TrapData.csv", namespace: "trap", id: "trapId" },
  { file: "ChampionsSquadSlotData.csv", namespace: "champions_slot", id: "slotIndex" },
  { file: "EntitlementProductData.csv", namespace: "entitlement", id: "productKind" },
];
const contentKeys = readCsv("ContentLocaleKeys.csv").slice(1)
  .map((row) => row[0]).filter(Boolean);
const localeByKey = localeCatalog.byKey;
for (const row of localeRows) {
  if (row.Source !== row.ko) failures.push(`LOCALE_SOURCE_NOT_KOREAN:${row.Key}`);
  failures.push(...localeFormatFailures(row, localeCatalog.localeColumns));
}
const registeredKeys = new Set(contentKeys);
for (const key of localeByKey.keys()) {
  if (!registeredKeys.has(key)) failures.push(`LOCALE_KEY_UNREGISTERED:${key}`);
}
for (const key of registeredKeys) {
  if (!localeByKey.has(key)) failures.push(`LOCALE_KEY_ORPHAN:${key}`);
}

for (const product of shopRows) {
  failures.push(...shopCopyFailures(product, localeByKey));
  const currencyKey = `shop.currency.${product.currencyKey.toLowerCase()}`;
  if (!localeByKey.has(currencyKey)) failures.push(`LOCALE_SHOP_CURRENCY_KEY_MISSING:${product.currencyKey}`);
  // Reads `grantItemId`: the column was renamed from `walletKey` when shop grants moved from the
  // wallet store to ledger-routed ITEM grants. Left on the old name this check silently became a
  // no-op -- `product.walletKey` is always undefined now, so every row skipped validation and the
  // gate reported clean. The `shop.wallet.*` key prefix itself is kept as-is: renaming it would
  // churn the locale tables and the key registry without changing what is verified.
  if (product.grantItemId) {
    const grantKey = `shop.wallet.${product.grantItemId.toLowerCase()}`;
    if (!localeByKey.has(grantKey)) failures.push(`LOCALE_SHOP_GRANT_KEY_MISSING:${product.grantItemId}`);
  }
}

let deterministicContentRows = 0;
for (const catalog of deterministicContentCatalogs) {
  const rows = objects(readCsv(catalog.file))
    .filter((row) => !row.enabled || row.enabled.toLowerCase() === "true");
  for (const row of rows) {
    deterministicContentRows += 1;
    const id = (row[catalog.id] || "").toLowerCase();
    const key = `${catalog.namespace}.${id}`;
    if (!id) failures.push(`LOCALE_CONTENT_ID_MISSING:${catalog.file}:${catalog.id}`);
    else if (!localeByKey.has(key)) failures.push(`LOCALE_CONTENT_KEY_MISSING:${catalog.file}:${key}`);
    else if (row.displayName && localeByKey.get(key)?.ko !== row.displayName) {
      failures.push(`LOCALE_KO_SOURCE_MISMATCH:${catalog.file}:${id}`);
    }
  }
}

let mappedContentRows = 0;
for (const mapping of [
  {
    sourceFile: "EquipmentCatalogData.csv", sourceId: "legacyAlias",
    localeFile: "EquipmentData.csv", localeId: "equipmentId",
  },
]) {
  const localeMapping = new Map(objects(readCsv(mapping.localeFile))
    .map((row) => [row[mapping.localeId], row.localeKey]));
  const sourceRows = objects(readCsv(mapping.sourceFile))
    .filter((row) => !row.enabled || row.enabled.toLowerCase() === "true");
  for (const row of sourceRows) {
    mappedContentRows += 1;
    const localeKey = localeMapping.get(row[mapping.sourceId]) || "";
    if (!localeKey) {
      failures.push(`LOCALE_CONTENT_MAPPING_MISSING:${mapping.sourceFile}:${row[mapping.sourceId]}`);
    } else if (!localeByKey.has(localeKey)) {
      failures.push(`LOCALE_CONTENT_KEY_MISSING:${mapping.localeFile}:${localeKey}`);
    } else if (row.displayName && localeByKey.get(localeKey)?.ko !== row.displayName) {
      failures.push(`LOCALE_KO_SOURCE_MISMATCH:${mapping.sourceFile}:${row[mapping.sourceId]}`);
    }
  }
}

for (const file of ["EventData.csv", "EventChoiceData.csv", "MonsterFullData.csv", "SkillPresentationData.csv"]) {
  for (const row of objects(readCsv(file))) {
    if (!localeByKey.has(row.localeKey)) failures.push(`LOCALE_CONTENT_KEY_MISSING:${file}:${row.localeKey}`);
    else if (localeByKey.get(row.localeKey)?.ko !== row.displayName) {
      failures.push(`LOCALE_KO_SOURCE_MISMATCH:${file}:${row.localeKey}`);
    }
  }
}

for (const language of languageRows) {
  if (!localeRows[0] || !(language.localeId in localeRows[0])) {
    failures.push(`LOCALE_COLUMN_MISSING:${language.localeId}`);
    continue;
  }
  for (const row of localeRows) {
    const value = row[language.localeId] || "";
    if (value === "") failures.push(`LOCALE_VALUE_EMPTY:${row.Key}:${language.localeId}`);
    if (language.localeId === "en" && /[가-힣]/.test(value)) {
      failures.push(`LOCALE_ENGLISH_CONTAINS_HANGUL:${row.Key}`);
    }
    if (language.localeId !== "ko" && language.localeId !== "en" && /[가-힣]/.test(value)) {
      failures.push(`LOCALE_TRANSLATION_CONTAINS_HANGUL:${row.Key}:${language.localeId}`);
    }
  }
}

const bindingByPath = new Map();
for (const binding of bindingRows) {
  const identity = `${binding.uiPath}:${binding.textField || "Text"}`;
  if (bindingByPath.has(identity)) failures.push(`LOCALE_UI_PATH_DUPLICATE:${identity}`);
  bindingByPath.set(identity, binding);
  if (!["STATIC", "DYNAMIC"].includes(binding.textMode)) failures.push(`LOCALE_UI_MODE_INVALID:${identity}`);
  if (!localeByKey.has(binding.localeKey)) {
    failures.push(`LOCALE_UI_KEY_MISSING:${binding.uiPath}:${binding.localeKey}`);
  }
}

let uiTextNodes = 0;
for (const fileName of fs.readdirSync(path.join(root, "ui")).filter((name) => name.endsWith(".ui"))) {
  const file = `ui/${fileName}`;
  const builder = UIBuilder.load(path.join(root, file));
  const paths = new Set(builder.listEntities().map((entity) => entity.path));
  for (const entity of builder.listEntities()) {
    const renderer = builder.getComponent(entity.path, "MOD.Core.TextGUIRendererComponent")
      || builder.getComponent(entity.path, "MOD.Core.TextComponent");
    if (renderer) {
      if ((renderer.Text || "") !== "") uiTextNodes += 1;
      failures.push(...textContractFailures({ path: entity.path, field: "Text", component: renderer },
        localeByKey, bindingByPath.get(`${entity.path}:Text`)));
    }
    const input = builder.getComponent(entity.path, "MOD.Core.TextGUIRendererInputComponent")
      || builder.getComponent(entity.path, "MOD.Core.TextInputComponent");
    if (input) failures.push(...textContractFailures({ path: entity.path, field: "PlaceHolder", component: input },
      localeByKey, bindingByPath.get(`${entity.path}:PlaceHolder`)));
  }
  for (const { uiPath } of bindingByPath.values()) {
    if (uiPath.startsWith(`/ui/${fileName.replace(/\.ui$/, "")}/`) && !paths.has(uiPath)) {
      failures.push(`LOCALE_UI_PATH_MISSING:${uiPath}`);
    }
  }
}

const directLocalizationAllowlist = new Set(["PresentationCopyCatalogLogic.mlua", "DungeonDialogUILogic.mlua", "LocalizedUIBindingLogic.mlua"]);
const mluaRoot = path.join(root, "RootDesk", "MyDesk");
function walk(directory) {
  const result = [];
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    const full = path.join(directory, entry.name);
    if (entry.isDirectory()) result.push(...walk(full));
    else if (entry.name.endsWith(".mlua")) result.push(full);
  }
  return result;
}
let dynamicUiSurfaces = 0;
const generatedUiRuntimeReferences = new Set();
for (const file of walk(mluaRoot)) {
  const text = fs.readFileSync(file, "utf8");
  for (const match of text.matchAll(/_PresentationCopyCatalogLogic:(?:Text|Format)\("(ui\.asset\.[^"]+)"(?=\s*[,\)])/g)) {
    generatedUiRuntimeReferences.add(match[1]);
  }
  if (text.includes("_LocalizationService") && !directLocalizationAllowlist.has(path.basename(file))) {
    failures.push(`LOCALE_SERVICE_BYPASS:${path.relative(root, file)}`);
  }
  const executableHangul = text.split(/\r?\n/)
    .filter((line) => !line.trimStart().startsWith("--") && /[가-힣]/.test(line));
  if (executableHangul.length > 0) failures.push(`LOCALE_MLUA_HARDCODE:${path.relative(root, file)}`);
  const dynamicUi = path.basename(file).endsWith("UILogic.mlua")
    && text.includes("_PresentationCopyCatalogLogic:Text")
    && /method void Open\(/.test(text);
  if (dynamicUi) {
    dynamicUiSurfaces += 1;
    if (!text.includes("handler OnLocalizationChanged(UIPresentationEvent event)")) {
      failures.push(`LOCALE_DYNAMIC_UI_REFRESH_MISSING:${path.relative(root, file)}`);
    }
  }
}

const generatedUiBoundKeys = new Set(bindingRows.map((row) => row.localeKey));
for (const row of localeRows) {
  if (!row.Key.startsWith("ui.asset.")) continue;
  if (!generatedUiBoundKeys.has(row.Key) && !generatedUiRuntimeReferences.has(row.Key)) {
    failures.push(`LOCALE_GENERATED_UI_ORPHAN:${row.Key}`);
  }
}

console.log(JSON.stringify({
  ok: failures.length === 0,
  supportedLocales: languageRows.map((row) => row.localeId),
  localeDataSets: localeCatalog.datasets.length,
  localeKeys: localeRows.length,
  routing: {
    layout: localeRoutes.layout,
    assigned: localeRoutes.assigned,
    plannedTargets: localeRoutes.plannedTargets,
  },
  uiBindings: bindingRows.length,
  uiTextNodes,
  shopProducts: shopRows.length,
  deterministicContentCatalogs: deterministicContentCatalogs.length,
  deterministicContentRows,
  mappedContentRows,
  dynamicUiSurfaces,
  failures,
}, null, 2));
process.exitCode = failures.length === 0 ? 0 : 1;
