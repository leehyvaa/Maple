const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "../..");
const dataDir = path.join(root, "RootDesk/MyDesk/Data/M2");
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

const expectedCounts = {
  M2MonsterFullData: 32,
  M2MonsterEncounterPoolData: 14,
  M2DungeonCatalogData: 20,
  M2DungeonMonsterPoolData: 128,
  M2EventData: 18,
  M2EventChoiceData: 22,
  M2EventPoolData: 50,
  M2TrapData: 4,
  M2TrapPoolData: 20,
  M2DungeonNodeData: 21,
  M2DungeonEdgeData: 44,
  M2DungeonEncounterData: 9,
};
const data = {};
for (const [name, count] of Object.entries(expectedCounts)) {
  data[name] = readCsv(name);
  check(data[name].length === count, `${name} expected ${count}, got ${data[name].length}`);
}

const monsters = data.M2MonsterFullData;
const monsterIds = unique(monsters, "monsterId", "monster");
const validThemes = new Set(["FOREST", "LAVA", "SNOW", "RUINS", "UNDERWATER"]);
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

const dungeons = data.M2DungeonCatalogData;
const dungeonIds = unique(dungeons, "dungeonId", "dungeon");
const gradeCoverage = new Map();
const themeCoverage = new Map();
for (const dungeon of dungeons) {
  strictNumber(dungeon.gradeOrder, `${dungeon.dungeonId}.gradeOrder`, { integer: true, min: 1, max: 4 });
  strictNumber(dungeon.recommendedPower, `${dungeon.dungeonId}.recommendedPower`, { integer: true, min: 1 });
  strictNumber(dungeon.nodeCount, `${dungeon.dungeonId}.nodeCount`, { integer: true, min: 13, max: 21 });
  strictNumber(dungeon.durationMs, `${dungeon.dungeonId}.durationMs`, { integer: true, min: 1000 });
  strictBoolean(dungeon.enabled, `${dungeon.dungeonId}.enabled`);
  check(validThemes.has(dungeon.themeId), `${dungeon.dungeonId} invalid theme ${dungeon.themeId}`);
  gradeCoverage.set(dungeon.grade, (gradeCoverage.get(dungeon.grade) || 0) + 1);
  themeCoverage.set(dungeon.themeId, (themeCoverage.get(dungeon.themeId) || 0) + 1);
}
for (const grade of ["LOWER", "INTERMEDIATE", "UPPER", "HIGHEST"]) check(gradeCoverage.get(grade) === 5, `${grade} coverage must be 5`);
for (const theme of validThemes) check(themeCoverage.get(theme) === 4, `${theme} coverage must be 4`);

const monsterById = new Map(monsters.map((row) => [row.monsterId, row]));
const dungeonById = new Map(dungeons.map((row) => [row.dungeonId, row]));
const dungeonPools = new Map();
const dungeonPoolKeys = new Set();
for (const row of data.M2DungeonMonsterPoolData) {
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
    check(monster.themeId === dungeon.themeId, `${key} theme mismatch`);
    check(monster.monsterKind === row.monsterRole, `${key} role mismatch`);
  }
  if (!dungeonPools.has(row.dungeonId)) dungeonPools.set(row.dungeonId, { NORMAL: 0, ELITE: 0, BOSS: 0 });
  dungeonPools.get(row.dungeonId)[row.monsterRole] += 1;
}
for (const dungeon of dungeons) {
  const pool = dungeonPools.get(dungeon.dungeonId) || {};
  check(pool.NORMAL >= 3 && pool.ELITE >= 1 && pool.BOSS >= 1, `${dungeon.dungeonId} role coverage invalid`);
}

const encounterSlots = new Set();
for (const row of data.M2MonsterEncounterPoolData) {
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

const events = data.M2EventData;
const eventIds = unique(events, "eventId", "event");
const eventById = new Map(events.map((row) => [row.eventId, row]));
for (const event of events) {
  check(event.poolKind === "COMMON" || event.poolKind === "THEME", `${event.eventId} invalid pool kind`);
  check(event.themeId === "COMMON" || validThemes.has(event.themeId), `${event.eventId} invalid theme`);
  strictNumber(event.weight, `${event.eventId}.weight`, { integer: true, min: 1 });
}
unique(data.M2EventChoiceData, "choiceId", "event choice");
const choiceCount = new Map();
for (const choice of data.M2EventChoiceData) {
  check(eventIds.has(choice.eventId), `${choice.choiceId} missing event ${choice.eventId}`);
  strictNumber(choice.sortOrder, `${choice.choiceId}.sortOrder`, { integer: true, min: 1 });
  strictBoolean(choice.majorFailEnabled, `${choice.choiceId}.majorFailEnabled`);
  for (const field of ["costJson", "successJson", "failureJson", "majorFailureJson"]) {
    const decoded = parseJson(choice[field], `${choice.choiceId}.${field}`);
    check(decoded === null || Array.isArray(decoded), `${choice.choiceId}.${field} must be an array`);
  }
  choiceCount.set(choice.eventId, (choiceCount.get(choice.eventId) || 0) + 1);
}
for (const event of events) check((choiceCount.get(event.eventId) || 0) >= 1, `${event.eventId} has no choices`);

const eventPoolKeys = new Set();
const eventPoolCoverage = new Map();
for (const row of data.M2EventPoolData) {
  check(validThemes.has(row.themeId), `${row.poolId} invalid theme ${row.themeId}`);
  check(row.scope === "COMMON" || row.scope === "THEME", `${row.poolId} invalid scope ${row.scope}`);
  strictNumber(row.scopeWeight, `${row.poolId}.scopeWeight`, { integer: true, min: 1, max: 100 });
  check(eventIds.has(row.eventId), `${row.poolId} missing event ${row.eventId}`);
  const key = `${row.themeId}:${row.scope}:${row.eventId}`;
  check(!eventPoolKeys.has(key), `duplicate event pool row ${key}`);
  eventPoolKeys.add(key);
  const event = eventById.get(row.eventId);
  if (event) check(row.scope === event.poolKind && (row.scope === "COMMON" || row.themeId === event.themeId), `${key} event scope mismatch`);
  const coverage = eventPoolCoverage.get(row.themeId) || { COMMON: 0, THEME: 0, commonWeight: 0, themeWeight: 0 };
  coverage[row.scope] += 1;
  if (row.scope === "COMMON") coverage.commonWeight = Number(row.scopeWeight); else coverage.themeWeight = Number(row.scopeWeight);
  eventPoolCoverage.set(row.themeId, coverage);
}
for (const theme of validThemes) {
  const coverage = eventPoolCoverage.get(theme) || {};
  check(coverage.COMMON === 8 && coverage.THEME === 2, `${theme} event pool must be 8 common + 2 theme`);
  check(coverage.commonWeight === 60 && coverage.themeWeight === 40, `${theme} event pool weights must be 60:40`);
}

const trapIds = unique(data.M2TrapData, "trapId", "trap");
for (const trap of data.M2TrapData) {
  strictNumber(trap.weight, `${trap.trapId}.weight`, { integer: true, min: 1 });
  strictBoolean(trap.majorFailEnabled, `${trap.trapId}.majorFailEnabled`);
  check(Array.isArray(parseJson(trap.failureJson, `${trap.trapId}.failureJson`)), `${trap.trapId}.failureJson must be array`);
  check(Array.isArray(parseJson(trap.majorFailureJson, `${trap.trapId}.majorFailureJson`)), `${trap.trapId}.majorFailureJson must be array`);
}
const trapPoolKeys = new Set();
const trapPoolCoverage = new Map();
for (const row of data.M2TrapPoolData) {
  check(trapIds.has(row.trapId), `${row.poolId} missing trap ${row.trapId}`);
  strictNumber(row.weight, `${row.poolId}:${row.trapId}.weight`, { integer: true, min: 1 });
  const key = `${row.poolId}:${row.trapId}`;
  check(!trapPoolKeys.has(key), `duplicate trap pool row ${key}`);
  trapPoolKeys.add(key);
  trapPoolCoverage.set(row.themeId, (trapPoolCoverage.get(row.themeId) || 0) + 1);
}
for (const theme of validThemes) check(trapPoolCoverage.get(theme) === 4, `${theme} trap pool must contain four canonical traps`);

const nodes = data.M2DungeonNodeData;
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

const encounters = data.M2DungeonEncounterData;
const encounterIds = unique(encounters, "encounterId", "encounter");
const encounterById = new Map(encounters.map((row) => [row.encounterId, row]));
for (const encounter of encounters) {
  for (const field of ["supplyDelta", "knowledgeDelta", "traceDelta"]) strictNumber(encounter[field], `${encounter.encounterId}.${field}`, { integer: true });
  strictBoolean(encounter.requiresChoice, `${encounter.encounterId}.requiresChoice`);
}
const handlerByNodeType = { MONSTER: ["MONSTER", "NORMAL"], ELITE: ["MONSTER", "ELITE"], BOSS: ["BOSS", "BOSS"], FARMING: ["FARMING"], EVENT: ["EVENT"], PORT: ["PORT"] };
for (const node of nodes) {
  if (node.nodeType === "START") check(node.encounterId === "", `${node.nodeId} START must not have encounter`);
  else {
    check(encounterIds.has(node.encounterId), `${node.nodeId} missing encounter ${node.encounterId}`);
    const expected = handlerByNodeType[node.nodeType];
    const actual = encounterById.get(node.encounterId);
    check(expected && actual && actual.handlerKind === expected[0] && (expected[1] === undefined || actual.mobTier === expected[1]), `${node.nodeId} handler mismatch`);
  }
}

const edges = data.M2DungeonEdgeData;
const edgeIds = unique(edges, "edgeId", "edge");
const edgePairs = new Set();
for (const edge of edges) {
  check(nodeIds.has(edge.fromNodeId) && nodeIds.has(edge.toNodeId) && edge.fromNodeId !== edge.toNodeId, `${edge.edgeId} invalid endpoints`);
  strictNumber(edge.cost, `${edge.edgeId}.cost`, { min: Number.EPSILON });
  strictBoolean(edge.closeable, `${edge.edgeId}.closeable`);
  const pair = [edge.fromNodeId, edge.toNodeId].sort().join(":");
  check(!edgePairs.has(pair), `${edge.edgeId} duplicate endpoint pair ${pair}`);
  edgePairs.add(pair);
}
check(edgeIds.size === 44, "edge IDs must be unique");

const variants = {
  GRAPH_13_COMPACT: { nodes: ["N01", "N03", "N05", "N07", "N09", "N11", "N13", "N15", "N17", "N18", "N19", "N20", "N21"], starts: ["N01", "N03", "N05", "N07"] },
  GRAPH_18_STANDARD: { nodes: ["N01", "N02", "N03", "N05", "N06", "N07", "N09", "N10", "N11", "N12", "N13", "N14", "N16", "N17", "N18", "N19", "N20", "N21"], starts: ["N01", "N02", "N03", "N05", "N06", "N07"] },
  GRAPH_21_STANDARD: { nodes: nodes.map((node) => node.nodeId), starts: ["N01", "N02", "N03", "N04", "N05", "N06", "N07", "N08"] },
};
for (const [graphId, variant] of Object.entries(variants)) {
  const active = new Set(variant.nodes);
  const adjacency = Object.fromEntries(variant.nodes.map((id) => [id, []]));
  for (const edge of edges) if (active.has(edge.fromNodeId) && active.has(edge.toNodeId)) {
    adjacency[edge.fromNodeId].push(edge.toNodeId);
    adjacency[edge.toNodeId].push(edge.fromNodeId);
  }
  check(variant.nodes.filter((id) => nodeById.get(id)?.nodeType === "BOSS").length === 1, `${graphId} must have one BOSS`);
  for (const start of variant.starts) {
    const queue = [start];
    const seen = new Set(queue);
    while (queue.length) for (const next of adjacency[queue.shift()] || []) if (!seen.has(next)) { seen.add(next); queue.push(next); }
    check(seen.has("N21"), `${graphId} ${start} cannot reach N21`);
  }
}

const output = {
  ok: failures.length === 0,
  counts: Object.fromEntries(Object.entries(data).map(([name, rows]) => [name, rows.length])),
  coverage: { grades: Object.fromEntries(gradeCoverage), themes: Object.fromEntries(themeCoverage), graphVariants: Object.keys(variants).length },
  failures,
};
console.log(JSON.stringify(output, null, 2));
if (failures.length) process.exitCode = 1;
