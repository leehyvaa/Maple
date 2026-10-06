"use strict";
const fs=require("node:fs"),path=require("node:path");
const {readCsv}=require("../dataset_generation_support.cjs");

// The authored pools define live species; compatibility and invasion records do not increase 79.
function validateDungeonMonsterRoster(root,skillRows){
  const source=JSON.parse(fs.readFileSync(path.join(root,"master/dungeon_monster_pools.json"),"utf8"));
  const skills=skillRows||JSON.parse(fs.readFileSync(path.join(root,"master/monster_skills.json"),"utf8"));
  const data=path.join(root,"RootDesk/MyDesk/Data/Catalogs");
  const fail=reason=>{throw Error("Dungeon roster: "+reason);};
  const bySkill=new Map(skills.map(row=>[row.skillId,row]));
  const grades=["LOW","MID","UP","TOP"],skillGrades=["COMMON","RARE","EPIC","LEGENDARY"];
  const themes=["FOREST","RUINS","SNOW","LAVA","UNDERWATER"];
  const byDungeon=new Map(source.pools.map(p=>[p.dungeon_id,p]));
  if(source.pools.length!==20||byDungeon.size!==20)fail("exactly 20 unique dungeon pools required");
  const ordinary=new Set(),bosses=new Set();
  for(const theme of themes){
    let previousElite=null;
    for(let index=0;index<4;index++){
      const id=`DUN_${grades[index]}_${theme}`,pool=byDungeon.get(id);
      if(!pool||pool.entries.length!==5)fail(id+" requires 2 NORMAL / 2 ELITE / 1 BOSS");
      const normal=pool.entries.filter(e=>e.role==="NORMAL"),elite=pool.entries.filter(e=>e.role==="ELITE"),boss=pool.entries.filter(e=>e.role==="BOSS");
      if(normal.length!==2||elite.length!==2||boss.length!==1||new Set(pool.entries.map(e=>e.monster_id)).size!==5)fail(id+" role counts or duplicate species");
      if(previousElite&&JSON.stringify(normal.map(e=>e.monster_id).sort())!==JSON.stringify(previousElite))fail(id+" must share the preceding ELITE identities");
      previousElite=elite.map(e=>e.monster_id).sort();
      for(const entry of pool.entries){
        const skill=bySkill.get("skill_monster_"+entry.monster_id);
        const grade=skillGrades[entry.role==="ELITE"?Math.min(3,index+1):index];
        if(!skill||skill.grade!==grade||skill.acquisitionEnabled===false||skill.parameters.bossSkillOrder)fail(id+":"+entry.monster_id+" ordinary skill grade/availability");
        if(entry.role==="BOSS"){if(bosses.has(entry.monster_id))fail("normal bosses must be distinct per dungeon");bosses.add(entry.monster_id);}else ordinary.add(entry.monster_id);
      }
    }
  }
  if(ordinary.size!==50||bosses.size!==20)fail("expected 50 shared species and 20 normal bosses");
  const hidden=new Set(readCsv(path.join(data,"DungeonHiddenBossPoolData.csv")).rows.map(r=>r.monsterId));
  const dimensional=new Set(readCsv(path.join(data,"DungeonDimensionalBossPoolData.csv")).rows.map(r=>r.monsterId));
  if(hidden.size!==5||dimensional.size!==4)fail("expected five hidden and four dimensional definitions");
  const tier=new Set([...hidden,...dimensional]);
  for(const id of tier){
    const owned=skills.filter(s=>s.monsterId===id&&s.parameters.bossSkillOrder);
    if(owned.length!==5||new Set(owned.map(s=>s.grade)).size!==5||owned.some(s=>s.parameters.bossSkillOrder!==[...skillGrades,"ULTIMATE"].indexOf(s.grade)+1))fail(id+" must own one of each grade COMMON through ULTIMATE");
  }
  const ultimate=skills.filter(s=>s.grade==="ULTIMATE");
  if(ultimate.length!==9||ultimate.some(s=>!tier.has(s.monsterId)||s.parameters.bossSkillOrder!==5))fail("only the nine hidden/dimensional capstone skills may be ULTIMATE");
  const allowed=new Set([...ordinary,...bosses,...tier]);
  if(skills.some(s=>s.acquisitionEnabled!==false&&!allowed.has(s.monsterId)&&!s.monsterId.startsWith("invader_")))fail("compatibility species must not enter acquisition pools");
  for(const s of skills.filter(s=>s.monsterId.startsWith("invader_"))){
    const match=/^invader_g([1-4])_(scout|raider|elite)$/.exec(s.monsterId);
    if(!match||s.grade!==skillGrades[Math.min(3,Number(match[1])-1+(match[2]==="elite"?1:0))])fail(s.monsterId+" invasion encounter skill grade");
  }
  const rules=readCsv(path.join(data,"CombatRuntimeRuleData.csv")).rows;
  const ruleById=new Map(rules.map(row=>[row.ruleId,row]));
  if(Number(ruleById.get("BOSS_PHASE_TWO_HP_BP")?.integerValue)!==5000)fail("normal-boss extra skill must unlock at HP 50%");
  for(const [index,cap] of [3,4,4,5].entries()){
    if(Number(ruleById.get("BOSS_TIER_SKILL_MAX_GRADE_"+(index+1))?.integerValue)!==cap)fail("hidden/dimensional battle caps must be 3/4/4/5");
  }
  const extra=JSON.parse(rules.find(r=>r.ruleId==="BOSS_EXTRA_SKILL_GRADE_JSON").stringValue);
  if(JSON.stringify(extra)!==JSON.stringify({1:"RARE",2:"EPIC",3:"LEGENDARY",4:"LEGENDARY"}))fail("normal-boss extra grade map");
  const top=rules.find(r=>r.ruleId==="BOSS_EXTRA_SKILL_TOP_POOL").stringValue.split(",");
  if(new Set(top).size!==top.length||top.length<2||top.some(id=>{const s=bySkill.get(id);return !s||s.grade!=="LEGENDARY"||s.kind!=="ACTIVE"||s.acquisitionEnabled===false||!ordinary.has(s.monsterId)&&!bosses.has(s.monsterId);}))fail("TOP extra pool must contain distinct LEGENDARY ordinary active skills");
  return {ordinary:ordinary.size,bosses:bosses.size,hidden:hidden.size,dimensional:dimensional.size,ultimate:ultimate.length,poolRows:100};
}
module.exports={validateDungeonMonsterRoster};
