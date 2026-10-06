"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { readCsv } = require("../builders/dataset_generation_support.cjs");
const { localeFormatFailures } = require("../lib/locale_catalog.cjs");

const part1 = require("./part1.cjs");
const part2 = require("./part2.cjs");
const part3 = require("./part3.cjs");
const part4 = require("./part4.cjs");
const part5 = require("./part5.cjs");
const part6 = require("./part6.cjs");
const part7 = require("./part7.cjs");

const combined = {
  ...part1,
  ...part2,
  ...part3,
  ...part4,
  ...part5,
  ...part6,
  ...part7
};

const csvPath = path.resolve(__dirname, "../../../RootDesk/MyDesk/Data/Catalogs/LocaleGeneratedUIData.csv");
const table = readCsv(csvPath);

console.log("Original CSV row count:", table.rows.length);
console.log("Combined translation count:", Object.keys(combined).length);

const TARGET_LOCALES = ["ja", "zh-cn", "zh-tw", "es"];
let missingKeys = [];
let hangulErrors = [];
let emptyErrors = [];
let formatErrors = [];

for (const row of table.rows) {
  const trans = combined[row.Key];
  if (!trans) {
    missingKeys.push(row.Key);
    continue;
  }
  for (const loc of TARGET_LOCALES) {
    const val = trans[loc];
    if (val === undefined || val === null || val === "") {
      emptyErrors.push(`EMPTY:${row.Key}:${loc}`);
    } else if (/[가-힣]/.test(val)) {
      hangulErrors.push(`HANGUL:${row.Key}:${loc}:${val}`);
    }
  }

  const testRow = {
    ...row,
    ja: trans.ja,
    "zh-cn": trans["zh-cn"],
    "zh-tw": trans["zh-tw"],
    es: trans.es
  };
  const fe = localeFormatFailures(testRow, TARGET_LOCALES);
  if (fe.length > 0) {
    formatErrors.push(...fe);
  }
}

console.log("Missing keys:", missingKeys.length);
if (missingKeys.length > 0) console.log("Missing:", missingKeys);

console.log("Empty errors:", emptyErrors.length);
if (emptyErrors.length > 0) console.log("Empty:", emptyErrors);

console.log("Hangul errors:", hangulErrors.length);
if (hangulErrors.length > 0) console.log("Hangul:", hangulErrors);

console.log("Format errors:", formatErrors.length);
if (formatErrors.length > 0) console.log("Format:", formatErrors);

if (missingKeys.length === 0 && emptyErrors.length === 0 && hangulErrors.length === 0 && formatErrors.length === 0) {
  const outputPath = path.resolve(__dirname, "LocaleGeneratedUIData.json");
  fs.writeFileSync(outputPath, JSON.stringify(combined, null, 2), "utf8");
  console.log("Successfully wrote:", outputPath);
} else {
  console.error("Validation failed! Fix issues before writing.");
  process.exit(1);
}
