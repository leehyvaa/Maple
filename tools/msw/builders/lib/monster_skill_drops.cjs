// GDD appendix 12 / redesign 2026-09-28: per-kill BASE skill-stone chance. Normal and elite 2%
// regardless of grade, every boss-kind definition 8% (its own skill). Hidden rows are authored separately.
"use strict";
const CHANCES = {
  NORMAL: [200, 200, 200, 200],
  ELITE: [200, 200, 200, 200],
  BOSS: [800, 800, 800, 800],
};

function syncMonsterSkillDrops(monsters, skills, drops) {
  const skillByMonster = new Map(skills.filter(s => s.skillId === 'skill_monster_' + s.monsterId).map(s => [s.monsterId, s.skillId]));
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
function validateMonsterSkillDrops(monsters, skills, drops) {
  const known = new Map(skills.map(s => [s.skillId, s]));
  const monsterIds = new Set(monsters.map(m => m.monsterId));
  const bossSkills = skills.filter(s => s.parameters?.bossSkillOrder);
  const activeBosses = new Set(bossSkills.map(s => s.monsterId));
  const baseSeen = new Set(), bossSeen = new Set();
  const keys = new Set();
  for (const row of drops) {
    const key = [row.monsterId, row.dropContext, row.entryId].join(':');
    if (keys.has(key)) throw Error('Duplicate drop key: ' + key);
    keys.add(key);
    if (row.itemKind !== 'SKILL_STONE') continue;
    const skill = known.get(row.itemTemplateId.replace(/^skill_stone\./, ''));
    if (!monsterIds.has(row.monsterId) || !skill || skill.monsterId !== row.monsterId)
      throw Error('Unknown monster skill drop: ' + key);
    if (activeBosses.has(row.monsterId)) {
      if (!skill.parameters?.bossSkillOrder || row.dropContext !== skill.dropContext
          || Number(row.minGradeOrder) !== skill.dropMinGradeOrder || bossSeen.has(skill.skillId))
        throw Error('Invalid boss skillbook: ' + key);
      bossSeen.add(skill.skillId);
    } else if (row.dropContext === 'BASE') {
      if (skill.skillId !== 'skill_monster_' + row.monsterId || baseSeen.has(row.monsterId))
        throw Error('Invalid representative skillbook: ' + key);
      baseSeen.add(row.monsterId);
    }
  }
  for (const monster of monsters) {
    if (!activeBosses.has(monster.monsterId) && !baseSeen.has(monster.monsterId))
      throw Error('Missing BASE skillbook: ' + monster.monsterId);
  }
  for (const skill of bossSkills) {
    if (!bossSeen.has(skill.skillId)) throw Error('Missing boss skillbook: ' + skill.skillId);
  }
  return drops;
}

module.exports = {syncMonsterSkillDrops, validateMonsterSkillDrops, baseChance};
