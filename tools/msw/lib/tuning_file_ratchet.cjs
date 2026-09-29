"use strict";
const fs = require("node:fs");
const path = require("node:path");

function tuningFileWarnings(root, rows) {
  const file = path.join(root, "tools/msw/fixtures/tuning_file_baseline.json");
  if (!fs.existsSync(file)) return [];
  const baseline = JSON.parse(fs.readFileSync(file, "utf8"));
  if (baseline.schema !== "tuning-file-baseline/v1" || !baseline.files
      || Array.isArray(baseline.files) || typeof baseline.files !== "object") {
    throw new Error("TUNING_FILE_BASELINE_INVALID");
  }
  for (const [name, count] of Object.entries(baseline.files)) {
    if (!name.startsWith("RootDesk/MyDesk/") || name.includes("..")
        || !Number.isInteger(count) || count < 0) throw new Error("TUNING_FILE_BASELINE_INVALID_ENTRY");
  }
  return rows.flatMap(row => {
    const actual = row.tuningNumberCount;
    const limit = baseline.files[row.file] ?? 0;
    return actual > limit ? [{ code: "TUNING_FILE_REGRESSION", severity: "warning",
      file: row.file, actual, baseline: limit, added: actual - limit }] : [];
  }).sort((a, b) => a.file.localeCompare(b.file));
}

module.exports = { tuningFileWarnings };
