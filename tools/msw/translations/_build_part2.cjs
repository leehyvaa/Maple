const fs = require('fs');
const path = require('path');
const { localeFormatFailures } = require('../lib/locale_catalog.cjs');

const inputPath = path.resolve('tools/msw/translations/Operations_input_part2.json');
const outputPath = path.resolve('tools/msw/translations/Operations_output_part2.json');

const input = JSON.parse(fs.readFileSync(inputPath, 'utf8'));

const d1 = require('./_part2_data_1.cjs');
const d2 = require('./_part2_data_2.cjs');
const d3 = require('./_part2_data_3.cjs');
const d4 = require('./_part2_data_4.cjs');

const merged = Object.assign({}, d1, d2, d3, d4);
const locales = ['ja', 'zh-cn', 'zh-tw', 'es'];

console.log('Input count:', input.length);
console.log('Merged output count:', Object.keys(merged).length);

const errors = [];

// 1. Check all input keys exist
for (const item of input) {
  const trans = merged[item.Key];
  if (!trans) {
    errors.push(`MISSING_KEY:${item.Key}`);
    continue;
  }
  for (const loc of locales) {
    const val = trans[loc];
    if (val === undefined || val === null || val === '') {
      errors.push(`EMPTY_VAL:${item.Key}:${loc}`);
      continue;
    }
    if (/[가-힣]/.test(val)) {
      errors.push(`CONTAINS_HANGUL:${item.Key}:${loc}:${val}`);
    }
  }

  // Format signature check
  const rowForCheck = {
    Key: item.Key,
    ko: item.ko,
    ...trans
  };
  const fmtErrors = localeFormatFailures(rowForCheck, locales);
  if (fmtErrors.length > 0) {
    errors.push(...fmtErrors);
  }
}

// 2. Check for extra keys
for (const key of Object.keys(merged)) {
  if (!input.find(i => i.Key === key)) {
    errors.push(`EXTRA_KEY:${key}`);
  }
}

if (errors.length > 0) {
  console.error(`Found ${errors.length} validation errors:`);
  errors.forEach(e => console.error('  ', e));
  process.exit(1);
} else {
  console.log('All checks passed cleanly! Writing output to:', outputPath);
  fs.writeFileSync(outputPath, JSON.stringify(merged, null, 2), 'utf8');
  console.log('Successfully written Operations_output_part2.json!');
}
