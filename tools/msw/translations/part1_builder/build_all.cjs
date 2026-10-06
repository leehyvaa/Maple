"use strict";

const fs = require("fs");
const path = require("path");
const inputData = require("../Adventure_input_part1.json");
const { validateRow, TARGET_LOCALES } = require("../../_locale_merge_validate.cjs");

const meta = require("./meta.js");
const monsters = require("./monsters.js");
const events = require("./events.js");
const uiAuto = require("./ui_auto.js");
const uiAutobattler = require("./ui_autobattler.js");
const uiMisc = require("./ui_misc.js");
const uiDispatch = require("./ui_dispatch.js");

const allTranslations = Object.assign(
  {},
  meta,
  monsters,
  events,
  uiAuto,
  uiAutobattler,
  uiMisc,
  uiDispatch
);

console.log(`Total translated keys: ${Object.keys(allTranslations).length}`);
console.log(`Total input keys: ${inputData.length}`);

if (Object.keys(allTranslations).length !== inputData.length) {
  console.error("Mismatch in key counts!");
}

let totalErrors = 0;
const missingKeys = [];
const extraKeys = new Set(Object.keys(allTranslations));

for (const row of inputData) {
  const trans = allTranslations[row.Key];
  if (!trans) {
    missingKeys.push(row.Key);
    continue;
  }
  extraKeys.delete(row.Key);

  const testRow = { ...row, ...trans };
  const rowErrors = validateRow(testRow);
  if (rowErrors.length > 0) {
    console.error(`Validation error on ${row.Key}:`, rowErrors);
    totalErrors += rowErrors.length;
  }
}

if (missingKeys.length > 0) {
  console.error("Missing keys:", missingKeys);
  totalErrors += missingKeys.length;
}

if (extraKeys.size > 0) {
  console.error("Extra keys:", [...extraKeys]);
  totalErrors += extraKeys.size;
}

if (totalErrors === 0) {
  const outputPath = path.resolve(__dirname, "../Adventure_output_part1.json");
  fs.writeFileSync(outputPath, JSON.stringify(allTranslations, null, 2), "utf8");
  console.log(`Saved clean translation output to ${outputPath}`);
  console.log("ALL 700 ROWS VALIDATED WITH 0 ERRORS!");
} else {
  console.error(`Total validation errors: ${totalErrors}`);
  process.exit(1);
}
