// Skills come from master/monster_skills.json. MonsterDropData is read and validated, not rewritten.
const fs = require("fs");
const path = require("path");
const {
  serializeCsv, readCsv, existingTextFormat, parseGenerationArgs, finalizeOutputs,
} = require("./dataset_generation_support.cjs");
const { validateMonsterSkillDrops } = require("./lib/monster_skill_drops.cjs");
const { validateSkillIcons } = require("./lib/skill_icons.cjs");

const headers = ["skillId", "monsterId", "displayName", "monsterName", "kind", "grade", "cooldownSec", "selector", "parametersJson", "description", "synergy", "casterRuid", "hitRuid", "iconRuid", "visualName", "visualStatus", "dropSummary", "acquisitionEnabled", "previewOmitPattern", "previewCooldownPattern", "previewCooldownFormat"];

const GRADE_ORDER = { COMMON: 1, RARE: 2, EPIC: 3, LEGENDARY: 4, ULTIMATE: 5 };

// Every monster owns exactly one representative skill `skill_monster_<monsterId>`. Hidden/dimensional
// bosses may add graded tier skills `skill_monster_<monsterId>_g<N>` where N is the skill grade order.
function validateMonsterSkillIdentity(monsters, skills) {
  const monsterIds = monsters.map((row) => row.monsterId);
  const monsterSet = new Set(monsterIds);
  if (monsterSet.size !== monsterIds.length) throw Error("Duplicate monster definition id");
  const representative = new Set();
  const bossSlots = new Map();
  const seen = new Set();
  const replacements = new Set();
  for (const skill of skills) {
    if (seen.has(skill.skillId)) throw Error("Duplicate monster skill id: " + skill.skillId);
    seen.add(skill.skillId);
    const retired = skill.parameters?.replacesSkillIds || [];
    if (!Array.isArray(retired)) throw Error('Invalid replacements: ' + skill.skillId);
    for (const id of retired) {
      if (typeof id !== 'string' || !id.startsWith('skill_monster_') || replacements.has(id))
        throw Error('Invalid or duplicate retired skill: ' + id);
      replacements.add(id);
    }
    if (!monsterSet.has(skill.monsterId)) throw Error("Skill without monster definition: " + skill.monsterId);
    const base = "skill_monster_" + skill.monsterId;
    if (skill.skillId === base) {
      representative.add(skill.monsterId);
      continue;
    }
    const slot = skill.parameters?.bossSkillOrder;
    if (slot !== undefined) {
      if (!skill.monsterId.startsWith("boss_") || !skill.skillId.startsWith(base + "__")
          || !Number.isInteger(slot) || slot < 1 || slot > 5
          || !["HIDDEN", "DIMENSIONAL"].includes(skill.parameters.bossSkillFamily)) throw Error("Invalid boss skill: " + skill.skillId);
      const slots = bossSlots.get(skill.monsterId) || new Set();
      if (slots.has(slot)) throw Error("Duplicate boss slot: " + skill.skillId);
      slots.add(slot); bossSlots.set(skill.monsterId, slots); representative.add(skill.monsterId);
      continue;
    }
    const tier = skill.skillId.startsWith(base + "_g") ? Number(skill.skillId.slice(base.length + 2)) : NaN;
    if (!(tier >= 1 && tier <= 5) || skill.skillId.length !== base.length + 3 || GRADE_ORDER[skill.grade] !== tier) {
      throw Error(skill.skillId + ": skillId must be skill_monster_<monsterId> or skill_monster_<monsterId>_g<grade>");
    }
  }
  for (const id of replacements) if (seen.has(id)) throw Error('Retired skill still executable: ' + id);
  for (const [id, slots] of bossSlots) if (slots.size !== 5) throw Error("Incomplete boss rotation: " + id);
  for (const monsterId of monsterSet) {
    if (!representative.has(monsterId)) throw Error("Missing representative skill: " + monsterId);
  }
}

function buildMonsterSkillRows(root) {
  const data = JSON.parse(fs.readFileSync(path.join(root, "master/monster_skills.json"), "utf8"));
  const rows = data.map((entry) => ({
    ...entry,
    parametersJson: JSON.stringify(entry.parameters),
    acquisitionEnabled: entry.acquisitionEnabled === false ? "false" : "true",
    // Presentation-only source-prose rules; combat numbers and the original Lv1 description stay unchanged.
    previewOmitPattern: "최종 기본 계수 %d+%.?%d*%%%.?%s*",
    previewCooldownPattern: "재사용%s+(%d+%.?%d*)초",
    previewCooldownFormat: "재사용 %s초",
  }));
  const dir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
  const monsters = readCsv(path.join(dir, "MonsterFullData.csv")).rows;
  validateMonsterSkillIdentity(monsters, rows);
  require("./lib/dungeon_monster_roster.cjs").validateDungeonMonsterRoster(root,data);
  const visualOwners = new Map();
  const visualOwner = row => row.skillId;
  for (const row of rows) {
    for (const key of ["casterRuid", "hitRuid", "iconRuid"]) {
      const ruid = row[key];
      if (!ruid) continue;
      if (!/^[0-9a-f]{32}$/.test(ruid)) throw Error(`${row.skillId}: invalid ${key}`);
      const owner = visualOwners.get(ruid);
      if (owner && owner !== visualOwner(row)) throw Error(`Duplicate visual: ${owner} / ${row.skillId} (${key})`);
      visualOwners.set(ruid, visualOwner(row));
    }
    if (!row.casterRuid && !row.hitRuid) throw Error(`${row.skillId}: missing effect`);
  }
  validateSkillIcons(root, rows);
  const visualMapping = JSON.parse(fs.readFileSync(path.join(root, "master/monster_skill_animations.json"), "utf8"));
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
    for (const role of ["casterRuid", "hitRuid"]) {
      if (row[role] !== mapping[role]) throw Error(`${row.skillId}: animation mapping differs (${role})`);
      if (row[role] && row[role] !== mapping.source.id) throw Error(`${row.skillId}: unverified animation role (${role})`);
    }
    const signature = [...new Set(frames)].sort().join(",");
    if (frameOwners.has(signature) && frameOwners.get(signature) !== visualOwner(row)) throw Error(`Duplicate animation frames: ${row.skillId}`);
    frameOwners.set(signature, visualOwner(row));
  }
  const drops = readCsv(path.join(dir, "MonsterDropData.csv"));
  validateMonsterSkillDrops(monsters, data, drops.rows);
  const tierRoles = new Map();
  for (const [file, role] of [["DungeonHiddenBossPoolData.csv", "HIDDEN_BOSS"], ["DungeonDimensionalBossPoolData.csv", "DIMENSIONAL_BOSS"]]) {
    for (const pool of readCsv(path.join(dir, file)).rows) tierRoles.set(pool.monsterId, role);
  }
  const settlementRules = readCsv(path.join(dir, "SettlementRuleData.csv")).rows;
  const tierRates = JSON.parse(settlementRules.find((rule) => rule.ruleId === "BOSS_TIER_SKILL_STONE_CHANCE_BP").jsonValue);
  const gradeLabels = ["", "하급", "중급", "상급", "최상급"];
  for (const row of rows) {
    // Reserve skills: defined for saved ownership only; no drop, pool, level-up or transfer offers them.
    if (row.acquisitionEnabled === "false") { row.dropSummary = "예비 스킬 · 현재 획득 불가 (기존 보유분 유지)"; continue; }
    const tierRole = tierRoles.get(row.monsterId);
    if (tierRole) {
      // Tier bosses drop every carried skill from the per-grade table; the authored rows do not roll.
      const skillGrade = GRADE_ORDER[row.grade];
      row.dropSummary = [1, 2, 3, 4].map((dungeonGrade) => {
        const chance = Number((tierRates[tierRole][String(dungeonGrade)] || [])[skillGrade - 1] || 0);
        return chance > 0 ? `${gradeLabels[dungeonGrade]} ${chance / 100}% · 1개` : "";
      }).filter(Boolean).join("\n");
      continue;
    }
    if (row.skillId !== "skill_monster_" + row.monsterId) {
      row.dropSummary = "";
      continue;
    }
    const books = drops.rows.filter((drop) => drop.monsterId === row.monsterId && drop.itemKind === "SKILL_STONE")
      .sort((left, right) => (left.dropContext === "BASE" ? 0 : Number(left.minGradeOrder)) - (right.dropContext === "BASE" ? 0 : Number(right.minGradeOrder)));
    row.dropSummary = books.map((drop) => {
      const context = drop.dropContext === "BASE" ? "기본" : drop.entryId === "awakened_skill_stone" ? "히든 추가" : "히든";
      const gate = Number(drop.minGradeOrder) > 1 ? ` · ${["", "하급", "중급", "상급", "최상급"][Number(drop.minGradeOrder)]} 이상` : "";
      const quantity = drop.minQuantity === drop.maxQuantity ? drop.minQuantity : `${drop.minQuantity}~${drop.maxQuantity}`;
      return `${context} ${Number(drop.chanceBp) / 100}% · ${quantity}개${gate}`;
    }).join("\n");
  }
  return { rows, dir };
}

function runMonsterSkillGenerator(argv) {
  const root = path.resolve(__dirname, "../../..");
  const { rows, dir } = buildMonsterSkillRows(root);
  const mode = parseGenerationArgs(argv.slice(2), { rootDir: root, liveDir: dir });
  const target = path.join(dir, "MonsterSkillData.csv");
  const output = serializeCsv(headers, rows, existingTextFormat(target));
  const manifestPath = path.join(dir, "DataSetManifestData.csv");
  const manifest = readCsv(manifestPath);
  const declarations = manifest.rows.filter((row) => row.dataSetName === "MonsterSkillData");
  if (declarations.length !== 1 || declarations[0].cardinalityMode !== "EXACT") {
    throw Error("MonsterSkillData must have one EXACT manifest declaration");
  }
  const nextManifest = manifest.rows.map((row) => row.dataSetName === "MonsterSkillData"
    ? { ...row, minRows: String(rows.length) } : row);
  const manifestOutput = serializeCsv(manifest.headers, nextManifest, existingTextFormat(manifestPath));
  const generation = finalizeOutputs({
    liveDir: dir,
    outputs: new Map([
      ["MonsterSkillData.csv", output],
      ["DataSetManifestData.csv", manifestOutput],
    ]),
    mode,
    label: "monster-skills",
  });
  console.log(`MonsterSkillData: ${rows.length} definitions mode=${mode.mode} changed=${generation.changed.join(",") || "none"}`);
  return { count: rows.length, changed: generation.changed.length > 0, mode: mode.mode };
}

if (typeof module !== "undefined") {
  module.exports = { runMonsterSkillGenerator, validateMonsterSkillIdentity, buildMonsterSkillRows };
}
if (typeof module === "undefined" || require.main === module) {
  runMonsterSkillGenerator(process.argv);
}
