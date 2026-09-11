"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { parseGenerationArgs, finalizeOutputs } = require("./dataset_generation_support.cjs");
const { loadLocaleCatalog } = require("../lib/locale_catalog.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const CATALOG = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const TARGET = path.join(CATALOG, "LocalizedUIBindingData.csv");
const mode = parseGenerationArgs(process.argv.slice(2), { rootDir: ROOT, liveDir: CATALOG });

function parseCsv(text) {
  const rows = []; let row = []; let field = ""; let quoted = false;
  for (let i = 0; i < text.length; i += 1) {
    const c = text[i];
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { field += '"'; i += 1; }
      else if (c === '"') quoted = false; else field += c;
    } else if (c === '"') quoted = true;
    else if (c === ",") { row.push(field); field = ""; }
    else if (c === "\n") { row.push(field.replace(/\r$/, "")); rows.push(row); row = []; field = ""; }
    else field += c;
  }
  if (field || row.length) { row.push(field.replace(/\r$/, "")); rows.push(row); }
  return rows;
}
function objects(file) {
  const rows = parseCsv(fs.readFileSync(file, "utf8")); const head = rows[0] || [];
  if (head[0]) head[0] = head[0].replace(/^\uFEFF/, "");
  return rows.slice(1).filter((r) => r.some(Boolean)).map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] || ""])));
}

const localeCatalog = loadLocaleCatalog(CATALOG, { rootDir: ROOT, strict: true });
const locales = localeCatalog.rows;
const localeByKey = new Map(locales.map((r) => [r.Key, r]));
const keysByText = new Map();
for (const locale of locales) for (const value of [locale.Source, locale.ko, locale.en]) {
  if (!value) continue;
  if (!keysByText.has(value)) keysByText.set(value, []);
  keysByText.get(value).push(locale.Key);
}
const oldRows = objects(TARGET);
const oldByPath = new Map(oldRows.map((r) => [r.uiPath, r.localeKey]));
const nodes = [];
for (const fileName of fs.readdirSync(path.join(ROOT, "ui")).filter((n) => n.endsWith(".ui")).sort()) {
  const builder = UIBuilder.load(path.join(ROOT, "ui", fileName));
  const uiName = fileName.replace(/\.ui$/, "");
  for (const entity of builder.listEntities()) {
    const renderer = builder.getComponent(entity.path, "MOD.Core.TextGUIRendererComponent")
      || builder.getComponent(entity.path, "MOD.Core.TextComponent");
    const value = renderer?.Text || ""; if (!value) continue;
    nodes.push({ path: entity.path, uiName, entityName: entity.name, value, isLocalizationKey: renderer.IsLocalizationKey === true });
  }
}

const resolvedByPath = new Map();
for (const node of nodes) {
  let localeKey = oldByPath.get(node.path);
  if (!localeByKey.has(localeKey) && localeByKey.has(node.value)) localeKey = node.value;
  if (!localeByKey.has(localeKey)) {
    const exact = [...new Set(keysByText.get(node.value) || [])];
    if (exact.length === 1) localeKey = exact[0];
  }
  if (localeByKey.has(localeKey)) resolvedByPath.set(node.path, localeKey);
}

// Resolve same-named nodes to a fixed point in one run. The previous implementation
// used only the prior output for this propagation, so every publish unlocked another
// layer and the generator never became immediately idempotent.
let changed = true;
while (changed) {
  changed = false;
  const keysByUiAndName = new Map();
  for (const node of nodes) {
    const localeKey = resolvedByPath.get(node.path);
    if (!localeKey) continue;
    const nameKey = `${node.uiName}:${node.entityName}`;
    if (!keysByUiAndName.has(nameKey)) keysByUiAndName.set(nameKey, new Set());
    keysByUiAndName.get(nameKey).add(localeKey);
  }
  for (const node of nodes) {
    if (resolvedByPath.has(node.path)) continue;
    const candidates = [...(keysByUiAndName.get(`${node.uiName}:${node.entityName}`) || [])];
    if (candidates.length === 1) {
      resolvedByPath.set(node.path, candidates[0]);
      changed = true;
    }
  }
}

const bindings = nodes.filter((node) => resolvedByPath.has(node.path))
  .map((node) => ({ uiPath: node.path, localeKey: resolvedByPath.get(node.path) }));
const unresolved = nodes.filter((node) => node.isLocalizationKey && !resolvedByPath.has(node.path))
  .map((node) => ({ path: node.path, text: node.value }));
if (unresolved.length) {
  console.error(JSON.stringify({ ok: false, unresolvedCount: unresolved.length, unresolved: unresolved.slice(0, 100) }, null, 2));
  process.exit(1);
}
const uniqueBindings = [...new Map(bindings.map((r) => [r.uiPath, r])).values()];
uniqueBindings.sort((a, b) => a.uiPath.localeCompare(b.uiPath));
const csv = ["uiPath,localeKey", ...uniqueBindings.map((r) => `${r.uiPath},${r.localeKey}`)].join("\n") + "\n";
const manifestPath = path.join(CATALOG, "DataSetManifestData.csv");
const manifest = fs.readFileSync(manifestPath, "utf8").replace(/(LocalizedUIBindingData,SYSTEM,uiPath,)\d+/, "$1" + uniqueBindings.length);
const result = finalizeOutputs({ liveDir: CATALOG, outputs: new Map([[path.basename(TARGET), csv], ["DataSetManifestData.csv", manifest]]), mode, label: "localized-ui-bindings" });
console.log(JSON.stringify({ ok: true, bindings: uniqueBindings.length, ...result }));
