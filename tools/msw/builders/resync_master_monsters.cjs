"use strict";
// Recovery tool for the master/ dual-source contract described in Docs/Architecture_Guide.md §6.
//
// Why this exists
// ---------------
// `master/monsters.json` carries role=generator-input in master/manifest.json, which means
// generate_content_datasets.cjs must be able to regenerate the committed monster CSVs from it and
// MASTER_CSV_DRIFT must stay at 0. That contract broke: the committed monster roster advanced a
// whole generation (61 MapleStory-named monsters) while master/monsters.json stayed on the previous
// invented-name generation (32 entries: mon_root_mite, mon_moss_wolf, ...). The generator therefore
// died with `generated content references missing locale monster.mon_root_mite` - it was resolving
// locale keys for a roster that no longer exists anywhere else in the project.
//
// The committed CSV is the truth (the runtime, the locale partitions and the dungeon pools all agree
// on the 61-monster roster), so recovery means lifting master/monsters.json back up to the committed
// generation, not regenerating CSVs from the stale master.
//
// This script is the exact inverse of the monster mapping in generate_content_datasets.cjs:
//   monsters[]      <- RootDesk/MyDesk/Data/Catalogs/MonsterFullData.csv
//   monster_pools[] <- RootDesk/MyDesk/Data/Catalogs/MonsterEncounterPoolData.csv
// Run it, then run generate_content_datasets.cjs; the regenerated CSV must come back byte-identical
// (that round trip is the proof the inverse is faithful).
//
// Usage: node tools/msw/builders/resync_master_monsters.cjs [--check]
//   --check  report whether the file would change, write nothing (exit 1 when it would).

const fs = require("node:fs");
const path = require("node:path");
const { readCsv, atomicReplace } = require("./dataset_generation_support.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const DATA = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const TARGET = path.join(ROOT, "master/monsters.json");
const checkOnly = process.argv.includes("--check");

// Inverse of runtimeThemeBySource in generate_content_datasets.cjs.
const SOURCE_THEME_BY_RUNTIME = {
  FOREST: "forest",
  LAVA: "volcano",
  RUINS: "ruins",
  SNOW: "glacier",
  CANYON: "canyon",
};

function fail(message) {
  throw new Error(`[resync-master-monsters] ${message}`);
}

function ratioFromBasisPoints(value, label) {
  const basisPoints = Number(value);
  if (!Number.isInteger(basisPoints) || basisPoints < 0 || basisPoints > 10000) {
    fail(`${label} is not a basis-point integer in [0,10000]: ${value}`);
  }
  // toFixed(4) keeps 300 -> 0.03 instead of 0.030000000000000002.
  return Number((basisPoints / 10000).toFixed(4));
}

function integerField(value, label) {
  const parsed = Number(value);
  if (!Number.isInteger(parsed)) fail(`${label} is not an integer: ${value}`);
  return parsed;
}

function parsedJsonField(value, label) {
  try {
    return JSON.parse(value);
  } catch (error) {
    fail(`${label} is not valid JSON: ${error.message}`);
  }
  return null;
}

const monsterRows = readCsv(path.join(DATA, "MonsterFullData.csv")).rows;
const encounterRows = readCsv(path.join(DATA, "MonsterEncounterPoolData.csv")).rows;
if (monsterRows.length === 0) fail("MonsterFullData.csv has no rows");

const monsters = monsterRows.map((row) => {
  const theme = SOURCE_THEME_BY_RUNTIME[row.themeId];
  if (theme === undefined) fail(`${row.monsterId} has unmapped themeId ${row.themeId}`);
  if (row.localeKey !== `monster.${row.monsterId}`) {
    fail(`${row.monsterId} has a non-derivable localeKey ${row.localeKey}`);
  }
  const attackIntervalMs = integerField(row.attackIntervalMs, `${row.monsterId}.attackIntervalMs`);
  return {
    id: row.monsterId,
    experience_by_dungeon_grade: Object.fromEntries(["LOW", "MID", "HIGH", "TOP"].map(grade =>
      [grade, integerField(row["experience" + grade], `${row.monsterId}.experience${grade}`)])),
    name: row.displayName,
    grade: row.sourceGrade,
    theme,
    rank: row.monsterKind,
    hp: integerField(row.hp, `${row.monsterId}.hp`),
    attack: integerField(row.attack, `${row.monsterId}.attack`),
    damage_type: String(row.damageType || "").toLowerCase(),
    attack_interval_sec: Number((attackIntervalMs / 1000).toFixed(3)),
    physical_reduction: ratioFromBasisPoints(row.physicalReductionBp, `${row.monsterId}.physicalReductionBp`),
    magic_reduction: ratioFromBasisPoints(row.magicReductionBp, `${row.monsterId}.magicReductionBp`),
    evasion: ratioFromBasisPoints(row.dodgeBp, `${row.monsterId}.dodgeBp`),
    element_defense: parsedJsonField(row.elementDefenseJson, `${row.monsterId}.elementDefenseJson`),
    drop_table_id: row.dropTableId,
    basic_attack: parsedJsonField(row.basicAttackJson, `${row.monsterId}.basicAttackJson`),
    patterns: parsedJsonField(row.patternsJson, `${row.monsterId}.patternsJson`),
  };
});

// Pools and encounters keep CSV order; slotOrder decides member order inside an encounter.
const pools = [];
const poolsById = new Map();
const encountersByKey = new Map();
for (const row of encounterRows) {
  let pool = poolsById.get(row.poolId);
  if (pool === undefined) {
    pool = { id: row.poolId, entries: [] };
    poolsById.set(row.poolId, pool);
    pools.push(pool);
  }
  const key = `${row.poolId}\u0000${row.encounterId}`;
  let encounter = encountersByKey.get(key);
  if (encounter === undefined) {
    encounter = {
      encounter_id: row.encounterId,
      weight: integerField(row.encounterWeight, `${row.encounterId}.encounterWeight`),
      members: [],
      slots: [],
    };
    encountersByKey.set(key, encounter);
    pool.entries.push(encounter);
  }
  encounter.slots.push({
    slotOrder: integerField(row.slotOrder, `${row.encounterId}.slotOrder`),
    member: {
      monster_id: row.monsterId,
      count: [
        integerField(row.minCount, `${row.encounterId}.minCount`),
        integerField(row.maxCount, `${row.encounterId}.maxCount`),
      ],
    },
  });
}
for (const encounter of encountersByKey.values()) {
  encounter.slots.sort((left, right) => left.slotOrder - right.slotOrder);
  encounter.members = encounter.slots.map((slot) => slot.member);
  delete encounter.slots;
}

const previous = JSON.parse(fs.readFileSync(TARGET, "utf8"));
const header = {
  schema_version: previous.schema_version,
  master_data_version: previous.master_data_version,
  element_defense_default: previous.element_defense_default,
};

// Hand-written master files keep one entity per line, so a roster change reads as a row diff rather
// than a whole-file reflow. JSON.stringify with an indent would reflow every nested object.
const lines = ["{"];
for (const [key, value] of Object.entries(header)) {
  lines.push(`  ${JSON.stringify(key)}: ${JSON.stringify(value)},`);
}
lines.push('  "monsters": [');
monsters.forEach((monster, index) => {
  lines.push(`    ${JSON.stringify(monster)}${index === monsters.length - 1 ? "" : ","}`);
});
lines.push("  ],");
lines.push('  "monster_pools": [');
pools.forEach((pool, index) => {
  lines.push(`    ${JSON.stringify(pool)}${index === pools.length - 1 ? "" : ","}`);
});
lines.push("  ]");
lines.push("}");
const current = fs.readFileSync(TARGET, "utf8");
// Preserve the existing author's layout, so resyncing data does not reflow the entire master file.
const pretty = /"monsters"\s*:\s*\[\s*\r?\n\s*\{\s*\r?\n/.test(current);
const next = pretty
  ? `${JSON.stringify({ ...header, monsters, monster_pools: pools }, null, 2)}\n`
  : `${lines.join("\n")}\n`;
const changed = current !== next;
if (checkOnly) {
  console.log(JSON.stringify({
    ok: !changed,
    changed,
    monsters: monsters.length,
    pools: pools.length,
    encounters: encountersByKey.size,
  }, null, 2));
  process.exitCode = changed ? 1 : 0;
} else {
  if (changed) atomicReplace(TARGET, Buffer.from(next, "utf8"));
  console.log(JSON.stringify({
    ok: true,
    written: changed,
    monsters: monsters.length,
    pools: pools.length,
    encounters: encountersByKey.size,
  }, null, 2));
}
