"use strict";

const fs = require("node:fs");
const path = require("node:path");
const normalize = source => source.replace(/\s+/g, " ").trim();
const keyOf = (file, row) => JSON.stringify([file, row.method, row.value, row.occurrence,
  row.sourceOccurrence || 1, normalize(row.source)]);

function loadTuningLineExceptions(root) {
  const file = path.join(root, "tools/msw/fixtures/tuning_line_exceptions.json");
  const entries = new Map();
  const seen = new Set();
  if (fs.existsSync(file)) {
    const data = JSON.parse(fs.readFileSync(file, "utf8"));
    if (data.schema !== "tuning-line-exceptions/v1" || !Array.isArray(data.entries)) {
      throw new Error("TUNING_EXCEPTION_INVALID_SCHEMA");
    }
    for (const row of data.entries) {
      if (!row || !/^RootDesk\/MyDesk\/.+\.mlua$/.test(row.file || "")
        || row.file.split("/").includes("..") || row.file.includes("\\")
        || typeof row.method !== "string" || !/^[A-Za-z0-9_]*$/.test(row.method)
        || typeof row.source !== "string" || normalize(row.source) === ""
        || typeof row.value !== "string" || !/^\d+(?:\.\d+)?$/.test(row.value)
        || !Number.isInteger(row.occurrence) || row.occurrence < 1
        || !Number.isInteger(row.sourceOccurrence || 1) || (row.sourceOccurrence || 1) < 1
        || !/^J[1-5]$/.test(row.judgement || "")
        || typeof row.reason !== "string" || !row.reason.trim()
        || !/^\d{4}-\d{2}-\d{2}$/.test(row.registeredAt || "")) {
        throw new Error("TUNING_EXCEPTION_INVALID_ENTRY: " + JSON.stringify(row));
      }
      const key = keyOf(row.file, row);
      if (entries.has(key)) throw new Error("TUNING_EXCEPTION_DUPLICATE: " + key);
      entries.set(key, row);
    }
  }
  return {
    match(file, row) {
      const key = keyOf(file, row);
      const entry = entries.get(key);
      if (!entry) return null;
      seen.add(key);
      return { judgement: entry.judgement, reason: entry.reason };
    },
    validate() {
      return [...entries].filter(([key]) => !seen.has(key)).map(([, row]) => ({
        code: "TUNING_EXCEPTION_STALE", file: row.file, method: row.method,
        value: row.value, occurrence: row.occurrence, sourceOccurrence: row.sourceOccurrence || 1,
        source: row.source,
      }));
    },
  };
}

module.exports = { loadTuningLineExceptions, keyOf, normalize };
