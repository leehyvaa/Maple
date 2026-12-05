const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "../..");
const dataDir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
const failures = [];
const check = (condition, message) => { if (!condition) failures.push(message); };

const { readCsv: parseCsv, readManifest } = require("./builders/dataset_generation_support.cjs");
function readCsv(name) { return parseCsv(path.join(dataDir, `${name}.csv`)).rows; }
const manifest = readManifest(dataDir);
const masterRoster = JSON.parse(fs.readFileSync(path.join(root, "master/dungeon_monster_pools.json"), "utf8"));
const masterSkills = JSON.parse(fs.readFileSync(path.join(root, "master/monster_skills.json"), "utf8"));
const activeBosses = new Set(masterSkills.filter(s => s.parameters?.bossSkillOrder).map(s => s.monsterId));
const skillOwners = new Map(masterSkills.map(s => [s.skillId, s]));

function unique(rows, key, label) {
  const result = new Set();
  for (const row of rows) {
    check(row[key] !== "", `${label} empty ${key}`);
    check(!result.has(row[key]), `${label} duplicate ${key}: ${row[key]}`);
    result.add(row[key]);
  }
  return result;
}

function strictNumber(value, label, { integer = false, min = -Infinity, max = Infinity } = {}) {
  check(typeof value === "string" && /^-?(?:0|[1-9]\d*)(?:\.\d+)?$/.test(value), `${label} malformed number: ${value}`);
  const number = Number(value);
  check(Number.isFinite(number) && number >= min && number <= max, `${label} out of range: ${value}`);
  if (integer) check(Number.isInteger(number), `${label} must be integer: ${value}`);
  return number;
}

function strictBoolean(value, label) {
  check(value === "true" || value === "false", `${label} malformed boolean: ${value}`);
  return value === "true";
}

function parseJson(value, label) {
  try {
    const decoded = JSON.parse(value);
    check(decoded !== null && typeof decoded === "object", `${label} must decode to object/array`);
    return decoded;
  } catch (error) {
    failures.push(`${label} malformed JSON: ${error.message}`);
    return null;
  }
}

// Effect-operation contract: op names and required parameters must match the
// canonical schema in tools/msw/builders/lib/event_effect_ops.cjs, which mirrors
// ValidateCanonicalOperations (DungeonContentRepositoryParseLogic.mlua).
const { OPS, isKnownOp } = require("./builders/lib/event_effect_ops.cjs");

const OP_JSON_KEYS = {
  ROLL_EQUIPMENT_DROP_KEEP_HIGHEST: { count: "rolls" },
  REVEAL_NODES: { count: "radius" },
  ENVIRONMENT_DAMAGE_IMMUNITY: { count: "action_count" },
  IGNORE_THEME_MOBILITY_PENALTY: { count: "move_count" },
  MOVE_ALONG_SELECTED_PATH: { count: "edge_count" },
  REVEAL_NEXT_NODE_TYPE: { nodeType: "node_type" },
  START_MONSTER_ENCOUNTER: { poolId: "pool_id" },
  RESOURCE_FLAT: { resourceId: "resource_id" },
  RESOURCE_RANGE: { resourceId: "resource_id" },
  RESOURCE_FLAT_CHANCE: { resourceId: "resource_id" },
  RESOURCE_RATE_LOSS: { resourceId: "resource_id", value: "min", valueMax: "max" },
  RUN_MODIFIER: { value: "damage_done_rate" },
};

function checkOperations(operations, label) {
  for (const [index, operation] of operations.entries()) {
    const at = `${label}[${index}]`;
    if (operation === null || typeof operation !== "object" || Array.isArray(operation)) {
      failures.push(`${at} must be an object`);
      continue;
    }
    const op = operation.op;
    if (!isKnownOp(op)) {
      failures.push(`${at} unknown op ${JSON.stringify(op)}`);
      continue;
    }
    const renames = OP_JSON_KEYS[op] || {};
    if (op === "RESOURCE_RANGE") {
      // Authored as two CSV columns (value/valueMax) but serialized as one [min,max] tuple.
      check(operation.resource_id !== undefined, `${at} RESOURCE_RANGE missing required resource_id`);
      check(Array.isArray(operation.value) && operation.value.length === 2
        && operation.value.every((entry) => typeof entry === "number"),
        `${at} RESOURCE_RANGE value must be a [min,max] number pair`);
      check(!Array.isArray(operation.value) || operation.value[0] <= operation.value[1],
        `${at} RESOURCE_RANGE min exceeds max`);
    } else {
      for (const column of OPS[op].required) {
        const key = renames[column] || column;
        check(operation[key] !== undefined, `${at} ${op} missing required ${key}`);
      }
    }
    if (op === "WEIGHTED_REWARD") {
      check(Array.isArray(operation.entries) && operation.entries.length > 0, `${at} WEIGHTED_REWARD needs entries`);
      for (const [entryIndex, entry] of (operation.entries || []).entries()) {
        const entryAt = `${at}.entries[${entryIndex}]`;
        check(typeof entry?.weight === "number" && entry.weight > 0, `${entryAt} weight must be a positive number`);
        check(Array.isArray(entry?.effects) && entry.effects.length > 0, `${entryAt} needs effects`);
        if (Array.isArray(entry?.effects)) checkOperations(entry.effects, `${entryAt}.effects`);
      }
    }
  }
}

const expectedCounts = {
  MonsterFullData: 141,
  MonsterEncounterPoolData: 14,
  DungeonCatalogData: 20,
  // 2026-09-28 chain roster: two NORMAL, two ELITE and one BOSS per dungeon.
  DungeonMonsterPoolData: 100,
  DungeonHiddenBossPoolData: 20,
  DungeonDimensionalBossPoolData: 20,
  // Ordinary drops plus twelve invaders and five legacy dimensional boss definitions.
  MonsterDropData: 595,
  EventData: 25,
  EventChoiceData: 29,
  EventPoolData: 260,
  TrapData: 4,
  TrapPoolData: 20,
  DungeonNodeData: 59,
  DungeonEdgeData: 83,
  DungeonGraphData: 3,
  DungeonGraphNodeData: 147,
  DungeonEncounterData: 10,
};
const data = {};
// Merged dungeons (2026-10-24) live beside the classic content: their catalog rows, the GRAPH_73_MERGED ring
// (nodes with a depthBand, its edges and memberships) and the mid-boss encounter are audited in their own
// section below, so the classic counts and topology stay pinned exactly as before.
const merged = { DungeonCatalogData: [], DungeonNodeData: [], DungeonEdgeData: [], DungeonGraphData: [],
  DungeonGraphNodeData: [], DungeonEncounterData: [] };
const mergedNodeIds = new Set();
const mergedGraphIds = new Set();
const isMergedRow = {
  DungeonCatalogData: (row) => (row.innerSourceDungeonId || "") !== "",
  DungeonNodeData: (row) => (row.depthBand || "") !== "",
  DungeonEdgeData: (row) => mergedNodeIds.has(row.fromNodeId) || mergedNodeIds.has(row.toNodeId),
  DungeonGraphData: (row) => (row.layoutKind || "") !== "",
  DungeonGraphNodeData: (row) => mergedGraphIds.has(row.graphId),
  DungeonEncounterData: (row) => row.handlerKind === "MID_BOSS",
};
for (const [name, count] of Object.entries(expectedCounts)) {
  data[name] = readCsv(name);
  if (isMergedRow[name]) {
    merged[name] = data[name].filter(isMergedRow[name]);
    data[name] = data[name].filter((row) => !isMergedRow[name](row));
    if (name === "DungeonNodeData") for (const row of merged[name]) mergedNodeIds.add(row.nodeId);
    if (name === "DungeonGraphData") for (const row of merged[name]) mergedGraphIds.add(row.graphId);
  }
  // Authored content grows through the manifest; graph geometry remains pinned below.
  const variable = ["MonsterFullData", "DungeonMonsterPoolData", "MonsterDropData", "EventData", "EventChoiceData", "EventPoolData"].includes(name);
  const entry = manifest.get(name);
  const expected = variable ? Number(entry?.minRows) : count;
  check(Number.isInteger(expected) && expected > 0, `${name} missing cardinality contract`);
  check(entry?.cardinalityMode === "MINIMUM" && variable ? data[name].length >= expected : data[name].length === expected,
    `${name} expected ${expected}, got ${data[name].length}`);
}

const monsters = data.MonsterFullData;
const monsterIds = unique(monsters, "monsterId", "monster");
const validThemes = new Set(["FOREST", "LAVA", "SNOW", "RUINS", "CANYON"]);
const validRoles = new Set(["NORMAL", "ELITE", "BOSS"]);
for (const monster of monsters) {
  check(validThemes.has(monster.themeId), `${monster.monsterId} invalid theme ${monster.themeId}`);
  check(validRoles.has(monster.monsterKind), `${monster.monsterId} invalid role ${monster.monsterKind}`);
  strictNumber(monster.sourceGradeOrder, `${monster.monsterId}.sourceGradeOrder`, { integer: true, min: 1, max: 4 });
  strictNumber(monster.hp, `${monster.monsterId}.hp`, { integer: true, min: 1 });
  strictNumber(monster.attack, `${monster.monsterId}.attack`, { integer: true, min: 1 });
  strictNumber(monster.attackIntervalMs, `${monster.monsterId}.attackIntervalMs`, { integer: true, min: 50 });
  for (const field of ["physicalReductionBp", "magicReductionBp", "dodgeBp"]) strictNumber(monster[field], `${monster.monsterId}.${field}`, { integer: true, min: 0, max: 10000 });
  parseJson(monster.elementDefenseJson, `${monster.monsterId}.elementDefenseJson`);
  parseJson(monster.basicAttackJson, `${monster.monsterId}.basicAttackJson`);
  parseJson(monster.patternsJson, `${monster.monsterId}.patternsJson`);
}

const dungeons = data.DungeonCatalogData;
const dungeonIds = unique(dungeons, "dungeonId", "dungeon");
const gradeCoverage = new Map();
const themeCoverage = new Map();
for (const dungeon of dungeons) {
  strictNumber(dungeon.gradeOrder, `${dungeon.dungeonId}.gradeOrder`, { integer: true, min: 1, max: 4 });
  strictNumber(dungeon.recommendedPower, `${dungeon.dungeonId}.recommendedPower`, { integer: true, min: 1 });
  strictNumber(dungeon.nodeCount, `${dungeon.dungeonId}.nodeCount`, { integer: true, min: 39, max: 59 });
  strictNumber(dungeon.durationMs, `${dungeon.dungeonId}.durationMs`, { integer: true, min: 1000 });
  strictBoolean(dungeon.enabled, `${dungeon.dungeonId}.enabled`);
  check(validThemes.has(dungeon.themeId), `${dungeon.dungeonId} invalid theme ${dungeon.themeId}`);
  gradeCoverage.set(dungeon.grade, (gradeCoverage.get(dungeon.grade) || 0) + 1);
  themeCoverage.set(dungeon.themeId, (themeCoverage.get(dungeon.themeId) || 0) + 1);
}

const monsterById = new Map(monsters.map((row) => [row.monsterId, row]));
const dungeonById = new Map(dungeons.map((row) => [row.dungeonId, row]));

const hiddenBossPoolCoverage = new Map();
const hiddenBossMonsterIds = new Set();
for (const row of data.DungeonHiddenBossPoolData) {
  check(dungeonIds.has(row.dungeonId), `hidden boss pool missing dungeon ${row.dungeonId}`);
  check(monsterIds.has(row.monsterId), `hidden boss pool missing monster ${row.monsterId}`);
  strictNumber(row.weight, `${row.dungeonId}:${row.monsterId}.hiddenWeight`, { integer: true, min: 1 });
  strictNumber(row.mobility, `${row.dungeonId}:${row.monsterId}.hiddenMobility`, { integer: true, min: 1, max: 25 });
  const dungeon = dungeonById.get(row.dungeonId);
  const monster = monsterById.get(row.monsterId);
  if (dungeon && monster) {
    check(monster.themeId === dungeon.themeId, `${row.dungeonId}:${row.monsterId} hidden theme mismatch`);
    check(monster.monsterKind === "BOSS", `${row.dungeonId}:${row.monsterId} hidden candidate must be BOSS`);
  }
  hiddenBossPoolCoverage.set(row.dungeonId, (hiddenBossPoolCoverage.get(row.dungeonId) || 0) + 1);
  hiddenBossMonsterIds.add(row.monsterId);
}
for (const dungeon of dungeons) check((hiddenBossPoolCoverage.get(dungeon.dungeonId) || 0) >= 1, `${dungeon.dungeonId} hidden boss pool empty`);

const dimensionalBossPoolCoverage = new Map();
const dimensionalBossMonsterIds = new Set();
for (const row of data.DungeonDimensionalBossPoolData) {
  check(dungeonIds.has(row.dungeonId), `dimensional boss pool missing dungeon ${row.dungeonId}`);
  check(monsterIds.has(row.monsterId), `dimensional boss pool missing monster ${row.monsterId}`);
  strictNumber(row.weight, `${row.dungeonId}:${row.monsterId}.dimensionalWeight`, { integer: true, min: 1 });
  strictNumber(row.mobility, `${row.dungeonId}:${row.monsterId}.dimensionalMobility`, { integer: true, min: 1, max: 25 });
  const dungeon = dungeonById.get(row.dungeonId);
  const monster = monsterById.get(row.monsterId);
  if (dungeon && monster) {
    // Dimensional bosses are graded, not themed: one boss per dungeon grade, shared by all five
    // themes of that grade. The previous theme-match check encoded the retired per-theme design and
    // could not hold once five dungeons of one grade point at a single monster, because a monster
    // declares exactly one themeId. The grade contract replaces it so the guard is not just dropped.
    // dungeon.gradeOrder (LOWER..HIGHEST = 1..4) and monster.sourceGradeOrder (LOW..TOP = 1..4)
    // share the same numbering, so the orders are compared directly instead of mapping the labels.
    check(Number(monster.sourceGradeOrder) === Number(dungeon.gradeOrder),
      `${row.dungeonId}:${row.monsterId} dimensional grade mismatch`
      + ` (monster ${monster.sourceGrade} vs dungeon ${dungeon.grade})`);
    check(monster.monsterKind === "BOSS", `${row.dungeonId}:${row.monsterId} dimensional candidate must be BOSS`);
  }
  dimensionalBossPoolCoverage.set(row.dungeonId, (dimensionalBossPoolCoverage.get(row.dungeonId) || 0) + 1);
  dimensionalBossMonsterIds.add(row.monsterId);
}
for (const dungeon of dungeons) check((dimensionalBossPoolCoverage.get(dungeon.dungeonId) || 0) >= 1, `${dungeon.dungeonId} dimensional boss pool empty`);

const skillCatalog = readCsv("SkillCatalogData");
const canonicalSlotSkillIds = new Set(skillCatalog
  .filter((row) => row.enabled === "true" && row.skillClass === "SLOT")
  .map((row) => row.skillId));
for (const row of readCsv("MonsterSkillData")) canonicalSlotSkillIds.add(row.skillId);
const dropKeys = new Set();
const baseDropCoverage = new Set();
const hiddenDropCoverage = new Set();
const baseSkillStoneCoverage = new Set();
const hiddenSkillStoneCoverage = new Set();
for (const row of data.MonsterDropData) {
  check(monsterIds.has(row.monsterId), `monster drop missing monster ${row.monsterId}`);
  check(row.dropContext === "BASE" || row.dropContext === "HIDDEN"
    || (row.dropContext === "DIMENSIONAL" && dimensionalBossMonsterIds.has(row.monsterId)), `${row.monsterId} invalid drop context ${row.dropContext}`);
  check(row.entryId !== "" && row.itemTemplateId !== "" && row.itemKind !== "", `${row.monsterId} incomplete drop entry`);
  strictNumber(row.chanceBp, `${row.monsterId}:${row.entryId}.chanceBp`, { integer: true, min: 0, max: 10000 });
  const minimum = strictNumber(row.minQuantity, `${row.monsterId}:${row.entryId}.minQuantity`, { integer: true, min: 1 });
  const maximum = strictNumber(row.maxQuantity, `${row.monsterId}:${row.entryId}.maxQuantity`, { integer: true, min: 1 });
  check(maximum >= minimum, `${row.monsterId}:${row.entryId} maxQuantity below minQuantity`);
  // minGradeOrder gates the entry behind the dungeon's gradeOrder, so it shares that 1..4 range.
  // BASE entries must stay ungated: an ordinary drop that vanishes in low dungeons is a content bug.
  const minGradeOrder = strictNumber(row.minGradeOrder, `${row.monsterId}:${row.entryId}.minGradeOrder`,
    { integer: true, min: 1, max: 4 });
  const promotionTierGrade = {
    theme_material: 1,
    theme_material_mid: 2,
    theme_material_up: 3,
  };
  if (row.dropContext === "BASE") {
    const expected = promotionTierGrade[row.entryId];
    if (expected != null && row.itemKind === "MATERIAL") {
      check(
        minGradeOrder === expected,
        `${row.monsterId}:${row.entryId} expected minGradeOrder ${expected}, got ${minGradeOrder}`
      );
    } else {
      check(
        minGradeOrder === 1,
        `${row.monsterId}:${row.entryId} non-tiered BASE drop must not be grade-gated (minGradeOrder ${minGradeOrder})`
      );
    }
  }
  const key = `${row.monsterId}:${row.dropContext}:${row.entryId}`;
  check(!dropKeys.has(key), `duplicate monster drop ${key}`);
  dropKeys.add(key);
  if (row.dropContext === "BASE") baseDropCoverage.add(row.monsterId); else hiddenDropCoverage.add(row.monsterId);
  if (row.itemKind === "SKILL_STONE") {
    const skillId = row.itemTemplateId.startsWith("skill_stone.") ? row.itemTemplateId.slice(12) : "";
    check(canonicalSlotSkillIds.has(skillId) && skillOwners.get(skillId)?.monsterId === row.monsterId, `${row.monsterId} invalid skill stone ${row.itemTemplateId}`);
    if (row.dropContext === "BASE") baseSkillStoneCoverage.add(row.monsterId);
    else hiddenSkillStoneCoverage.add(row.monsterId);
  }
}
for (const monsterId of monsterIds) {
  check(baseDropCoverage.has(monsterId), `${monsterId} missing BASE drop table`);
  const grade = Number(monsterId.match(/^invader_g([1-4])_/)?.[1] || 0);
  const invasionBoss = monsterId.startsWith("boss_dimensional_");
  if (grade || invasionBoss) {
    const rows = data.MonsterDropData.filter(row => row.monsterId === monsterId && row.itemKind !== "SKILL_STONE");
    const quantity = invasionBoss ? 1 : [0, 3, 5, 10, 15][grade];
    check(rows.length === 1, monsterId + " must have exactly one invasion drop");
    const row = rows[0] || {};
    check(row.dropContext === "BASE" && row.itemTemplateId === (invasionBoss ? "dimension_crystal" : "dimension_crystal_fragment")
      && row.itemKind === (invasionBoss ? "CURRENCY" : "MATERIAL")
      && Number(row.chanceBp) === (invasionBoss ? 10000 : 500)
      && Number(row.minQuantity) === quantity && Number(row.maxQuantity) === quantity,
      monsterId + " invasion drop contract invalid");
  }
  check(activeBosses.has(monsterId) || baseSkillStoneCoverage.has(monsterId), monsterId + " missing BASE skill stone");
}
for (let grade = 1; grade <= 4; grade++) {
  const roster = monsters.filter(row => row.monsterId.startsWith("invader_g" + grade + "_"));
  check(roster.length === 3 && roster.filter(row => row.monsterKind === "NORMAL").length === 2
    && roster.filter(row => row.monsterKind === "ELITE").length === 1, "invasion grade " + grade + " roster invalid");
}
for (const monsterId of hiddenBossMonsterIds) {
  check(hiddenDropCoverage.has(monsterId), `${monsterId} missing HIDDEN drop table`);
  check(hiddenSkillStoneCoverage.has(monsterId), `${monsterId} missing HIDDEN skill stone`);
}
for (const grade of ["LOWER", "INTERMEDIATE", "UPPER", "HIGHEST"]) check(gradeCoverage.get(grade) === 5, `${grade} coverage must be 5`);
for (const theme of validThemes) check(themeCoverage.get(theme) === 4, `${theme} coverage must be 4`);

const dungeonPools = new Map();
const dungeonPoolKeys = new Set();
for (const row of data.DungeonMonsterPoolData) {
  check(dungeonIds.has(row.dungeonId), `dungeon pool missing dungeon ${row.dungeonId}`);
  check(monsterIds.has(row.monsterId), `dungeon pool missing monster ${row.monsterId}`);
  check(validRoles.has(row.monsterRole), `dungeon pool invalid role ${row.monsterRole}`);
  strictNumber(row.weight, `${row.dungeonId}:${row.monsterId}.weight`, { integer: true, min: 1 });
  const key = `${row.dungeonId}:${row.monsterRole}:${row.monsterId}`;
  check(!dungeonPoolKeys.has(key), `duplicate dungeon pool row ${key}`);
  dungeonPoolKeys.add(key);
  const dungeon = dungeonById.get(row.dungeonId);
  const monster = monsterById.get(row.monsterId);
  if (dungeon && monster) {
    // Explicit dungeon pools may reuse species; encounter theme owns elemental policy.
    // A NORMAL-kind species may fill an ELITE slot one grade below its normal grade.
    check(monster.monsterKind === row.monsterRole
      || (row.monsterRole === "ELITE" && monster.monsterKind === "NORMAL"), `${key} role mismatch`);
  }
  if (!dungeonPools.has(row.dungeonId)) dungeonPools.set(row.dungeonId, { NORMAL: 0, ELITE: 0, BOSS: 0 });
  dungeonPools.get(row.dungeonId)[row.monsterRole] += 1;
}
const normalPoolMinRows = Number(readCsv("CombatRuntimeRuleData")
  .find((row) => row.ruleId === "DUNGEON_NORMAL_POOL_MIN_ROWS").integerValue);
check(Number.isInteger(normalPoolMinRows) && normalPoolMinRows >= 1, "invalid NORMAL pool minimum");
for (const dungeon of dungeons) {
  const pool = dungeonPools.get(dungeon.dungeonId) || {};
  check(pool.NORMAL >= normalPoolMinRows && pool.ELITE >= 1 && pool.BOSS >= 1, `${dungeon.dungeonId} role coverage invalid`);
}

const encounterSlots = new Set();
// Explicit authored species reuse supersedes the retired grade-chain roster. Compare every
// member, role and weight to the authoring source so this is not a count-only exception.
const canonicalRoster = masterRoster.pools.flatMap(pool => pool.entries.map(entry =>
  ({dungeonId:pool.dungeon_id,monsterId:entry.monster_id,monsterRole:entry.role,weight:String(entry.weight)})));
check(JSON.stringify(data.DungeonMonsterPoolData) === JSON.stringify(canonicalRoster), "explicit dungeon roster differs from master source");
try {
  require("./builders/lib/monster_skill_drops.cjs").validateMonsterSkillDrops(monsters, masterSkills, data.MonsterDropData);
} catch (error) { failures.push(error.message); }
for (const row of data.MonsterDropData.filter(r => r.itemKind === "SKILL_STONE" && activeBosses.has(r.monsterId))) {
  const skill = skillOwners.get(row.itemTemplateId.slice(12));
  check(skill && Number(row.chanceBp) === skill.dropChanceBp && Number(row.minQuantity) === 1 && Number(row.maxQuantity) === 1,
    `${row.monsterId}:${row.entryId} boss skill drop probability/quantity drift`);
}

for (const row of data.MonsterEncounterPoolData) {
  check(monsterIds.has(row.monsterId), `${row.encounterId} missing monster ${row.monsterId}`);
  strictNumber(row.encounterWeight, `${row.encounterId}.weight`, { integer: true, min: 1 });
  strictNumber(row.slotOrder, `${row.encounterId}.slotOrder`, { integer: true, min: 1 });
  const min = strictNumber(row.minCount, `${row.encounterId}.minCount`, { integer: true, min: 1 });
  const max = strictNumber(row.maxCount, `${row.encounterId}.maxCount`, { integer: true, min: 1 });
  check(max >= min, `${row.encounterId} maxCount below minCount`);
  const key = `${row.poolId}:${row.encounterId}:${row.slotOrder}`;
  check(!encounterSlots.has(key), `duplicate encounter slot ${key}`);
  encounterSlots.add(key);
}

const events = data.EventData;
const eventIds = unique(events, "eventId", "event");
const eventById = new Map(events.map((row) => [row.eventId, row]));
for (const event of events) {
  check(event.poolKind === "COMMON" || event.poolKind === "THEME", `${event.eventId} invalid pool kind`);
  check(event.themeId === "COMMON" || validThemes.has(event.themeId), `${event.eventId} invalid theme`);
  strictNumber(event.weight, `${event.eventId}.weight`, { integer: true, min: 1 });
  check(event.hiddenBossTriggerId === "" || event.hiddenBossTriggerId === "A" || event.hiddenBossTriggerId === "B",
    `${event.eventId} invalid hidden trigger ${event.hiddenBossTriggerId}`);
  check((event.hiddenBossTriggerId === "") === (event.notificationLocaleKey === ""),
    `${event.eventId} trigger notification pair invalid`);
}
unique(data.EventChoiceData, "choiceId", "event choice");
const choiceCount = new Map();
for (const choice of data.EventChoiceData) {
  check(eventIds.has(choice.eventId), `${choice.choiceId} missing event ${choice.eventId}`);
  strictNumber(choice.sortOrder, `${choice.choiceId}.sortOrder`, { integer: true, min: 1 });
  strictBoolean(choice.majorFailEnabled, `${choice.choiceId}.majorFailEnabled`);
  for (const field of ["costJson", "successJson", "failureJson", "majorFailureJson"]) {
    const decoded = parseJson(choice[field], `${choice.choiceId}.${field}`);
    check(decoded === null || Array.isArray(decoded), `${choice.choiceId}.${field} must be an array`);
    if (Array.isArray(decoded)) checkOperations(decoded, `${choice.choiceId}.${field}`);
  }
  choiceCount.set(choice.eventId, (choiceCount.get(choice.eventId) || 0) + 1);
}
for (const event of events) check((choiceCount.get(event.eventId) || 0) >= 1, `${event.eventId} has no choices`);

// Validate EventEffectData.csv authoring source table
try {
  const { validateEffectTable } = require("./builders/build_event_effect_data.cjs");
  const effectRows = readCsv("EventEffectData");
  validateEffectTable({ rows: effectRows }, { rows: data.EventChoiceData });
} catch (error) {
  failures.push(`EventEffectData validation error: ${error.message}`);
}

const eventPoolKeys = new Set();
const eventPoolCoverage = new Map();
for (const row of data.EventPoolData) {
  check(validThemes.has(row.themeId), `${row.poolId} invalid theme ${row.themeId}`);
  check(row.scope === "COMMON" || row.scope === "THEME", `${row.poolId} invalid scope ${row.scope}`);
  strictNumber(row.scopeWeight, `${row.poolId}.scopeWeight`, { integer: true, min: 1, max: 100 });
  check(eventIds.has(row.eventId), `${row.poolId} missing event ${row.eventId}`);
  check(dungeonIds.has(row.dungeonId), `${row.poolId} invalid dungeon ${row.dungeonId}`);
  const dungeon = dungeonById.get(row.dungeonId);
  if (dungeon) check(dungeon.themeId === row.themeId, `${row.poolId} dungeon/theme mismatch`);
  const key = `${row.dungeonId}:${row.scope}:${row.eventId}`;
  check(!eventPoolKeys.has(key), `duplicate event pool row ${key}`);
  eventPoolKeys.add(key);
  const event = eventById.get(row.eventId);
  if (event) check(row.scope === event.poolKind && (row.scope === "COMMON" || row.themeId === event.themeId), `${key} event scope mismatch`);
  const coverage = eventPoolCoverage.get(row.dungeonId) || { COMMON: 0, THEME: 0, commonWeight: 0, themeWeight: 0, triggers: new Set() };
  coverage[row.scope] += 1;
  if (row.scope === "COMMON") coverage.commonWeight = Number(row.scopeWeight); else coverage.themeWeight = Number(row.scopeWeight);
  if (event?.hiddenBossTriggerId) coverage.triggers.add(event.hiddenBossTriggerId);
  eventPoolCoverage.set(row.dungeonId, coverage);
}
for (const dungeon of dungeons) {
  const coverage = eventPoolCoverage.get(dungeon.dungeonId) || {};
  check(coverage.COMMON >= 9 && coverage.THEME >= 3, `${dungeon.dungeonId} event pool coverage invalid`);
  check(coverage.commonWeight === 60 && coverage.themeWeight === 40, `${dungeon.dungeonId} event pool weights must be 60:40`);
  check(coverage.triggers?.size === 0,
    `${dungeon.dungeonId} must not contain retired A/B trigger events`);
}

const trapIds = unique(data.TrapData, "trapId", "trap");
for (const trap of data.TrapData) {
  strictNumber(trap.weight, `${trap.trapId}.weight`, { integer: true, min: 1 });
  strictBoolean(trap.majorFailEnabled, `${trap.trapId}.majorFailEnabled`);
  check(Array.isArray(parseJson(trap.failureJson, `${trap.trapId}.failureJson`)), `${trap.trapId}.failureJson must be array`);
  check(Array.isArray(parseJson(trap.majorFailureJson, `${trap.trapId}.majorFailureJson`)), `${trap.trapId}.majorFailureJson must be array`);
}
const trapPoolKeys = new Set();
const trapPoolCoverage = new Map();
for (const row of data.TrapPoolData) {
  check(trapIds.has(row.trapId), `${row.poolId} missing trap ${row.trapId}`);
  strictNumber(row.weight, `${row.poolId}:${row.trapId}.weight`, { integer: true, min: 1 });
  const key = `${row.poolId}:${row.trapId}`;
  check(!trapPoolKeys.has(key), `duplicate trap pool row ${key}`);
  trapPoolKeys.add(key);
  trapPoolCoverage.set(row.themeId, (trapPoolCoverage.get(row.themeId) || 0) + 1);
}
for (const theme of validThemes) check(trapPoolCoverage.get(theme) === 4, `${theme} trap pool must contain four canonical traps`);

const nodes = data.DungeonNodeData;
const nodeIds = unique(nodes, "nodeId", "node");
const nodeById = new Map(nodes.map((row) => [row.nodeId, row]));
const startSlots = new Set();
let bossCount = 0;
for (const node of nodes) {
  strictNumber(node.x, `${node.nodeId}.x`);
  strictNumber(node.y, `${node.nodeId}.y`);
  strictNumber(node.restDistance, `${node.nodeId}.restDistance`, { integer: true, min: 0 });
  const slot = strictNumber(node.startSlot, `${node.nodeId}.startSlot`, { integer: true, min: 0, max: 8 });
  if (node.nodeType === "START") { check(slot > 0 && !startSlots.has(slot), `${node.nodeId} invalid start slot`); startSlots.add(slot); }
  else check(slot === 0, `${node.nodeId} non-start node has start slot`);
  if (node.nodeType === "BOSS") bossCount += 1;
  check(node.nodeType !== "TRAP", `${node.nodeId} standalone trap node forbidden`);
}
check(startSlots.size === 8, "canonical graph must have 8 unique start slots");
check(bossCount === 1, "canonical graph must have exactly one BOSS node");

const encounters = data.DungeonEncounterData;
const encounterIds = unique(encounters, "encounterId", "encounter");
const encounterById = new Map(encounters.map((row) => [row.encounterId, row]));
for (const encounter of encounters) {
  for (const field of ["supplyDelta", "traceDelta"]) strictNumber(encounter[field], `${encounter.encounterId}.${field}`, { integer: true });
  strictBoolean(encounter.requiresChoice, `${encounter.encounterId}.requiresChoice`);
}
const handlerByNodeType = { MONSTER: ["MONSTER", "NORMAL"], ELITE: ["MONSTER", "ELITE"], BOSS: ["BOSS", "BOSS"], FARMING: ["FARMING"], EVENT: ["EVENT"], PORT: ["PORT"], TREASURE: ["TREASURE"] };
for (const node of nodes) {
  if (node.nodeType === "START") check(node.encounterId === "", `${node.nodeId} START must not have encounter`);
  else {
    check(encounterIds.has(node.encounterId), `${node.nodeId} missing encounter ${node.encounterId}`);
    const expected = handlerByNodeType[node.nodeType];
    const actual = encounterById.get(node.encounterId);
    check(expected && actual && actual.handlerKind === expected[0] && (expected[1] === undefined || actual.mobTier === expected[1]), `${node.nodeId} handler mismatch`);
  }
}

const edges = data.DungeonEdgeData;
const edgeIds = unique(edges, "edgeId", "edge");
const edgePairs = new Set();
for (const edge of edges) {
  check(nodeIds.has(edge.fromNodeId) && nodeIds.has(edge.toNodeId) && edge.fromNodeId !== edge.toNodeId, `${edge.edgeId} invalid endpoints`);
  strictNumber(edge.cost, `${edge.edgeId}.cost`, { min: Number.EPSILON });
  strictBoolean(edge.closeable, `${edge.edgeId}.closeable`);
  const pair = [edge.fromNodeId, edge.toNodeId].sort().join(":");
  check(!edgePairs.has(pair), `${edge.edgeId} duplicate endpoint pair ${pair}`);
  edgePairs.add(pair);

  const fromNode = nodeById.get(edge.fromNodeId);
  const toNode = nodeById.get(edge.toNodeId);
  const dist = Math.hypot(Number(fromNode.x) - Number(toNode.x), Number(fromNode.y) - Number(toNode.y));
  check(dist >= 120 && dist <= 250, `${edge.edgeId} distance out of range [120, 250]: ${dist.toFixed(1)}`);
}
check(edgeIds.size === 83, "edge IDs must be unique (83 edges)");

const graphRows = data.DungeonGraphData;
const graphNodeRows = data.DungeonGraphNodeData;
const expectedGraphSpecs = new Map([
  ["GRAPH_39_LOWER", { nodeCount: 39, partyCount: 4 }],
  ["GRAPH_49_INTERMEDIATE", { nodeCount: 49, partyCount: 6 }],
  ["GRAPH_59_UPPER", { nodeCount: 59, partyCount: 8 }],
]);
// One authored TREASURE row (converted from an ORE farming node) is shared by every graph, so
// each dungeon gets exactly one treasure chest and FARMING drops by one across the board.
const expectedRoleCounts = {
  39: { START: 4, MONSTER: 9, FARMING: 8, EVENT: 6, PORT: 6, ELITE: 4, BOSS: 1, TREASURE: 1 },
  49: { START: 6, MONSTER: 12, FARMING: 9, EVENT: 7, PORT: 8, ELITE: 5, BOSS: 1, TREASURE: 1 },
  59: { START: 8, MONSTER: 15, FARMING: 10, EVENT: 8, PORT: 9, ELITE: 7, BOSS: 1, TREASURE: 1 }
};

const graphIds = unique(graphRows, "graphId", "graph");
const membershipSortOrders = new Set();

for (const row of graphNodeRows) {
  check(graphIds.has(row.graphId), `${row.graphId}:${row.nodeId} missing graph`);
  check(nodeIds.has(row.nodeId), `${row.graphId}:${row.nodeId} missing node`);
  strictBoolean(row.enabled, `${row.graphId}:${row.nodeId}.enabled`);
  strictBoolean(row.isStart, `${row.graphId}:${row.nodeId}.isStart`);

  const sortOrder = strictNumber(
    row.sortOrder,
    `${row.graphId}:${row.nodeId}.sortOrder`,
    { integer: true, min: 1, max: graphNodeRows.length }
  );
  check(!membershipSortOrders.has(sortOrder), `duplicate graph-node sortOrder ${sortOrder}`);
  membershipSortOrders.add(sortOrder);

  const startOrder = strictNumber(
    row.startOrder,
    `${row.graphId}:${row.nodeId}.startOrder`,
    { integer: true, min: 0, max: 8 }
  );
  check(row.isStart === "true" ? startOrder > 0 : startOrder === 0,
    `${row.graphId}:${row.nodeId} invalid startOrder`);
}

for (const dungeon of dungeons) {
  const spec = expectedGraphSpecs.get(dungeon.nodeMapId);
  check(spec !== undefined, `${dungeon.dungeonId} missing graph ${dungeon.nodeMapId}`);
  if (spec) {
    check(Number(dungeon.nodeCount) === spec.nodeCount,
      `${dungeon.dungeonId} nodeCount mismatch`);
  }
}

const variants = {};
for (const graph of graphRows) {
  const members = graphNodeRows.filter((row) => row.graphId === graph.graphId && row.enabled === "true");
  const memberNodeIds = members.map((row) => row.nodeId);
  const starts = members.filter((row) => row.isStart === "true").map((row) => row.nodeId);
  variants[graph.graphId] = { nodes: memberNodeIds, starts, partyCount: Number(graph.partyCount) };
}

for (const [graphId, variant] of Object.entries(variants)) {
  const spec = expectedGraphSpecs.get(graphId);
  check(spec !== undefined, `${graphId} unexpected graph`);
  if (spec) {
    check(variant.nodes.length === spec.nodeCount,
      `${graphId} expected ${spec.nodeCount} members, got ${variant.nodes.length}`);
    check(variant.starts.length === spec.partyCount,
      `${graphId} expected ${spec.partyCount} starts, got ${variant.starts.length}`);
  }

  const active = new Set(variant.nodes);
  const adjacency = Object.fromEntries(variant.nodes.map((id) => [id, []]));
  const graphEdges = [];
  for (const edge of edges) if (active.has(edge.fromNodeId) && active.has(edge.toNodeId)) {
    adjacency[edge.fromNodeId].push(edge.toNodeId);
    adjacency[edge.toNodeId].push(edge.fromNodeId);
    graphEdges.push(edge);
  }
  check(variant.nodes.filter((id) => nodeById.get(id)?.nodeType === "BOSS").length === 1, `${graphId} must have one BOSS`);

  // Role counts check
  const roleCounts = {};
  for (const id of variant.nodes) {
    const type = nodeById.get(id)?.nodeType;
    roleCounts[type] = (roleCounts[type] || 0) + 1;
  }
  const expected = expectedRoleCounts[variant.nodes.length];
  if (expected) {
    for (const [role, count] of Object.entries(expected)) {
      check(roleCounts[role] === count, `${graphId} role ${role} expected ${count}, got ${roleCounts[role]}`);
    }
  }

  // Reachability
  for (const start of variant.starts) {
    const queue = [start];
    const seen = new Set(queue);
    while (queue.length) for (const next of adjacency[queue.shift()] || []) if (!seen.has(next)) { seen.add(next); queue.push(next); }
    check(seen.has("N21"), `${graphId} ${start} cannot reach N21`);
  }

  // Earthquake resilience: removing last 3 closeable edges preserves reachability
  const closeableEdges = graphEdges.filter((e) => e.closeable === "true");
  const tailRemoved = new Set(closeableEdges.slice(-3).map((e) => e.edgeId));
  const resilientAdjacency = Object.fromEntries(variant.nodes.map((id) => [id, []]));
  for (const edge of graphEdges) if (!tailRemoved.has(edge.edgeId)) {
    resilientAdjacency[edge.fromNodeId].push(edge.toNodeId);
    resilientAdjacency[edge.toNodeId].push(edge.fromNodeId);
  }
  for (const start of variant.starts) {
    const queue = [start];
    const seen = new Set(queue);
    while (queue.length) for (const next of resilientAdjacency[queue.shift()] || []) if (!seen.has(next)) { seen.add(next); queue.push(next); }
    check(seen.has("N21"), `${graphId} ${start} cannot reach N21 after earthquake tail closures`);
  }
}

// Treasure chest payout contract. TreasureChestRewardCatalogLogic duplicates the schema-v2
// recovered-resource vocabulary locally, because a CATALOG must not call a DOMAIN class. Pin the
// two lists together so they can never drift apart silently.
{
  const readMlua = (relative) => fs.readFileSync(path.join(root, relative), "utf8");
  const summary = readMlua("RootDesk/MyDesk/Exploration/Domain/ManualRewardSummaryDomainLogic.mlua");
  const chest = readMlua("RootDesk/MyDesk/Exploration/Catalog/TreasureChestRewardCatalogLogic.mlua");
  const domainIds = [...summary.matchAll(/"([a-z_]+(?:_stone|_ore|_resource))"/g)].map((m) => m[1]);
  const catalogIds = [...chest.matchAll(/([a-z_]+(?:_stone|_ore|_resource))\s*=\s*true/g)].map((m) => m[1]);
  const domainSet = new Set([...domainIds, ...[...summary.matchAll(/\b(?:resources|recovered)\.([a-z_]+)\s*=/g)].map(m => m[1])]);
  check(catalogIds.length > 0, "treasure chest catalog declares no resource vocabulary");
  for (const id of catalogIds) {
    check(domainSet.has(id), `treasure chest resource ${id} is not in the schema-v2 vocabulary`);
  }
  const rewards = readCsv("TreasureChestRewardData");
  check(rewards.length === 4, `TreasureChestRewardData expected 4 graded rows, got ${rewards.length}`);
  const catalogSet = new Set(catalogIds);
  const grades = new Set();
  for (const row of rewards) {
    check(["LOWER", "MIDDLE", "UPPER", "HIGHEST"].includes(row.grade), `chest reward invalid grade ${row.grade}`);
    check(!grades.has(row.grade), `chest reward duplicate grade ${row.grade}`);
    grades.add(row.grade);
    strictNumber(row.gradeOrder, `${row.grade}.gradeOrder`, { integer: true, min: 1, max: 4 });
    strictNumber(row.baseResourceScore, `${row.grade}.baseResourceScore`, { integer: true, min: 1 });
    strictNumber(row.scoreBonusMaxBp, `${row.grade}.scoreBonusMaxBp`, { integer: true, min: 0, max: 10000 });
    strictNumber(row.skillStoneChanceBp, `${row.grade}.skillStoneChanceBp`, { integer: true, min: 0, max: 10000 });
    strictNumber(row.bonusSkillStoneChanceBp, `${row.grade}.bonusSkillStoneChanceBp`, { integer: true, min: 0, max: 10000 });
    strictNumber(row.dimensionCrystalFragmentCount, `${row.grade}.dimensionCrystalFragmentCount`, { integer: true, min: 0 });
    strictBoolean(row.enabled, `${row.grade}.enabled`);
    for (const column of ["resourceIdPrimary", "resourceIdSecondary"]) {
      check(catalogSet.has(row[column]), `${row.grade}.${column} names a non-allowed resource ${row[column]}`);
    }
  }
  check(grades.size === 4, "TreasureChestRewardData must cover all four canonical grades");
}

// Merged dungeons (2026-10-24): one ring graph shared by fifteen rows, each joining a classic outer source
// with the next-grade classic inner source of the same theme. The classic rows stay (dispatchable=false).
{
  const classicById = new Map(dungeons.map((row) => [row.dungeonId, row]));
  for (const row of dungeons) {
    check(row.dispatchable === "false", `${row.dungeonId} classic row must be retired (dispatchable=false)`);
  }
  const mergedIds = unique(merged.DungeonCatalogData, "dungeonId", "merged dungeon");
  check(merged.DungeonCatalogData.length === 15, `merged dungeons expected 15, got ${merged.DungeonCatalogData.length}`);
  const mergedCoverage = new Map();
  for (const row of merged.DungeonCatalogData) {
    check(!classicById.has(row.dungeonId), `${row.dungeonId} merged id collides with a classic row`);
    const outer = classicById.get(row.outerSourceDungeonId);
    const inner = classicById.get(row.innerSourceDungeonId);
    check(outer !== undefined && inner !== undefined, `${row.dungeonId} merged sources missing`);
    if (outer && inner) {
      check(outer.themeId === row.themeId && inner.themeId === row.themeId, `${row.dungeonId} merged source theme mismatch`);
      check(Number(inner.gradeOrder) === Number(outer.gradeOrder) + 1, `${row.dungeonId} inner source must be one grade above outer`);
      check(row.grade === outer.grade && row.gradeOrder === outer.gradeOrder, `${row.dungeonId} grade must be the outer source's`);
      check(row.recommendedPower === outer.recommendedPower, `${row.dungeonId} recommendedPower must be the outer source's`);
      check(row.displayName === inner.displayName, `${row.dungeonId} displayName must be the inner source's`);
    }
    check(row.nodeMapId === "GRAPH_73_MERGED" && row.nodeCount === "73", `${row.dungeonId} must use GRAPH_73_MERGED (73 nodes)`);
    check(row.dispatchable === "true" && row.enabled === "true", `${row.dungeonId} must be enabled and dispatchable`);
    mergedCoverage.set(`${row.themeId}:${row.gradeOrder}`, (mergedCoverage.get(`${row.themeId}:${row.gradeOrder}`) || 0) + 1);
  }
  for (const theme of validThemes) for (const order of [1, 2, 3]) {
    check(mergedCoverage.get(`${theme}:${order}`) === 1, `merged coverage ${theme} grade ${order} must be 1`);
  }
  check(mergedIds.size === 15, "merged dungeon ids must be unique");

  check(merged.DungeonEncounterData.length === 1 && merged.DungeonEncounterData[0].encounterId === "E_MID_BOSS",
    "merged dungeons need exactly one MID_BOSS encounter (E_MID_BOSS)");
  const mergedEncounterIds = new Set([...encounterIds, ...merged.DungeonEncounterData.map((row) => row.encounterId)]);
  const mergedNodeById = new Map(merged.DungeonNodeData.map((row) => [row.nodeId, row]));
  unique(merged.DungeonNodeData, "nodeId", "merged node");
  const bands = new Set(["INNER", "GATE", "OUTER"]);
  const roleBands = { START: ["OUTER"], BOSS: ["INNER"], MID_BOSS: ["GATE"] };
  const startSlotsMerged = new Set();
  for (const node of merged.DungeonNodeData) {
    check(!nodeIds.has(node.nodeId), `${node.nodeId} merged node collides with a classic node`);
    check(bands.has(node.depthBand), `${node.nodeId} invalid depthBand ${node.depthBand}`);
    strictNumber(node.x, `${node.nodeId}.x`);
    strictNumber(node.y, `${node.nodeId}.y`);
    const slot = strictNumber(node.startSlot, `${node.nodeId}.startSlot`, { integer: true, min: 0, max: 64 });
    if (node.nodeType === "START") { check(slot > 0 && !startSlotsMerged.has(slot), `${node.nodeId} invalid start slot`); startSlotsMerged.add(slot); }
    else check(slot === 0, `${node.nodeId} non-start node has start slot`);
    check(node.nodeType !== "TRAP", `${node.nodeId} standalone trap node forbidden`);
    if (roleBands[node.nodeType]) check(roleBands[node.nodeType].includes(node.depthBand), `${node.nodeId} ${node.nodeType} must sit in ${roleBands[node.nodeType]}`);
    if (node.nodeType !== "START") check(mergedEncounterIds.has(node.encounterId), `${node.nodeId} missing encounter ${node.encounterId}`);
    if (node.nodeType === "MID_BOSS") check(node.encounterId === "E_MID_BOSS", `${node.nodeId} mid-boss must use E_MID_BOSS`);
  }
  const mergedEdgePairs = new Set();
  unique(merged.DungeonEdgeData, "edgeId", "merged edge");
  for (const edge of merged.DungeonEdgeData) {
    check(!edgeIds.has(edge.edgeId), `${edge.edgeId} merged edge collides with a classic edge`);
    const fromNode = mergedNodeById.get(edge.fromNodeId);
    const toNode = mergedNodeById.get(edge.toNodeId);
    check(fromNode && toNode && edge.fromNodeId !== edge.toNodeId, `${edge.edgeId} merged edge endpoints must be merged nodes`);
    const pair = [edge.fromNodeId, edge.toNodeId].sort().join(":");
    check(!mergedEdgePairs.has(pair), `${edge.edgeId} duplicate endpoint pair ${pair}`);
    mergedEdgePairs.add(pair);
    strictBoolean(edge.closeable, `${edge.edgeId}.closeable`);
    if (fromNode && toNode) {
      // Inner rings are tighter than the classic maps (six seats at r120, twelve at r230).
      const dist = Math.hypot(Number(fromNode.x) - Number(toNode.x), Number(fromNode.y) - Number(toNode.y));
      check(dist >= 100 && dist <= 250, `${edge.edgeId} merged distance out of range [100, 250]: ${dist.toFixed(1)}`);
    }
  }
  check(merged.DungeonGraphData.length === 1, "merged dungeons need exactly one ring graph");
  for (const graph of merged.DungeonGraphData) {
    check(graph.layoutKind === "MERGED_RING" && graph.partyCount === "8", `${graph.graphId} must be an 8-party MERGED_RING graph`);
    const members = merged.DungeonGraphNodeData.filter((row) => row.graphId === graph.graphId && row.enabled === "true");
    const memberIds = members.map((row) => row.nodeId);
    const starts = members.filter((row) => row.isStart === "true").map((row) => row.nodeId);
    check(memberIds.length === 73, `${graph.graphId} expected 73 members, got ${memberIds.length}`);
    check(starts.length === 8, `${graph.graphId} expected 8 starts, got ${starts.length}`);
    check(memberIds.every((id) => mergedNodeById.has(id)), `${graph.graphId} members must all be banded merged nodes`);
    const types = memberIds.map((id) => mergedNodeById.get(id)?.nodeType);
    const countOf = (type) => types.filter((value) => value === type).length;
    check(countOf("BOSS") === 1 && graph.bossNodeId === memberIds.find((id) => mergedNodeById.get(id)?.nodeType === "BOSS"),
      `${graph.graphId} must have one BOSS matching bossNodeId`);
    check(countOf("MID_BOSS") === 2, `${graph.graphId} must have two MID_BOSS seats`);
    const chests = memberIds.filter((id) => mergedNodeById.get(id)?.nodeType === "TREASURE");
    check(chests.length === 2 && chests.some((id) => mergedNodeById.get(id).depthBand === "INNER")
      && chests.some((id) => mergedNodeById.get(id).depthBand === "OUTER"), `${graph.graphId} needs one INNER and one OUTER chest`);
    check(memberIds.filter((id) => mergedNodeById.get(id)?.hiddenBossAnchor === "true").length >= 1, `${graph.graphId} needs a hidden boss anchor`);
    const graphEdges = merged.DungeonEdgeData.filter((edge) => memberIds.includes(edge.fromNodeId) && memberIds.includes(edge.toNodeId));
    const reach = (edgeList) => {
      const adjacency = Object.fromEntries(memberIds.map((id) => [id, []]));
      for (const edge of edgeList) { adjacency[edge.fromNodeId].push(edge.toNodeId); adjacency[edge.toNodeId].push(edge.fromNodeId); }
      return (start) => {
        const queue = [start]; const seen = new Set(queue);
        while (queue.length) for (const next of adjacency[queue.shift()] || []) if (!seen.has(next)) { seen.add(next); queue.push(next); }
        return seen;
      };
    };
    const full = reach(graphEdges);
    const tailRemoved = new Set(graphEdges.filter((e) => e.closeable === "true").slice(-3).map((e) => e.edgeId));
    const resilient = reach(graphEdges.filter((e) => !tailRemoved.has(e.edgeId)));
    for (const start of starts) {
      check(full(start).size === memberIds.length, `${graph.graphId} ${start} cannot reach every node`);
      check(resilient(start).has(graph.bossNodeId), `${graph.graphId} ${start} cannot reach ${graph.bossNodeId} after earthquake tail closures`);
    }
  }
}

const output = {
  ok: failures.length === 0,
  counts: Object.fromEntries(Object.entries(data).map(([name, rows]) => [name, rows.length])),
  mergedCounts: Object.fromEntries(Object.entries(merged).map(([name, rows]) => [name, rows.length])),
  coverage: { grades: Object.fromEntries(gradeCoverage), themes: Object.fromEntries(themeCoverage), graphVariants: Object.keys(variants).length },
  failures,
};
console.log(JSON.stringify(output, null, 2));
if (failures.length) process.exitCode = 1;
