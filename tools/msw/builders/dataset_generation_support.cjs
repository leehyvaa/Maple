"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { randomUUID } = require("node:crypto");
const { types } = require("node:util");

function invariant(condition, message) {
  if (!condition) throw new Error(message);
}

function parseCsvLine(line) {
  const values = [];
  let value = "";
  let quoted = false;
  for (let index = 0; index < line.length; index += 1) {
    const char = line[index];
    if (quoted) {
      if (char === '"' && line[index + 1] === '"') {
        value += '"';
        index += 1;
      } else if (char === '"') {
        quoted = false;
      } else {
        value += char;
      }
    } else if (char === '"') {
      quoted = true;
    } else if (char === ",") {
      values.push(value);
      value = "";
    } else {
      value += char;
    }
  }
  invariant(!quoted, "CSV row has an unterminated quoted cell");
  values.push(value);
  return values;
}

function parseCsvText(text, source = "<memory>") {
  const normalized = String(text).replace(/^\uFEFF/, "");
  // Split logical records, not physical lines. Keep embedded CR/LF bytes intact;
  // parseCsvLine remains the single owner of cell decoding and quote validation.
  const lines = [];
  let recordStart = 0;
  let quoted = false;
  for (let index = 0; index < normalized.length; index += 1) {
    const char = normalized[index];
    if (char === '"') {
      if (quoted && normalized[index + 1] === '"') index += 1;
      else quoted = !quoted;
    } else if (char === "\n" && !quoted) {
      const recordEnd = normalized[index - 1] === "\r" ? index - 1 : index;
      lines.push(normalized.slice(recordStart, recordEnd));
      recordStart = index + 1;
    }
  }
  lines.push(normalized.slice(recordStart));
  while (lines.length > 0 && lines.at(-1) === "") lines.pop();
  invariant(lines.length > 0, `${source}: CSV is empty`);
  const headers = parseCsvLine(lines[0]);
  invariant(headers.length > 0 && headers.every(Boolean), `${source}: CSV has an empty header`);
  invariant(new Set(headers).size === headers.length, `${source}: CSV has duplicate headers`);
  const rows = lines.slice(1).map((line, rowIndex) => {
    const values = parseCsvLine(line);
    invariant(values.length === headers.length,
      `${source}: row ${rowIndex + 2} has ${values.length} cells; expected ${headers.length}`);
    return Object.fromEntries(headers.map((header, index) => [header, values[index]]));
  });
  return { source, headers, rows };
}

function readCsv(filePath) {
  return parseCsvText(fs.readFileSync(filePath, "utf8"), filePath);
}

function csvCell(value) {
  const text = value === undefined || value === null ? "" : String(value);
  return /[",\r\n]|^\s|\s$/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

function serializeCsv(headers, rows, options = {}) {
  invariant(Array.isArray(headers) && headers.length > 0, "CSV headers are required");
  invariant(new Set(headers).size === headers.length, "CSV headers must be unique");
  const newline = options.newline === "\r\n" ? "\r\n" : "\n";
  const lines = [headers.map(csvCell).join(",")];
  for (const row of rows) {
    const record = headers.map((header) => csvCell(row[header])).join(",");
    // An empty single-column row must survive the trailing blank-record policy.
    lines.push(record === "" ? '""' : record);
  }
  const suffix = options.finalNewline === false ? "" : newline;
  return `${options.bom ? "\uFEFF" : ""}${lines.join(newline)}${suffix}`;
}

function existingTextFormat(filePath, fallback = {}) {
  if (!fs.existsSync(filePath)) {
    return { bom: fallback.bom === true, newline: fallback.newline || "\n", finalNewline: fallback.finalNewline !== false };
  }
  const buffer = fs.readFileSync(filePath);
  const text = buffer.toString("utf8");
  return {
    bom: buffer.length >= 3 && buffer[0] === 0xef && buffer[1] === 0xbb && buffer[2] === 0xbf,
    newline: text.includes("\r\n") ? "\r\n" : "\n",
    finalNewline: text.endsWith("\n"),
  };
}

function expectHeaders(table, expected, label = table.source) {
  invariant(JSON.stringify(table.headers) === JSON.stringify(expected),
    `${label}: expected headers ${expected.join(",")}; got ${table.headers.join(",")}`);
}

function indexBy(rows, keyName, label) {
  const result = new Map();
  for (const [index, row] of rows.entries()) {
    const key = row[keyName];
    invariant(typeof key === "string" && key !== "", `${label}: row ${index + 2} has an empty ${keyName}`);
    invariant(!result.has(key), `${label}: duplicate ${keyName} ${key}`);
    result.set(key, row);
  }
  return result;
}

function readManifest(dataDir) {
  const table = readCsv(path.join(dataDir, "DataSetManifestData.csv"));
  for (const column of ["dataSetName", "category", "primaryKey", "minRows", "cardinalityMode", "maintainerNote"]) {
    invariant(table.headers.includes(column), `dataset manifest: missing required column ${column}`);
  }
  const entries = indexBy(table.rows, "dataSetName", "dataset manifest");
  for (const [name, row] of entries) {
    const minimum = Number(row.minRows);
    invariant(Number.isInteger(minimum) && minimum >= 0, `dataset manifest: ${name} has invalid minRows ${row.minRows}`);
    invariant(row.cardinalityMode === "MINIMUM" || row.cardinalityMode === "EXACT",
      `dataset manifest: ${name} has invalid cardinalityMode ${row.cardinalityMode}`);
    row.minimum = minimum;
  }
  return entries;
}

function requireMinimum(manifest, dataSetName, rows) {
  const entry = manifest.get(dataSetName);
  invariant(entry, `dataset manifest is missing ${dataSetName}`);
  if (entry.cardinalityMode === "EXACT") {
    invariant(rows.length === entry.minimum,
      `${dataSetName}: expected exactly ${entry.minimum} rows; got ${rows.length}`);
  } else {
    invariant(entry.cardinalityMode === "MINIMUM", `${dataSetName}: unsupported cardinalityMode ${entry.cardinalityMode}`);
    invariant(rows.length >= entry.minimum,
      `${dataSetName}: expected at least ${entry.minimum} rows; got ${rows.length}`);
  }
}

function isInside(parent, candidate) {
  const relative = path.relative(parent, candidate);
  return relative === "" || (!relative.startsWith(`..${path.sep}`) && relative !== ".." && !path.isAbsolute(relative));
}

function parseGenerationArgs(argv, options) {
  let mode = "dry-run";
  let stagingDir = null;
  let selected = false;
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (arg === "--dry-run") {
      invariant(!selected, "Choose only one of --dry-run, --check, --staging-dir, or --publish");
      selected = true;
      mode = "dry-run";
    } else if (arg === "--check") {
      invariant(!selected, "Choose only one of --dry-run, --check, --staging-dir, or --publish");
      selected = true;
      mode = "check";
    } else if (arg === "--publish") {
      invariant(!selected, "Choose only one of --dry-run, --check, --staging-dir, or --publish");
      selected = true;
      mode = "publish";
    } else if (arg === "--staging-dir") {
      invariant(!selected, "Choose only one of --dry-run, --check, --staging-dir, or --publish");
      invariant(argv[index + 1], "--staging-dir requires a path");
      selected = true;
      mode = "staging";
      stagingDir = path.resolve(options.rootDir, argv[index + 1]);
      index += 1;
    } else {
      throw new Error(`Unknown option: ${arg}`);
    }
  }
  if (stagingDir !== null) {
    const liveDir = path.resolve(options.liveDir);
    invariant(!isInside(liveDir, stagingDir), "The staging directory must be outside the live dataset directory");
  }
  return { mode, stagingDir };
}

function normalizedOutputEntries(liveDir, outputs) {
  invariant(types.isMap(outputs), "outputs must be a Map of relative paths to content");
  const resolvedLiveDir = path.resolve(liveDir);
  return [...outputs.entries()].map(([relativePath, content]) => {
    invariant(typeof relativePath === "string" && relativePath !== "", "output path is required");
    invariant(!path.isAbsolute(relativePath), `output path must be relative: ${relativePath}`);
    const target = path.resolve(resolvedLiveDir, relativePath);
    invariant(isInside(resolvedLiveDir, target) && target !== resolvedLiveDir,
      `output path escapes the live dataset directory: ${relativePath}`);
    const buffer = Buffer.isBuffer(content) ? content : Buffer.from(String(content), "utf8");
    const original = fs.existsSync(target) ? fs.readFileSync(target) : null;
    return { relativePath, target, buffer, original, changed: original === null || !original.equals(buffer) };
  });
}

function writeStagingDirectory(stagingDir, entries) {
  for (const entry of entries) {
    const target = path.join(stagingDir, entry.relativePath);
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.writeFileSync(target, entry.buffer);
    invariant(fs.readFileSync(target).equals(entry.buffer), `staging verification failed: ${entry.relativePath}`);
  }
}

function atomicReplace(target, buffer) {
  fs.mkdirSync(path.dirname(target), { recursive: true });
  const temporary = `${target}.tmp-${randomUUID()}`;
  try {
    fs.writeFileSync(temporary, buffer);
    fs.renameSync(temporary, target);
  } finally {
    if (fs.existsSync(temporary)) fs.rmSync(temporary, { force: true });
  }
}

function publishTransaction(liveDir, entries, label) {
  const changed = entries.filter((entry) => entry.changed);
  if (changed.length === 0) return;
  const transactionDir = path.join(path.dirname(path.resolve(liveDir)), `.${label}-stage-${randomUUID()}`);
  const applied = [];
  try {
    writeStagingDirectory(transactionDir, changed);
    for (const entry of changed) {
      const staged = fs.readFileSync(path.join(transactionDir, entry.relativePath));
      atomicReplace(entry.target, staged);
      applied.push(entry);
    }
  } catch (error) {
    for (const entry of applied.reverse()) {
      if (entry.original === null) fs.rmSync(entry.target, { force: true });
      else atomicReplace(entry.target, entry.original);
    }
    throw error;
  } finally {
    fs.rmSync(transactionDir, { recursive: true, force: true });
  }
}

function finalizeOutputs(options) {
  const entries = normalizedOutputEntries(options.liveDir, options.outputs);
  if (options.mode.mode === "check") {
    const changed = entries.filter((entry) => entry.changed).map((entry) => entry.relativePath);
    if (changed.length > 0) throw new Error(`CHECK_DIFF ${changed.join(",")}`);
  } else if (options.mode.mode === "staging") {
    writeStagingDirectory(options.mode.stagingDir, entries);
  } else if (options.mode.mode === "publish") {
    publishTransaction(options.liveDir, entries, options.label || "dataset-generation");
  }
  return {
    mode: options.mode.mode,
    stagingDir: options.mode.stagingDir,
    outputs: entries.length,
    changed: entries.filter((entry) => entry.changed).map((entry) => entry.relativePath),
    unchanged: entries.filter((entry) => !entry.changed).map((entry) => entry.relativePath),
  };
}

module.exports = {
  invariant,
  parseCsvLine,
  parseCsvText,
  readCsv,
  csvCell,
  serializeCsv,
  existingTextFormat,
  expectHeaders,
  indexBy,
  readManifest,
  requireMinimum,
  parseGenerationArgs,
  // Exported so tools that write a single file outside the live dataset directory (for example the
  // master/ generator-input recovery tools) still get write-then-rename semantics instead of a raw
  // writeFileSync. finalizeOutputs only covers the live-dataset transaction case.
  atomicReplace,
  finalizeOutputs,
};
