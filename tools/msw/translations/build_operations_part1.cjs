"use strict";

const fs = require("node:fs");
const path = require("node:path");

const commands = require("./part1_data_commands.cjs");
const admin = require("./part1_data_admin.cjs");
const examples = require("./part1_data_examples.cjs");
const { translateTitle } = require("./part1_data_titles.cjs");
const copies1 = require("./part1_data_copies_1.cjs");
const copies2 = require("./part1_data_copies_2.cjs");
const copies3 = require("./part1_data_copies_3.cjs");

const copiesMap = { ...copies1, ...copies2, ...copies3 };

const inputPath = path.resolve(__dirname, "Operations_input_part1.json");
const outputPath = path.resolve(__dirname, "Operations_output_part1.json");

const input = JSON.parse(fs.readFileSync(inputPath, "utf8"));
console.log(`Loaded ${input.length} input rows.`);

const output = {};
let missingCount = 0;
const errors = [];

for (const row of input) {
  let trans = null;

  if (commands[row.Key]) {
    trans = commands[row.Key];
  } else if (admin[row.Key]) {
    trans = admin[row.Key];
  } else if (examples[row.Key]) {
    trans = examples[row.Key];
  } else if (row.Key.startsWith("ui.ops.tour.title.")) {
    trans = translateTitle(row.ko);
  } else if (row.Key.startsWith("ui.ops.tour.copy.")) {
    trans = copiesMap[row.ko];
    if (!trans) {
      console.error(`Missing copy translation for: "${row.ko}" (Key: ${row.Key})`);
      missingCount++;
    }
  } else {
    console.error(`Unrecognized Key pattern: ${row.Key}`);
    missingCount++;
  }

  if (trans) {
    for (const lang of ["ja", "zh-cn", "zh-tw", "es"]) {
      const val = trans[lang];
      if (val === undefined || val === null || val === "") {
        errors.push(`EMPTY:${row.Key}:${lang}`);
      } else if (/[가-힣]/.test(val)) {
        errors.push(`CONTAINS_HANGUL:${row.Key}:${lang}:${val}`);
      }
    }
    output[row.Key] = trans;
  }
}

if (missingCount > 0) {
  console.error(`Total missing translations: ${missingCount}`);
  process.exit(1);
}

if (errors.length > 0) {
  console.error(`Validation errors found: ${errors.length}`);
  for (const err of errors) {
    console.error("  ", err);
  }
  process.exit(1);
}

fs.writeFileSync(outputPath, JSON.stringify(output, null, 2), "utf8");
console.log(`Successfully generated ${Object.keys(output).length} translations in ${outputPath}`);
