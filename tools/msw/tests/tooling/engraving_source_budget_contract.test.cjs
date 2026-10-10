"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const test = require("node:test");
const { readCsv } = require("../../builders/dataset_generation_support.cjs");
const {
  resolveEngravingSourceBudgetKind,
  engravingDropChances,
  engravingDropCoverageFailures,
} = require("../../lib/engraving_drop_contract.cjs");

const ROOT = path.resolve(__dirname, "../../../..");
const DATA = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const rows = name => readCsv(path.join(DATA, `${name}.csv`)).rows;
const NORMAL = { targeted: 20, chaos: 50, refine: 0 };
const ELITE = { targeted: 150, chaos: 300, refine: 50 };

test("legacy source families retain their budget independently of intrinsic kind", () => {
  for (const grade of ["low", "mid", "high", "top"]) {
    for (const monsterKind of ["NORMAL", "ELITE"]) {
      assert.deepEqual(engravingDropChances({ monsterKind, dropTableId: `dt_normal_${grade}` }), NORMAL);
      assert.deepEqual(engravingDropChances({ monsterKind, dropTableId: `dt_elite_${grade}` }), ELITE);
    }
  }
});

test("custom and boss definitions keep the established generation policy", () => {
  assert.deepEqual(engravingDropChances({ monsterKind: "NORMAL", dropTableId: "drop_mon_fixture" }), NORMAL);
  assert.deepEqual(engravingDropChances({ monsterKind: "ELITE", dropTableId: "drop_mon_fixture" }), ELITE);
  for (const [sourceGradeOrder, expected] of [
    [1, { targeted: 500, chaos: 800, refine: 200 }],
    [2, { targeted: 650, chaos: 1000, refine: 300 }],
    [3, { targeted: 800, chaos: 1200, refine: 400 }],
    [4, { targeted: 1200, chaos: 1750, refine: 750 }],
  ]) {
    for (const dropTableId of ["dt_boss_low", "drop_boss_fixture"]) {
      assert.deepEqual(engravingDropChances({ monsterKind: "BOSS", sourceGradeOrder, dropTableId }), expected);
    }
  }
});

test("invalid monsters and malformed legacy families fail instead of guessing a budget", () => {
  for (const value of [null, undefined, [], "NORMAL", {}, { monsterKind: "UNKNOWN" },
    { monsterKind: "NORMAL", dropTableId: 1 }, { monsterKind: "NORMAL", dropTableId: "dt_normal_typo" },
    { monsterKind: "ELITE", dropTableId: "dt_elite_" }]) {
    assert.throws(() => resolveEngravingSourceBudgetKind(value), /ENGRAVING_SOURCE_BUDGET_INVALID/);
  }
});

test("shared pool roles preserve source coverage and still reject missing or substituted entries", () => {
  const monsters = rows("MonsterFullData");
  const drops = rows("MonsterDropData");
  const pools = rows("DungeonMonsterPoolData");
  for (const id of ["mon_yeti", "mon_dark_yeti"]) {
    const definition = monsters.find(row => row.monsterId === id);
    assert.deepEqual(new Set(pools.filter(row => row.monsterId === id).map(row => row.monsterRole)),
      new Set(["NORMAL", "ELITE"]));
    assert.equal(definition.monsterKind, "NORMAL");
    assert.deepEqual(engravingDropChances(definition), ELITE);
  }
  for (const id of ["mon_red_centaur", "mon_fire_pyrope", "mon_blue_centaur"]) {
    const definition = monsters.find(row => row.monsterId === id);
    assert.equal(definition.monsterKind, "ELITE");
    assert.deepEqual(engravingDropChances(definition), NORMAL);
  }
  assert.deepEqual(engravingDropCoverageFailures(monsters, drops), []);
  const removed = drops.filter(row => !(row.monsterId === "mon_yeti" && row.entryId === "engraving_refine"));
  assert(engravingDropCoverageFailures(monsters, removed)
    .includes("ENGRAVING_DROP_MISSING:engraving_refine:mon_yeti"));
  const substituted = drops.map(row => row.monsterId === "mon_yeti" && row.entryId === "engraving_refine"
    ? { ...row, monsterId: "mon_red_centaur" } : row);
  const failures = engravingDropCoverageFailures(monsters, substituted);
  assert(failures.includes("ENGRAVING_DROP_MISSING:engraving_refine:mon_yeti"));
  assert(failures.includes("ENGRAVING_DROP_UNEXPECTED:engraving_refine:mon_red_centaur"));
});

test("actual producer stages the complete unchanged drop contract without touching product data", () => {
  const productNames = ["MonsterFullData", "DungeonMonsterPoolData", "MonsterDropData", "ShopProductData",
    "DataSetManifestData", "LocaleEconomyData", "ContentLocaleKeys"];
  const before = new Map(productNames.map(name => [name, fs.readFileSync(path.join(DATA, `${name}.csv`))]));
  const stagingDir = fs.mkdtempSync(path.join(os.tmpdir(), "DungeonExplorers-engraving-source-budget-"));
  const result = spawnSync(process.execPath, ["tools/msw/builders/sync_magic_engraving_distribution.cjs",
    "--staging-dir", stagingDir], { cwd: ROOT, encoding: "utf8" });
  assert.equal(result.status, 0, result.stdout + result.stderr);
  for (const [name, bytes] of before) {
    assert(fs.readFileSync(path.join(DATA, `${name}.csv`)).equals(bytes), `${name} product bytes changed`);
  }
  const original = readCsv(path.join(DATA, "MonsterDropData.csv"));
  const candidate = readCsv(path.join(stagingDir, "MonsterDropData.csv"));
  assert.deepEqual(candidate.headers, original.headers);
  const key = row => `${row.monsterId}|${row.dropContext}|${row.entryId}`;
  const originalByKey = new Map(original.rows.map(row => [key(row), row]));
  const candidateByKey = new Map(candidate.rows.map(row => [key(row), row]));
  assert.equal(originalByKey.size, original.rows.length, "original duplicate drop keys");
  assert.equal(candidateByKey.size, candidate.rows.length, "candidate duplicate drop keys");
  assert.equal(candidateByKey.size, originalByKey.size);
  for (const [entryKey, row] of originalByKey) {
    // All fields: stable ID/context, free item identity, odds, quantity and grade gate.
    assert.deepEqual(candidateByKey.get(entryKey), row, entryKey);
  }
  assert.deepEqual(engravingDropCoverageFailures(rows("MonsterFullData"), candidate.rows), []);
});
