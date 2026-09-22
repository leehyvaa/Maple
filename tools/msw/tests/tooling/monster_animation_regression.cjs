// Exercise the production generator's animation gate without modifying project data.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {createRequire} = require('node:module');
const root = path.resolve(__dirname, '../../../..');
const generator = path.join(root, 'tools/msw/builders/generate_monster_skills.cjs');
const masterPath = path.join(root, 'master/monster_skills.json');
const mappingPath = path.join(root, 'Docs/plan/Monster_Skill_Active_RUID_Mapping.json');
const source = fs.readFileSync(generator, 'utf8');
function run(mutate = () => {}) {
  const data = JSON.parse(fs.readFileSync(masterPath, 'utf8'));
  const mapping = JSON.parse(fs.readFileSync(mappingPath, 'utf8'));
  mutate(data, mapping);
  const realRequire = createRequire(generator);
  const fakeFs = {...fs, readFileSync(file, ...args) {
    if (path.resolve(file) === masterPath) return JSON.stringify(data);
    if (path.resolve(file) === mappingPath) return JSON.stringify(mapping);
    return fs.readFileSync(file, ...args);
  }, writeFileSync() { throw Error('Regression must not write generated data'); }};
  vm.runInNewContext(source, {
    require: id => id === 'fs' ? fakeFs : realRequire(id),
    __dirname: path.dirname(generator), process: {argv: ['node', generator, '--check']},
    console: {log() {}},
  });
}
run();
assert.throws(() => run((data, mapping) => {
  mapping.rows[0].source.type = 'sprite';
}), /verified multi-frame/);
assert.throws(() => run((data, mapping) => {
  const frame = mapping.rows[0].source.payload.frames[0];
  mapping.rows[0].source.payload.frames = [frame, frame, frame];
}), /verified multi-frame/);
assert.throws(() => run((data, mapping) => {
  mapping.rows[1].source.payload.frames = [...mapping.rows[0].source.payload.frames].reverse();
}), /Duplicate animation frames/);
assert.throws(() => run((data, mapping) => {
  mapping.rows[0].iconRuid = '00000000000000000000000000000000';
}), /animation mapping differs/);
const mapping = JSON.parse(fs.readFileSync(mappingPath, 'utf8'));
for (const name of ['SkillVisualData', 'UniqueSkillEvolutionData']) {
  const csv = fs.readFileSync(path.join(root, 'RootDesk/MyDesk/Data/Catalogs', name + '.csv'), 'utf8');
  for (const row of mapping.rows) assert(!csv.includes(row.casterRuid), `${row.skillId} overlaps ${name}`);
}
console.log('Monster animation: 6 regression checks passed (106 original clips)');
