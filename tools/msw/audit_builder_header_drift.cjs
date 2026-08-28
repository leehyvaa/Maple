// Compares the header list build_dungeon_hidden_boss_data.cjs writes against the
// header actually shipped in each CSV, so column-dropping drift is visible before the builder runs.
const fs = require('node:fs');
const path = require('node:path');

const ROOT = 'C:/DungeonExplorers';
const OUT = path.join(ROOT, 'RootDesk/MyDesk/Data/Catalogs');
const BUILDER = path.join(ROOT, 'tools/msw/builders/build_dungeon_hidden_boss_data.cjs');

const src = fs.readFileSync(BUILDER, 'utf8');
const declared = new Map();
const re = /write\(\s*"([A-Za-z]+)"\s*,\s*\[([^\]]*)\]/g;
let m;
while ((m = re.exec(src)) !== null) {
  const cols = m[2].split(',').map((s) => s.trim().replace(/^"|"$/g, '')).filter(Boolean);
  declared.set(m[1], cols);
}
// Tables written with a pass-through header variable rather than a literal list.
const passthrough = [];
const re2 = /write\(\s*"([A-Za-z]+)"\s*,\s*([A-Za-z]+)\.headers/g;
while ((m = re2.exec(src)) !== null) passthrough.push(m[1]);

function shippedHeader(name) {
  const p = path.join(OUT, `${name}.csv`);
  if (!fs.existsSync(p)) return null;
  const raw = fs.readFileSync(p, 'utf8').replace(/^\uFEFF/, '');
  return raw.split(/\r?\n/)[0].split(',');
}

const failures = [];
console.log('--- literal header lists ---');
for (const [name, cols] of declared) {
  const ship = shippedHeader(name);
  if (ship === null) { failures.push(`${name}:SHIPPED_CSV_MISSING`); console.log(`${name}: shipped CSV missing`); continue; }
  const missing = ship.filter((c) => !cols.includes(c));
  const extra = cols.filter((c) => !ship.includes(c));
  const verdict = missing.length === 0 && extra.length === 0 ? 'OK' : 'DRIFT';
  if (verdict === 'DRIFT') {
    failures.push(`${name}:${missing.length ? `WOULD_DROP=[${missing.join(',')}]` : ''}`
      + `${extra.length ? `WOULD_ADD=[${extra.join(',')}]` : ''}`);
  }
  console.log(`${name}: ${verdict}  builder=${cols.length} shipped=${ship.length}`
    + (missing.length ? `  WOULD_DROP=[${missing.join(',')}]` : '')
    + (extra.length ? `  WOULD_ADD=[${extra.join(',')}]` : ''));
}
console.log('--- header pass-through (safe) ---');
console.log(passthrough.join(', ') || '(none)');
console.log(JSON.stringify({ failures }, null, 2));
if (failures.length > 0) process.exit(1);
