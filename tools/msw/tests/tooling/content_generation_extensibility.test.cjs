"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const root = path.resolve(__dirname, "../../../..");
const { validateMonsterSkillIdentity } = require("../../builders/generate_monster_skills.cjs");
const { loadLiveDungeonCatalog, themeEventIncluded } = require("../../builders/lib/live_dungeon_catalog.cjs");
const { readCsv } = require("../../builders/dataset_generation_support.cjs");
const { compareCatalogs } = require("../../lib/content_compatibility.cjs");

const dataDir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
const themes = readCsv(path.join(dataDir, "ContentThemeData.csv")).rows;
const localeKeys = new Set(readCsv(path.join(dataDir, "LocaleAdventureData.csv")).rows.map((row) => row.Key));
const livePath = path.join(root, "master/live_dungeon_catalog.json");
const before = fs.readFileSync(livePath);

const loaded = loadLiveDungeonCatalog(livePath, { themeRows: themes, localeKeys });
assert.equal(loaded.dungeons.length, 20);
assert.deepEqual(loaded.dungeons.map((dungeon) => dungeon.dungeonId).slice(0, 2), ["DUN_LOW_FOREST", "DUN_LOW_RUINS"]);

const extension = JSON.parse(before.toString("utf8"));
const sample = { ...extension.dungeons[0] };
sample.dungeonId = "DUN_LOW_FOREST_B";
sample.catalogOrder = 21;
sample.eventPoolOrder = 21;
sample.displayName = "fixture second forest";
sample.hiddenSealLocaleKeys = {
  A: "event.hidden_seal.dun_low_forest.a",
  B: "event.hidden_seal.dun_low_forest.b",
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
const forest = { themeId: "FOREST", dungeonId: "DUN_LOW_FOREST" };
const forestExtra = { themeId: "FOREST", dungeonId: "DUN_LOW_FOREST_B" };
const sealA = { themeId: "FOREST", hiddenBossTriggerId: "A", ownerDungeonId: "DUN_LOW_FOREST" };
const sealB = { themeId: "FOREST", hiddenBossTriggerId: "A", ownerDungeonId: "DUN_LOW_FOREST_B" };
assert.equal(themeEventIncluded(sealA, forest), true);
assert.equal(themeEventIncluded(sealA, forestExtra), false);
assert.equal(themeEventIncluded(sealB, forest), false);
assert.equal(themeEventIncluded({ themeId: "FOREST", hiddenBossTriggerId: "" }, forestExtra), true);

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
  [{ monsterId: "mon_a", skillId: "skill_monster_mon_a" }, { monsterId: "mon_b", skillId: "skill_monster_mon_b" }],
), /Missing representative skill/);

const diffs = compareCatalogs(
  [{ skillId: "skill_a", displayName: "A" }],
  [{ skillId: "skill_b", displayName: "B" }],
  "skillId",
  ["skillId"],
);
assert.deepEqual(diffs.map((diff) => diff.kind).sort(), ["ADDITION", "IDENTITY_BREAK"]);

const skillFile = path.join(dataDir, "MonsterSkillData.csv");
const skillBefore = fs.readFileSync(skillFile);
const dungeonCheck = spawnSync(process.execPath, ["tools/msw/builders/generate_content_datasets.cjs", "--check"], { cwd: root, encoding: "utf8" });
assert.equal(dungeonCheck.status, 0, dungeonCheck.stderr || dungeonCheck.stdout);
const check = spawnSync(process.execPath, ["tools/msw/builders/generate_monster_skills.cjs", "--check"], { cwd: root, encoding: "utf8" });
assert.equal(check.status, 0, check.stderr);
assert.equal(fs.readFileSync(skillFile).equals(skillBefore), true);
require("../../builders/generate_monster_skills.cjs");
assert.equal(fs.readFileSync(skillFile).equals(skillBefore), true);

console.log("content generation extensibility: checks passed");
