const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const dataDir = path.resolve(__dirname, '../../RootDesk/MyDesk/Data/Catalogs');

function read(name) {
  const lines = fs.readFileSync(path.join(dataDir, name + '.csv'), 'utf8').trim().split(/\r?\n/);
  function parse(line) {
    const cells = []; let cell = ''; let quoted = false;
    for (let i = 0; i < line.length; i++) {
      const c = line[i];
      if (c === '"' && quoted && line[i + 1] === '"') { cell += '"'; i++; }
      else if (c === '"') quoted = !quoted;
      else if (c === ',' && !quoted) { cells.push(cell); cell = ''; }
      else cell += c;
    }
    assert.equal(quoted, false, 'Unclosed CSV quote');
    return [...cells, cell];
  }
  const headers = parse(lines.shift());
  return lines.map(line => {
    const cells = parse(line);
    assert.equal(cells.length, headers.length, name + ' column count');
    return Object.fromEntries(headers.map((h, i) => [h, cells[i]]));
  });
}

const source = read('WeaponSourceData');
const visuals = read('WeaponSourceVisualData');
const ids = new Set(source.map(x => x.sourceItemId));
assert.equal(ids.size, source.length, 'Duplicate source IDs');
assert.equal(visuals.length, source.length, 'Visual FK coverage');
assert.equal(new Set(visuals.map(x => x.sourceItemId)).size, visuals.length, 'Duplicate visual IDs');
const counts = {};
for (const row of source) {
  assert.match(row.sourceItemId, /^\d{7}$/);
  assert.ok(row.displayName && row.categoryName && row.weaponCategory);
  assert.ok(row.requiredLevel === '' || /^\d+$/.test(row.requiredLevel));
  assert.ok(['AVAILABLE', 'DETAIL_UNAVAILABLE'].includes(row.detailStatus));
  assert.equal(typeof JSON.parse(row.requirementsJson), 'object');
  assert.ok(Array.isArray(JSON.parse(row.sourceStatsJson)));
  assert.ok(row.sourceUrl.endsWith('/item_detail/' + row.sourceItemId));
  counts[row.categoryName] = (counts[row.categoryName] || 0) + 1;
}
const floors = {'한손검':34,'두손검':34,'한손도끼':22,'두손도끼':20,'한손둔기':35,'두손둔기':20,'창':24,'폴암':27,'활':36,'석궁':34,'완드':24,'스태프':31,'단검':49,'아대':49,'너클':19,'총':20};
for (const [category, count] of Object.entries(floors)) assert.ok(counts[category] >= count, category + ' source coverage');
for (const row of visuals) {
  assert.ok(ids.has(row.sourceItemId), 'Unknown visual FK');
  assert.ok(row.searchQuery);
  if (row.matchStatus === 'NOT_FOUND') {
    assert.equal(row.avatarItemRuid + row.avatarSlot + row.iconImageRuid + row.matchedName, '');
  } else {
    assert.ok(['EXACT_KO_NAME', 'TRANSLATED_NAME'].includes(row.matchStatus));
    assert.match(row.avatarItemRuid, /^[a-f0-9]{32}$/);
    assert.ok(['ONE_HANDED_WEAPON', 'TWO_HANDED_WEAPON'].includes(row.avatarSlot));
    assert.equal(row.iconImageRuid, 'thumbnail://' + row.avatarItemRuid);
    assert.ok(row.matchedName);
  }
}
console.log(JSON.stringify({ok:true, rows:source.length, categories:counts, matched:visuals.filter(x=>x.avatarItemRuid).length, unresolved:visuals.filter(x=>x.matchStatus==='NOT_FOUND').length, unavailableDetails:source.filter(x=>x.detailStatus==='DETAIL_UNAVAILABLE').length}, null, 2));
