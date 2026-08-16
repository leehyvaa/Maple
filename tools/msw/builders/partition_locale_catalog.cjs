#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const {
  invariant,
  serializeCsv,
  existingTextFormat,
  readCsv,
  parseGenerationArgs,
  finalizeOutputs,
} = require("./dataset_generation_support.cjs");
const { loadLocaleCatalog, readExpectedCoreVersion, walkFiles } = require("../lib/locale_catalog.cjs");
const { CONTRACT, evaluateLocaleRoutes } = require("../lib/locale_partition_contract.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const DATA_DIR = path.join(ROOT, "RootDesk", "MyDesk", "Data", "Catalogs");
const SOURCE_NAME = "LocaleData";
const mode = parseGenerationArgs(process.argv.slice(2), { rootDir: ROOT, liveDir: DATA_DIR });

function stableHash(rows, headers) {
  const canonical = [...rows]
    .sort((left, right) => left.Key.localeCompare(right.Key, "en"))
    .map((row) => headers.map((header) => row[header] || ""));
  return crypto.createHash("sha256").update(JSON.stringify(canonical)).digest("hex");
}

function wrapperText(definition, expectedCoreVersion) {
  const metadata = {
    Id: "",
    GameId: "",
    EntryKey: `localedataset://${definition.id}`,
    ContentType: "x-mod/localedataset",
    Content: "",
    Usage: 0,
    UsePublish: 1,
    UseService: 0,
    CoreVersion: expectedCoreVersion,
    StudioVersion: "0.1.0.0",
    DynamicLoading: 0,
    ContentProto: {
      Use: "Json",
      Json: {
        name: definition.name,
        id: definition.id,
        serveronly: false,
        syncDataSetWebUrl: "",
        iswebsync: false,
      },
    },
  };
  return `${JSON.stringify(metadata, null, 2)}\n`;
}

const catalog = loadLocaleCatalog(DATA_DIR, { rootDir: ROOT, strict: true });
const routes = evaluateLocaleRoutes(catalog.entries, CONTRACT, { enforceLayout: false });
invariant(routes.diagnostics.length === 0, `Locale ownership routing failed:\n${routes.diagnostics.join("\n")}`);
invariant(routes.assigned === catalog.entries.length, "Every locale key must have exactly one target");
const headers = ["Key", "Source", "Note", ...catalog.localeColumns];
const sourceFormatPath = catalog.datasets.find((dataset) => dataset.datasetName === SOURCE_NAME)?.csvPath
  || catalog.datasets[0]?.csvPath;
invariant(sourceFormatPath, "Locale catalog has no source CSV format");
const fallbackFormat = existingTextFormat(sourceFormatPath, { bom: true, newline: "\r\n", finalNewline: true });
const rowsByTarget = new Map(CONTRACT.targets.map((target) => [target, []]));
for (const entry of catalog.entries) rowsByTarget.get(routes.assignments.get(entry.key).target).push(entry.row);
for (const rows of rowsByTarget.values()) rows.sort((left, right) => left.Key.localeCompare(right.Key, "en"));

const expectedCoreVersion = readExpectedCoreVersion(ROOT);
const outputs = new Map();
for (const definition of CONTRACT.datasets) {
  const csvPath = path.join(DATA_DIR, `${definition.name}.csv`);
  const wrapperPath = path.join(DATA_DIR, `${definition.name}.localedataset`);
  outputs.set(`${definition.name}.csv`, serializeCsv(headers, rowsByTarget.get(definition.name),
    existingTextFormat(csvPath, fallbackFormat)));
  const expectedWrapper = wrapperText(definition, expectedCoreVersion);
  if (fs.existsSync(wrapperPath)) {
    const existing = JSON.parse(fs.readFileSync(wrapperPath, "utf8"));
    invariant(existing.ContentProto?.Json?.id === definition.id,
      `${definition.name}: existing UUID differs from the partition contract`);
    invariant(existing.ContentProto?.Json?.name === definition.name,
      `${definition.name}: existing declared name differs from the partition contract`);
  }
  outputs.set(`${definition.name}.localedataset`, expectedWrapper);
}

if (CONTRACT.layout === "single") {
  const sourceCsvPath = path.join(DATA_DIR, `${SOURCE_NAME}.csv`);
  outputs.set(`${SOURCE_NAME}.csv`, serializeCsv(headers, [], existingTextFormat(sourceCsvPath, fallbackFormat)));
}

const unionRows = [...rowsByTarget.values()].flat();
const beforeHash = stableHash(catalog.rows, headers);
const afterHash = stableHash(unionRows, headers);
invariant(unionRows.length === catalog.rows.length, "Partition row count drift");
invariant(beforeHash === afterHash, "Partition value drift");
const contentKeys = readCsv(path.join(DATA_DIR, "ContentLocaleKeys.csv")).rows.map((row) => row.localeKey);
invariant(contentKeys.length === unionRows.length, "ContentLocaleKeys row count differs from locale union");
invariant(JSON.stringify([...contentKeys].sort()) === JSON.stringify(unionRows.map((row) => row.Key).sort()),
  "ContentLocaleKeys differs from locale union");

const generatedUiKeys = new Set(rowsByTarget.get("LocaleGeneratedUIData").map((row) => row.Key));
const bindingKeys = new Set(readCsv(path.join(DATA_DIR, "LocalizedUIBindingData.csv")).rows
  .map((row) => row.localeKey)
  .filter((key) => generatedUiKeys.has(key)));
const dynamicKeys = new Set();
for (const file of walkFiles(path.join(ROOT, "RootDesk", "MyDesk"), ".mlua")) {
  const text = fs.readFileSync(file, "utf8");
  for (const match of text.matchAll(/_PresentationCopyCatalogLogic:Text\("(ui\.asset\.[^"]+)"\)/g)) {
    if (generatedUiKeys.has(match[1])) dynamicKeys.add(match[1]);
  }
}
const unreferencedGeneratedUiKeys = [...generatedUiKeys]
  .filter((key) => !bindingKeys.has(key) && !dynamicKeys.has(key))
  .sort((left, right) => left.localeCompare(right, "en"));

const generation = finalizeOutputs({
  liveDir: DATA_DIR,
  outputs,
  mode,
  label: "locale-partition",
});

console.log(JSON.stringify({
  ok: true,
  contractVersion: CONTRACT.version,
  sourceLayout: CONTRACT.layout,
  localeColumns: catalog.localeColumns,
  beforeRows: catalog.rows.length,
  afterRows: unionRows.length,
  beforeHash,
  afterHash,
  counts: Object.fromEntries([...rowsByTarget].map(([name, rows]) => [name, rows.length])),
  generatedUiOwnership: {
    total: generatedUiKeys.size,
    bound: bindingKeys.size,
    dynamic: dynamicKeys.size,
    unreferencedCandidates: unreferencedGeneratedUiKeys.length,
    sample: unreferencedGeneratedUiKeys.slice(0, 20),
  },
  generation,
}, null, 2));
