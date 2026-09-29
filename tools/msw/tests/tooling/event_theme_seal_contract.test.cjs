"use strict";
const assert=require("node:assert/strict");
const path=require("node:path");
const {readCsv}=require("../../builders/dataset_generation_support.cjs");
const {loadLiveDungeonCatalog}=require("../../builders/lib/live_dungeon_catalog.cjs");
const root=path.resolve(__dirname,"../../../..");
const dataDir=path.join(root,"RootDesk/MyDesk/Data/Catalogs");
const loaded=loadLiveDungeonCatalog(path.join(root,"master/live_dungeon_catalog.json"),{themeRows:readCsv(path.join(dataDir,"ContentThemeData.csv")).rows,localeKeys:new Set(readCsv(path.join(dataDir,"LocaleAdventureData.csv")).rows.map(r=>r.Key))});
// Altar offerings replace every former A/B seal event in all dungeon pools.
const eventRows = readCsv(path.join(dataDir, "EventData.csv")).rows;
const eventPoolRows = readCsv(path.join(dataDir, "EventPoolData.csv")).rows;
assert.equal(eventRows.length, 25);
assert.equal(eventRows.filter(row => row.hiddenBossTriggerId).length, 0);
assert.equal(eventPoolRows.filter(row => row.eventId.startsWith("evt_hidden_seal_")).length, 0);
for (const dungeon of loaded.dungeons) {
  assert(eventPoolRows.some(row => row.dungeonId === dungeon.dungeonId && row.eventId.startsWith("evt_luminous_bloom_")));
}
const localeRows = readCsv(path.join(dataDir, "LocaleAdventureData.csv")).rows;
for (const row of localeRows) {
  const n = Number(row.Key.match(/^ui\.manual\.(\d+)$/)?.[1]);
  if (!row.Key.startsWith("event.") && !(n >= 176 && n <= 246) && row.Key !== "ui.manual.147") continue;
  assert.doesNotMatch(row.ko, /히든\s*보스|보스|토큰 데이터|엘리트 몬스터|스폰|트리거/, row.Key);
  assert.doesNotMatch(row.en, /\bboss\b|token data|\bspawn\b|\btrigger\b/i, row.Key);
}

console.log("PASS: retired A/B events, all dungeon flower pools, immersive ko/en event copy");
