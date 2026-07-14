const fs = require("node:fs");
const path = require("node:path");
const { randomUUID } = require("node:crypto");

const ROOT = path.resolve(__dirname, "../..");
const OUT = path.join(ROOT, "RootDesk/MyDesk/Data/M2");
const MONSTER_SOURCE = path.join(ROOT, "master/monsters.json");
const EVENT_SOURCE = path.join(ROOT, "master/events.json");

fs.mkdirSync(OUT, { recursive: true });

function fail(message) {
  throw new Error(`[content-dataset] ${message}`);
}

function assert(condition, message) {
  if (!condition) fail(message);
}

function readJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

function csvCell(value) {
  const text = value === undefined || value === null ? "" : String(value);
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

function writeCsv(name, headers, rows) {
  const lines = [headers.map(csvCell).join(",")];
  for (const row of rows) lines.push(headers.map((header) => csvCell(row[header])).join(","));
  fs.writeFileSync(path.join(OUT, name), `\uFEFF${lines.join("\r\n")}\r\n`, "utf8");
}

function writeMeta(name) {
  const target = path.join(OUT, `${name}.userdataset`);
  if (fs.existsSync(target)) return;
  const id = randomUUID();
  const data = {
    Id: "",
    GameId: "",
    EntryKey: `userdataset://${id}`,
    ContentType: "x-mod/userdataset",
    Content: "",
    Usage: 0,
    UsePublish: 1,
    UseService: 1,
    CoreVersion: "26.5.0.0",
    StudioVersion: "0.1.0.0",
    DynamicLoading: 0,
    ContentProto: {
      Use: "Json",
      Json: { name, id, serveronly: true, syncDataSetWebUrl: "", dynamicloading: 0 },
    },
  };
  fs.writeFileSync(target, `${JSON.stringify(data, null, 2)}\n`, "utf8");
}

function uniqueBy(rows, keyName, label) {
  const seen = new Set();
  for (const row of rows) {
    const value = row[keyName];
    assert(typeof value === "string" && value.length > 0, `${label} has an empty ${keyName}`);
    assert(!seen.has(value), `${label} duplicate ${keyName}: ${value}`);
    seen.add(value);
  }
  return seen;
}

function requiredNumber(value, label, options = {}) {
  assert(typeof value === "number" && Number.isFinite(value), `${label} must be a finite number`);
  if (options.integer) assert(Number.isInteger(value), `${label} must be an integer`);
  if (options.min !== undefined) assert(value >= options.min, `${label} must be >= ${options.min}`);
  if (options.max !== undefined) assert(value <= options.max, `${label} must be <= ${options.max}`);
  return value;
}

function pad(number, width = 2) {
  return String(number).padStart(width, "0");
}

function basisToAggregation(basis) {
  if (basis === "PARTY_AVG" || basis === "PARTY_AVERAGE" || basis === "PARTY_LUCK_NORMALIZED") return "AVERAGE";
  if (basis === "TOP3_SUM" || basis === "SENSE_TOP3") return "SENSE_THREE_MEMBER";
  return "HIGHEST";
}

function titleFromId(value) {
  return String(value)
    .replace(/^evt_/, "")
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

const choiceLabelKo = {
  recover: "보급품 회수",
  search: "수색",
  force_mine: "강제 채굴",
  detour: "우회",
  unlock: "봉인 해제",
  share_supply: "보급품 나누기",
  pass: "지나가기",
  ore_trade: "광석 거래",
  medical_supply: "의약품 구매",
  interpret: "해석",
  offer: "공물 바치기",
  guard_ring: "요정 고리 지키기",
  track: "추적",
  rest: "휴식",
  mine: "채굴",
  restart: "재가동",
  synchronize: "동기화",
  rescue: "구조",
  sprint: "전력 질주",
  maintain: "공기주머니 정비",
};

const monsterMaster = readJson(MONSTER_SOURCE);
const eventMaster = readJson(EVENT_SOURCE);
const monstersSource = monsterMaster.monsters;
const eventsSource = eventMaster.events;
const trapsSource = eventMaster.traps;

assert(Array.isArray(monstersSource) && monstersSource.length === 32, "master/monsters.json must contain exactly 32 monsters");
assert(Array.isArray(eventsSource) && eventsSource.length === 18, "master/events.json must contain exactly 18 events");
assert(Array.isArray(trapsSource) && trapsSource.length === 4, "master/events.json must contain exactly 4 traps");

const monsterIds = uniqueBy(monstersSource, "id", "monster");
const eventIds = uniqueBy(eventsSource, "id", "event");
const trapIds = uniqueBy(trapsSource, "id", "trap");
const validMonsterGrades = new Set(["LOW", "MID", "HIGH", "TOP"]);
const validRanks = new Set(["NORMAL", "ELITE", "BOSS"]);
const validMonsterThemes = new Set(["forest", "volcano", "ruins", "glacier", "underwater"]);
const supportedMonsterOperations = new Set([
  "DAMAGE", "APPLY_STATUS", "MODIFY_DAMAGE_REDUCTION", "MODIFY_DAMAGE_DONE_RATE",
  "MULTI_HIT_DAMAGE", "MODIFY_ALL_DAMAGE_REDUCTION_PP", "CHAIN_DAMAGE",
  "HEAL_MAX_HP_RATE", "DAMAGE_AND_SELF_HEAL",
]);

for (const monster of monstersSource) {
  assert(validMonsterGrades.has(monster.grade), `monster ${monster.id} has invalid grade ${monster.grade}`);
  assert(validRanks.has(monster.rank), `monster ${monster.id} has invalid rank ${monster.rank}`);
  assert(validMonsterThemes.has(monster.theme), `monster ${monster.id} has invalid theme ${monster.theme}`);
  requiredNumber(monster.hp, `${monster.id}.hp`, { integer: true, min: 1 });
  requiredNumber(monster.attack, `${monster.id}.attack`, { integer: true, min: 1 });
  requiredNumber(monster.attack_interval_sec, `${monster.id}.attack_interval_sec`, { min: 0.05 });
  for (const field of ["physical_reduction", "magic_reduction", "evasion"]) {
    requiredNumber(monster[field], `${monster.id}.${field}`, { min: 0, max: 1 });
  }
  assert(monster.basic_attack && typeof monster.basic_attack === "object", `${monster.id}.basic_attack must be an object`);
  assert(Array.isArray(monster.patterns), `${monster.id}.patterns must be an array`);
  const patternIds = new Set();
  for (const pattern of monster.patterns) {
    assert(typeof pattern.id === "string" && pattern.id.length > 0 && !patternIds.has(pattern.id), `${monster.id} has invalid/duplicate pattern id ${pattern.id}`);
    patternIds.add(pattern.id);
    if (pattern.cooldown_sec !== undefined) requiredNumber(pattern.cooldown_sec, `${monster.id}:${pattern.id}.cooldown_sec`, { min: 0.05 });
    else requiredNumber(pattern.uses_per_combat, `${monster.id}:${pattern.id}.uses_per_combat`, { integer: true, min: 1 });
    assert(Array.isArray(pattern.effects) && pattern.effects.length > 0, `${monster.id}:${pattern.id} has no effects`);
    for (const operation of pattern.effects) assert(supportedMonsterOperations.has(operation.op), `${monster.id}:${pattern.id} has unsupported op ${operation.op}`);
  }
}

const monsterEncounterRows = [];
const encounterIds = new Set();
const monsterPoolIds = new Set();
for (const pool of monsterMaster.monster_pools || []) {
  assert(typeof pool.id === "string" && pool.id.length > 0, "monster pool id is required");
  assert(!monsterPoolIds.has(pool.id), `duplicate monster pool id: ${pool.id}`);
  monsterPoolIds.add(pool.id);
  assert(Array.isArray(pool.entries) && pool.entries.length > 0, `monster pool ${pool.id} has no entries`);
  for (const entry of pool.entries) {
    assert(typeof entry.encounter_id === "string" && entry.encounter_id.length > 0, `${pool.id} has an empty encounter id`);
    assert(!encounterIds.has(entry.encounter_id), `duplicate monster encounter id: ${entry.encounter_id}`);
    encounterIds.add(entry.encounter_id);
    requiredNumber(entry.weight, `${entry.encounter_id}.weight`, { integer: true, min: 1 });
    assert(Array.isArray(entry.members) && entry.members.length > 0, `${entry.encounter_id} has no members`);
    entry.members.forEach((member, memberIndex) => {
      assert(monsterIds.has(member.monster_id), `${entry.encounter_id} references missing monster ${member.monster_id}`);
      assert(Array.isArray(member.count) && member.count.length === 2, `${entry.encounter_id} member count must be [min,max]`);
      requiredNumber(member.count[0], `${entry.encounter_id}.minCount`, { integer: true, min: 1 });
      requiredNumber(member.count[1], `${entry.encounter_id}.maxCount`, { integer: true, min: member.count[0] });
      monsterEncounterRows.push({
        poolId: pool.id,
        encounterId: entry.encounter_id,
        encounterWeight: entry.weight,
        slotOrder: memberIndex + 1,
        monsterId: member.monster_id,
        minCount: member.count[0],
        maxCount: member.count[1],
      });
    });
  }
}

const gradeOrderBySource = { LOW: 1, MID: 2, HIGH: 3, TOP: 4 };
const runtimeThemeBySource = {
  forest: "FOREST",
  volcano: "LAVA",
  ruins: "RUINS",
  glacier: "SNOW",
  underwater: "UNDERWATER",
};
const monsters = monstersSource.map((monster) => ({
  monsterId: monster.id,
  displayName: monster.name,
  sourceGrade: monster.grade,
  sourceGradeOrder: gradeOrderBySource[monster.grade],
  themeId: runtimeThemeBySource[monster.theme],
  monsterKind: monster.rank,
  hp: monster.hp,
  attack: monster.attack,
  damageType: String(monster.damage_type || "physical").toUpperCase(),
  attackIntervalMs: Math.round(monster.attack_interval_sec * 1000),
  physicalReductionBp: Math.round(monster.physical_reduction * 10000),
  magicReductionBp: Math.round(monster.magic_reduction * 10000),
  dodgeBp: Math.round(monster.evasion * 10000),
  elementDefenseJson: JSON.stringify(monster.element_defense || {}),
  basicAttackJson: JSON.stringify(monster.basic_attack),
  patternsJson: JSON.stringify(monster.patterns),
  dropTableId: monster.drop_table_id,
  localeKey: `monster.${monster.id}`,
}));

const dungeonGrades = [
  { prefix: "LOW", grade: "LOWER", order: 1, nodeMapId: "GRAPH_13_COMPACT", nodeCount: 13, durationMs: 14400000 },
  { prefix: "MID", grade: "INTERMEDIATE", order: 2, nodeMapId: "GRAPH_18_STANDARD", nodeCount: 18, durationMs: 21600000 },
  { prefix: "UP", grade: "UPPER", order: 3, nodeMapId: "GRAPH_21_STANDARD", nodeCount: 21, durationMs: 28800000 },
  { prefix: "TOP", grade: "HIGHEST", order: 4, nodeMapId: "GRAPH_21_STANDARD", nodeCount: 21, durationMs: 43200000 },
];
const dungeonThemes = [
  {
    id: "FOREST",
    names: ["초록 이끼 숲", "엘리니아 심층림", "고대 정령의 숲", "세계수의 심연"],
    powers: [90, 220, 480, 980],
    environments: ["수풀과 오래된 유적", "거대 수목과 독성 포자", "고대 정령과 변이 식물", "세계수 뿌리 아래의 봉인지"],
  },
  {
    id: "LAVA",
    names: ["붉은 재 동굴", "용암 단층지대", "마그마 심장부", "발록의 용광로"],
    powers: [105, 250, 540, 1100],
    environments: ["고열 지대와 지진 간선", "용암 단층과 지진 간선", "화산의 심장과 고열 지대", "발록의 불꽃과 용암 폭풍"],
  },
  {
    id: "SNOW",
    names: ["서리바람 오솔길", "빙결 요새", "눈보라 협곡", "백룡 설봉"],
    powers: [100, 235, 510, 1040],
    environments: ["빙판과 감각 대응 안개", "빙결 요새와 감각 대응 안개", "시야를 삼키는 눈보라와 빙벽", "백룡의 둥지가 있는 영구동토"],
  },
  {
    id: "RUINS",
    names: ["잊힌 석문 유적", "룬 기계 회랑", "고대 기록 보관소", "차원의 문 심층부"],
    powers: [100, 235, 510, 1060],
    environments: ["봉인 장치와 초급 함정", "룬 장치와 회전식 함정", "고대 장치와 고난도 퍼즐", "차원 왜곡과 최상급 봉인 장치"],
  },
  {
    id: "UNDERWATER",
    names: ["산호빛 침수 통로", "가라앉은 신전", "심해 산호 성채", "레비아탄의 해구"],
    powers: [100, 240, 520, 1060],
    environments: ["산호 지대와 이동 보급 소모", "침수 신전과 조류", "심해 수압과 전류", "레비아탄의 해구와 강한 수압"],
  },
];

const dungeons = [];
const dungeonMonsterPoolRows = [];
for (const grade of dungeonGrades) {
  for (const theme of dungeonThemes) {
    const dungeonId = `DUN_${grade.prefix}_${theme.id}`;
    const sizeSummary = grade.nodeCount === 13 ? "소형 외곽 4개 출발점" : grade.nodeCount === 18 ? "중형 외곽 6개 출발점" : "대형 외곽 8개 출발점";
    dungeons.push({
      dungeonId,
      grade: grade.grade,
      gradeOrder: grade.order,
      themeId: theme.id,
      displayName: theme.names[grade.order - 1],
      recommendedPower: theme.powers[grade.order - 1],
      nodeMapId: grade.nodeMapId,
      nodeCount: grade.nodeCount,
      durationMs: grade.durationMs,
      environmentSummary: `${sizeSummary}·${theme.environments[grade.order - 1]}`,
      enabled: true,
    });
    const themeMonsters = monsters.filter((monster) => monster.themeId === theme.id);
    for (const monster of themeMonsters) {
      dungeonMonsterPoolRows.push({
        dungeonId,
        monsterId: monster.monsterId,
        monsterRole: monster.monsterKind,
        weight: monster.monsterKind === "NORMAL" ? 100 : monster.monsterKind === "ELITE" ? 35 : 15,
      });
    }
  }
}

assert(dungeons.length === 20, "dungeon catalog must contain 20 rows");
uniqueBy(dungeons, "dungeonId", "dungeon");
for (const dungeon of dungeons) {
  const pool = dungeonMonsterPoolRows.filter((row) => row.dungeonId === dungeon.dungeonId);
  assert(pool.filter((row) => row.monsterRole === "NORMAL").length >= 3, `${dungeon.dungeonId} requires at least three NORMAL monsters`);
  assert(pool.some((row) => row.monsterRole === "ELITE"), `${dungeon.dungeonId} requires an ELITE monster`);
  assert(pool.some((row) => row.monsterRole === "BOSS"), `${dungeon.dungeonId} requires a BOSS monster`);
  for (const row of pool) assert(monsterIds.has(row.monsterId), `${dungeon.dungeonId} references missing monster ${row.monsterId}`);
}

const events = [];
const choices = [];
const supportedEventOperations = new Set([
  "CONSUME_ACTION", "DROP_SKILL_STONE", "ENVIRONMENT_DAMAGE_IMMUNITY", "GRANT_FARM_PROFILE_RATE",
  "IGNORE_POST_COMBAT_SUPPLY_COST", "IGNORE_THEME_MOBILITY_PENALTY", "MOVE_ALONG_SELECTED_PATH",
  "NEXT_COMBAT_START_STATUS", "NEXT_ELITE_DROP_RATE", "PARTY_HEAL_MAX_HP_RATE", "PARTY_MAX_HP_DAMAGE_RATE",
  "REMOVE_ALL_TRACES", "RESOURCE_FLAT", "RESOURCE_FLAT_CHANCE", "RESOURCE_RANGE", "RESOURCE_RATE_LOSS",
  "REVEAL_MAP_FIELDS", "REVEAL_NEXT_NODE_TYPE", "REVEAL_NODES", "ROLL_EQUIPMENT_DROP",
  "ROLL_EQUIPMENT_DROP_KEEP_HIGHEST", "ROLL_INJURY", "RUN_MODIFIER", "START_ELITE_ENCOUNTER",
  "START_MONSTER_ENCOUNTER", "SUPPLY_FLAT", "TARGET_MAX_HP_DAMAGE_RATE", "WEIGHTED_REWARD",
]);
function validateEventOperations(operations, label) {
  for (const operation of operations) {
    assert(operation && typeof operation === "object" && supportedEventOperations.has(operation.op), `${label} has unsupported operation ${operation?.op}`);
    if (operation.op === "START_MONSTER_ENCOUNTER") assert(monsterPoolIds.has(operation.pool_id), `${label} references missing monster pool ${operation.pool_id}`);
    if (operation.op === "WEIGHTED_REWARD") {
      assert(Array.isArray(operation.entries) && operation.entries.length > 0, `${label} weighted reward has no entries`);
      operation.entries.forEach((entry, index) => {
        requiredNumber(entry.weight, `${label}.entries[${index}].weight`, { integer: true, min: 1 });
        assert(Array.isArray(entry.effects), `${label}.entries[${index}].effects must be an array`);
        validateEventOperations(entry.effects, `${label}.entries[${index}]`);
      });
    }
  }
}
for (const event of eventsSource) {
  requiredNumber(event.weight, `${event.id}.weight`, { integer: true, min: 1 });
  assert(event.pool === "COMMON" || validMonsterThemes.has(String(event.pool).toLowerCase()), `${event.id} has invalid pool ${event.pool}`);
  assert(Array.isArray(event.choices) && event.choices.length > 0, `${event.id} has no choices`);
  events.push({
    eventId: event.id,
    displayName: event.name,
    poolKind: event.pool === "COMMON" ? "COMMON" : "THEME",
    themeId: event.pool === "COMMON" ? "COMMON" : runtimeThemeBySource[String(event.pool).toLowerCase()],
    weight: event.weight,
    localeKey: `event.${event.id}`,
  });
  event.choices.forEach((choice, index) => {
    assert(typeof choice.id === "string" && choice.id.length > 0, `${event.id} has an empty choice id`);
    assert(Array.isArray(choice.cost) && Array.isArray(choice.success) && Array.isArray(choice.failure), `${event.id}:${choice.id} has malformed operation lists`);
    validateEventOperations(choice.cost, `${event.id}:${choice.id}.cost`);
    validateEventOperations(choice.success, `${event.id}:${choice.id}.success`);
    validateEventOperations(choice.failure, `${event.id}:${choice.id}.failure`);
    validateEventOperations(choice.major_failure || [], `${event.id}:${choice.id}.major_failure`);
    const check = choice.check || {};
    if (choice.check !== null) {
      assert(typeof check.stat === "string" && check.stat.length > 0, `${event.id}:${choice.id} check.stat is required`);
      assert(typeof check.basis === "string" && check.basis.length > 0, `${event.id}:${choice.id} check.basis is required`);
      assert(typeof check.difficulty === "string" && check.difficulty.length > 0, `${event.id}:${choice.id} check.difficulty is required`);
    }
    choices.push({
      choiceId: `${event.id}__${choice.id}`,
      eventId: event.id,
      actionId: choice.id,
      displayName: choiceLabelKo[choice.id] || titleFromId(choice.id),
      sortOrder: index + 1,
      nature: choice.nature,
      stat: check.stat || "",
      basis: check.basis || "",
      aggregation: choice.check === null ? "NONE" : basisToAggregation(check.basis),
      difficulty: check.difficulty || "NONE",
      majorFailEnabled: check.major_fail_enabled === true,
      costJson: JSON.stringify(choice.cost),
      successJson: JSON.stringify(choice.success),
      failureJson: JSON.stringify(choice.failure),
      majorFailureJson: JSON.stringify(choice.major_failure || []),
      localeKey: `event.choice.${event.id}.${choice.id}`,
    });
  });
}
assert(choices.length === 22, "canonical event catalog must contain exactly 22 choices");
uniqueBy(choices, "choiceId", "event choice");
for (const choice of choices) assert(eventIds.has(choice.eventId), `${choice.choiceId} references missing event ${choice.eventId}`);

const commonEventIds = events.filter((event) => event.poolKind === "COMMON").map((event) => event.eventId);
assert(commonEventIds.length === 8, "canonical event catalog must contain exactly 8 common events");
const eventPoolRows = [];
for (const theme of dungeonThemes) {
  const themeEventIds = events.filter((event) => event.themeId === theme.id).map((event) => event.eventId);
  assert(themeEventIds.length === 2, `${theme.id} must contain exactly two themed events`);
  const poolId = `event_pool_${theme.id.toLowerCase()}`;
  commonEventIds.forEach((eventId) => eventPoolRows.push({ poolId, themeId: theme.id, scope: "COMMON", scopeWeight: 60, eventId }));
  themeEventIds.forEach((eventId) => eventPoolRows.push({ poolId, themeId: theme.id, scope: "THEME", scopeWeight: 40, eventId }));
}
assert(eventPoolRows.length === 50, "event pools must contain 50 reference rows");
for (const row of eventPoolRows) assert(eventIds.has(row.eventId), `${row.poolId} references missing event ${row.eventId}`);

const traps = trapsSource.map((trap) => {
  requiredNumber(trap.weight, `${trap.id}.weight`, { integer: true, min: 1 });
  assert(trap.check && typeof trap.check === "object", `${trap.id}.check is required`);
  assert(Array.isArray(trap.failure) && Array.isArray(trap.major_failure), `${trap.id} has malformed operation lists`);
  validateEventOperations(trap.failure, `${trap.id}.failure`);
  validateEventOperations(trap.major_failure, `${trap.id}.major_failure`);
  return {
    trapId: trap.id,
    displayName: trap.name,
    weight: trap.weight,
    stat: trap.check.stat,
    basis: trap.check.basis,
    aggregation: basisToAggregation(trap.check.basis),
    difficulty: trap.check.difficulty,
    majorFailEnabled: trap.check.major_fail_enabled === true,
    failureJson: JSON.stringify(trap.failure),
    majorFailureJson: JSON.stringify(trap.major_failure),
  };
});
const trapPoolRows = [];
for (const sourcePool of eventMaster.trap_pools || []) {
  for (const theme of dungeonThemes) {
    const poolId = `trap_pool_${theme.id.toLowerCase()}`;
    for (const entry of sourcePool.entries || []) {
      assert(trapIds.has(entry.trap_id), `${sourcePool.id} references missing trap ${entry.trap_id}`);
      requiredNumber(entry.weight, `${sourcePool.id}:${entry.trap_id}.weight`, { integer: true, min: 1 });
      trapPoolRows.push({ poolId, themeId: theme.id, trapId: entry.trap_id, weight: entry.weight });
    }
  }
}
assert(trapPoolRows.length === 20, "five canonical theme trap pools must contain 20 rows");

const skills = [];
for (let index = 1; index <= 38; index += 1) {
  skills.push({ skillId: `SK_SLOT_${pad(index)}`, skillClass: "SLOT", effectKind: ["DAMAGE", "SHIELD", "HEAL", "BUFF"][index % 4], power: 20 + index, cooldownMs: 3000 + (index % 5) * 500, localeKey: `skill.slot.${pad(index)}` });
}
for (let index = 1; index <= 18; index += 1) {
  skills.push({ skillId: `SK_UNIQUE_${pad(index)}`, skillClass: "UNIQUE", effectKind: ["DAMAGE", "STATUS", "SUMMON"][index % 3], power: 40 + index * 2, cooldownMs: 5000 + (index % 4) * 1000, localeKey: `skill.unique.${pad(index)}` });
}

const equipment = [];
for (let index = 1; index <= 20; index += 1) equipment.push({ equipmentId: `EQ_W_${pad(index)}`, slotKind: "WEAPON", tier: index, power: 5 + index, localeKey: `equipment.weapon.${pad(index)}` });
for (let index = 1; index <= 15; index += 1) equipment.push({ equipmentId: `EQ_A_${pad(index)}`, slotKind: "ARMOR", tier: index, power: 4 + index, localeKey: `equipment.armor.${pad(index)}` });
for (let index = 1; index <= 17; index += 1) equipment.push({ equipmentId: `EQ_X_${pad(index)}`, slotKind: "ACCESSORY", tier: index, power: 3 + index, localeKey: `equipment.accessory.${pad(index)}` });

const autoDirectives = [
  { directiveId: "SAFE", forcedPriority: "REST_OR_PORT", scoreProfile: "SURVIVAL", tieBreak: "STABLE_ID", target: "REST", nodeScore: 120, lowSupplyThreshold: 25, lowSupplyScore: 500, closureScore: 700, forceRestNode: "N12", forcePortNode: "N20", bossNode: "N21" },
  { directiveId: "FAST", forcedPriority: "NONE", scoreProfile: "PATH_COST", tieBreak: "STABLE_ID", target: "BOSS", nodeScore: 110, lowSupplyThreshold: 25, lowSupplyScore: 500, closureScore: 700, forceRestNode: "N12", forcePortNode: "N20", bossNode: "N21" },
  { directiveId: "TREASURE", forcedPriority: "NONE", scoreProfile: "EVENT_VALUE", tieBreak: "STABLE_ID", target: "EVENT", nodeScore: 100, lowSupplyThreshold: 25, lowSupplyScore: 500, closureScore: 700, forceRestNode: "N12", forcePortNode: "N20", bossNode: "N21" },
  { directiveId: "BOSS", forcedPriority: "BOSS_GATE", scoreProfile: "BOSS_DAMAGE", tieBreak: "STABLE_ID", target: "BOSS", nodeScore: 180, lowSupplyThreshold: 25, lowSupplyScore: 500, closureScore: 700, forceRestNode: "N12", forcePortNode: "N20", bossNode: "N21" },
];

writeCsv("M2SkillData.csv", ["skillId", "skillClass", "effectKind", "power", "cooldownMs", "localeKey"], skills);
writeCsv("M2EquipmentData.csv", ["equipmentId", "slotKind", "tier", "power", "localeKey"], equipment);
writeCsv("M2MonsterFullData.csv", ["monsterId", "displayName", "sourceGrade", "sourceGradeOrder", "themeId", "monsterKind", "hp", "attack", "damageType", "attackIntervalMs", "physicalReductionBp", "magicReductionBp", "dodgeBp", "elementDefenseJson", "basicAttackJson", "patternsJson", "dropTableId", "localeKey"], monsters);
writeCsv("M2MonsterEncounterPoolData.csv", ["poolId", "encounterId", "encounterWeight", "slotOrder", "monsterId", "minCount", "maxCount"], monsterEncounterRows);
writeCsv("M2DungeonCatalogData.csv", ["dungeonId", "grade", "gradeOrder", "themeId", "displayName", "recommendedPower", "nodeMapId", "nodeCount", "durationMs", "environmentSummary", "enabled"], dungeons);
writeCsv("M2DungeonMonsterPoolData.csv", ["dungeonId", "monsterId", "monsterRole", "weight"], dungeonMonsterPoolRows);
writeCsv("M2EventData.csv", ["eventId", "displayName", "poolKind", "themeId", "weight", "localeKey"], events);
writeCsv("M2EventChoiceData.csv", ["choiceId", "eventId", "actionId", "displayName", "sortOrder", "nature", "stat", "basis", "aggregation", "difficulty", "majorFailEnabled", "costJson", "successJson", "failureJson", "majorFailureJson", "localeKey"], choices);
writeCsv("M2EventPoolData.csv", ["poolId", "themeId", "scope", "scopeWeight", "eventId"], eventPoolRows);
writeCsv("M2TrapData.csv", ["trapId", "displayName", "weight", "stat", "basis", "aggregation", "difficulty", "majorFailEnabled", "failureJson", "majorFailureJson"], traps);
writeCsv("M2TrapPoolData.csv", ["poolId", "themeId", "trapId", "weight"], trapPoolRows);
writeCsv("M2AutoDirectiveData.csv", ["directiveId", "forcedPriority", "scoreProfile", "tieBreak", "target", "nodeScore", "lowSupplyThreshold", "lowSupplyScore", "closureScore", "forceRestNode", "forcePortNode", "bossNode"], autoDirectives);

const localeKeys = new Set();
for (const row of [...skills, ...equipment, ...monsters, ...events, ...choices]) localeKeys.add(row.localeKey);
writeCsv("M2ContentLocaleKeys.csv", ["localeKey"], [...localeKeys].sort().map((localeKey) => ({ localeKey })));

for (const name of [
  "M2SkillData",
  "M2EquipmentData",
  "M2MonsterFullData",
  "M2MonsterEncounterPoolData",
  "M2DungeonCatalogData",
  "M2DungeonMonsterPoolData",
  "M2EventData",
  "M2EventChoiceData",
  "M2EventPoolData",
  "M2TrapData",
  "M2TrapPoolData",
  "M2AutoDirectiveData",
  "M2ContentLocaleKeys",
]) writeMeta(name);

assert(skills.length === 56, "skill count mismatch");
assert(equipment.length === 52, "equipment count mismatch");
assert(monsters.length === 32, "monster count mismatch");
assert(events.length === 18, "event count mismatch");
assert(choices.length === 22, "choice count mismatch");
assert(localeKeys.size === 180, "locale key count mismatch");

console.log(JSON.stringify({
  skills: skills.length,
  equipment: equipment.length,
  monsters: monsters.length,
  monsterEncounterRows: monsterEncounterRows.length,
  dungeons: dungeons.length,
  dungeonMonsterPoolRows: dungeonMonsterPoolRows.length,
  events: events.length,
  choices: choices.length,
  eventPoolRows: eventPoolRows.length,
  traps: traps.length,
  trapPoolRows: trapPoolRows.length,
  localeKeys: localeKeys.size,
  refs: "ok",
}));
