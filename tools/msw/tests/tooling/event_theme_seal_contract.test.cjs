"use strict";
const assert=require("node:assert/strict");
const path=require("node:path");
const {readCsv}=require("../../builders/dataset_generation_support.cjs");
const {loadLiveDungeonCatalog}=require("../../builders/lib/live_dungeon_catalog.cjs");
const root=path.resolve(__dirname,"../../../..");
const dataDir=path.join(root,"RootDesk/MyDesk/Data/Catalogs");
const loaded=loadLiveDungeonCatalog(path.join(root,"master/live_dungeon_catalog.json"),{themeRows:readCsv(path.join(dataDir,"ContentThemeData.csv")).rows,localeKeys:new Set(readCsv(path.join(dataDir,"LocaleAdventureData.csv")).rows.map(r=>r.Key))});
// Each theme owns exactly one A/B pair; every grade references those same two ids.
const eventRows = readCsv(path.join(dataDir, "EventData.csv")).rows;
const eventPoolRows = readCsv(path.join(dataDir, "EventPoolData.csv")).rows;
const seals = eventRows.filter(row => row.hiddenBossTriggerId);
assert.equal(seals.length, new Set(loaded.dungeons.map(d => d.themeId)).size * 2);
for (const dungeon of loaded.dungeons) {
  const expected = ["a", "b"].map(id => `evt_hidden_seal_${dungeon.themeId.toLowerCase()}_${id}`);
  const actual = eventPoolRows.filter(row => row.dungeonId === dungeon.dungeonId && row.eventId.startsWith("evt_hidden_seal_")).map(row => row.eventId);
  assert.deepEqual(actual.sort(), expected.sort());
  assert.equal(seals.filter(row => row.themeId === dungeon.themeId).length, 2);
}
const localeRows = readCsv(path.join(dataDir, "LocaleAdventureData.csv")).rows;
for (const row of localeRows) {
  const n = Number(row.Key.match(/^ui\.manual\.(\d+)$/)?.[1]);
  if (!row.Key.startsWith("event.") && !(n >= 176 && n <= 246) && row.Key !== "ui.manual.147") continue;
  assert.doesNotMatch(row.ko, /히든\s*보스|보스|토큰 데이터|엘리트 몬스터|스폰|트리거/, row.Key);
  assert.doesNotMatch(row.en, /\bboss\b|token data|\bspawn\b|\btrigger\b/i, row.Key);
}

console.log("PASS: 10 theme-shared seals, 20 dungeon A/B references, immersive ko/en event copy");
