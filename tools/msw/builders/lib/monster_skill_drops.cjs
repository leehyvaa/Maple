// GDD appendix 12: per-monster BASE chance. Invasion uses kind + source grade.
"use strict";
const CHANCES = {
  NORMAL: [400, 600, 900, 1200],
  ELITE: [1800, 2500, 3500, 5000],
  BOSS: [3500, 5000, 6500, 8000],
};

function syncMonsterSkillDrops(monsters, skills, drops) {
  const skillByMonster = new Map(skills.filter(s => !s.parameters?.bossSkillOrder).map(s => [s.monsterId, s.skillId]));
  const monsterById = new Map(monsters.map(m => [m.monsterId, m]));
  const activeBosses = new Set(skills.filter(s => s.parameters?.bossSkillOrder).map(s => s.monsterId));
  if (monsters.some(m => !skillByMonster.has(m.monsterId) && !activeBosses.has(m.monsterId)))
    throw Error('Monster skill coverage mismatch');
  const baseSeen = new Set();
  const rows = drops.filter(row => !row.entryId.startsWith('boss_skill_')
    && !(row.itemKind === 'SKILL_STONE' && activeBosses.has(row.monsterId))).map(row => {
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
    // Active hidden/dimensional bosses drop only the five skills they actually cast.
    if (activeBosses.has(monster.monsterId)) continue;
    const skillId = skillByMonster.get(monster.monsterId);
    if (!skillId) throw Error('Missing representative skill: ' + monster.monsterId);
    if (!baseSeen.has(monster.monsterId)) rows.push({
      monsterId: monster.monsterId, dropContext: 'BASE', entryId: 'skill_stone',
      itemTemplateId: 'skill_stone.' + skillId, itemKind: 'SKILL_STONE',
      chanceBp: String(baseChance(monster)), minQuantity: '1', maxQuantity: '1', minGradeOrder: '1',
    });
  }
  for (const skill of skills.filter(s => s.parameters?.bossSkillOrder)) {
    if (!monsterById.has(skill.monsterId) || !['HIDDEN','DIMENSIONAL'].includes(skill.dropContext))
      throw Error('Invalid boss skill source: ' + skill.skillId);
    rows.push({monsterId:skill.monsterId,dropContext:skill.dropContext,
      entryId:'boss_skill_'+skill.parameters.bossSkillOrder,itemTemplateId:'skill_stone.'+skill.skillId,
      itemKind:'SKILL_STONE',chanceBp:String(skill.dropChanceBp),minQuantity:'1',maxQuantity:'1',
      minGradeOrder:String(skill.dropMinGradeOrder)});
  }
  return rows;
}

function baseChance(monster) {
  const chance = CHANCES[monster.monsterKind]?.[Number(monster.sourceGradeOrder) - 1];
  if (!chance) throw Error('Unknown monster kind/grade: ' + monster.monsterId);
  return chance;
}
module.exports = {syncMonsterSkillDrops, baseChance};
