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


const source=read('SkillSourceData'), visual=read('SkillSourceVisualData'), animations=read('SkillSourceAnimationData');
const keys=new Set(source.map(x=>x.sourceSkillKey));
assert.equal(keys.size,source.length);
assert.equal(new Set(visual.map(x=>x.sourceSkillKey)).size,source.length);
assert.equal(visual.length,source.length);
const counts={};
for(const [i,row] of source.entries()) {
  assert.equal(Number(row.sortOrder),i+1);
  assert.ok(row.displayName && row.jobBranch && row.jobLine);
  assert.ok(['ACTIVE','PASSIVE'].includes(row.skillKind));
  assert.ok(Number.isInteger(Number(row.maxLevel)) && Number(row.maxLevel)>0);
  assert.ok(row.sourceSkillId==='' || /^\d+$/.test(row.sourceSkillId));
  assert.ok(Array.isArray(JSON.parse(row.levelFactsJson)));
  assert.ok(new URL(row.sourceUrl).pathname.startsWith('/api/skills_tree/'));
  counts[row.family]=(counts[row.family]||0)+1;
}
for(const [family,min] of Object.entries({'전사':102,'도적':56,'궁수':56,'마법사':85,'해적':58})) assert.ok(counts[family]>=min,family);
assert.ok(new Set(source.map(x=>x.jobBranch)).size>=12);
const clips={}; const animationKeys=new Set(); const ruids=new Set();
for(const row of animations) {
  assert.ok(keys.has(row.sourceSkillKey));
  assert.ok(!animationKeys.has(row.animationKey)); animationKeys.add(row.animationKey);
  assert.equal(row.animationKey,row.sourceSkillKey+':'+row.relativePath);
  assert.ok(row.relativePath);
  assert.match(row.animationRuid,/^[a-f0-9]{32}$/); ruids.add(row.animationRuid);
  assert.ok(Number.isInteger(Number(row.frameCount)) && Number(row.frameCount)>=0);
  (clips[row.sourceSkillKey] ||= []).push(row);
}
for(const row of visual) {
  assert.ok(keys.has(row.sourceSkillKey));
  const names = JSON.parse(row.resourceNamesJson);
  assert.ok(names && typeof names === 'object' && !Array.isArray(names));
  assert.ok(Object.values(names).every(values => Array.isArray(values) && values.every(value => typeof value === 'string')));
  assert.equal(Number(row.animationCount),(clips[row.sourceSkillKey]||[]).length);
  if(row.matchStatus==='NOT_FOUND') {
    assert.equal(row.resourcePackId+row.iconImageRuid,'');
    assert.equal(Number(row.animationCount),0);
    assert.equal(row.animationStatus,'RESOURCE_NOT_FOUND');
  } else {
    assert.ok(['EXACT_ID','ID_MATCH_NAME_CHANGED','NAME_MATCH_DIFFERENT_ID'].includes(row.matchStatus));
    assert.ok(row.resourcePackId);
    if(row.iconImageRuid) assert.match(row.iconImageRuid,/^[a-f0-9]{32}$/);
    assert.equal(row.animationStatus,Number(row.animationCount)>0?'AVAILABLE':'NO_ANIMATION_IN_PACK');
  }
}
assert.ok(animations.length>=694 && ruids.size>=501,'Imported animation coverage');
console.log(JSON.stringify({ok:true,rows:source.length,families:counts,animationReferences:animations.length,uniqueClips:ruids.size},null,2));
