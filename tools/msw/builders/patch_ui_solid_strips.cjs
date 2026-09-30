'use strict';
const fs = require('node:fs');
const {UIBuilder} = require('./lib/project_ui_builder.cjs');
const {applyProgressPolicy} = require('./lib/ui_progress_policy.cjs');
const {applySolidStripPolicy} = require('./lib/ui_solid_strip_policy.cjs');
let screens = 0, surfaces = 0;
for (const name of fs.readdirSync('ui').filter(n => n.endsWith('.ui'))) {
  const file = 'ui/' + name, b = UIBuilder.read(file);
  const changed = [...applyProgressPolicy(b), ...applySolidStripPolicy(b)];
  if (!changed.length) continue;
  b.write(file); screens++; surfaces += new Set(changed).size;
  console.log(`${name}: ${new Set(changed).size} solid surfaces`);
}
console.log(`Updated ${screens} screens / ${surfaces} surfaces`);
