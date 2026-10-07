'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {readExecutionContract,validateExecutionRule,validateUniqueParameters}=require('../../builders/lib/skill_effect_contract.cjs');
const {buildRows,rules}=require('../../builders/lib/monster_skill_v2_rules.cjs');
const base=require('../../../../master/monster_skills.json');
const plan=require('../../../../master/monster_skill_balance_v2.json');
const {readCsv}=require('../../builders/dataset_generation_support.cjs');
const path=require('node:path');

test('unique effect fields use the same generated contract for all 50 definitions',()=>{
  const contract=readExecutionContract();
  const rows=readCsv(path.resolve(__dirname,'../../../../RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv')).rows;
  assert.equal(rows.length,50);
  for(const row of rows)validateUniqueParameters(JSON.parse(row.parametersJson),row.behaviorKey,row.stageSkillId,contract,row.activationMode);
  const p=JSON.parse(rows.find(r=>r.behaviorKey==='vitality').parametersJson);
  assert.throws(()=>validateUniqueParameters({...p,radius:57},'vitality','bad',contract),/parameters.radius/);
  assert.throws(()=>validateUniqueParameters({...p,healHpBp:-1},'vitality','bad',contract),/parameters.healHpBp/);
  assert.throws(()=>validateUniqueParameters({...p,targets:1.5},'vitality','bad',contract),/parameters.targets/);
  assert.throws(()=>validateUniqueParameters({...p,unknownEffect:1},'vitality','bad',contract),/parameters.unknownEffect/);
  const missing={...p};delete missing.thresholdBp;
  assert.throws(()=>validateUniqueParameters(missing,'vitality','bad',contract),/parameters.thresholdBp/);
});

test('unique cross-field validation observes activation and feature guards',()=>{
  const contract=readExecutionContract();
  const rows=readCsv(path.resolve(__dirname,'../../../../RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv')).rows;
  for(const entry of require('../../fixtures/unique_effect_validation_cases.json')) {
    const row=rows.find(r=>r.stageSkillId===entry.base);
    const p={...JSON.parse(row.parametersJson),...entry.patch};
    const validate=()=>validateUniqueParameters(p,row.behaviorKey,entry.name,contract,row.activationMode);
    if(entry.valid)assert.doesNotThrow(validate);
    else assert.throws(validate,new RegExp('parameters.'+entry.field));
  }
});

test('effect fields, subtypes and nested actions share the runtime rejection contract',()=>{
  const contract=readExecutionContract();
  for(const entry of require('../../fixtures/skill_effect_validation_cases.json')) {
    const rule={coefficientBp:0,hits:1,targets:1,ops:entry.ops};
    if(entry.valid) assert.doesNotThrow(()=>validateExecutionRule(rule,entry.name,contract));
    else assert.throws(()=>validateExecutionRule(rule,entry.name,contract));
  }
});

test('builder rejects operations the runtime does not register',()=>{
  const contract=readExecutionContract();
  assert(contract.operations.has('DOT'));
  assert(!contract.operations.has('DOT_TICK'));
  const node={coefficientBp:0,hits:1,targets:1};
  assert.throws(()=>validateExecutionRule({...node,ops:[{op:'UNKNOWN'}]},'new',contract),/unknown operation/);
  assert.throws(()=>validateExecutionRule({...node,ops:[{op:'PULSE',count:2,interval:1,actions:[{op:'UNKNOWN'}]}]},'new',contract),/unknown operation/);
});

test('representative content can grow while preserving every current definition',()=>{
  const template=base.find(row=>row.skillId==='skill_monster_mon_slime');
  const entry=plan.entries.find(row=>row.monsterId==='mon_slime');
  const current=buildRows(base,plan);
  rules.new_contract_monster=structuredClone(rules.mon_slime);
  try {
    const rows=buildRows([...base,{...template,monsterId:'new_contract_monster',skillId:'skill_monster_new_contract_monster'}],
      {...plan,entries:[...plan.entries,{...entry,monsterId:'new_contract_monster'}]});
    assert.equal(rows.length,base.length+1);
    assert(rows.some(row=>row.skillId==='skill_monster_new_contract_monster'));
    assert.deepEqual(rows.filter(row=>row.skillId!=='skill_monster_new_contract_monster'),current);
  } finally {delete rules.new_contract_monster;}
});
