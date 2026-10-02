"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { readCsv } = require("../builders/dataset_generation_support.cjs");

const BASE_HEADERS = Object.freeze(["Key", "Source", "Note"]);
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function mergeGeneratedLocaleRow(current, desired, localeColumns, requiredLocaleColumns = localeColumns) {
  const row = { ...current, ...desired, Source: desired.ko };
  for (const locale of localeColumns) {
    if (locale === "ko" || locale === "en") continue;
    if (current && current.ko !== desired.ko && current[locale] && !desired[locale]) {
      throw new Error(`LOCALE_RETRANSLATION_REQUIRED:${desired.Key}:${locale}`);
    }
    if (!row[locale]) {
      if (requiredLocaleColumns.includes(locale)) throw new Error(`LOCALE_TRANSLATION_REQUIRED:${desired.Key}:${locale}`);
      row[locale] = "";
    }
  }
  return row;
}

function localeFormatFailures(row, localeColumns) {
  const signature = value => ({
    printf: (value.match(/%(?:[-+ #0]*\d*(?:\.\d+)?[cdiouxXeEfgGqs%])/g) || []).filter(x => x !== "%%"),
    arguments: [...new Set([...value.matchAll(/\{([A-Za-z_][\w]*|\d+)(?=[:}])/g)].map(m => m[1]))].sort(),
    tags: value.match(/<\/?(?:b|i|u|s|color|size|sprite|font|alpha|align|voffset|space|cspace|mspace|nobr|br)(?=[=\s/>])[^>]*>/gi) || [],
    newlines: (value.match(/\\n|\r?\n/g) || []).length,
  });
  const expected = signature(row.ko || "");
  const failures = [];
  for (const locale of localeColumns) {
    if (locale === "ko") continue;
    if (!row[locale]) continue; // Enabled empty cells are rejected by the catalog gate.
    const actual = signature(row[locale] || "");
    for (const field of Object.keys(expected)) {
      // Ordinary prose/native ordinal formats may contain "% of" or "% for".
      if (field === "printf" && expected.printf.length === 0) continue;
      // Existing English copy intentionally wraps some lists differently.
      if (field === "newlines" && locale === "en") continue;
      if (JSON.stringify(expected[field]) !== JSON.stringify(actual[field])) {
        failures.push(`LOCALE_FORMAT_MISMATCH:${row.Key}:${locale}:${field}`);
      }
    }
  }
  return failures;
}

function relativeLabel(rootDir, filePath) {
  return path.relative(rootDir, filePath).replaceAll("\\", "/");
}

function walkFiles(directory, extension, out = []) {
  if (!fs.existsSync(directory)) return out;
  const entries = fs.readdirSync(directory, { withFileTypes: true })
    .sort((left, right) => left.name.localeCompare(right.name, "en"));
  for (const entry of entries) {
    const absolute = path.join(directory, entry.name);
    if (entry.isDirectory()) walkFiles(absolute, extension, out);
    else if (entry.isFile() && entry.name.endsWith(extension)) out.push(absolute);
  }
  return out;
}

function readExpectedCoreVersion(rootDir) {
  const configPath = path.join(rootDir, "Environment", "config");
  const config = JSON.parse(fs.readFileSync(configPath, "utf8"));
  if (typeof config.CoreVersion !== "string" || config.CoreVersion === "") {
    throw new Error(`CORE_VERSION_CONFIG:${relativeLabel(rootDir, configPath)}`);
  }
  return config.CoreVersion;
}

function readLanguageColumns(catalogRoot, enabledOnly) {
  const languagePath = path.join(catalogRoot, "LanguageOptionData.csv");
  if (!fs.existsSync(languagePath)) return null;
  const languageTable = readCsv(languagePath);
  if (!languageTable.headers.includes("localeId") || !languageTable.headers.includes("enabled")) {
    throw new Error("LOCALE_LANGUAGE_OPTION_SCHEMA:LanguageOptionData.csv");
  }
  return languageTable.rows
    .filter((row) => !enabledOnly || String(row.enabled).toLowerCase() === "true")
    .map((row) => row.localeId);
}

function readEnabledLocaleColumns(catalogRoot) {
  return readLanguageColumns(catalogRoot, true);
}

function loadLocaleCatalog(catalogRoot, options = {}) {
  const rootDir = path.resolve(options.rootDir || path.join(catalogRoot, "../../../.."));
  const resolvedCatalogRoot = path.resolve(catalogRoot);
  const diagnostics = [];
  const datasets = [];
  const entries = [];
  const byKey = new Map();
  const provenanceByKey = new Map();
  const datasetNames = new Map();
  const datasetIds = new Map();
  const expectedCoreVersion = options.expectedCoreVersion === undefined
    ? readExpectedCoreVersion(rootDir)
    : options.expectedCoreVersion;
  let expectedLocaleColumns = options.expectedLocaleColumns || readLanguageColumns(resolvedCatalogRoot, false);
  const enabledLocaleColumns = options.requiredLocaleColumns || readEnabledLocaleColumns(resolvedCatalogRoot);
  const wrappers = walkFiles(resolvedCatalogRoot, ".localedataset");

  if (wrappers.length === 0) diagnostics.push("LOCALE_DATASET_MISSING");

  for (const wrapperPath of wrappers) {
    const basePath = wrapperPath.slice(0, -".localedataset".length);
    const csvPath = `${basePath}.csv`;
    const wrapperLabel = relativeLabel(rootDir, wrapperPath);
    const csvLabel = relativeLabel(rootDir, csvPath);
    const fileName = path.basename(basePath);
    if (!fs.existsSync(csvPath)) {
      diagnostics.push(`LOCALE_DATASET_PAIR_MISSING:${wrapperLabel}`);
      continue;
    }

    let metadata;
    try {
      metadata = JSON.parse(fs.readFileSync(wrapperPath, "utf8"));
    } catch (error) {
      diagnostics.push(`LOCALE_DATASET_JSON:${wrapperLabel}:${error.message}`);
      continue;
    }

    const id = metadata.ContentProto?.Json?.id || "";
    const datasetName = metadata.ContentProto?.Json?.name || "";
    const entryKey = metadata.EntryKey || "";
    if (!entryKey.startsWith("localedataset://") || id !== entryKey.slice("localedataset://".length) || !UUID_PATTERN.test(id)) {
      diagnostics.push(`LOCALE_DATASET_META:${wrapperLabel}`);
    }
    if (metadata.ContentType !== "x-mod/localedataset" || typeof metadata.ContentProto?.Json?.serveronly !== "boolean") {
      diagnostics.push(`LOCALE_DATASET_CONTRACT:${wrapperLabel}`);
    }
    if (expectedCoreVersion !== null && metadata.CoreVersion !== expectedCoreVersion) {
      diagnostics.push(`LOCALE_DATASET_CORE_VERSION:${wrapperLabel}:expected=${expectedCoreVersion}:actual=${metadata.CoreVersion || ""}`);
    }
    if (metadata.ContentProto?.Json?.serveronly !== false) {
      diagnostics.push(`LOCALE_DATASET_SERVERONLY:${wrapperLabel}`);
    }
    if (datasetName !== fileName) diagnostics.push(`LOCALE_DATASET_NAME:${wrapperLabel}:declared=${datasetName}`);
    if (datasetNames.has(datasetName)) {
      diagnostics.push(`LOCALE_DATASET_DECLARED_NAME_DUPLICATE:${datasetName}:${wrapperLabel}<->${datasetNames.get(datasetName)}`);
    } else if (datasetName !== "") {
      datasetNames.set(datasetName, wrapperLabel);
    }
    if (datasetIds.has(id)) {
      diagnostics.push(`DATASET_UUID_DUPLICATE:${wrapperLabel}<->${datasetIds.get(id)}`);
    } else if (id !== "") {
      datasetIds.set(id, wrapperLabel);
    }

    let table;
    try {
      table = readCsv(csvPath);
    } catch (error) {
      diagnostics.push(`LOCALE_DATASET_CSV:${csvLabel}:${error.message}`);
      continue;
    }
    if (JSON.stringify(table.headers.slice(0, BASE_HEADERS.length)) !== JSON.stringify(BASE_HEADERS)
      || table.headers.length <= BASE_HEADERS.length) {
      diagnostics.push(`LOCALE_DATASET_SCHEMA_DRIFT:${csvLabel}:headers=${table.headers.join(",")}`);
      continue;
    }
    const localeColumns = table.headers.slice(BASE_HEADERS.length);
    if (expectedLocaleColumns === null) expectedLocaleColumns = localeColumns;
    if (JSON.stringify(localeColumns) !== JSON.stringify(expectedLocaleColumns)) {
      diagnostics.push(`LOCALE_LANGUAGE_COLUMNS_DRIFT:${csvLabel}:expected=${expectedLocaleColumns.join(",")}:actual=${localeColumns.join(",")}`);
    }

    const dataset = { datasetName, wrapperPath, csvPath, wrapperLabel, csvLabel, metadata, table, localeColumns };
    datasets.push(dataset);
    let previousKey = null;
    const keysInFile = new Set();
    for (const [rowIndex, row] of table.rows.entries()) {
      const rowNumber = rowIndex + 2;
      const key = row.Key || "";
      const provenance = { datasetName, csvPath, csvLabel, rowNumber };
      if (key === "") diagnostics.push(`LOCALE_KEY_EMPTY:${csvLabel}:row=${rowNumber}`);
      if ((row.Source || "") === "" || (row.Note || "") === "") {
        diagnostics.push(`LOCALE_METADATA_EMPTY:${csvLabel}:row=${rowNumber}:key=${key}`);
      }
      for (const localeColumn of localeColumns) {
        if ((enabledLocaleColumns || localeColumns).includes(localeColumn) && (row[localeColumn] || "") === "") {
          diagnostics.push(`LOCALE_VALUE_EMPTY:${csvLabel}:row=${rowNumber}:key=${key}:locale=${localeColumn}`);
        }
      }
      if (keysInFile.has(key)) diagnostics.push(`LOCALE_KEY_DUPLICATE:${csvLabel}:row=${rowNumber}:key=${key}`);
      keysInFile.add(key);
      if (previousKey !== null && previousKey.localeCompare(key, "en") > 0) {
        diagnostics.push(`LOCALE_KEY_UNSORTED:${csvLabel}:row=${rowNumber}:previous=${previousKey}:key=${key}`);
      }
      previousKey = key;
      if (byKey.has(key)) {
        const previous = provenanceByKey.get(key);
        if (previous.csvPath !== csvPath) {
          diagnostics.push(`LOCALE_KEY_DUPLICATE_CROSS_FILE:${key}:${previous.csvLabel}:${previous.rowNumber}<->${csvLabel}:${rowNumber}`);
        }
      } else if (key !== "") {
        byKey.set(key, row);
        provenanceByKey.set(key, provenance);
      }
      entries.push({ key, row, ...provenance });
    }
  }

  const catalog = {
    rootDir,
    catalogRoot: resolvedCatalogRoot,
    expectedCoreVersion,
    localeColumns: expectedLocaleColumns || [],
    enabledLocaleColumns: enabledLocaleColumns || expectedLocaleColumns || [],
    datasets,
    entries,
    rows: entries.map((entry) => entry.row),
    byKey,
    provenanceByKey,
    diagnostics,
  };
  if (options.strict === true && diagnostics.length > 0) {
    throw new Error(`Locale catalog validation failed:\n${diagnostics.join("\n")}`);
  }
  return catalog;
}

module.exports = {
  mergeGeneratedLocaleRow,
  localeFormatFailures,
  BASE_HEADERS,
  walkFiles,
  readExpectedCoreVersion,
  readEnabledLocaleColumns,
  loadLocaleCatalog,
};
