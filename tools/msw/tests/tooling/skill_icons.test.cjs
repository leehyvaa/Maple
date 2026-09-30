const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const {validateSkillIcons} = require('../../builders/lib/skill_icons.cjs');
const {readCsv, serializeCsv} = require('../../builders/dataset_generation_support.cjs');
const project = path.resolve(__dirname, '../../../..');
const catalog = path.join(project, 'RootDesk/MyDesk/Data/Catalogs');
const sources = JSON.parse(fs.readFileSync(path.join(project, 'master/skill_icons.json'), 'utf8'));
const animations = JSON.parse(fs.readFileSync(path.join(project, 'master/monster_skill_animations.json'), 'utf8'));

function fixture(run) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'de-skill-icon-test-'));
  const data = path.join(root, 'RootDesk/MyDesk/Data/Catalogs');
  fs.mkdirSync(data, {recursive: true}); fs.mkdirSync(path.join(root, 'master'));
  const monsters = readCsv(path.join(catalog, 'MonsterSkillData.csv'));
  const uniques = readCsv(path.join(catalog, 'UniqueSkillEvolutionData.csv'));
  const row = {...monsters.rows[0]}, unique = {...uniques.rows[0]};
  const mapping = structuredClone(sources.rows.filter(s => [row.skillId, unique.stageSkillId].includes(s.skillId)));
  const animation = structuredClone(animations.rows.find(s => s.skillId === row.skillId));
  const save = () => {
    fs.writeFileSync(path.join(data, 'MonsterSkillData.csv'), serializeCsv(monsters.headers, [row]));
    fs.writeFileSync(path.join(data, 'UniqueSkillEvolutionData.csv'), serializeCsv(uniques.headers, [unique]));
    fs.writeFileSync(path.join(root, 'master/skill_icons.json'), JSON.stringify({rows: mapping}));
    fs.writeFileSync(path.join(root, 'master/monster_skill_animations.json'), JSON.stringify({rows: [animation]}));
  };
  try { run({root, row, unique, mapping, animation, save}); }
  finally {
    const target = fs.realpathSync(root);
    assert(target.startsWith(path.join(fs.realpathSync(os.tmpdir()), 'de-skill-icon-test-')));
    fs.rmSync(target, {recursive: true, force: true});
  }
}

test('all live skill icons have independent static sources', () => {
  const result = validateSkillIcons(project);
  assert.equal(result.count, result.uniqueImages);
  assert.equal(result.count, result.uniqueRuids);
});

test('reject the formerly permitted animation-thumbnail fallback', () => fixture(f => {
  f.row.iconRuid = f.animation.casterRuid;
  f.animation.iconRuid = f.row.iconRuid;
  f.mapping.splice(f.mapping.findIndex(s => s.skillId === f.row.skillId), 1);
  f.save();
  assert.throws(() => validateSkillIcons(f.root), /missing static skill icon source/);
}));

test('reject non-icon sizes and a generated icon outside D3vBO', () => fixture(f => {
  const source = f.mapping.find(s => s.skillId === f.row.skillId);
  source.width = 320; source.height = 240; f.save();
  assert.throws(() => validateSkillIcons(f.root), /invalid static skill icon source/);
  source.width = source.height = 32;
  source.origin = 'GENERATED_GROUP'; source.groupCode = 'wrong-group';
  source.path = 'Assets/UI/SkillIcons/fixture.png'; f.save();
  assert.throws(() => validateSkillIcons(f.root), /invalid static skill icon source/);
}));

test('verify generated PNG bytes against the reviewed source', () => fixture(f => {
  const source = f.mapping.find(s => s.skillId === f.row.skillId);
  source.origin = 'GENERATED_GROUP'; source.groupCode = 'D3vBO';
  source.path = 'Assets/UI/SkillIcons/fixture.png';
  const target = path.join(f.root, source.path); fs.mkdirSync(path.dirname(target), {recursive: true});
  fs.copyFileSync(path.join(project, 'output/skill-icon-review/images', f.row.iconRuid + '.png'), target);
  f.save(); assert.equal(validateSkillIcons(f.root).count, 2);
  const bytes = fs.readFileSync(target); bytes[bytes.length - 1] ^= 1; fs.writeFileSync(target, bytes);
  assert.throws(() => validateSkillIcons(f.root), /differs from verified source/);
}));
