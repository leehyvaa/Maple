const fs = require("node:fs");
const path = require("node:path");
const { randomUUID } = require("node:crypto");
const {
  readCsv,
  serializeCsv,
  existingTextFormat,
  expectHeaders,
  indexBy,
  readManifest,
  requireMinimum,
  parseGenerationArgs,
  finalizeOutputs,
} = require("./dataset_generation_support.cjs");
const { loadLocaleCatalog, readExpectedCoreVersion } = require("../lib/locale_catalog.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const OUT = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const MONSTER_SOURCE = path.join(ROOT, "master/monsters.json");
const EVENT_SOURCE = path.join(ROOT, "master/events.json");
const DUNGEON_MONSTER_POOL_SOURCE = path.join(ROOT, "master/dungeon_monster_pools.json");
const generationMode = parseGenerationArgs(process.argv.slice(2), { rootDir: ROOT, liveDir: OUT });
const outputs = new Map();
const manifest = readManifest(OUT);
const expectedCoreVersion = readExpectedCoreVersion(ROOT);

function fail(message) {
  throw new Error(`[content-dataset] ${message}`);
}

function assert(condition, message) {
  if (!condition) fail(message);
}

function readJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

function queueCsv(name, headers, rows) {
  const target = path.join(OUT, name);
  outputs.set(name, serializeCsv(headers, rows, existingTextFormat(target, { bom: true })));
}

function queueMeta(name) {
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
    CoreVersion: expectedCoreVersion,
    StudioVersion: "0.1.0.0",
    DynamicLoading: 0,
    ContentProto: {
      Use: "Json",
      Json: { name, id, serveronly: true, syncDataSetWebUrl: "", dynamicloading: 0 },
    },
  };
  outputs.set(`${name}.userdataset`, `${JSON.stringify(data, null, 2)}\n`);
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
  brace: "흔들림 견디기",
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
  maintain: "등반 장비 정비",
  gather: "채집한다",
  pry: "보관함 개봉",
};

const monsterMaster = readJson(MONSTER_SOURCE);
const eventMaster = readJson(EVENT_SOURCE);
const monstersSource = monsterMaster.monsters;
const eventsSource = eventMaster.events;
const trapsSource = eventMaster.traps;

assert(Array.isArray(monstersSource), "master/monsters.json monsters must be an array");
assert(Array.isArray(eventsSource), "master/events.json events must be an array");
assert(Array.isArray(trapsSource), "master/events.json traps must be an array");
requireMinimum(manifest, "MonsterFullData", monstersSource);
// EventData also includes two generated one-shot hidden-boss seal events per dungeon.
requireMinimum(manifest, "TrapData", trapsSource);

const monsterIds = uniqueBy(monstersSource, "id", "monster");
const eventIds = uniqueBy(eventsSource, "id", "event");
const trapIds = uniqueBy(trapsSource, "id", "trap");
const validMonsterGrades = new Set(["LOW", "MID", "HIGH", "TOP"]);
const validRanks = new Set(["NORMAL", "ELITE", "BOSS"]);
const validMonsterThemes = new Set(["forest", "volcano", "ruins", "glacier", "canyon"]);
const supportedMonsterOperations = new Set([
  "DAMAGE", "APPLY_STATUS", "MODIFY_DAMAGE_REDUCTION", "MODIFY_DAMAGE_DONE_RATE",
  "MULTI_HIT_DAMAGE", "MODIFY_ALL_DAMAGE_REDUCTION_PP", "CHAIN_DAMAGE",
  "HEAL_MAX_HP_RATE", "DAMAGE_AND_SELF_HEAL",
]);

for (const monster of monstersSource) {
  for (const grade of ["LOW", "MID", "HIGH", "TOP"]) {
    requiredNumber(monster.experience_by_dungeon_grade?.[grade], `${monster.id}.experience_by_dungeon_grade.${grade}`, { integer: true, min: 0, max: 100000000 });
  }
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
  canyon: "CANYON",
};
const monsters = monstersSource.map((monster) => ({
  monsterId: monster.id,
  ...Object.fromEntries(["LOW", "MID", "HIGH", "TOP"].map(grade => ["experience" + grade, monster.experience_by_dungeon_grade[grade]])),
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
  { prefix: "LOW", grade: "LOWER", order: 1, nodeMapId: "GRAPH_39_LOWER", nodeCount: 39, durationMs: 14400000 },
  { prefix: "MID", grade: "INTERMEDIATE", order: 2, nodeMapId: "GRAPH_49_INTERMEDIATE", nodeCount: 49, durationMs: 21600000 },
  { prefix: "UP", grade: "UPPER", order: 3, nodeMapId: "GRAPH_59_UPPER", nodeCount: 59, durationMs: 28800000 },
  { prefix: "TOP", grade: "HIGHEST", order: 4, nodeMapId: "GRAPH_59_UPPER", nodeCount: 59, durationMs: 43200000 },
];
// Theme order is part of the emitted CSV contract: DungeonCatalogData / DungeonMonsterPoolData /
// EventPoolData are all written in `for grade { for theme }` order, so this array's order is the row
// order the gate compares byte for byte. It is FOREST -> RUINS -> SNOW -> LAVA -> UNDERWATER, which
// is also the ascending `recommendedPower` order inside every grade.
//
// `powers` is the shipped recommended-power ladder (base 1500 / 3400 / 5700 / 9000 per grade, +300 /
// +400 / +600 / +800 per theme step). The earlier 90..1100 values were the pre-flat-combat scale and
// no longer match any shipped dataset.
const dungeonThemes = [
  {
    id: "FOREST",
    names: ["초록 이끼 숲", "엘리니아 심층림", "고대 정령의 숲", "세계수의 심연"],
    powers: [1500, 3400, 5700, 9000],
    environments: ["수풀과 오래된 유적", "거대 수목과 독성 포자", "고대 정령과 변이 식물", "세계수 뿌리 아래의 봉인지"],
  },
  {
    id: "RUINS",
    names: ["잊힌 석문 유적", "룬 기계 회랑", "고대 기록 보관소", "차원의 문 심층부"],
    powers: [1800, 3800, 6300, 9800],
    environments: ["봉인 장치와 초급 함정", "룬 장치와 회전식 함정", "고대 장치와 고난도 퍼즐", "차원 왜곡과 최상급 봉인 장치"],
  },
  {
    id: "SNOW",
    names: ["서리바람 오솔길", "빙결 요새", "눈보라 협곡", "백룡 설봉"],
    powers: [2100, 4200, 6900, 10600],
    environments: ["빙판과 감각 대응 안개", "빙결 요새와 감각 대응 안개", "시야를 삼키는 눈보라와 빙벽", "백룡의 둥지가 있는 영구동토"],
  },
  {
    id: "LAVA",
    names: ["붉은 재 동굴", "용암 단층지대", "마그마 심장부", "발록의 용광로"],
    powers: [2400, 4600, 7500, 11400],
    environments: ["고열 지대와 지진 간선", "용암 단층과 지진 간선", "화산의 심장과 고열 지대", "발록의 불꽃과 용암 폭풍"],
  },
  {
    id: "CANYON", stableId: "UNDERWATER",
    names: ["바람깎인 절벽길", "칼바람 협곡", "폭풍의 첨봉", "천공룡의 둥지"],
    powers: [2700, 5000, 8100, 12200],
    environments: Array(4).fill("깎아지른 절벽과 강풍·비행형 몬스터·높은 회피율"),
  },
];

// Second shipped theme order. TrapPoolData, the hidden-seal EventData rows and the EventPoolData pool
// sequence were all frozen before the catalog order above was settled, so they still ship as
// FOREST -> LAVA -> SNOW -> RUINS -> UNDERWATER. Reusing `dungeonThemes` for those tables silently
// rewrites their row order, which is why this list is explicit rather than derived.
const legacyThemeOrder = ["FOREST", "LAVA", "SNOW", "RUINS", "CANYON"];

const dungeons = [];
const dungeonMonsterPoolRows = [];
for (const grade of dungeonGrades) {
  for (const theme of dungeonThemes) {
    const dungeonId = `DUN_${grade.prefix}_${theme.stableId || theme.id}`;
    const sizeSummary = grade.nodeCount === 39 ? "39노드·외곽 4개 출발점" : grade.nodeCount === 49 ? "49노드·외곽 6개 출발점" : "59노드·외곽 8개 출발점";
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
  }
}

// The dungeon encounter roster is authored, not derived.
//
// It used to be derived as "every monster whose theme matches the dungeon's theme", which produced
// 244 rows against the 110 shipped ones and put TOP-grade monsters into LOW dungeons. No derivation
// can reproduce the shipped table, and the reason is a content gap rather than curation: several
// tiers still reuse the tier below because the roster has no higher-grade monster for that theme yet
// (the original forest roster only contained LOW monsters). A generator
// cannot invent monsters that do not exist, so the roster is authored in
// master/dungeon_monster_pools.json and emitted 1:1 here.
const dungeonMonsterPoolMaster = readJson(DUNGEON_MONSTER_POOL_SOURCE);
const normalPoolMinRows = Number(readCsv(path.join(OUT, "CombatRuntimeRuleData.csv"))
  .rows.find((row) => row.ruleId === "DUNGEON_NORMAL_POOL_MIN_ROWS").integerValue);
assert(Number.isInteger(normalPoolMinRows) && normalPoolMinRows >= 1, "Invalid NORMAL pool minimum");
assert(Array.isArray(dungeonMonsterPoolMaster.pools), "master/dungeon_monster_pools.json pools must be an array");
const dungeonIdsInOrder = new Set(dungeons.map((dungeon) => dungeon.dungeonId));
const seenPoolDungeonIds = new Set();
for (const pool of dungeonMonsterPoolMaster.pools) {
  const dungeonId = String(pool?.dungeon_id || "");
  assert(dungeonIdsInOrder.has(dungeonId), `dungeon monster pool references unknown dungeon ${dungeonId || "<empty>"}`);
  assert(!seenPoolDungeonIds.has(dungeonId), `duplicate dungeon monster pool for ${dungeonId}`);
  seenPoolDungeonIds.add(dungeonId);
  assert(Array.isArray(pool.entries) && pool.entries.length > 0, `${dungeonId} monster pool has no entries`);
  for (const entry of pool.entries) {
    assert(monsterIds.has(entry.monster_id), `${dungeonId} references missing monster ${entry.monster_id}`);
    assert(validRanks.has(entry.role), `${dungeonId}:${entry.monster_id} has invalid role ${entry.role}`);
    requiredNumber(entry.weight, `${dungeonId}:${entry.monster_id}.weight`, { integer: true, min: 1 });
    dungeonMonsterPoolRows.push({
      dungeonId,
      monsterId: entry.monster_id,
      monsterRole: entry.role,
      weight: entry.weight,
    });
  }
}
for (const dungeonId of dungeonIdsInOrder) {
  assert(seenPoolDungeonIds.has(dungeonId), `dungeon monster pool missing for ${dungeonId}`);
}

requireMinimum(manifest, "DungeonCatalogData", dungeons);
uniqueBy(dungeons, "dungeonId", "dungeon");
for (const dungeon of dungeons) {
  const pool = dungeonMonsterPoolRows.filter((row) => row.dungeonId === dungeon.dungeonId);
  assert(pool.filter((row) => row.monsterRole === "NORMAL").length >= normalPoolMinRows, `${dungeon.dungeonId} requires the configured minimum NORMAL species`);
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
  "START_MONSTER_ENCOUNTER", "MOBILITY_FLAT", "SUPPLY_FLAT", "TARGET_MAX_HP_DAMAGE_RATE", "WEIGHTED_REWARD",
  "TRIGGER_EARTHQUAKE", "GRANT_TREASURE_KEY", "EMPOWER_BOSS",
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
    hiddenBossTriggerId: "",
    notificationLocaleKey: "",
    // Authored per event in master/events.json (only the empowered-boss events carry one today).
    // The generator used to drop this column entirely, so the shipped CSV had a 9th column the
    // regeneration could not reproduce - i.e. permanent MASTER_CSV_DRIFT on EventData.
    promptLocaleKey: event.prompt_locale_key || "",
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
// The hidden-seal events and the event pools ship in the legacy theme order, the same one TrapPoolData
// uses, while DungeonCatalogData / DungeonMonsterPoolData ship in the catalog order above. Two orders
// coexist in the shipped data; iterate the matching one per table instead of quietly rewriting rows.
const legacyOrderedDungeons = [];
for (const grade of dungeonGrades) {
  for (const themeId of legacyThemeOrder) {
    const dungeon = dungeons.find((candidate) => candidate.gradeOrder === grade.order && candidate.themeId === themeId);
    assert(dungeon !== undefined, `legacy dungeon order references unknown dungeon DUN_${grade.prefix}_${themeId}`);
    legacyOrderedDungeons.push(dungeon);
  }
}
assert(legacyOrderedDungeons.length === dungeons.length, "legacy dungeon order must cover every dungeon");

for (const dungeon of legacyOrderedDungeons) {
  for (const triggerId of ["A", "B"]) {
    const eventId = `evt_hidden_seal_${dungeon.dungeonId.toLowerCase()}_${triggerId.toLowerCase()}`;
    eventIds.add(eventId);
    events.push({ eventId, displayName: "봉인의 전조", poolKind: "THEME", themeId: dungeon.themeId,
      // Shipped weight is 1. The generator still carried the pre-tuning 3.
      weight: 1, localeKey: "event.hidden_seal.trigger", hiddenBossTriggerId: triggerId,
      notificationLocaleKey: `event.hidden_seal.${dungeon.dungeonId.toLowerCase()}.${triggerId.toLowerCase()}`,
      promptLocaleKey: "" });
    choices.push({ choiceId: `${eventId}__observe`, eventId, actionId: "observe", displayName: "징조를 살핀다",
      sortOrder: 1, nature: "NEUTRAL", stat: "", basis: "", aggregation: "NONE", difficulty: "NONE",
      majorFailEnabled: false, costJson: "[]", successJson: "[]", failureJson: "[]", majorFailureJson: "[]",
      localeKey: "event.choice.hidden_seal.observe" });
  }
}
requireMinimum(manifest, "EventChoiceData", choices);
uniqueBy(choices, "choiceId", "event choice");
for (const choice of choices) assert(eventIds.has(choice.eventId), `${choice.choiceId} references missing event ${choice.eventId}`);

const commonEventIds = events.filter((event) => event.poolKind === "COMMON").map((event) => event.eventId);
assert(commonEventIds.length > 0, "canonical event catalog must contain at least one common event");
const eventPoolRows = [];
for (const dungeon of legacyOrderedDungeons) {
  const themeEvents = events.filter((event) => event.themeId === dungeon.themeId
    && (event.hiddenBossTriggerId === "" || event.eventId.includes(dungeon.dungeonId.toLowerCase())));
  // Inside a pool the empowered-boss event leads the THEME block, then the ordinary themed events in
  // master order, then the two hidden-seal triggers (which are appended to `events` last). The
  // empowered-boss event is identified by its authored prompt key, not by a hardcoded id list.
  const themeEventIds = [
    ...themeEvents.filter((event) => event.promptLocaleKey !== ""),
    ...themeEvents.filter((event) => event.promptLocaleKey === ""),
  ].map((event) => event.eventId);
  assert(themeEventIds.length > 0, `${dungeon.dungeonId} must contain themed events`);
  const poolId = `event_pool_${dungeon.dungeonId.toLowerCase()}`;
  commonEventIds.forEach((eventId) => eventPoolRows.push({ poolId, dungeonId: dungeon.dungeonId, themeId: dungeon.themeId, scope: "COMMON", scopeWeight: 60, eventId }));
  themeEventIds.forEach((eventId) => eventPoolRows.push({ poolId, dungeonId: dungeon.dungeonId, themeId: dungeon.themeId, scope: "THEME", scopeWeight: 40, eventId }));
}
requireMinimum(manifest, "EventPoolData", eventPoolRows);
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
// TrapPoolData is one of the tables on the legacy theme order (see `legacyThemeOrder`).
const trapPoolThemes = legacyThemeOrder.map((id) => {
  const theme = dungeonThemes.find((candidate) => candidate.id === id);
  assert(theme !== undefined, `trap pool theme order references unknown theme ${id}`);
  return theme;
});
const trapPoolRows = [];
for (const sourcePool of eventMaster.trap_pools || []) {
  for (const theme of trapPoolThemes) {
    const poolId = `trap_pool_${(theme.stableId || theme.id).toLowerCase()}`;
    for (const entry of sourcePool.entries || []) {
      assert(trapIds.has(entry.trap_id), `${sourcePool.id} references missing trap ${entry.trap_id}`);
      requiredNumber(entry.weight, `${sourcePool.id}:${entry.trap_id}.weight`, { integer: true, min: 1 });
      trapPoolRows.push({ poolId, themeId: theme.id, trapId: entry.trap_id, weight: entry.weight });
    }
  }
}
requireMinimum(manifest, "TrapPoolData", trapPoolRows);

const autoDirectives = [
  { directiveId: "SAFE", scoreProfile: "SURVIVAL", target: "REST", nodeScore: 120 },
  { directiveId: "FAST", scoreProfile: "PATH_COST", target: "BOSS", nodeScore: 110 },
  { directiveId: "TREASURE", scoreProfile: "EVENT_VALUE", target: "EVENT", nodeScore: 100 },
  { directiveId: "BOSS", scoreProfile: "BOSS_DAMAGE", target: "BOSS", nodeScore: 180 },
];

const localeCatalog = loadLocaleCatalog(OUT, { rootDir: ROOT, strict: true });
const localeRowsByKey = localeCatalog.byKey;
const localeContract = readCsv(path.join(OUT, "ContentLocaleKeys.csv"));
expectHeaders(localeContract, ["localeKey"], "ContentLocaleKeys");
const contractRowsByKey = indexBy(localeContract.rows, "localeKey", "ContentLocaleKeys");
for (const key of localeRowsByKey.keys()) assert(contractRowsByKey.has(key), `ContentLocaleKeys is missing ${key}`);
for (const key of contractRowsByKey.keys()) assert(localeRowsByKey.has(key), `ContentLocaleKeys has orphan ${key}`);
for (const row of [...monsters, ...events, ...choices]) {
  assert(localeRowsByKey.has(row.localeKey), `generated content references missing locale ${row.localeKey}`);
}

const generatedTables = new Map([
  ["MonsterFullData", monsters],
  ["MonsterEncounterPoolData", monsterEncounterRows],
  ["DungeonCatalogData", dungeons],
  ["DungeonMonsterPoolData", dungeonMonsterPoolRows],
  ["EventData", events],
  ["EventChoiceData", choices],
  ["EventPoolData", eventPoolRows],
  ["TrapData", traps],
  ["TrapPoolData", trapPoolRows],
  ["AutoDirectiveData", autoDirectives],
]);
for (const [name, rows] of generatedTables) requireMinimum(manifest, name, rows);

queueCsv("MonsterFullData.csv", ["monsterId", "displayName", "sourceGrade", "sourceGradeOrder", "themeId", "monsterKind", "hp", "attack", "damageType", "attackIntervalMs", "physicalReductionBp", "magicReductionBp", "dodgeBp", "elementDefenseJson", "basicAttackJson", "patternsJson", "dropTableId", "localeKey", "experienceLOW", "experienceMID", "experienceHIGH", "experienceTOP"], monsters);
queueCsv("MonsterEncounterPoolData.csv", ["poolId", "encounterId", "encounterWeight", "slotOrder", "monsterId", "minCount", "maxCount"], monsterEncounterRows);
queueCsv("DungeonCatalogData.csv", ["dungeonId", "grade", "gradeOrder", "themeId", "displayName", "recommendedPower", "nodeMapId", "nodeCount", "durationMs", "environmentSummary", "enabled"], dungeons);
queueCsv("DungeonMonsterPoolData.csv", ["dungeonId", "monsterId", "monsterRole", "weight"], dungeonMonsterPoolRows);
queueCsv("EventData.csv", ["eventId", "displayName", "poolKind", "themeId", "weight", "localeKey", "hiddenBossTriggerId", "notificationLocaleKey", "promptLocaleKey"], events);
queueCsv("EventChoiceData.csv", ["choiceId", "eventId", "actionId", "displayName", "sortOrder", "nature", "stat", "basis", "aggregation", "difficulty", "majorFailEnabled", "costJson", "successJson", "failureJson", "majorFailureJson", "localeKey"], choices);
queueCsv("EventPoolData.csv", ["poolId", "dungeonId", "themeId", "scope", "scopeWeight", "eventId"], eventPoolRows);
queueCsv("TrapData.csv", ["trapId", "displayName", "weight", "stat", "basis", "aggregation", "difficulty", "majorFailEnabled", "failureJson", "majorFailureJson"], traps);
queueCsv("TrapPoolData.csv", ["poolId", "themeId", "trapId", "weight"], trapPoolRows);
queueCsv("AutoDirectiveData.csv", ["directiveId", "scoreProfile", "target", "nodeScore"], autoDirectives);

for (const name of [
  "MonsterFullData",
  "MonsterEncounterPoolData",
  "DungeonCatalogData",
  "DungeonMonsterPoolData",
  "EventData",
  "EventChoiceData",
  "EventPoolData",
  "TrapData",
  "TrapPoolData",
  "AutoDirectiveData",
]) queueMeta(name);

const generation = finalizeOutputs({
  liveDir: OUT,
  outputs,
  mode: generationMode,
  label: "content-datasets",
});

console.log(JSON.stringify({
  monsters: monsters.length,
  monsterEncounterRows: monsterEncounterRows.length,
  dungeons: dungeons.length,
  dungeonMonsterPoolRows: dungeonMonsterPoolRows.length,
  events: events.length,
  choices: choices.length,
  eventPoolRows: eventPoolRows.length,
  traps: traps.length,
  trapPoolRows: trapPoolRows.length,
  localeKeys: localeRowsByKey.size,
  refs: "ok",
  generation,
}, null, 2));
