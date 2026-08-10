"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { parseGenerationArgs, finalizeOutputs } = require("./dataset_generation_support.cjs");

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

const locales = objects(path.join(CATALOG, "LocaleData.csv"));
const localeByKey = new Map(locales.map((r) => [r.Key, r]));
const keysByText = new Map();
for (const locale of locales) for (const value of [locale.Source, locale.ko, locale.en]) {
  if (!value) continue;
  if (!keysByText.has(value)) keysByText.set(value, []);
  keysByText.get(value).push(locale.Key);
}
const oldRows = objects(TARGET);
const oldByPath = new Map(oldRows.map((r) => [r.uiPath, r.localeKey]));
const oldByUiAndName = new Map();
for (const row of oldRows) {
  const parts = row.uiPath.split("/"); const name = parts.at(-1); const ui = parts[2]; const key = `${ui}:${name}`;
  if (!oldByUiAndName.has(key)) oldByUiAndName.set(key, []);
  oldByUiAndName.get(key).push(row.localeKey);
}

const bindings = []; const unresolved = [];
for (const fileName of fs.readdirSync(path.join(ROOT, "ui")).filter((n) => n.endsWith(".ui")).sort()) {
  const builder = UIBuilder.load(path.join(ROOT, "ui", fileName));
  const uiName = fileName.replace(/\.ui$/, "");
  for (const entity of builder.listEntities()) {
    const renderer = builder.getComponent(entity.path, "MOD.Core.TextGUIRendererComponent")
      || builder.getComponent(entity.path, "MOD.Core.TextComponent");
    const value = renderer?.Text || ""; if (!value) continue;
    let localeKey = oldByPath.get(entity.path);
    if (!localeByKey.has(localeKey) && localeByKey.has(value)) localeKey = value;
    if (!localeByKey.has(localeKey)) {
      const exact = [...new Set(keysByText.get(value) || [])];
      if (exact.length === 1) localeKey = exact[0];
    }
    if (!localeByKey.has(localeKey)) {
      const candidates = [...new Set(oldByUiAndName.get(`${uiName}:${entity.name}`) || [])].filter((k) => localeByKey.has(k));
      if (candidates.length === 1) localeKey = candidates[0];
    }
    if (!localeByKey.has(localeKey) && renderer.IsLocalizationKey === true) unresolved.push({ path: entity.path, text: value });
    else if (localeByKey.has(localeKey)) bindings.push({ uiPath: entity.path, localeKey });
  }
}
if (unresolved.length) {
  console.error(JSON.stringify({ ok: false, unresolvedCount: unresolved.length, unresolved: unresolved.slice(0, 100) }, null, 2));
  process.exit(1);
}
const uniqueBindings = [...new Map(bindings.map((r) => [r.uiPath, r])).values()];
uniqueBindings.sort((a, b) => a.uiPath.localeCompare(b.uiPath));
const csv = ["uiPath,localeKey", ...uniqueBindings.map((r) => `${r.uiPath},${r.localeKey}`)].join("\n") + "\n";
const result = finalizeOutputs({ liveDir: CATALOG, outputs: new Map([[path.basename(TARGET), csv]]), mode, label: "localized-ui-bindings" });
console.log(JSON.stringify({ ok: true, bindings: uniqueBindings.length, ...result }));
