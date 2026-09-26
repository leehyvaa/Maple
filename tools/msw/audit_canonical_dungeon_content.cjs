const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "../..");
const dataDir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
const failures = [];
const check = (condition, message) => { if (!condition) failures.push(message); };

function parseCsvLine(line) {
  const values = [];
  let value = "";
  let quoted = false;
  for (let index = 0; index < line.length; index += 1) {
    const char = line[index];
    if (quoted) {
      if (char === '"' && line[index + 1] === '"') { value += '"'; index += 1; }
      else if (char === '"') quoted = false;
      else value += char;
    } else if (char === '"') quoted = true;
    else if (char === ",") { values.push(value); value = ""; }
    else value += char;
  }
  values.push(value);
  return values;
}

function readCsv(name) {
  const lines = fs.readFileSync(path.join(dataDir, `${name}.csv`), "utf8").replace(/^\uFEFF/, "").trim().split(/\r?\n/);
  const headers = parseCsvLine(lines.shift());
  return lines.map((line) => Object.fromEntries(parseCsvLine(line).map((value, index) => [headers[index], value])));
}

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
  MonsterFullData: 106,
  MonsterEncounterPoolData: 14,
  DungeonCatalogData: 20,
  DungeonMonsterPoolData: 105,
  DungeonHiddenBossPoolData: 20,
  DungeonDimensionalBossPoolData: 20,
  // Ordinary drops plus twelve invaders and five legacy dimensional boss definitions.
  MonsterDropData: 720,
  EventData: 35,
  EventChoiceData: 39,
  EventPoolData: 300,
  TrapData: 4,
  TrapPoolData: 20,
  DungeonNodeData: 59,
  DungeonEdgeData: 83,
  DungeonGraphData: 3,
  DungeonGraphNodeData: 147,
  DungeonEncounterData: 10,
};
const data = {};
for (const [name, count] of Object.entries(expectedCounts)) {
  data[name] = readCsv(name);
  check(data[name].length === count, `${name} expected ${count}, got ${data[name].length}`);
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
  check(row.dropContext === "BASE" || row.dropContext === "HIDDEN", `${row.monsterId} invalid drop context ${row.dropContext}`);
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
    check(canonicalSlotSkillIds.has(skillId) && skillId === `skill_monster_${row.monsterId}`, `${row.monsterId} invalid skill stone ${row.itemTemplateId}`);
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
  check(baseSkillStoneCoverage.has(monsterId), monsterId + " missing BASE skill stone");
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
    check(monster.monsterKind === row.monsterRole, `${key} role mismatch`);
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
// Theme test progression: the previous tier's elite species become ordinary monsters.
const testRosters = {
  DUN_LOW_LAVA: [["mon_fire_boar","mon_lava_fire_stone_ball"],["mon_lava_red_drake_elite","mon_lava_fire_bomb_elite"]],
  DUN_MID_LAVA: [["mon_lava_red_drake","mon_lava_fire_bomb"],["mon_lava_pirate_elite","mon_lava_deep_buffoon_elite"]],
  DUN_UP_LAVA: [["mon_lava_pirate","mon_lava_deep_buffoon"],["mon_lava_fire_dog_elite","mon_lava_pianus_elite"]],
  DUN_LOW_RUINS: [["mon_ruins_stone_ball","mon_ruins_dark_leatty"],["mon_ruins_samiho_elite","mon_ruins_blin_elite"]],
  DUN_MID_RUINS: [["mon_ruins_samiho","mon_ruins_blin"],["mon_ruins_coolie_zombie_elite","mon_ruins_eliza_elite"]],
  DUN_UP_RUINS: [["mon_ruins_coolie_zombie","mon_ruins_eliza"],["mon_ruins_crimson_balrog_elite","mon_ruins_thanatos_elite"]],
  DUN_LOW_FOREST: [["mon_slime", "mon_green_mushroom"], ["mon_forest_evil_eye_elite", "mon_forest_curse_eye_elite"]],
  DUN_MID_FOREST: [["mon_forest_evil_eye", "mon_forest_curse_eye"], ["mon_forest_mix_golem_elite", "mon_forest_copper_drake_elite"]],
  DUN_UP_FOREST: [["mon_forest_mix_golem", "mon_forest_copper_drake"], ["mon_forest_wild_kargo_elite", "mon_forest_jr_balrog_elite"]],
};
for (const [dungeonId, roles] of Object.entries(testRosters)) {
  for (const [index, role] of ["NORMAL", "ELITE"].entries()) {
    const actual = data.DungeonMonsterPoolData.filter((row) => row.dungeonId === dungeonId && row.monsterRole === role);
    check(actual.length === 2 && roles[index].every((id) => actual.some((row) => row.monsterId === id)),
      `${dungeonId}:${role} test roster drift`);
  }
}
for (const normalId of ["mon_forest_evil_eye","mon_forest_curse_eye","mon_forest_mix_golem","mon_forest_copper_drake","mon_lava_red_drake","mon_lava_fire_bomb","mon_lava_pirate","mon_lava_deep_buffoon","mon_ruins_samiho","mon_ruins_blin","mon_ruins_coolie_zombie","mon_ruins_eliza"]) {
  const normal = monsterById.get(normalId);
  const elite = monsterById.get(normalId + "_elite");
  for (const key of ["sourceGrade", "sourceGradeOrder", "hp", "attack", "damageType", "attackIntervalMs",
    "physicalReductionBp", "magicReductionBp", "dodgeBp", "elementDefenseJson", "basicAttackJson", "patternsJson"]) {
    check(normal?.[key] === elite?.[key], `${normalId} promoted NORMAL ${key} drift`);
  }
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
  check(coverage.COMMON >= 9 && coverage.THEME >= 4, `${dungeon.dungeonId} event pool coverage invalid`);
  check(coverage.commonWeight === 60 && coverage.themeWeight === 40, `${dungeon.dungeonId} event pool weights must be 60:40`);
  check(coverage.triggers?.has("A") && coverage.triggers?.has("B") && coverage.triggers.size === 2,
    `${dungeon.dungeonId} must contain one-shot A/B trigger events`);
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
  39: { START: 4, MONSTER: 10, FARMING: 7, EVENT: 7, PORT: 5, ELITE: 4, BOSS: 1, TREASURE: 1 },
  49: { START: 6, MONSTER: 13, FARMING: 8, EVENT: 8, PORT: 7, ELITE: 5, BOSS: 1, TREASURE: 1 },
  59: { START: 8, MONSTER: 16, FARMING: 9, EVENT: 9, PORT: 8, ELITE: 7, BOSS: 1, TREASURE: 1 }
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
  const domainSet = new Set(domainIds);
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
    strictBoolean(row.enabled, `${row.grade}.enabled`);
    for (const column of ["resourceIdPrimary", "resourceIdSecondary"]) {
      check(catalogSet.has(row[column]), `${row.grade}.${column} names a non-allowed resource ${row[column]}`);
    }
  }
  check(grades.size === 4, "TreasureChestRewardData must cover all four canonical grades");
}

const output = {
  ok: failures.length === 0,
  counts: Object.fromEntries(Object.entries(data).map(([name, rows]) => [name, rows.length])),
  coverage: { grades: Object.fromEntries(gradeCoverage), themes: Object.fromEntries(themeCoverage), graphVariants: Object.keys(variants).length },
  failures,
};
console.log(JSON.stringify(output, null, 2));
if (failures.length) process.exitCode = 1;
