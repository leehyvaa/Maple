'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {buildRows} = require('./lib/monster_skill_v2_rules.cjs');
const root = path.resolve(__dirname, '../../..');
const file = path.join(root, 'master/monster_skills.json');
const current = JSON.parse(fs.readFileSync(file, 'utf8'));
const plan = JSON.parse(fs.readFileSync(path.join(root, 'master/monster_skill_balance_v2.json'), 'utf8'));
const next = buildRows(current, plan);
// Reserve rows (2026-10-05): dimensional-boss representatives that no combat, drop, pool or level-up uses.
// They stay defined for saved ownership but are not newly obtainable (acquisitionEnabled=false).
const RESERVE = ['skill_monster_boss_dimensional_forest','skill_monster_boss_dimensional_snow',
  'skill_monster_boss_dimensional_lava','skill_monster_boss_dimensional_ruins'];
const reserve = next.filter(row=>row.acquisitionEnabled === false).map(row=>row.skillId).sort();
if (JSON.stringify(reserve) !== JSON.stringify([...RESERVE].sort())) throw Error('Reserve rows mismatch: '+reserve.join(','));
const counts = {};
for (const row of next.filter(row=>row.acquisitionEnabled !== false && !row.parameters.bossSkillOrder)) counts[row.grade] = (counts[row.grade] || 0) + 1;
for (const [grade, expected] of Object.entries({COMMON:35, RARE:28, EPIC:22, LEGENDARY:11, ULTIMATE:6})) {
  if (counts[grade] !== expected) throw Error('Grade count mismatch: '+grade);
}
if (process.argv.includes('--check')) {
  if (JSON.stringify(current) !== JSON.stringify(next)) throw Error('monster_skills.json differs from v2 rules');
} else fs.writeFileSync(file, JSON.stringify(next, null, 2)+'\n');
console.log(`Monster skill v2: ${next.length} definitions (106 representatives + 45 boss skills); `+(process.argv.includes('--check')?'verified':'applied'));
