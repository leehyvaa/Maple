#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const {
  invariant,
  readCsv,
  serializeCsv,
  existingTextFormat,
  parseGenerationArgs,
  finalizeOutputs,
} = require("./dataset_generation_support.cjs");
const { loadLocaleCatalog, walkFiles } = require("../lib/locale_catalog.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const DATA_DIR = path.join(ROOT, "RootDesk", "MyDesk", "Data", "Catalogs");
const GENERATED_NAME = "LocaleGeneratedUIData";
const REVIEWED_KEYS = Object.freeze([
  "ui.asset.001", "ui.asset.035",
  "ui.asset.051", "ui.asset.052", "ui.asset.053", "ui.asset.054", "ui.asset.055", "ui.asset.056",
  "ui.asset.071", "ui.asset.072", "ui.asset.074", "ui.asset.075", "ui.asset.087",
  "ui.asset.195", "ui.asset.198", "ui.asset.202", "ui.asset.205", "ui.asset.217", "ui.asset.218",
  "ui.asset.278", "ui.asset.279", "ui.asset.282",
  "ui.asset.284", "ui.asset.285", "ui.asset.286", "ui.asset.287", "ui.asset.288", "ui.asset.289", "ui.asset.290",
  "ui.asset.314", "ui.asset.315", "ui.asset.330", "ui.asset.331", "ui.asset.332", "ui.asset.339",
  "ui.asset.352", "ui.asset.353",
  "ui.asset.359", "ui.asset.360", "ui.asset.361", "ui.asset.362",
  "ui.asset.363", "ui.asset.364", "ui.asset.365", "ui.asset.366",
  "ui.asset.376", "ui.asset.377", "ui.asset.378",
]);

invariant(REVIEWED_KEYS.length === 48 && new Set(REVIEWED_KEYS).size === REVIEWED_KEYS.length,
  "Reviewed locale asset cleanup list must contain exactly 48 unique keys");

const mode = parseGenerationArgs(process.argv.slice(2), { rootDir: ROOT, liveDir: DATA_DIR });
const catalog = loadLocaleCatalog(DATA_DIR, { rootDir: ROOT, strict: true });
const generated = catalog.datasets.find((dataset) => dataset.datasetName === GENERATED_NAME);
invariant(generated, `${GENERATED_NAME}.localedataset is missing`);
const rowsByKey = new Map(generated.table.rows.map((row) => [row.Key, row]));
const presentReviewedKeys = REVIEWED_KEYS.filter((key) => rowsByKey.has(key));
invariant(presentReviewedKeys.length === 0 || presentReviewedKeys.length === REVIEWED_KEYS.length,
  `Reviewed cleanup is partially applied: ${presentReviewedKeys.length}/${REVIEWED_KEYS.length} keys remain`);
const alreadyPruned = presentReviewedKeys.length === 0;

const bindingPath = path.join(DATA_DIR, "LocalizedUIBindingData.csv");
const boundKeys = new Set(readCsv(bindingPath).rows.map((row) => row.localeKey));
for (const key of presentReviewedKeys) invariant(!boundKeys.has(key), `Refusing to prune bound UI key: ${key}`);

const referenceFiles = [
  ...walkFiles(path.join(ROOT, "RootDesk", "MyDesk"), ".mlua"),
  ...walkFiles(path.join(ROOT, "RootDesk", "MyDesk", "Data"), ".csv"),
].filter((file) => ![
  generated.csvPath,
  bindingPath,
  path.join(DATA_DIR, "ContentLocaleKeys.csv"),
].includes(file));
for (const file of referenceFiles) {
  const text = fs.readFileSync(file, "utf8");
  for (const key of presentReviewedKeys) {
    invariant(!text.includes(key), `Refusing to prune referenced locale key ${key} from ${path.relative(ROOT, file)}`);
  }
}

const generatedRows = generated.table.rows.filter((row) => !presentReviewedKeys.includes(row.Key));
invariant(generated.table.rows.length - generatedRows.length === presentReviewedKeys.length,
  "Generated UI locale prune count drift");
const contentPath = path.join(DATA_DIR, "ContentLocaleKeys.csv");
const contentTable = readCsv(contentPath);
const contentRows = contentTable.rows.filter((row) => !presentReviewedKeys.includes(row.localeKey));
invariant(contentTable.rows.length - contentRows.length === presentReviewedKeys.length,
  "ContentLocaleKeys prune count drift");

const expectedUnion = catalog.rows.filter((row) => !presentReviewedKeys.includes(row.Key)).map((row) => row.Key).sort();
const prunedContract = contentRows.map((row) => row.localeKey).sort();
invariant(JSON.stringify(expectedUnion) === JSON.stringify(prunedContract),
  "Pruned ContentLocaleKeys differs from the locale union");

const outputs = new Map([
  [`${GENERATED_NAME}.csv`, serializeCsv(generated.table.headers, generatedRows,
    existingTextFormat(generated.csvPath, { bom: true, newline: "\r\n", finalNewline: true }))],
  ["ContentLocaleKeys.csv", serializeCsv(contentTable.headers, contentRows,
    existingTextFormat(contentPath, { bom: true, newline: "\r\n", finalNewline: true }))],
]);
const generation = finalizeOutputs({
  liveDir: DATA_DIR,
  outputs,
  mode,
  label: "locale-asset-prune",
});

console.log(JSON.stringify({
  ok: true,
  reviewed: REVIEWED_KEYS.length,
  alreadyPruned,
  removedThisRun: presentReviewedKeys.length,
  beforeGeneratedUi: generated.table.rows.length,
  afterGeneratedUi: generatedRows.length,
  beforeLocaleKeys: catalog.rows.length,
  afterLocaleKeys: expectedUnion.length,
  removed: presentReviewedKeys,
  generation,
}, null, 2));

module.exports = { REVIEWED_KEYS };
