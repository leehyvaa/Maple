
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {readCsv} = require("./builders/dataset_generation_support.cjs");
const root = path.resolve(__dirname,"../..");
const rows = name => readCsv(path.join(root,"RootDesk/MyDesk/Data/Catalogs",name+".csv")).rows;
const monsters = rows("MonsterFullData"), drops = rows("MonsterDropData");
const bosses = rows("DungeonDimensionalBossPoolData");
const rules = new Map(rows("ExplorationNumericRuleData").map(r=>[r.ruleId,Number(r.value)]));
// Appendix 08 owns the run chance; invasions are off for launch (0 basis points, previously 500).
for(const [key,value] of Object.entries({INVASION_CHANCE_BP:0,INVASION_TRIGGER_TICK_RANGE:20,
 INVASION_EROSION_INTERVAL_TICKS:40,INVASION_MONSTER_STAT_BP:15000,INVASION_ELITE_CHANCE_BP:2000,
 INVASION_FRAGMENT_EXCHANGE_COST:100})) assert.equal(rules.get(key),value,key);
const tiers = ["LOW","MID","UP","TOP"], amounts=[3,5,10,15], distinctBosses=new Set();
for(let grade=1;grade<=4;grade++){
 const roster=monsters.filter(m=>m.monsterId.startsWith("invader_g"+grade+"_"));
 assert.equal(roster.filter(m=>m.monsterKind==="NORMAL").length,2);
 assert.equal(roster.filter(m=>m.monsterKind==="ELITE").length,1);
 for(const monster of roster){
  assert.equal(Number(monster.sourceGradeOrder),grade);
  const drop=drops.filter(d=>d.monsterId===monster.monsterId && d.itemKind!=="SKILL_STONE");
  assert.equal(drop.length,1);
  assert.deepEqual([drop[0].dropContext,drop[0].itemTemplateId,drop[0].itemKind,Number(drop[0].chanceBp),
   Number(drop[0].minQuantity),Number(drop[0].maxQuantity)],["BASE","dimension_crystal_fragment","MATERIAL",500,amounts[grade-1],amounts[grade-1]]);
 }
 const pool=bosses.filter(b=>b.dungeonId.startsWith("DUN_"+tiers[grade-1]+"_"));
 assert.equal(pool.length,5);
 assert.equal(new Set(pool.map(b=>b.monsterId)).size,1);
 const id=pool[0].monsterId;distinctBosses.add(id);
 const drop=drops.filter(d=>d.monsterId===id && d.itemKind!=="SKILL_STONE");
 assert.equal(drop.length,1);
 assert.deepEqual([drop[0].itemTemplateId,Number(drop[0].chanceBp),Number(drop[0].minQuantity),Number(drop[0].maxQuantity)],
  ["dimension_crystal",10000,1,1]);
}
assert.equal(distinctBosses.size,4);
const exchangePolicies=rows("RequestRateLimitData").filter(r=>r.functionName==="RequestExchangeDimensionFragments");
assert.equal(exchangePolicies.length,1,"exchange RPC must be admitted by one policy");
assert.equal(exchangePolicies[0].logicName,"GameRequestBridgeCharacterLogic");
assert.ok(Number(exchangePolicies[0].maxCalls)>0 && Number(exchangePolicies[0].refillPerSecond)>0);
for(const name of ["CombatRuntimeRuleData","ExplorationNumericRuleData","AutoExplorationScoreRuleData","RequestRateLimitData"]){
 const data=rows(name), manifest=rows("DataSetManifestData").find(r=>r.dataSetName===name);
 assert.ok(manifest,"manifest "+name);
 const minimum=Number(manifest.minRows), mode=manifest.cardinalityMode;
 if(mode==="EXACT") assert.equal(data.length,minimum,"row count "+name);
 else if(mode==="MINIMUM") assert.ok(data.length>=minimum,"minimum row count "+name);
 else assert.fail("unsupported cardinality mode "+name+":"+mode);
}
const locale=rows("LocaleAdventureData").find(r=>r.Key==="ui.manual.168");
assert.ok(locale.ko.includes("중앙 탈출 포트") && locale.ko.includes("전리품") && locale.ko.includes("계속"));
for (const key of ["escape_blocked", "retry", "boss_withdrawn", "preparation_changed"]) {
 const text=rows("LocaleAdventureData").find(r=>r.Key==="ui.manual.invasion."+key);
 assert.ok(text && text.ko && text.en,"invasion copy "+key);
 assert.ok(rows("ContentLocaleKeys").some(r=>r.localeKey===text.Key),"registered "+key);
}
assert.ok(rows("ResourceLedgerData").some(r=>r.itemId==="dimension_crystal_fragment"));
console.log("DIMENSIONAL_INVASION_REGRESSION_PASS grades=4 roster=12 bosses=4 fragments=3/5/10/15");
