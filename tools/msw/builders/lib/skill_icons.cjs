const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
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
  // An animation thumbnail can be white, nearly empty, or a character frame.
  // Every live skill requires a separately verified static icon.
  const ruids = new Set(), images = new Set();
  for (const row of rows) {
    const source = byId.get(row.skillId);
    if (!source) throw Error(`${row.skillId}: missing static skill icon source`);
    if (source.iconRuid !== row.iconRuid) throw Error(`${row.skillId}: icon mapping differs`);
    const generated = source.origin === 'GENERATED_GROUP';
    const validOrigin = generated
      ? source.groupCode === 'D3vBO' && /^Assets\/UI\/SkillIcons\/[^/]+\.png$/.test(source.path || '')
      : /^skill\//.test(source.packId);
    if (source.type !== 'sprite' || source.relPath !== 'icon' || !validOrigin
        || source.width !== 32 || source.height !== 32 || !/^[0-9a-f]{32}$/.test(source.iconRuid)
        || !/^[0-9a-f]{64}$/.test(source.sha256)) throw Error(`${row.skillId}: invalid static skill icon source`);
    if (generated) {
      const bytes = fs.readFileSync(path.join(root, source.path));
      if (bytes.subarray(1, 4).toString() !== 'PNG' || bytes.readUInt32BE(16) !== 32
          || bytes.readUInt32BE(20) !== 32 || bytes[25] !== 6
          || crypto.createHash('sha256').update(bytes).digest('hex') !== source.sha256) {
        throw Error(`${row.skillId}: generated RGBA icon differs from verified source`);
      }
    }
    if (row.iconRuid === row.casterRuid || row.iconRuid === row.hitRuid) throw Error(`${row.skillId}: icon must be separate from animation`);
    if (ruids.has(row.iconRuid) || images.has(source.sha256)) throw Error(`${row.skillId}: duplicate skill icon`);
    ruids.add(row.iconRuid); images.add(source.sha256);
  }
  return {count: rows.length, uniqueRuids: ruids.size, uniqueImages: images.size};
}
module.exports = { validateSkillIcons };
