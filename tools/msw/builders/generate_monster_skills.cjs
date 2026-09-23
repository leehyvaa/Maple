// Skills come from master/monster_skills.json. MonsterDropData is read and validated, not rewritten.
const fs = require("fs");
const path = require("path");
const { serializeCsv, readCsv, existingTextFormat } = require("./dataset_generation_support.cjs");
const { validateMonsterSkillDrops } = require("./lib/monster_skill_drops.cjs");

const headers = ["skillId", "monsterId", "displayName", "monsterName", "kind", "grade", "cooldownSec", "selector", "parametersJson", "description", "synergy", "casterRuid", "hitRuid", "iconRuid", "visualName", "visualStatus", "dropSummary", "acquisitionEnabled"];

function validateMonsterSkillIdentity(monsters, skills) {
  const monsterIds = monsters.map((row) => row.monsterId);
  const skillMonsterIds = skills.map((row) => row.monsterId);
  const monsterSet = new Set(monsterIds);
  const skillSet = new Set(skillMonsterIds);
  if (monsterSet.size !== monsterIds.length) throw Error("Duplicate monster definition id");
  if (skillSet.size !== skillMonsterIds.length) throw Error("Duplicate monster skill monsterId");
  for (const monsterId of monsterSet) {
    if (!skillSet.has(monsterId)) throw Error("Missing representative skill: " + monsterId);
  }
  for (const monsterId of skillSet) {
    if (!monsterSet.has(monsterId)) throw Error("Skill without monster definition: " + monsterId);
  }
  for (const skill of skills) {
    if (skill.skillId !== "skill_monster_" + skill.monsterId) {
      throw Error(skill.skillId + ": skillId must be skill_monster_<monsterId>");
    }
  }
}

function buildMonsterSkillRows(root) {
  const data = JSON.parse(fs.readFileSync(path.join(root, "master/monster_skills.json"), "utf8"));
  const rows = data.map((entry) => ({
    ...entry,
    parametersJson: JSON.stringify(entry.parameters),
    acquisitionEnabled: entry.acquisitionEnabled === false ? "false" : "true",
  }));
  const dir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
  const monsters = readCsv(path.join(dir, "MonsterFullData.csv")).rows;
  validateMonsterSkillIdentity(monsters, rows);
  const visualOwners = new Map();
  for (const row of rows) {
    for (const key of ["casterRuid", "hitRuid", "iconRuid"]) {
      const ruid = row[key];
      if (!ruid) continue;
      if (!/^[0-9a-f]{32}$/.test(ruid)) throw Error(`${row.skillId}: invalid ${key}`);
      const owner = visualOwners.get(ruid);
      if (owner && owner !== row.skillId) throw Error(`Duplicate visual: ${owner} / ${row.skillId} (${key})`);
      visualOwners.set(ruid, row.skillId);
    }
    if (!row.casterRuid && !row.hitRuid) throw Error(`${row.skillId}: missing effect`);
  }
  const visualMapping = JSON.parse(fs.readFileSync(path.join(root, "Docs/plan/Monster_Skill_Active_RUID_Mapping.json"), "utf8"));
  const mappedSkills = new Map(visualMapping.rows.map((row) => [row.skillId, row]));
  if (mappedSkills.size !== rows.length || visualMapping.rows.length !== rows.length) {
    throw Error("Monster animation mapping count mismatch");
  }
  const frameOwners = new Map();
  for (const row of rows) {
    const mapping = mappedSkills.get(row.skillId);
    const frames = mapping?.source?.payload?.frames;
    if (row.visualStatus !== "MAPLE_ANIMATION" || mapping?.source?.type !== "animationclip"
        || mapping.source.id !== row.casterRuid || !Array.isArray(frames)
        || frames.length < 3 || new Set(frames).size < 3
        || frames.some((frame) => typeof frame !== "string" || !/^[0-9a-f]{32}$/.test(frame))) {
      throw Error(`${row.skillId}: requires a verified multi-frame Maple animation`);
    }
    for (const role of ["casterRuid", "hitRuid", "iconRuid"]) {
      if (row[role] !== mapping[role]) throw Error(`${row.skillId}: animation mapping differs (${role})`);
      if (row[role] && row[role] !== mapping.source.id) throw Error(`${row.skillId}: unverified animation role (${role})`);
    }
    const signature = [...new Set(frames)].sort().join(",");
    if (frameOwners.has(signature)) throw Error(`Duplicate animation frames: ${row.skillId}`);
    frameOwners.set(signature, row.skillId);
  }
  const drops = readCsv(path.join(dir, "MonsterDropData.csv"));
  validateMonsterSkillDrops(monsters, data, drops.rows);
  for (const row of rows) {
    const books = drops.rows.filter((drop) => drop.monsterId === row.monsterId && drop.itemKind === "SKILL_STONE")
      .sort((left, right) => (left.dropContext === "BASE" ? 0 : Number(left.minGradeOrder)) - (right.dropContext === "BASE" ? 0 : Number(right.minGradeOrder)));
    row.dropSummary = books.map((drop) => {
      const context = drop.dropContext === "BASE" ? "기본" : drop.entryId === "awakened_skill_stone" ? "히든 추가" : "히든";
      const gate = Number(drop.minGradeOrder) > 1 ? ` · ${["", "하급", "중급", "상급", "최상급"][Number(drop.minGradeOrder)]} 이상` : "";
      const quantity = drop.minQuantity === drop.maxQuantity ? drop.minQuantity : `${drop.minQuantity}~${drop.maxQuantity}`;
      return `${context} ${Number(drop.chanceBp) / 100}% · ${quantity}권${gate}`;
    }).join("\n");
  }
  return { rows, dir };
}

function runMonsterSkillGenerator(argv) {
  const root = path.resolve(__dirname, "../../..");
  const mode = argv.includes("--publish") ? "publish" : (argv.includes("--check") ? "check" : "dry-run");
  if ([argv.includes("--publish"), argv.includes("--check"), argv.includes("--dry-run")].filter(Boolean).length > 1) {
    throw Error("Choose only one of --dry-run, --check, or --publish");
  }
  const { rows, dir } = buildMonsterSkillRows(root);
  const target = path.join(dir, "MonsterSkillData.csv");
  const output = serializeCsv(headers, rows, existingTextFormat(target));
  const current = fs.existsSync(target) ? fs.readFileSync(target, "utf8") : "";
  const changed = current !== output;
  if (mode === "check" && changed) throw Error("MonsterSkillData.csv differs from authored rules");
  if (mode === "publish" && changed) fs.writeFileSync(target, output);
  const manifestPath = path.join(dir, "DataSetManifestData.csv");
  const manifest = readCsv(manifestPath);
  const nextManifest = manifest.rows.map((row) => row.dataSetName === "MonsterSkillData"
    ? { ...row, minRows: String(rows.length) } : row);
  const manifestOutput = serializeCsv(manifest.headers, nextManifest, existingTextFormat(manifestPath));
  const manifestChanged = fs.readFileSync(manifestPath, "utf8") !== manifestOutput;
  if (mode === "check" && manifestChanged) throw Error("DataSetManifestData.csv MonsterSkillData count differs");
  if (mode === "publish" && manifestChanged) fs.writeFileSync(manifestPath, manifestOutput);
  console.log(`MonsterSkillData: ${rows.length} definitions ${mode === "publish" ? "written" : "verified"} changed=${changed || manifestChanged}`);
  return { count: rows.length, changed: changed || manifestChanged, mode };
}

if (typeof module !== "undefined") {
  module.exports = { runMonsterSkillGenerator, validateMonsterSkillIdentity, buildMonsterSkillRows };
}
if (typeof module === "undefined" || require.main === module) {
  runMonsterSkillGenerator(process.argv);
}
