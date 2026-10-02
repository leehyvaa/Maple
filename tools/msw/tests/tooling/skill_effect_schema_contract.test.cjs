'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {validateContractSchema}=require('../../builders/lib/skill_effect_schema_contract.cjs');
const {render,schemaPath}=require('../../builders/generate_skill_effect_schema.cjs');
const base=JSON.parse(fs.readFileSync(schemaPath,'utf8'));
function reject(change,reason) {
  const broken=structuredClone(base);change(broken);
  assert.throws(()=>validateContractSchema(broken),reason);
  assert.throws(()=>render(broken),reason);
}
test('current complete schema validates before rendering',()=>{
  assert.equal(validateContractSchema(base),base);
  assert.match(render(base),/script SkillEffectSchemaLogic/);
});
test('authoring can replace a stale projection while retaining source registry validation',()=>{
  const path=require('node:path');
  const {readExecutionContract}=require('../../builders/lib/skill_effect_contract.cjs');
  const root=path.resolve(__dirname,'../../../..');
  const projection=path.join(root,'RootDesk/MyDesk/Skill/Policy/SkillEffectSchemaLogic.mlua');
  const originalRead=fs.readFileSync;
  try {
    fs.readFileSync=function(file,...args){
      if(path.resolve(String(file))===projection) return 'stale generated projection';
      return originalRead.call(this,file,...args);
    };
    assert.throws(()=>readExecutionContract(root),/projection is stale/);
    assert.doesNotThrow(()=>readExecutionContract(root,{checkProjection:false}));
    const invalid=structuredClone(base);
    invalid.operations.UNREGISTERED_OPERATION=structuredClone(Object.values(base.operations)[0]);
    invalid.operations.UNREGISTERED_OPERATION.fields.op.enum=['UNREGISTERED_OPERATION'];
    fs.readFileSync=function(file,...args){
      if(path.resolve(String(file))===schemaPath) return JSON.stringify(invalid);
      return originalRead.call(this,file,...args);
    };
    assert.throws(()=>readExecutionContract(root,{checkProjection:false}),/schemas and registry differ/);
  } finally { fs.readFileSync=originalRead; }
});
test('schema rejects misspelled guard and comparison references',()=>{
  reject(s=>s.unique.venom.constraints.find(c=>c.lteField).when[0].field='harvestBpx',/unique.venom.constraints.*when.*field/);
  reject(s=>s.unique.venom.constraints.find(c=>c.lteField).lteField='stackMak',/lteField/);
  reject(s=>s.unique.venom.constraints[0].field='missing',/constraints.*field/);
  reject(s=>s.unique.venom.constraints[0].when[0].gte=0,/gte.*unknown schema keyword/);
  reject(s=>s.unique.venom.constraints[0].activationModes=['MIXD'],/activationModes/);
});
test('schema rejects unsupported field types and impossible bounds',()=>{
  reject(s=>s.unique.venom.fields.stackMax.type='integer',/stackMax.type/);
  reject(s=>s.unique.venom.fields.stackMax.min=100,/finite ordered bounds/);
  reject(s=>s.unique.venom.fields.stackMax.max=Infinity,/finite ordered bounds/);
  reject(s=>Object.assign(s.unique.venom.fields.stackMax,{min:0.1,max:0.9}),/integer range is empty/);
  reject(s=>s.unique.venom.fields.stackMax.requird=true,/requird/);
  reject(s=>s.unique.gravity.constraints[0].gt=56,/reachable threshold/);
});
test('schema rejects contradictory subtype field lists and discriminators',()=>{
  reject(s=>s.operations.ARM.variants.HIT_BLOCK.allowed.push('damageBpx'),/allowed.*unknown field/);
  reject(s=>s.operations.ARM.variants.HIT_BLOCK.allowed.push('charges'),/duplicate entries/);
  reject(s=>s.operations.ARM.variants.HIT_BLOCK.allowed=s.operations.ARM.variants.HIT_BLOCK.allowed.filter(k=>k!=='charges'),/required field excluded/);
  reject(s=>delete s.operations.ARM.variants.HIT_BLOCK,/kind enum and variant keys differ/);
  reject(s=>{s.operations.ARM.fields.kind={type:'number',min:0,max:2,enum:[1]};s.operations.ARM.variants={'1':s.operations.ARM.variants.HIT_BLOCK};},/kind enum and variant keys differ/);
  reject(s=>s.operations.ARM.fields.op.enum=['ARM_WRONG'],/operation discriminator mismatch/);
});
test('schema rejects passive/root mismatch and unsupported contract keywords',()=>{
  reject(s=>s.version=2,/unsupported contract version/);
  reject(s=>s.root.fields.passive.enum.pop(),/passive registry keys differ/);
  reject(s=>s.passives.HIT_SHIELD.fields.rateBp.max=200000,/passive bounds exceed root/);
  reject(s=>s.statFields.push(s.statFields[0]),/duplicate entries/);
  reject(s=>s.unique.venom.contraints=[],/contraints/);
  reject(s=>s.operations.DOT.constraints=[{field:'bp',gt:0,activationModes:['ACTIVE']}],/activation context/);
});
