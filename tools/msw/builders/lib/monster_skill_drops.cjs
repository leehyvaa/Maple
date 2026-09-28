// GDD appendix 12 / redesign 2026-09-28: per-kill BASE skill-stone chance. Normal and elite 2%
// regardless of grade, every boss-kind definition 8% (its own skill). Hidden rows are authored separately.
"use strict";
const CHANCES = {
  NORMAL: [200, 200, 200, 200],
  ELITE: [200, 200, 200, 200],
  BOSS: [800, 800, 800, 800],
};

function syncMonsterSkillDrops(monsters, skills, drops) {
  const skillByMonster = new Map(skills.map(s => [s.monsterId, s.skillId]));
  const monsterById = new Map(monsters.map(m => [m.monsterId, m]));
  if (skillByMonster.size !== monsters.length) throw Error('Monster skill coverage mismatch');
  const baseSeen = new Set();
  const rows = drops.map(row => {
    if (row.itemKind !== 'SKILL_STONE') return {...row};
    const monster = monsterById.get(row.monsterId);
    const skillId = skillByMonster.get(row.monsterId);
    if (!monster || !skillId) throw Error('Unknown monster skill drop: ' + row.monsterId);
    const next = {...row, itemTemplateId: 'skill_stone.' + skillId};
    if (row.dropContext === 'BASE') {
      if (baseSeen.has(row.monsterId)) throw Error('Duplicate BASE skillbook: ' + row.monsterId);
      baseSeen.add(row.monsterId);
      next.chanceBp = String(baseChance(monster));
      next.minQuantity = next.maxQuantity = next.minGradeOrder = '1';
    }
    // Hidden bonus rolls retain their existing probability, quantity and grade gate.
    return next;
  });
  for (const monster of monsters) {
    const skillId = skillByMonster.get(monster.monsterId);
    if (!skillId) throw Error('Missing representative skill: ' + monster.monsterId);
    if (!baseSeen.has(monster.monsterId)) rows.push({
      monsterId: monster.monsterId, dropContext: 'BASE', entryId: 'skill_stone',
      itemTemplateId: 'skill_stone.' + skillId, itemKind: 'SKILL_STONE',
      chanceBp: String(baseChance(monster)), minQuantity: '1', maxQuantity: '1', minGradeOrder: '1',
    });
  }
  return rows;
}

function baseChance(monster) {
  const chance = CHANCES[monster.monsterKind]?.[Number(monster.sourceGradeOrder) - 1];
  if (!chance) throw Error('Unknown monster kind/grade: ' + monster.monsterId);
  return chance;
}
function validateMonsterSkillDrops(monsters, skills, drops) {
  const skillByMonster = new Map(skills.map((skill) => [skill.monsterId, skill.skillId]));
  const monsterIds = new Set(monsters.map((monster) => monster.monsterId));
  if (skillByMonster.size !== monsters.length) throw Error("Monster skill coverage mismatch");
  const baseSeen = new Set();
  for (const row of drops) {
    if (row.itemKind !== "SKILL_STONE") continue;
    const skillId = skillByMonster.get(row.monsterId);
    if (!monsterIds.has(row.monsterId) || !skillId) throw Error("Unknown monster skill drop: " + row.monsterId);
    if (row.itemTemplateId !== "skill_stone." + skillId) {
      throw Error("Skillbook link mismatch: " + row.monsterId + " " + row.entryId);
    }
    if (row.dropContext === "BASE") {
      if (baseSeen.has(row.monsterId)) throw Error("Duplicate BASE skillbook: " + row.monsterId);
      baseSeen.add(row.monsterId);
    }
  }
  for (const monster of monsters) {
    if (!baseSeen.has(monster.monsterId)) throw Error("Missing BASE skillbook: " + monster.monsterId);
  }
  return drops;
}

module.exports = {syncMonsterSkillDrops, validateMonsterSkillDrops, baseChance};
