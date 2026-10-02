import assert from 'node:assert/strict';
import fs from 'node:fs';
import {buildSkills, itemResolver} from '../../../../GameCatalog/lib/catalog.mjs';
import {buildItems} from '../../../../GameCatalog/lib/items.mjs';
const warnings = [];
const warn = value => warnings.push(value);
const skills = buildSkills(warn);
const items = buildItems(warn, skills);
const stones = items.items.filter(i => i.group === 'SKILL_STONE');
assert.equal(stones.length, 5);
const manifest = JSON.parse(fs.readFileSync('Assets/UI/SkillStones/manifest.json', 'utf8'));
const byId = new Map(skills.skills.map(s => [s.id, s]));
const resolve = itemResolver(warn);
for (const grade of manifest.grades) {
  const card = stones.find(s => s.grade === grade.grade);
  assert.equal(card.link.ruid, grade.ruid);
  assert(card.skillChoices.length > 0);
  assert.equal(card.skillIcon, card.skillChoices[0].icon);
  for (const choice of card.skillChoices) {
    assert.equal(byId.get(choice.id).grade, grade.grade);
    const resolved = resolve('skill_stone.' + choice.id, byId);
    assert.equal(resolved.link.ruid, grade.ruid);
    assert.equal(resolved.skillIcon, choice.icon);
  }
}
assert(!warnings.some(w => /UI.SKILL_STONE|스킬석/.test(w)), warnings.join('\n'));
console.log('PASS five skill-stone catalog cards, grade choices and composed drop icons');
