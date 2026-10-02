'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {readRegistry}=require('../../lib/mlua_registry.cjs');
const {validateContractSchema}=require('./skill_effect_schema_contract.cjs');

function readExecutionContract(root = path.resolve(__dirname, '../../../..'), { checkProjection = true } = {}) {
  const domain = path.join(root, 'RootDesk/MyDesk/Combat/Domain');
  const effect = fs.readFileSync(path.join(domain, 'MonsterSkillV2EffectLogic.mlua'), 'utf8');
  const passive = fs.readFileSync(path.join(domain, 'MonsterSkillV2PassiveLogic.mlua'), 'utf8');
  const operations = readRegistry(effect,'GetHandlers',['handlers','self._T.OperationHandlers']);
  for (const op of ['AREA_TICK', 'PULSE_TICK', 'DOT_TICK', 'BOMB_EXPLODE']) operations.delete(op);
  operations.add('MOVE');
  const passives = readRegistry(passive,'GetPassiveHandlers',['self._T.PassiveHandlers']);
  const schema = JSON.parse(fs.readFileSync(path.join(root,'schemas/skill_effect_contract.json'),'utf8'));
  validateContractSchema(schema);
  const lifecycle=fs.readFileSync(path.join(domain,'UniqueSkillLifecycleLogic.mlua'),'utf8');
  const behaviors=readRegistry(lifecycle,'GetHandlers',['self._T.Handlers']);
  if(behaviors.size!==Object.keys(schema.unique).length || [...behaviors].some(key=>!schema.unique[key]))throw Error('Unique behavior schemas and lifecycle registry differ');
  if (operations.size !== Object.keys(schema.operations).length || [...operations].some(op=>!schema.operations[op])
      || passives.size !== Object.keys(schema.passives).length || [...passives].some(p=>!schema.passives[p])) throw Error('Skill effect schemas and registry differ');
  if (checkProjection) require('../generate_skill_effect_schema.cjs').check();
  return {operations, passives, schema};
}

function validateExecutionRule(rule, id, contract) {
  const schema=contract.schema;
  if(schema) validateSchema(rule,id,schema);
  if (!Array.isArray(rule.ops)) throw Error(`${id}: missing operations`);
  if (rule.passive != null && !contract.passives.has(rule.passive)) throw Error(`${id}: unknown passive ${rule.passive}`);
  const queue = [rule];
  for (let i = 0; i < queue.length; i++) {
    const entry = queue[i];
    if (entry.op != null && !contract.operations.has(entry.op)) throw Error(`${id}: unknown operation ${entry.op}`);
    for (const value of Object.values(entry)) {
      if (value != null && typeof value === 'object') queue.push(value);
      else if (typeof value === 'number' && (!Number.isFinite(value) || Math.abs(value) > 1000000)) throw Error(`${id}: invalid number`);
    }
    if (queue.length > 256) throw Error(`${id}: effect graph exceeds contract`);
  }
}

function validateSchema(rule,id,schema) {
  return validateNode(rule,id,schema,schema.root,'v2');
}

function validateUniqueParameters(parameters,behavior,id,contract,activationMode='') {
  const schema=contract.schema;
  if(!schema.unique[behavior])throw Error(`${id}: behaviorKey unknown behavior ${behavior}`);
  return validateNode(parameters,id,schema,schema.unique[behavior],'parameters',activationMode);
}

function validateNode(rule,id,schema,initialSpec,initialPath,activationMode='') {
  const queue=[{node:rule,spec:initialSpec,path:initialPath,strict:true}];
  const fail=(at,why)=>{throw Error(`${id}: ${at} ${why}`);};
  for(let i=0;i<queue.length;i++) {
    if(queue.length>256) fail('v2','effect graph exceeds contract');
    const {node,spec,path:at,strict}=queue[i];
    if(!node || typeof node!=='object' || Array.isArray(node)) fail(at,'expected object');
    for(const [key,s] of Object.entries(spec.fields).sort(([a],[b])=>a<b?-1:a>b?1:0)) {
      const value=node[key]; const p=`${at}.${key}`;
      if(value==null) { if(s.required)fail(p,'required');continue; }
      if(s.type==='number') {
        if(typeof value!=='number'||!Number.isFinite(value)||value<s.min||value>s.max||s.integer&&value!==Math.floor(value))fail(p,'invalid number');
      } else if(s.type==='operations') {
        if(!Array.isArray(value))fail(p,'expected operations array');
        value.forEach((op,j)=>{
          if(!op||!schema.operations[op.op])fail(`${p}[${j+1}]`,'unknown operation');
          queue.push({node:op,spec:schema.operations[op.op],path:`${p}[${j+1}]`,strict:true});
        });
      } else if(s.type==='stats') {
        if(!value||typeof value!=='object'||Array.isArray(value))fail(p,'expected stat map');
        for(const [field,bp]of Object.entries(value))if(!schema.statFields.includes(field)||typeof bp!=='number'||!Number.isFinite(bp)||Math.abs(bp)>100000)fail(`${p}.${field}`,'invalid stat');
      } else if(typeof value!==s.type || s.enum&&!s.enum.includes(value))fail(p,'invalid type or enum');
    }
    if(strict)for(const key of Object.keys(node))if(!spec.fields[key])fail(`${at}.${key}`,'unknown field');
    if(spec.oneOf&&!spec.oneOf.some(key=>node[key]!=null))fail(at,`requires ${spec.oneOf.join(' or ')}`);
    if(spec.variants) {
      const variant=spec.variants[node.kind];
      if(!variant)fail(`${at}.kind`,'unknown kind');
      for(const key of variant.required||[])if(node[key]==null)fail(`${at}.${key}`,'required for kind');
      for(const key of Object.keys(node).sort())if(!variant.allowed.includes(key))fail(`${at}.${key}`,`not allowed for kind ${node.kind}`);
    }
    for(const constraint of spec.constraints||[]) {
      if(constraint.activationModes && !constraint.activationModes.includes(activationMode))continue;
      if(!(constraint.when||[]).every(condition=>matchesConstraint(node,condition)))continue;
      if(!matchesConstraint(node,constraint))fail(`${at}.${constraint.field}`,
        constraint.lteField ? `must be <= ${constraint.lteField}` : `must be > ${constraint.gt}`);
    }
    if(initialPath==='v2' && i===0 && node.passive!=null)queue.push({node,spec:schema.passives[node.passive],path:at,strict:false});
  }
}

function matchesConstraint(node,constraint) {
  const value=node[constraint.field];
  if(typeof value!=='number')return false;
  if(constraint.gt!=null && !(value>constraint.gt))return false;
  if(constraint.lteField!=null && !(value<=node[constraint.lteField]))return false;
  return true;
}

module.exports = {readExecutionContract, validateExecutionRule, validateSchema, validateUniqueParameters};
