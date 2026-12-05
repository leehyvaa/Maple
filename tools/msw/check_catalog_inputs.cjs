"use strict";
// Read-only deployment input validation. This tool creates no fallback datasets.
const fs = require("node:fs");
const path = require("node:path");
const { readCsv } = require("./builders/dataset_generation_support.cjs");

function checkManifest(tables, nativeNames) {
  const issues = [], manifest = tables.get("DataSetManifestData");
  if (!manifest) return [{ code: "MANIFEST_MISSING" }];
  const seen = new Set();
  for (const row of manifest.rows) {
    const name = row.dataSetName, table = tables.get(name), minimum = Number(row.minRows);
    if (!name || seen.has(name)) issues.push({ code: "MANIFEST_NAME_INVALID", name });
    seen.add(name);
    if (String(name || "").startsWith("RLS_") || name === "CatalogReleaseIndexData") issues.push({ code: "REMOVED_FALLBACK_DECLARED", name });
    if (!Number.isSafeInteger(minimum) || minimum < 0 || !["MINIMUM", "EXACT"].includes(row.cardinalityMode)) issues.push({ code: "CARDINALITY_INVALID", name });
    if (name === "DataSetManifestData" && (row.cardinalityMode !== "MINIMUM" || minimum !== manifest.rows.length)) issues.push({ code: "SELF_CARDINALITY_INVALID", minimum, count: manifest.rows.length });
    if (!table || !nativeNames.has(name)) { issues.push({ code: "DECLARED_NATIVE_DATASET_MISSING", name }); continue; }
    const count = table.rows.length;
    if (count < minimum || (row.cardinalityMode === "EXACT" && count !== minimum)) issues.push({ code: "ROW_COUNT_INVALID", name, minimum, count });
    const keys = String(row.primaryKey || "").split(",").map(v => v.trim());
    if (keys.some(key => !key || !table.headers.includes(key))) { issues.push({ code: "PRIMARY_KEY_COLUMN_INVALID", name }); continue; }
    const values = new Set();
    for (const [index, value] of table.rows.entries()) {
      const parts = keys.map(key => value[key]);
      const key = JSON.stringify(parts);
      if (parts.some(part => !part) || values.has(key)) issues.push({ code: "PRIMARY_KEY_INVALID", name, row: index + 2 });
      values.add(key);
    }
  }
  if (!seen.has("DataSetManifestData")) issues.push({ code: "SELF_ENTRY_MISSING" });
  for (const name of nativeNames) if (!seen.has(name)) issues.push({ code: "NATIVE_DATASET_UNDECLARED", name });
  return issues;
}

// Runtime readers deliberately use immutable wire dictionaries. Deployment must
// still reject an edited canonical dictionary instead of hiding it behind them.
function checkCodecAliases(table, expected) {
  const issues = [], codecs = new Map();
  if (!table) return [{ code: "CODEC_ALIAS_TABLE_MISSING" }];
  for (const [index, row] of table.rows.entries()) {
    const codec = row.codecId, order = Number(row.aliasOrder), property = row.propertyName;
    if (!Object.hasOwn(expected, codec) || !Number.isSafeInteger(order) || order < 1 || order > 9999
      || !/^[A-Za-z_][A-Za-z0-9_]*$/.test(property || "") || row.enabled !== "true" || !row.maintainerNote) {
      issues.push({ code: "CODEC_ALIAS_ROW_INVALID", codec, row: index + 2 });
      continue;
    }
    if (!codecs.has(codec)) codecs.set(codec, { orders: new Map(), properties: new Set() });
    const entries = codecs.get(codec);
    if (entries.orders.has(order) || entries.properties.has(property)) issues.push({ code: "CODEC_ALIAS_REUSED", codec, row: index + 2 });
    entries.orders.set(order, property); entries.properties.add(property);
  }
  for (const [codec, expectedFingerprint] of Object.entries(expected)) {
    const entries = codecs.get(codec);
    if (!entries || !entries.orders.size) { issues.push({ code: "CODEC_ALIAS_DICTIONARY_MISSING", codec }); continue; }
    let fingerprint = 17;
    const ordered = [...entries.orders.entries()].sort((a, b) => a[0] - b[0]);
    for (const [index, [order, property]] of ordered.entries()) {
      if (order !== index + 1) issues.push({ code: "CODEC_ALIAS_ORDER_GAP", codec, order });
      for (const byte of Buffer.from(`${order}:${property};`, "utf8")) fingerprint = (fingerprint * 131 + byte) % 2147483647;
    }
    if (fingerprint !== expectedFingerprint) issues.push({ code: "CODEC_ALIAS_FINGERPRINT_MISMATCH", codec, expected: expectedFingerprint, actual: fingerprint });
  }
  return issues;
}

function run(root = process.cwd()) {
  const directory = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
  const tables = new Map(), names = new Set(), issues = [];
  for (const file of fs.readdirSync(directory)) {
    if (file.startsWith("RLS_") || file.startsWith("CatalogReleaseIndexData.")) issues.push({ code: "REMOVED_FALLBACK_ARTIFACT", file });
    if (file.endsWith(".csv")) {
      try { tables.set(file.slice(0, -4), readCsv(path.join(directory, file))); }
      catch (error) { issues.push({ code: "CSV_INVALID", file, detail: error.message }); }
    }
    if (file.endsWith(".userdataset")) {
      try {
        const entry = JSON.parse(fs.readFileSync(path.join(directory, file), "utf8").replace(/^\uFEFF/, ""));
        const native = typeof entry.ContentProto.Json === "string" ? JSON.parse(entry.ContentProto.Json) : entry.ContentProto.Json;
        const name = file.slice(0, -12);
        if (native.name !== name || names.has(name)) issues.push({ code: "NATIVE_NAME_INVALID", file });
        names.add(name);
      } catch (error) { issues.push({ code: "NATIVE_METADATA_INVALID", file, detail: error.message }); }
    }
  }
  issues.push(...checkManifest(tables, names));
  try {
    const released = JSON.parse(fs.readFileSync(path.join(root, "tools/msw/fixtures/resilience/released_alias_faults.json"), "utf8"));
    if (!released.fingerprints || Object.keys(released.fingerprints).length !== 7) throw new Error("Expected seven released wire dictionaries");
    issues.push(...checkCodecAliases(tables.get("PersistenceCodecAliasData"), released.fingerprints));
  } catch (error) { issues.push({ code: "CODEC_ALIAS_BASELINE_INVALID", detail: error.message }); }
  return { ok: issues.length === 0, status: issues.length ? "FAIL" : "PASS", canonicalTables: names.size, csvFiles: tables.size, issues };
}
if (require.main === module) {
  const result = run();
  console.log(JSON.stringify(result));
  if (!result.ok) process.exitCode = 1;
}
module.exports = { checkManifest, checkCodecAliases, run };
