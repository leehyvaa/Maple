"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const root = path.resolve(__dirname, "../../../..");
const { validateMonsterSkillIdentity } = require("../../builders/generate_monster_skills.cjs");
const { validateMonsterSkillDrops } = require("../../builders/lib/monster_skill_drops.cjs");
const { buildEventChoicePlan } = require("../../builders/build_event_effect_data.cjs");
const { loadLiveDungeonCatalog, themeEventIncluded } = require("../../builders/lib/live_dungeon_catalog.cjs");
const { readCsv, finalizeOutputs } = require("../../builders/dataset_generation_support.cjs");
const { compareCatalogs } = require("../../lib/content_compatibility.cjs");
const { runMasterDataAudit } = require("../../lib/audit_master_data.cjs");

const dataDir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
const authoredEffects = readCsv(path.join(dataDir, "EventEffectData.csv"));
const existingChoices = readCsv(path.join(dataDir, "EventChoiceData.csv"));
const fixtureChoiceId = "evt_fixture__new_choice";
const fixtureEffect = Object.fromEntries(authoredEffects.headers.map((header) => [header, ""]));
Object.assign(fixtureEffect, {
  seq: String(Math.max(...authoredEffects.rows.map((row) => Number(row.seq))) + 1),
  choiceId: fixtureChoiceId, phase: "SUCCESS", op: "SUPPLY_FLAT", value: "1",
});
const plannedChoice = buildEventChoicePlan(
  { ...authoredEffects, rows: [...authoredEffects.rows, fixtureEffect] },
  { ...existingChoices, rows: [...existingChoices.rows,
    { ...existingChoices.rows[0], choiceId: fixtureChoiceId, eventId: "evt_fixture" }] },
).rebuilt.at(-1);
assert.equal(plannedChoice.choiceId, fixtureChoiceId);
assert.deepEqual(JSON.parse(plannedChoice.successJson), [{ op: "SUPPLY_FLAT", value: 1 }]);
const themes = readCsv(path.join(dataDir, "ContentThemeData.csv")).rows;
const localeKeys = new Set(readCsv(path.join(dataDir, "LocaleAdventureData.csv")).rows.map((row) => row.Key));
const livePath = path.join(root, "master/live_dungeon_catalog.json");
const before = fs.readFileSync(livePath);

const loaded = loadLiveDungeonCatalog(livePath, { themeRows: themes, localeKeys });
assert.equal(loaded.dungeons.length, 20);
// The loader keeps catalogOrder (1..N, no gaps); the onboarding dungeon stays first. The order inside a
// grade is design data (DungeonCatalogData.csv, checked against the loader below), not pinned here.
assert.equal(loaded.dungeons[0].dungeonId, "DUN_LOW_FOREST");
assert.deepEqual(loaded.dungeons.map((dungeon) => dungeon.catalogOrder),
  loaded.dungeons.map((_, index) => index + 1));

const extension = JSON.parse(before.toString("utf8"));
const sample = { ...extension.dungeons[0] };
sample.dungeonId = "DUN_LOW_FOREST_B";
sample.catalogOrder = 21;
sample.eventPoolOrder = 21;
sample.displayName = "fixture second forest";
sample.hiddenSealLocaleKeys = {
  A: "event.hidden_seal.forest.a",
  B: "event.hidden_seal.forest.b",
};
extension.dungeons.push(sample);
const fixture = path.join(os.tmpdir(), "de-live-dungeon-extension.json");
fs.writeFileSync(fixture, JSON.stringify(extension));
const extended = loadLiveDungeonCatalog(fixture, { themeRows: themes, localeKeys });
assert.equal(extended.dungeons.at(-1).dungeonId, "DUN_LOW_FOREST_B");
assert.equal(extended.eventPoolOrder.find((dungeon) => dungeon.dungeonId === "DUN_LOW_FOREST").ownerDungeonId, undefined);
fs.unlinkSync(fixture);
assert.equal(fs.readFileSync(livePath).equals(before), true);

const broken = JSON.parse(before.toString("utf8"));
broken.dungeons[0].grade = "MYTHIC";
const brokenPath = path.join(os.tmpdir(), "de-live-dungeon-broken.json");
fs.writeFileSync(brokenPath, JSON.stringify(broken));
assert.throws(() => loadLiveDungeonCatalog(brokenPath, { themeRows: themes, localeKeys }), /not a supported grade/);
fs.unlinkSync(brokenPath);
for (const [field, value, pattern] of [
  ["nodeCount", 1, /nodeCount does not match/],
  ["nodeMapId", "GRAPH_MISSING", /is not a supported graph/],
  ["hiddenBossPool", [], /hiddenBossPool is required/],
]) {
  const invalid = JSON.parse(before.toString("utf8"));
  invalid.dungeons[0][field] = value;
  const invalidPath = path.join(os.tmpdir(), `de-live-dungeon-${field}.json`);
  fs.writeFileSync(invalidPath, JSON.stringify(invalid));
  assert.throws(() => loadLiveDungeonCatalog(invalidPath, { themeRows: themes, localeKeys }), pattern);
  fs.unlinkSync(invalidPath);
}
const catalogIds = readCsv(path.join(dataDir, "DungeonCatalogData.csv")).rows.map((row) => row.dungeonId);
assert.deepEqual(loaded.catalogRows.map((dungeon) => dungeon.dungeonId), catalogIds);
// Merged dungeons (2026-10-24): fifteen rows after the standard ones; the standard rows are retired.
assert.equal(loaded.merged.length, 15);
assert.ok(loaded.dungeons.every((dungeon) => dungeon.dispatchable === false));
assert.ok(loaded.merged.every((dungeon) => dungeon.dispatchable === true && dungeon.nodeMapId === "GRAPH_73_MERGED"));
for (const [field, value, pattern] of [
  ["innerSourceDungeonId", "DUN_MISSING", /innerSourceDungeonId DUN_MISSING is not a standard dungeon/],
  ["innerSourceDungeonId", "DUN_TOP_FOREST", /one grade above/],
  ["nodeMapId", "GRAPH_49_INTERMEDIATE", /is not a merged graph/],
  ["dungeonId", "DUN_LOW_FOREST", /collides with a standard dungeon/],
]) {
  const invalid = JSON.parse(before.toString("utf8"));
  invalid.merged[0][field] = value;
  const invalidPath = path.join(os.tmpdir(), `de-live-dungeon-merged-${field}.json`);
  fs.writeFileSync(invalidPath, JSON.stringify(invalid));
  assert.throws(() => loadLiveDungeonCatalog(invalidPath, { themeRows: themes, localeKeys }), pattern);
  fs.unlinkSync(invalidPath);
}
const forest = { themeId: "FOREST", dungeonId: "DUN_LOW_FOREST" };
const forestExtra = { themeId: "FOREST", dungeonId: "DUN_LOW_FOREST_B" };
const sealA = { themeId: "FOREST", hiddenBossTriggerId: "A" };
const sealB = { themeId: "FOREST", hiddenBossTriggerId: "B" };
assert.equal(themeEventIncluded(sealA, forest), true);
assert.equal(themeEventIncluded(sealA, forestExtra), true);
assert.equal(themeEventIncluded(sealB, forest), true);
assert.equal(themeEventIncluded(sealA, { themeId: "LAVA" }), false);
assert.equal(themeEventIncluded({ themeId: "FOREST", hiddenBossTriggerId: "" }, forestExtra), true);

require("./event_theme_seal_contract.test.cjs");

validateMonsterSkillIdentity(
  [{ monsterId: "mon_a" }, { monsterId: "mon_b" }],
  [{ monsterId: "mon_a", skillId: "skill_monster_mon_a" }, { monsterId: "mon_b", skillId: "skill_monster_mon_b" }],
);
assert.throws(() => validateMonsterSkillIdentity(
  [{ monsterId: "mon_a" }, { monsterId: "mon_b" }],
  [{ monsterId: "mon_a", skillId: "skill_monster_mon_a" }, { monsterId: "mon_a", skillId: "skill_monster_mon_a" }],
), /Duplicate/);
assert.throws(() => validateMonsterSkillIdentity(
  [{ monsterId: "mon_a" }, { monsterId: "mon_c" }],
  [{ monsterId: "mon_a", skillId: "skill_monster_mon_a" }],
), /Missing representative skill/);
assert.throws(() => validateMonsterSkillIdentity(
  [{ monsterId: "mon_a" }],
  [{ monsterId: "mon_b", skillId: "skill_monster_mon_b" }],
), /Skill without monster definition/);
const extraMonsters = [
  { monsterId: "mon_a" }, { monsterId: "mon_b" }, { monsterId: "mon_c" }, { monsterId: "mon_d" },
];
const extraSkills = extraMonsters.map((monster) => ({
  monsterId: monster.monsterId,
  skillId: `skill_monster_${monster.monsterId}`,
}));
validateMonsterSkillIdentity(extraMonsters, extraSkills);
validateMonsterSkillIdentity(extraMonsters.slice(0, 2), extraSkills.slice(0, 2));
const shippedMonsters = readCsv(path.join(dataDir, "MonsterFullData.csv")).rows;
const shippedSkills = readCsv(path.join(dataDir, "MonsterSkillData.csv")).rows.map(row => ({
  ...row, parameters: JSON.parse(row.parametersJson),
}));
const doubledMonsters = shippedMonsters.concat(shippedMonsters.map((row) => ({
  ...row, monsterId: `${row.monsterId}_fixture`,
})));
const doubledSkills = shippedSkills.concat(shippedSkills.map((row) => ({
  ...row, monsterId: `${row.monsterId}_fixture`,
  skillId: row.skillId.replace(`skill_monster_${row.monsterId}`, `skill_monster_${row.monsterId}_fixture`),
  parameters: { ...row.parameters, replacesSkillIds: (row.parameters.replacesSkillIds || []).map(id => `${id}_fixture`) },
})));
assert.equal(doubledMonsters.length, shippedMonsters.length * 2);
validateMonsterSkillIdentity(doubledMonsters, doubledSkills);
assert.throws(() => validateMonsterSkillIdentity(
  [{ monsterId: "mon_a" }],
  [{ monsterId: "mon_a", skillId: "skill_wrong_mon_a" }],
), /skillId must be skill_monster_/);
const dropMonster = [{ monsterId: "mon_a" }];
const dropSkill = [{ monsterId: "mon_a", skillId: "skill_monster_mon_a" }];
validateMonsterSkillDrops(dropMonster, dropSkill, [{
  monsterId: "mon_a", itemKind: "SKILL_STONE", itemTemplateId: "skill_stone.skill_monster_mon_a",
  dropContext: "BASE", entryId: "base",
}]);
assert.throws(() => validateMonsterSkillDrops(dropMonster, dropSkill, [{
  monsterId: "mon_a", itemKind: "SKILL_STONE", itemTemplateId: "skill_stone.other",
  dropContext: "BASE", entryId: "base",
}]), /Unknown monster skill drop/);
assert.throws(() => validateMonsterSkillDrops(dropMonster, dropSkill, []), /Missing BASE skillbook/);

const diffs = compareCatalogs(
  [{ skillId: "skill_a", displayName: "A" }],
  [{ skillId: "skill_b", displayName: "B" }],
  "skillId",
  ["skillId"],
);
assert.deepEqual(diffs.map((diff) => diff.kind).sort(), ["ADDITION", "IDENTITY_BREAK"]);

const skillFile = path.join(dataDir, "MonsterSkillData.csv");
const skillBefore = fs.readFileSync(skillFile);
const manifestFile = path.join(dataDir, "DataSetManifestData.csv");
const manifestBefore = fs.readFileSync(manifestFile);
const dungeonCheck = spawnSync(process.execPath, ["tools/msw/builders/generate_content_datasets.cjs", "--check"], { cwd: root, encoding: "utf8" });
assert.equal(dungeonCheck.status, 0, dungeonCheck.stderr || dungeonCheck.stdout);
const legacyCheck = spawnSync(process.execPath, ["tools/msw/builders/build_dungeon_hidden_boss_data.cjs", "--check"], { cwd: root, encoding: "utf8" });
assert.equal(legacyCheck.status, 0, legacyCheck.stderr || legacyCheck.stdout);
const legacyPublish = spawnSync(process.execPath, ["tools/msw/builders/build_dungeon_hidden_boss_data.cjs", "--publish"], { cwd: root, encoding: "utf8" });
assert.notEqual(legacyPublish.status, 0);
assert.match(legacyPublish.stderr, /LEGACY_BUILDER_READ_ONLY/);
const headerAudit = spawnSync(process.execPath, ["tools/msw/audit_builder_header_drift.cjs"], { cwd: root, encoding: "utf8" });
assert.equal(headerAudit.status, 0, headerAudit.stderr || headerAudit.stdout);
const imported = spawnSync(process.execPath, ["-e", "require('./tools/msw/builders/generate_content_datasets.cjs')"], { cwd: root, encoding: "utf8" });
assert.equal(imported.status, 0, imported.stderr);
assert.equal(imported.stdout, "", "import must not execute or log the generator");
const check = spawnSync(process.execPath, ["tools/msw/builders/generate_monster_skills.cjs", "--check"], { cwd: root, encoding: "utf8" });
assert.equal(check.status, 0, check.stderr);
const staging = fs.mkdtempSync(path.join(os.tmpdir(), "de-monster-skills-"));
try {
  const staged = spawnSync(process.execPath, ["tools/msw/builders/generate_monster_skills.cjs", "--staging-dir", staging], { cwd: root, encoding: "utf8" });
  assert.equal(staged.status, 0, staged.stderr || staged.stdout);
  assert.equal(fs.readFileSync(path.join(staging, "MonsterSkillData.csv")).equals(skillBefore), true);
  assert.equal(fs.readFileSync(path.join(staging, "DataSetManifestData.csv")).equals(manifestBefore), true);
} finally {
  for (const name of ["MonsterSkillData.csv", "DataSetManifestData.csv"]) {
    const stagedFile = path.join(staging, name);
    if (fs.existsSync(stagedFile)) fs.unlinkSync(stagedFile);
  }
  fs.rmdirSync(staging);
}
assert.equal(fs.readFileSync(skillFile).equals(skillBefore), true);
assert.equal(fs.readFileSync(manifestFile).equals(manifestBefore), true);
const transactionRoot = fs.mkdtempSync(path.join(os.tmpdir(), "de-content-publish-"));
const transactionData = path.join(transactionRoot, "catalogs");
fs.mkdirSync(transactionData);
const firstFile = path.join(transactionData, "MonsterSkillData.csv");
const secondFile = path.join(transactionData, "DataSetManifestData.csv");
fs.writeFileSync(firstFile, "skill-before");
fs.writeFileSync(secondFile, "manifest-before");
const originalRename = fs.renameSync;
try {
  fs.renameSync = function(source, target) {
    if (target === secondFile) throw Error("fixture second-file publish failure");
    return originalRename(source, target);
  };
  assert.throws(() => finalizeOutputs({
    liveDir: transactionData,
    outputs: new Map([
      ["MonsterSkillData.csv", "skill-after"],
      ["DataSetManifestData.csv", "manifest-after"],
    ]),
    mode: { mode: "publish" },
    label: "monster-skill-regression",
  }), /fixture second-file publish failure/);
} finally {
  fs.renameSync = originalRename;
  assert.equal(fs.readFileSync(firstFile, "utf8"), "skill-before");
  assert.equal(fs.readFileSync(secondFile, "utf8"), "manifest-before");
  fs.unlinkSync(firstFile);
  fs.unlinkSync(secondFile);
  fs.rmdirSync(transactionData);
  fs.rmdirSync(transactionRoot);
}
const masterAudit = runMasterDataAudit({ root });
assert.deepEqual(masterAudit.failures.filter((failure) => failure.startsWith("MASTER_")), []);
const eventMaster = JSON.parse(fs.readFileSync(path.join(root, "master/events.json"), "utf8"));
for (const event of eventMaster.events) for (const choice of event.choices) {
  for (const phase of ["cost", "success", "failure", "major_failure"]) {
    assert.equal(Object.hasOwn(choice, phase), false, `${event.id}:${choice.id} duplicates EventEffectData ${phase}`);
  }
}
assert.ok(JSON.parse(fs.readFileSync(path.join(root, "master/manifest.json"), "utf8")).files
  .some((entry) => entry.path === "master/monster_skills.json" && entry.role === "generator-input"));
require("../../builders/generate_monster_skills.cjs");
assert.equal(fs.readFileSync(skillFile).equals(skillBefore), true);

console.log("content generation extensibility: checks passed");
