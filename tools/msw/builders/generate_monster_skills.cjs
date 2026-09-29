// Skills come from master/monster_skills.json; only authored monster book drops are linked here.
const fs = require('fs');
const path = require('path');
const {serializeCsv, readCsv, existingTextFormat} = require('./dataset_generation_support.cjs');
const {syncMonsterSkillDrops} = require('./lib/monster_skill_drops.cjs');
const root = path.resolve(__dirname, '../../..');
const data = JSON.parse(fs.readFileSync(path.join(root, 'master/monster_skills.json'), 'utf8'));
const headers = ['skillId','monsterId','displayName','monsterName','kind','grade','cooldownSec','selector','parametersJson','description','synergy','casterRuid','hitRuid','iconRuid','visualName','visualStatus','dropSummary'];
const rows = data.map(x => ({...x, parametersJson:JSON.stringify(x.parameters)}));
if (rows.length !== 151 || new Set(rows.map(x=>x.skillId)).size !==151
    || new Set(rows.map(x=>x.monsterId)).size !==111) throw Error('Expected 151 skills for 111 monsters');
const bossGroups = new Map();
for (const row of data.filter(x=>x.parameters.bossSkillOrder)) {
  const slots = bossGroups.get(row.monsterId) || new Set();
  if (slots.has(row.parameters.bossSkillOrder)) throw Error('Duplicate boss slot: '+row.skillId);
  slots.add(row.parameters.bossSkillOrder); bossGroups.set(row.monsterId,slots);
}
if (bossGroups.size !== 9 || [...bossGroups.values()].some(slots=>[1,2,3,4,5].some(i=>!slots.has(i))))
  throw Error('Expected nine bosses with five new skills each');
// One skill owns its whole visual identity, including cross-role reuse.
const visualOwners = new Map();
for (const row of rows) {
  for (const key of ['casterRuid','hitRuid','iconRuid']) {
    const ruid = row[key];
    if (!ruid) continue;
    if (!/^[0-9a-f]{32}$/.test(ruid)) throw Error(`${row.skillId}: invalid ${key}`);
    const owner = visualOwners.get(ruid);
    if (owner && owner !== row.skillId) throw Error(`Duplicate visual: ${owner} / ${row.skillId} (${key})`);
    visualOwners.set(ruid, row.skillId);
  }
  if (!row.casterRuid && !row.hitRuid) throw Error(`${row.skillId}: missing effect`);
}
const target = path.join(root,'RootDesk/MyDesk/Data/Catalogs/MonsterSkillData.csv');
// Reject static artwork and duplicate frame sets before writing any generated file.
const visualMapping = JSON.parse(fs.readFileSync(path.join(root,
  'Docs/plan/Monster_Skill_Active_RUID_Mapping.json'), 'utf8'));
const mappedSkills = new Map(visualMapping.rows.map(row => [row.skillId, row]));
if (mappedSkills.size !== rows.length || visualMapping.rows.length !== rows.length)
  throw Error('Monster animation mapping count mismatch');
const frameOwners = new Map();
for (const row of rows) {
  const mapping = mappedSkills.get(row.skillId);
  const frames = mapping?.source?.payload?.frames;
  if (row.visualStatus !== 'MAPLE_ANIMATION' || mapping?.source?.type !== 'animationclip'
      || mapping.source.id !== row.casterRuid || !Array.isArray(frames)
      || frames.length < 3 || new Set(frames).size < 3
      || frames.some(frame => typeof frame !== 'string' || !/^[0-9a-f]{32}$/.test(frame)))
    throw Error(`${row.skillId}: requires a verified multi-frame Maple animation`);
  for (const role of ['casterRuid', 'hitRuid', 'iconRuid']) {
    if (row[role] !== mapping[role]) throw Error(`${row.skillId}: animation mapping differs (${role})`);
    if (row[role] && row[role] !== mapping.source.id)
      throw Error(`${row.skillId}: unverified animation role (${role})`);
  }
  const signature = [...new Set(frames)].sort().join(',');
  if (frameOwners.has(signature)) throw Error(`Duplicate animation frames: ${row.skillId}`);
  frameOwners.set(signature, row.skillId);
}
const dir = path.dirname(target);
const dropsPath = path.join(dir, 'MonsterDropData.csv');
const drops = readCsv(dropsPath);
const nextDrops = syncMonsterSkillDrops(readCsv(path.join(dir, 'MonsterFullData.csv')).rows, data, drops.rows);
for (const row of rows) {
  const books = nextDrops.filter(d => d.monsterId === row.monsterId && d.itemTemplateId === 'skill_stone.'+row.skillId && d.itemKind === 'SKILL_STONE')
    .sort((a,b) => (a.dropContext === 'BASE' ? 0 : Number(a.minGradeOrder)) - (b.dropContext === 'BASE' ? 0 : Number(b.minGradeOrder)));
  row.dropSummary = books.map(d => {
    const context = d.dropContext === 'BASE' ? '기본' : d.dropContext === 'DIMENSIONAL' ? '차원' : d.entryId === 'awakened_skill_stone' ? '히든 추가' : '히든';
    const gate = Number(d.minGradeOrder) > 1 ? ` · ${['','하급','중급','상급','최상급'][Number(d.minGradeOrder)]} 이상` : '';
    const quantity = d.minQuantity === d.maxQuantity ? d.minQuantity : `${d.minQuantity}~${d.maxQuantity}`;
    return `${context} ${Number(d.chanceBp)/100}% · ${quantity}권${gate}`;
  }).join('\n') || '신규 드롭 없음 · 기존 보유 스킬 호환';
}
const output = serializeCsv(headers, rows);
const manifestPath = path.join(dir, 'DataSetManifestData.csv');
const manifest = readCsv(manifestPath);
const nextManifest = manifest.rows.map(row => row.dataSetName === 'MonsterDropData'
  ? {...row, minRows: String(nextDrops.length)} : row.dataSetName === 'MonsterSkillData'
  ? {...row,minRows:String(rows.length)} : row);
const outputs = [
  [target, output],
  [dropsPath, serializeCsv(drops.headers, nextDrops, existingTextFormat(dropsPath))],
  [manifestPath, serializeCsv(manifest.headers, nextManifest, existingTextFormat(manifestPath))],
];
for (const [file, content] of outputs) {
  if (process.argv.includes('--check')) {
    if (fs.readFileSync(file,'utf8') !== content) throw Error(path.basename(file) + ' differs from authored rules');
  } else if (fs.readFileSync(file,'utf8') !== content) fs.writeFileSync(file,content);
}
console.log(`MonsterSkillData: ${rows.length} definitions ${process.argv.includes('--check')?'verified':'written'}`);
