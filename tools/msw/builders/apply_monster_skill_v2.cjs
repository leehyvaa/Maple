'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {buildRows} = require('./lib/monster_skill_v2_rules.cjs');
const root = path.resolve(__dirname, '../../..');
const file = path.join(root, 'master/monster_skills.json');
const current = JSON.parse(fs.readFileSync(file, 'utf8'));
const plan = JSON.parse(fs.readFileSync(path.join(root, 'master/monster_skill_balance_v2.json'), 'utf8'));
const next = buildRows(current, plan);
// Retired species remain readable by existing owners; acquisition follows the current dungeon roster.
const {validateDungeonMonsterRoster} = require('./lib/dungeon_monster_roster.cjs');
validateDungeonMonsterRoster(root,next);
if (process.argv.includes('--check')) {
  if (JSON.stringify(current) !== JSON.stringify(next)) throw Error('monster_skills.json differs from v2 rules');
} else fs.writeFileSync(file, JSON.stringify(next, null, 2)+'\n');
console.log(`Monster skill rules: ${next.length} definitions; `+(process.argv.includes('--check')?'verified':'applied'));
