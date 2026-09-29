const fs = require('node:fs');
const path = require('node:path');
const { readCsv } = require('../dataset_generation_support.cjs');

// Both live catalogs share one namespace. A different RUID can still contain
// the same PNG, so validate the downloaded image fingerprint as well.
function validateSkillIcons(root, monsterRows) {
  const catalog = path.join(root, 'RootDesk/MyDesk/Data/Catalogs');
  const monsters = monsterRows || readCsv(path.join(catalog, 'MonsterSkillData.csv')).rows;
  const uniques = readCsv(path.join(catalog, 'UniqueSkillEvolutionData.csv')).rows;
  const sources = JSON.parse(fs.readFileSync(path.join(root, 'master/skill_icons.json'), 'utf8')).rows;
  const byId = new Map(sources.map(row => [row.skillId, row]));
  const rows = [...monsters, ...uniques.map(row => ({...row, skillId: row.stageSkillId}))];
  if (byId.size !== sources.length) throw Error('Skill icon coverage mismatch');
  const animations = JSON.parse(fs.readFileSync(path.join(root, 'master/monster_skill_animations.json'), 'utf8')).rows;
  const animationById = new Map(animations.map(row => [row.skillId, row]));
  const ruids = new Set(), images = new Set();
  for (const row of rows) {
    const source = byId.get(row.skillId);
    if (!source) {
      const animation = animationById.get(row.skillId);
      if (!animation || animation.source?.type !== 'animationclip' || animation.source.id !== row.iconRuid
          || animation.iconRuid !== row.iconRuid || new Set(animation.source.payload?.frames || []).size < 3
          || ruids.has(row.iconRuid)) throw Error(`${row.skillId}: unverified animation icon`);
      ruids.add(row.iconRuid); continue;
    }
    if (source.iconRuid !== row.iconRuid) throw Error(`${row.skillId}: icon mapping differs`);
    if (source.type !== 'sprite' || source.relPath !== 'icon'
        || !/^skill\//.test(source.packId) || !/^[0-9a-f]{32}$/.test(source.iconRuid)
        || !/^[0-9a-f]{64}$/.test(source.sha256)) throw Error(`${row.skillId}: invalid static skill icon source`);
    if (row.iconRuid === row.casterRuid || row.iconRuid === row.hitRuid) throw Error(`${row.skillId}: icon must be separate from animation`);
    if (ruids.has(row.iconRuid) || images.has(source.sha256)) throw Error(`${row.skillId}: duplicate skill icon`);
    ruids.add(row.iconRuid); images.add(source.sha256);
  }
  return {count: rows.length, uniqueRuids: ruids.size, uniqueImages: images.size};
}
module.exports = { validateSkillIcons };
