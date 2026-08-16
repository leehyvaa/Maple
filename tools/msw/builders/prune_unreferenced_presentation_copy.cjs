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
const REVIEWED_KEYS = Object.freeze([
  "ui.auto.001", "ui.auto.002",
  "ui.manual.042", "ui.manual.170", "ui.manual.node_function_choice_title",
  "ui.character.041",
  "ui.skillchoice.024", "ui.skillchoice.025", "ui.skillchoice.052",
  "ui.p2.common.refresh",
  "ui.shop.004", "ui.shop.017", "ui.shop.018",
  "ui.shop.024", "ui.shop.025", "ui.shop.026", "ui.shop.027", "ui.shop.028",
  "ui.shop.029", "ui.shop.030", "ui.shop.031", "ui.shop.032", "ui.shop.042",
  "ui.facility.115",
  "ui.headquarters.020", "ui.headquarters.083", "ui.headquarters.084",
  "ui.headquarters.085", "ui.headquarters.095", "ui.headquarters.105",
  "ui.headquarters.106", "ui.headquarters.107",
  "ui.maintenance.009", "ui.maintenance.010", "ui.maintenance.019",
  "ui.maintenance.020", "ui.maintenance.050", "ui.maintenance.052",
  "ui.maintenance.070", "ui.maintenance.078",
]);

invariant(REVIEWED_KEYS.length === 40 && new Set(REVIEWED_KEYS).size === REVIEWED_KEYS.length,
  "Reviewed presentation-copy cleanup list must contain exactly 40 unique keys");

const mode = parseGenerationArgs(process.argv.slice(2), { rootDir: ROOT, liveDir: DATA_DIR });
const catalog = loadLocaleCatalog(DATA_DIR, { rootDir: ROOT, strict: true });
const reviewed = new Set(REVIEWED_KEYS);
const present = REVIEWED_KEYS.filter((key) => catalog.byKey.has(key));
invariant(present.length === 0 || present.length === REVIEWED_KEYS.length,
  `Reviewed presentation cleanup is partially applied: ${present.length}/${REVIEWED_KEYS.length} keys remain`);
const alreadyPruned = present.length === 0;

const bindingPath = path.join(DATA_DIR, "LocalizedUIBindingData.csv");
const boundKeys = new Set(readCsv(bindingPath).rows.map((row) => row.localeKey));
for (const key of present) invariant(!boundKeys.has(key), `Refusing to prune bound UI key: ${key}`);

const localeCsvPaths = new Set(catalog.datasets.map((dataset) => path.resolve(dataset.csvPath)));
const contentPath = path.join(DATA_DIR, "ContentLocaleKeys.csv");
const excluded = new Set([...localeCsvPaths, path.resolve(bindingPath), path.resolve(contentPath)]);
const referenceFiles = [
  ...walkFiles(path.join(ROOT, "RootDesk", "MyDesk"), ".mlua"),
  ...walkFiles(path.join(ROOT, "RootDesk", "MyDesk", "Data"), ".csv"),
].filter((file) => !excluded.has(path.resolve(file)));
for (const file of referenceFiles) {
  const text = fs.readFileSync(file, "utf8");
  for (const key of present) {
    invariant(!text.includes(key),
      `Refusing to prune referenced presentation key ${key} from ${path.relative(ROOT, file)}`);
  }
}

const outputs = new Map();
for (const dataset of catalog.datasets) {
  const removed = dataset.table.rows.filter((row) => reviewed.has(row.Key)).length;
  if (removed === 0) continue;
  const rows = dataset.table.rows.filter((row) => !reviewed.has(row.Key));
  outputs.set(`${dataset.datasetName}.csv`, serializeCsv(dataset.table.headers, rows,
    existingTextFormat(dataset.csvPath, { bom: true, newline: "\r\n", finalNewline: true })));
}

const contentTable = readCsv(contentPath);
const contentRows = contentTable.rows.filter((row) => !reviewed.has(row.localeKey));
invariant(contentTable.rows.length - contentRows.length === present.length,
  "ContentLocaleKeys presentation prune count drift");
const expectedUnion = catalog.rows.filter((row) => !reviewed.has(row.Key)).map((row) => row.Key).sort();
const prunedContract = contentRows.map((row) => row.localeKey).sort();
invariant(JSON.stringify(expectedUnion) === JSON.stringify(prunedContract),
  "Pruned ContentLocaleKeys differs from the locale union");
outputs.set("ContentLocaleKeys.csv", serializeCsv(contentTable.headers, contentRows,
  existingTextFormat(contentPath, { bom: true, newline: "\r\n", finalNewline: true })));

const generation = finalizeOutputs({
  liveDir: DATA_DIR,
  outputs,
  mode,
  label: "presentation-copy-prune",
});

console.log(JSON.stringify({
  ok: true,
  reviewed: REVIEWED_KEYS.length,
  alreadyPruned,
  removedThisRun: present.length,
  beforeLocaleKeys: catalog.rows.length,
  afterLocaleKeys: expectedUnion.length,
  removed: present,
  generation,
}, null, 2));

module.exports = { REVIEWED_KEYS };
