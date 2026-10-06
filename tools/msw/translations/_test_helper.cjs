// Validation test helper
const fs = require('fs');
const path = require('path');
const input = JSON.parse(fs.readFileSync('tools/msw/translations/Operations_input_part2.json', 'utf8'));
console.log('Loaded input count:', input.length);
