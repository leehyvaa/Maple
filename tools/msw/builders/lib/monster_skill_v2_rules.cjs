'use strict';

// Reviewed Lv1 execution data. Percentages are basis points; distances remain hex cells.
// This map is deliberately explicit: prose is never parsed to invent runtime behavior.
const stat = (field, bp, sec, target='TARGET') => ({op:'STAT',field,bp,sec,target});
const stop = sec => ({op:'MANA_STOP',sec});
const control = (sec,kind='STUN') => ({op:'CONTROL',sec,kind});
const mana = (amount,recipient='NONE',minimum=0) => ({op:'MANA_DRAIN',amount,recipient,minimum});
const drainRate = (bp,capBp=10000) => ({op:'MANA_DRAIN',bp,capBp});
const dot = (bp,sec,element='',extra={}) => ({op:'DOT',bp,sec,element,debuffKind:element==='FIRE'?'BURN':'BLEED',...extra});
const arm = (kind,sec,extra={}) => ({op:'ARM',kind,sec,target:'SELF',...extra});
const move = (cells,kind='APPROACH') => ({op:'MOVE',cells,kind,target:'SELF'});
const cd = (seconds,bp=0,extra={}) => ({op:'COOLDOWN',seconds,bp,...extra});
const rules = {};
const add = (id,coefficient,ops=[],extra={}) => {
  if (rules[id]) throw Error('Duplicate '+id);
  rules[id]={coefficientBp:coefficient*100,hits:1,targets:1,ops,...extra};
};
const passive = (id,kind,extra={}) => add(id,0,[],{passive:kind,...extra});

passive('mon_slime','HIT_SHIELD',{rateBp:800,capHpBp:500,sec:2,interval:6});
add('mon_orange_mushroom',80,[move(2)],{rangeBonus:true});
add('mon_green_mushroom',0,[{op:'PULSE',count:3,interval:1,actions:[stat('attack',-200,3)],maxStacks:3}],{targets:2,radius:1});
add('mon_horned_mushroom',60,[],{projectile:true,forcedCriticalBp:12500});
add('mon_stump',70,[stat('attackSpeed',-500,2)]);
add('mon_dark_stump',80,[{op:'STEAL_DEFENSE',bp:500,capBp:1000,sec:3}],{targets:2,shape:'LINE'});
add('boss_mix_golem',100,[control(.4)],{targets:3,radius:1.5});
add('boss_dimensional_forest',120,[{op:'HEAL_ALLIES',hpBp:800,targets:3,radius:2}],{targets:4,radius:2});
add('mon_forest_evil_eye_elite',70,[{op:'EXECUTE',hpBp:200,elite:false,fallbackBp:1000}]);
add('mon_forest_evil_eye',75,[move(1),control(.2,'ROOT')]);
add('mon_forest_curse_eye_elite',80,[mana(1,'SELF',1)],{damageType:'MAGICAL',cooldownSec:10});
passive('mon_forest_curse_eye','CURSE',{reductionBp:500,attackBp:-500,sec:2,interval:8});
add('mon_forest_mix_golem_elite',85,[control(.3),{op:'OBSTACLE',hpBp:1000,sec:.5,pushCells:1}]);
passive('mon_forest_mix_golem','START_SHIELD',{hpBp:800,sec:4,breakBp:2000,targets:2,radius:1});
add('mon_forest_copper_drake_elite',110,[],{ignoreDefenseBp:3500});
passive('mon_forest_copper_drake','MELEE_DEFENSE',{bp:1000,sec:3,delay:.15,interval:10});
add('mon_forest_wild_kargo_elite',110,[stat('naturalManaRateBp',-2500,3)],{targets:4,radius:2});
add('mon_forest_jr_balrog_elite',0,[arm('PROJECTILE_REFLECT',1,{charges:1,rateBp:2000,capAttackBp:5000}),stat('physicalReductionBp',1500,3,'SELF'),stat('magicReductionBp',1500,3,'SELF')],{instant:true});
add('invader_g1_scout',70,[],{targets:2,shape:'CHAIN',secondaryBp:4000});
add('invader_g1_raider',60,[],{hits:2,basicHits:true,onHitBp:3000});
add('invader_g1_elite',0,[{op:'MARK',kind:'ALLY_DAMAGE',sec:3,bp:1000,capAttackBp:6000}]);
add('mon_red_drake',0,[{op:'STACK',kind:'IGNITE',sec:5,count:3,hpBp:200,capAttackBp:5000,interval:4}]);
add('mon_dark_drake',90,[move(1.5),{op:'PUSH',cells:1,wallStun:.3}]);
add('mon_red_centaur',50,[{op:'AREA',radius:.5,sec:2,interval:1,damageBp:1000,element:'FIRE'}],{targets:2,shape:'LINE'});
add('mon_manon',0,[stat('attackSpeed',2000,4,'SELF'),stat('attack',1000,4,'SELF'),arm('BUFF_ERODE',4,{charges:3,interval:1,seconds:.3})],{instant:true});
add('boss_crimson_balrog',180,[control(1,'AIRBORNE')],{hits:3,damageType:'MAGICAL',element:'FIRE',targets:5,radius:2});
passive('mon_fire_pyrope','LAST_STAND',{sec:.8,attackBp:1500});
add('mon_wild_boar',70,[move(1),{op:'PUSH',cells:1},{op:'INTERRUPT',chanceBp:2000,normalOnly:true}]);
add('mon_fire_boar',60,[dot(500,2,'FIRE'),{...stat('healingReductionBp',1000,2),linkedDot:true}]);
add('mon_drake',60,[dot(500,2,'',{movementBp:500,movementCapBp:1000})],{hits:2});
passive('mon_iron_mutt','STORE',{rateBp:800,capHpBp:500,sec:3,releaseBp:5000,interval:6});
add('mon_fallen_imp',80,[],{debuffBonusBp:800,debuffMax:3});
add('boss_jr_balrog',0,[{op:'AREA',radius:1,sec:3,interval:1,damageBp:2000,element:'FIRE',stats:{moveSpeed:-1000}}],{targets:3,radius:1});
add('boss_dimensional_lava',0,[{op:'ISOLATE',sec:2,damageBp:2000,element:'FIRE',bossAmplifyBp:1000}]);
add('mon_lava_fire_stone_ball',70,[{op:'EXTEND_DEBUFF',seconds:.5,capBp:12000}],{damageType:'MAGICAL',debuffBonusBp:1000,debuffMax:1});
add('mon_lava_red_drake_elite',0,[stat('attack',-800,3),{op:'MARK',kind:'CAST_RECOIL',sec:3,bp:1500,charges:2}]);
add('mon_lava_red_drake',60,[{op:'STACK',kind:'DEFENSE',sec:3,count:4,bp:-200}],{element:'FIRE'});
add('mon_lava_fire_bomb_elite',0,[{op:'BOMB',sec:2,bp:10000,spreadBp:3000,targets:2}],{damageType:'MAGICAL'});
add('mon_lava_fire_bomb',70,[stat('attackSpeed',-1000,2),{op:'SMOKE',radius:.5,sec:1}],{targets:2,radius:1});
add('mon_lava_pirate_elite',0,[arm('HIT_COUNTER',5,{stackBp:300,maxStacks:4,damageBp:6000,targets:3,radius:1})],{instant:true,cooldownSec:12});
passive('mon_lava_pirate','EVADE',{dodgeBp:600,moveBp:1500,sec:2,interval:10});
add('mon_lava_deep_buffoon_elite',100,[{op:'MANA_DRAIN',bp:1500,capBp:1000,damagePerMpBp:500,damageCapBp:3000}],{damageType:'MAGICAL'});
add('mon_lava_deep_buffoon',90,[stop(.5),cd(-.5,0,{target:'SELF',longest:true})],{damageType:'MAGICAL'});
add('mon_lava_fire_dog_elite',100,[move(3),dot(800,3,'FIRE')],{targets:4,shape:'LINE'});
add('mon_lava_pianus_elite',120,[dot(800,3),{op:'BREAK_SHIELD',bp:4000,capAttackBp:10000}]);
add('invader_g2_scout',0,[dot(800,3,'',{postDeathSec:1,debuffKind:'DOT'})]);
add('invader_g2_raider',60,[dot(500,2)],{targets:2,shape:'LINE',range:3,secondaryBp:10500,projectile:true});
add('invader_g2_elite',0,[{op:'ARM_ALLIES',kind:'NEXT_ACTIVE',sec:4,bp:2000,capAttackBp:4000,targets:3,excludeSelf:true}],{instant:true});
passive('invader_g4_scout','DOT_HEAL',{reduceBp:2000,healBp:5000,capHpBp:100,interval:1});
add('mon_stige',0,[cd(0,-500,{target:'ALLIES',targets:2,radius:1,capSeconds:.5})],{instant:true,cooldownSec:10});
add('mon_dark_stone_golem',70,[mana(1,'SELF')],{cooldownSec:10});
add('mon_evil_eye',90,[control(.4)]);
add('mon_jr_wraith',0,[stop(1),stat('rangeCells',-2000,1)]);
add('boss_skelegon',0,[drainRate(2000),cd(1,0,{interval:8})],{targets:5,radius:3});
add('mon_thanatos',110,[drainRate(1500,1000),control(.6,'MANA_SEAL')]);
add('boss_papulatus',0,[{op:'AREA',radius:2,sec:4,allies:3,targets:5,cooldownRateBp:3000,stats:{moveSpeed:-2000,projectileSpeed:-2000}}],{instant:true});
add('mon_curse_eye',0,[stat('attack',-400,2),stat('physicalReductionBp',-400,2),stat('magicReductionBp',-400,2),stat('attackSpeed',-400,2)]);
add('mon_lupin',60,[stat('naturalManaRateBp',1500,2,'SELF')],{hits:2,projectile:true});
add('mon_zombie_lupin',60,[{op:'STACK',kind:'DECAY',sec:4,count:3,healHpBp:200,interval:8}]);
add('mon_stone_golem',70,[control(.2),{op:'ERODE_DEFENSE',seconds:.5}]);
add('mon_cold_eye',0,[cd(.5,0,{interval:6,onlyRunning:true})],{targets:2,shape:'LINE'});
add('boss_dimensional_ruins',0,[cd(0,-4000,{target:'ALLIES',targets:3,capSeconds:3,interval:12}),stop(1)],{targets:5,radius:3});
add('mon_ruins_stone_ball',70,[stat('attackSpeed',800,2,'SELF')],{projectile:true});
passive('mon_ruins_dark_leatty','DARK_HEAL',{count:3,stackInterval:1,missingHpBp:500,capHpBp:200,interval:8});
add('mon_ruins_samiho_elite',75,[mana(1,'SELF'),{op:'ALL_HITS_CONTROL',sec:.25,kind:'CHARM'}],{hits:3,damageType:'MAGICAL',projectile:true,homing:true});
add('mon_ruins_samiho',60,[move(.5,'BACKSTEP'),stat('attackSpeed',1000,2,'SELF'),stat('dodgeBp',500,2,'SELF')],{projectile:true});
add('mon_ruins_blin_elite',60,[control(.2)],{targets:2,radius:.75});
passive('mon_ruins_blin','ALLY_MANA',{bp:800,sec:2,interval:8});
add('mon_ruins_coolie_zombie_elite',0,[stat('naturalManaRateBp',-1500,3),stat('healingReductionBp',2500,3)],{targets:3,shape:'LINE'});
add('mon_ruins_coolie_zombie',90,[stat('moveSpeed',-2000,2),stat('attack',-1000,2)]);
add('mon_ruins_eliza_elite',0,[control(.5,'MANA_SEAL'),cd(.3,0,{interval:8,onlyRunning:true})],{targets:3,radius:1.5});
add('mon_ruins_eliza',0,[control(.6,'MANA_SEAL'),mana(1,'ALLY')]);
add('mon_ruins_crimson_balrog_elite',110,[control(.6),mana(1)],{targets:4,radius:1.5});
add('mon_ruins_thanatos_elite',130,[drainRate(2000,1000),{op:'EXECUTE',hpBp:800,elite:true,fallbackBp:3000}]);
add('mon_dark_pepe',90,[move(1.5),stat('attackSpeed',-1200,2)]);
add('mon_yeti_pepe',100,[control(.6)],{hits:2});
add('mon_hector',0,[{op:'AREA',radius:1,sec:3,stats:{attackSpeed:-1200}}],{targets:3,radius:1});
add('mon_dark_yeti',0,[stat('skillDamageBp',-2000,3)],{targets:4,radius:2});
add('boss_zakum',0,[arm('SKILL_BLOCK',3,{charges:1,afterBp:2500,afterSec:3})],{instant:true});
add('mon_blue_centaur',100,[stat('naturalManaRateBp',-2000,3)],{targets:3,shape:'LINE',element:'ICE'});
passive('mon_white_fang','FROST_STACK',{count:3,sec:4,damageBp:2000,targets:2,radius:.5,controlSec:.15,interval:8});
passive('mon_coolie_zombie','HIT_SLOW',{bp:-200,count:3,sec:3,interval:1});
add('mon_jr_yeti',60,[stat('attackSpeed',800,2,'SELF')],{hits:2,projectile:true});
add('mon_ice_drake',65,[stat('attackSpeed',-500,2),stat('naturalManaRateBp',-500,2)]);
add('mon_yeti',0,[stat('attackSpeed',-1200,2),stop(.3)],{targets:2,shape:'LINE'});
add('boss_snowman',80,[control(.3),stat('attackSpeed',-1000,2)],{targets:3,radius:1.5});
add('boss_dimensional_snow',0,[{op:'PULSE',count:3,interval:1,actions:[{op:'STACK',kind:'SNOW',sec:2,count:3,damageBp:14000,controlSec:.6,rateBp:-2000,rateSec:2}]}],{targets:4,radius:2});
add('invader_g3_scout',0,[move(1.5,'BLINK'),stat('naturalManaRateBp',1500,3,'SELF')],{instant:true});
add('invader_g3_raider',75,[{op:'MARK',kind:'NEXT_ACTIVE_DOWN',sec:3,bp:1000,charges:1}],{targets:2,radius:1});
add('invader_g3_elite',0,[{op:'AREA',radius:2,sec:3,stats:{attackSpeed:-2000,projectileSpeed:-1500}}],{targets:4,radius:2});
add('invader_g4_elite',130,[arm('HIT_BLOCK',2,{charges:1})],{targets:3,shape:'LINE'});
add('boss_horntail',0,[stat('physicalDamageReductionBp',2500,6,'SELF'),{op:'PULSE',count:3,interval:2,actions:[{op:'MANA_GAIN',amount:1,target:'SELF'}]}],{instant:true});
add('mon_bonefish',0,[stat('physicalReductionBp',3000,4,'SELF'),arm('MELEE_REFLECT',4,{rateBp:1000,capAttackBp:3000,interval:1})],{instant:true});
add('mon_shark',0,[arm('THIRD_BASIC',6,{count:3,damageBp:6000,targets:3,radius:1})],{instant:true,cooldownSec:12});
add('mon_blood_harp',0,[{op:'ALLY_STAT',field:'naturalManaRateBp',bp:1200,sec:3,targets:2,radius:1}],{instant:true});
add('mon_krilla',120,[move(2),stat('physicalDamageReductionBp',2000,3,'SELF')]);
add('boss_leviathan',140,[{op:'MANA_GAIN',maxMpBp:3000,target:'SELF'},arm('MISSING_HP_BASIC',6,{charges:3,hpBp:200,capAttackBp:4000})]);
add('mon_cyti',120,[move(2),stat('physicalReductionBp',2000,3,'SELF'),stat('magicReductionBp',2000,3,'SELF'),stat('naturalManaRateBp',2000,3,'SELF')]);
add('mon_octopus',0,[arm('THIRD_BASIC',4,{count:3,damageBp:1000,hits:4,targets:1}),stat('physicalReductionBp',400,2,'SELF')],{instant:true,cooldownSec:10});
passive('mon_krapi','FIRST_PHYSICAL',{reductionBp:1500,defenseBp:600});
add('mon_cickle',0,[stat('physicalDamageReductionBp',500,2,'SELF'),arm('CRITICAL_BASIC',4,{charges:1,forcedCriticalBp:12000})],{instant:true});
add('mon_martian',70,[stat('naturalManaRateBp',1200,2,'SELF')],{channelSec:.5,damageType:'MAGICAL'});
add('mon_kappa',0,[stat('physicalDodgeBp',800,2,'SELF'),stat('physicalReductionBp',1500,2,'SELF')],{instant:true});
add('boss_water_spirit',0,[{op:'PULL',cells:.5},control(.3,'ROOT'),{op:'ALLY_STAT',field:'naturalManaRateBp',bp:1500,sec:3,targets:2,radius:1}],{targets:2,radius:1});
add('boss_dimensional_underwater',100,[stat('rangedPhysicalReductionBp',1500,3,'SELF')],{targets:3,shape:'LINE'});
add('invader_g4_raider',100,[move(2),arm('PIERCE_BASIC',4,{charges:2,ignoreDefenseBp:3000,shieldBypassBp:3000})]);

function buildRows(base, plan) {
  const {readExecutionContract, validateExecutionRule} = require('./skill_effect_contract.cjs');
  const contract = readExecutionContract();
  const grades={일반:'COMMON',고급:'RARE',희귀:'EPIC',영웅:'LEGENDARY',전설:'ULTIMATE'};
  const cooldownA={COMMON:8,RARE:10,EPIC:12,LEGENDARY:16,ULTIMATE:20};
  const cooldownU={COMMON:16,RARE:20,EPIC:24,LEGENDARY:28,ULTIMATE:36};
  const entries=new Map(plan.entries.map(e=>[e.monsterId,e]));
  const primary = base.filter(row=>row.skillId==='skill_monster_'+row.monsterId && entries.has(row.monsterId));
  if(entries.size < 1 || primary.length !== entries.size || Object.keys(rules).length !== entries.size)
    throw Error('Representative skill identities must match base, plan and execution registry');
  const representatives = primary.map(row=>{
    const e=entries.get(row.monsterId), v2=structuredClone(rules[row.monsterId]);
    if(!e || !v2) throw Error('Missing v2 '+row.monsterId);
    validateExecutionRule(v2,row.monsterId,contract);
    const grade=grades[e.proposedGrade], skillType={P:'PASSIVE',A:'ACTIVE',U:'ULTIMATE'}[e.type];
    if(!grade || !skillType || (e.type==='P')!==Boolean(v2.passive)) throw Error('Invalid type/grade '+row.monsterId);
    const cooldownSec=e.type==='P'?0:v2.cooldownSec??(e.type==='U'?cooldownU:cooldownA)[grade];
    v2.damageType=v2.damageType||'PHYSICAL';
    return {...row,displayName:e.name,description:e.proposal,grade,kind:e.type==='P'?'PASSIVE':'ACTIVE',cooldownSec,
      selector:v2.instant?'SELF':'NEAREST_ENEMY',
      parameters:{coefficientBp:v2.coefficientBp,hits:v2.hits,targets:v2.targets,cooldownSec,
        damageType:v2.damageType,element:v2.element||'',status:'',statusBp:0,statusSec:0,
        primaryOnly:false,passive:e.type==='P'?'V2':'',durationSec:0,valueBp:0,intervalSec:1,
        healBp:0,shieldBp:0,thresholdBp:0,skillType,v2,
        ...(row.parameters?.replacesSkillIds ? {replacesSkillIds:row.parameters.replacesSkillIds} : {})}};
  });
  const additions = require('../../../../master/boss_skills.json');
  if(!Array.isArray(additions)) throw Error('Boss skill catalog must be an array');
  for(const row of additions) validateExecutionRule(row.parameters.v2,row.skillId,contract);
  const active = representatives.concat(structuredClone(additions));
  // Retired definitions are replaced during load; only current skills are executable.
  return active;
}
module.exports={rules,buildRows};
