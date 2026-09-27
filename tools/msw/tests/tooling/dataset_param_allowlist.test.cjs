"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { runDatasetParamAudit } = require("../../lib/audit_dataset_params.cjs");
const { collectMethodBlocks } = require("../../lib/audit_mlua_extract.cjs");

const additions = [
  ["DungeonContentRepositoryLoaderLogic", "BuildDungeonThemeIndex", "dungeonData"],
  ["DungeonContentRepositoryLoaderLogic", "BuildDungeonHiddenBossPools", "hiddenBossPoolData"],
  ["DungeonContentRepositoryLoaderLogic", "BuildDungeonDimensionalBossPools", "dimensionalBossPoolData"],
  ["DungeonContentRepositoryLoaderLogic", "BuildMonsterDropEntries", "monsterDropData"],
  ["DungeonContentRepositoryLoaderLogic", "BuildMonsterDropEntries", "skillData"],
  ["SkillCompatibilityCatalogLogic", "ReadLegacyPool", "pool"],
  ["SkillEconomyCatalogLogic", "EnsureLoaded_ParseOptionPool", "poolData"],
  ["SkillGrowthRuleCatalogLogic", "ParseSkillMasteryRuleData", "masteryData"],
  ["PartyStatusHudPresentationCatalogLogic", "LoadScalars", "ruleData"],
  ["PartyStatusHudPresentationCatalogLogic", "LoadStatuses", "statusData"],
];

test("dataset exceptions retain exact readonly surfaces and reject writes stale keys and arbitrary objects", () => {
  const root = path.resolve(__dirname, "../../../..");
  const desk = path.join(root, "RootDesk/MyDesk");
  const classes = new Map(fs.readdirSync(desk, { recursive: true })
    .filter(file => file.endsWith(".mlua"))
    .map(file => [path.basename(file, ".mlua"), { text: fs.readFileSync(path.join(desk, file), "utf8") }]));
  const baseline = runDatasetParamAudit({ root, classes });
  assert.deepEqual(baseline.failures, []);
  for (const [className, method, param] of additions) {
    const key = `${className}:${method}:${param}`;
    assert.ok(baseline.excludedKeys.has(key), key);
    const original = classes.get(className).text;
    const lines = original.split(/\r?\n/);
    const block = collectMethodBlocks(original).find(entry => entry.name === method);
    assert.ok(block, method);
    for (const [statement, expected] of [
      [`${param}.Name = "mutated"`, "WRITE"],
      [`${param}:UnrelatedGameCommand()`, "SURFACE"],
    ]) {
      const changed = lines.slice();
      changed.splice(block.bodyStart, 0, `\t\t${statement}`);
      const mutant = new Map(classes);
      mutant.set(className, { text: changed.join("\n") });
      const result = runDatasetParamAudit({ root, classes: mutant });
      assert.ok(result.failures.some(failure => failure.startsWith(`DATASET_PARAM_ALLOWLIST_${expected}:${key}:`)), key);
      assert.equal(result.excludedKeys.has(key), false, key);
    }
    const removed = lines.slice();
    removed.splice(block.bodyStart - 1, block.end - block.bodyStart + 2);
    const stale = new Map(classes);
    stale.set(className, { text: removed.join("\n") });
    assert.ok(runDatasetParamAudit({ root, classes: stale }).failures.includes(`DATASET_PARAM_ALLOWLIST_STALE:${key}`));
  }
  const arbitrary = new Map(classes);
  arbitrary.set("NotADataSet", { text: "@Logic\nscript NotADataSet extends Logic\n\tmethod number Read(any view)\n\t\treturn view:GetRowCount()\n\tend\nend" });
  assert.equal(runDatasetParamAudit({ root, classes: arbitrary }).excludedKeys.has("NotADataSet:Read:view"), false);
});
