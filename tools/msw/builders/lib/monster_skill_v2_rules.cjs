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
const addBp = (id,bp,ops=[],extra={}) => { add(id,0,ops,extra); rules[id].coefficientBp=bp; };

addBp('mon_slime',0,[],{"hits":1,"targets":1,"passive":"HIT_SHIELD","rateBp":1200,"capHpBp":750,"sec":2,"interval":6,"damageType":"PHYSICAL"});
addBp('mon_orange_mushroom',6225,[{"op":"MOVE","cells":2,"kind":"APPROACH","target":"SELF"}],{"hits":1,"targets":1,"rangeBonus":true,"damageType":"PHYSICAL"});
addBp('mon_green_mushroom',0,[{"op":"PULSE","count":3,"interval":1,"actions":[{"op":"STAT","field":"attack","bp":-2239,"sec":3,"target":"TARGET"}],"maxStacks":3}],{"hits":1,"targets":2,"radius":1,"damageType":"PHYSICAL"});
addBp('mon_horned_mushroom',6962,[],{"hits":1,"targets":1,"projectile":true,"forcedCriticalBp":14062,"damageType":"PHYSICAL"});
addBp('mon_stump',11485,[{"op":"STAT","field":"attackSpeed","bp":-548,"sec":2,"target":"TARGET"}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_dark_stump',9375,[{"op":"STEAL_DEFENSE","bp":625,"capBp":1000,"sec":3}],{"hits":1,"targets":2,"shape":"LINE","damageType":"PHYSICAL"});
addBp('boss_mix_golem',7910,[{"op":"CONTROL","sec":0.4,"kind":"STUN"}],{"hits":1,"targets":3,"radius":1.5,"damageType":"PHYSICAL"});
addBp('boss_dimensional_forest',3691,[{"op":"HEAL_ALLIES","hpBp":788,"targets":3,"radius":2}],{"hits":1,"targets":4,"radius":2,"damageType":"PHYSICAL"});
addBp('mon_forest_evil_eye_elite',7999,[{"op":"EXECUTE","hpBp":200,"elite":false,"fallbackBp":1406}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_forest_evil_eye',7691,[{"op":"MOVE","cells":1,"kind":"APPROACH","target":"SELF"},{"op":"CONTROL","sec":0.2,"kind":"ROOT"}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_forest_curse_eye_elite',13535,[{"op":"MANA_DRAIN","amount":1.1,"recipient":"SELF","minimum":1}],{"hits":1,"targets":1,"damageType":"MAGICAL","cooldownSec":10.0});
addBp('mon_forest_curse_eye',0,[],{"hits":1,"targets":1,"passive":"CURSE","reductionBp":141,"attackBp":-141,"sec":2,"interval":8,"damageType":"PHYSICAL"});
addBp('mon_forest_mix_golem_elite',10904,[{"op":"CONTROL","sec":0.3,"kind":"STUN"},{"op":"OBSTACLE","hpBp":1172,"sec":0.5,"pushCells":1}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_forest_mix_golem',0,[],{"hits":1,"targets":2,"passive":"START_SHIELD","hpBp":309,"sec":4,"breakBp":773,"radius":1,"damageType":"PHYSICAL"});
addBp('mon_forest_copper_drake_elite',11520,[],{"hits":1,"targets":1,"ignoreDefenseBp":3500,"damageType":"PHYSICAL"});
addBp('mon_forest_copper_drake',0,[],{"hits":1,"targets":1,"passive":"MELEE_DEFENSE","bp":8000,"sec":3,"delay":0.15,"interval":10,"damageType":"PHYSICAL"});
addBp('mon_forest_wild_kargo_elite',8594,[{"op":"STAT","field":"naturalManaRateBp","bp":-2500,"sec":3,"target":"TARGET"}],{"hits":1,"targets":4,"radius":2,"damageType":"PHYSICAL"});
addBp('mon_forest_jr_balrog_elite',0,[{"op":"ARM","kind":"PROJECTILE_REFLECT","sec":1,"target":"SELF","charges":1,"rateBp":62,"capAttackBp":5000},{"op":"STAT","field":"physicalReductionBp","bp":47,"sec":3,"target":"SELF"},{"op":"STAT","field":"magicReductionBp","bp":47,"sec":3,"target":"SELF"}],{"hits":1,"targets":1,"instant":true,"damageType":"PHYSICAL","cooldownSec":24.0});
addBp('invader_g1_scout',8613,[],{"hits":1,"targets":2,"shape":"CHAIN","secondaryBp":4000,"damageType":"PHYSICAL","cooldownSec":16.0});
addBp('invader_g1_raider',8990,[],{"hits":2,"targets":1,"basicHits":true,"onHitBp":3000,"damageType":"PHYSICAL"});
addBp('invader_g1_elite',0,[{"op":"MARK","kind":"ALLY_DAMAGE","sec":3,"bp":8000,"capAttackBp":6000}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
add('mon_red_drake',0,[{op:'STACK',kind:'IGNITE',sec:5,count:3,hpBp:200,capAttackBp:5000,interval:4}]);
addBp('mon_dark_drake',8614,[{"op":"MOVE","cells":1.5,"kind":"APPROACH","target":"SELF"},{"op":"PUSH","cells":1,"wallStun":0.3}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_red_centaur',6107,[{"op":"AREA","radius":0.5,"sec":2,"interval":1,"damageBp":1504,"element":"FIRE"}],{"hits":1,"targets":2,"shape":"LINE","damageType":"PHYSICAL"});
addBp('mon_manon',0,[{"op":"STAT","field":"attackSpeed","bp":1000,"sec":4,"target":"SELF"},{"op":"STAT","field":"attack","bp":500,"sec":4,"target":"SELF"},{"op":"ARM","kind":"BUFF_ERODE","sec":4,"target":"SELF","charges":3,"interval":1,"seconds":0.3}],{"hits":1,"targets":1,"instant":true,"damageType":"PHYSICAL"});
addBp('boss_crimson_balrog',7031,[{"op":"CONTROL","sec":1,"kind":"AIRBORNE"}],{"hits":3,"targets":5,"damageType":"MAGICAL","element":"FIRE","radius":2});
addBp('mon_fire_pyrope',0,[],{"hits":1,"targets":1,"passive":"LAST_STAND","sec":0.1,"attackBp":47,"damageType":"PHYSICAL"});
addBp('mon_wild_boar',7382,[{"op":"MOVE","cells":1,"kind":"APPROACH","target":"SELF"},{"op":"PUSH","cells":1},{"op":"INTERRUPT","chanceBp":2250,"normalOnly":true}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_fire_boar',8438,[{"op":"DOT","bp":703,"sec":2,"element":"FIRE","debuffKind":"BURN"},{"op":"STAT","field":"healingReductionBp","bp":1125,"sec":2,"target":"TARGET","linkedDot":true}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_drake',9136,[{"op":"DOT","bp":871,"sec":2,"element":"","debuffKind":"BLEED","movementBp":500,"movementCapBp":1000}],{"hits":2,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_iron_mutt',0,[],{"hits":1,"targets":1,"passive":"STORE","rateBp":488,"capHpBp":303,"sec":3,"releaseBp":3046,"interval":6,"damageType":"PHYSICAL"});
addBp('mon_fallen_imp',9493,[],{"hits":1,"targets":1,"debuffBonusBp":800,"debuffMax":3,"damageType":"PHYSICAL"});
addBp('boss_jr_balrog',0,[{"op":"AREA","radius":1,"sec":3,"interval":1,"damageBp":3271,"element":"FIRE","stats":{"moveSpeed":-1635}}],{"hits":1,"targets":3,"radius":1,"damageType":"PHYSICAL"});
addBp('boss_dimensional_lava',0,[{"op":"ISOLATE","sec":2,"damageBp":7500,"element":"FIRE","bossAmplifyBp":1000}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_lava_fire_stone_ball',11074,[{"op":"EXTEND_DEBUFF","seconds":0.5,"capBp":12000}],{"hits":1,"targets":1,"damageType":"MAGICAL","debuffBonusBp":1000,"debuffMax":1});
addBp('mon_lava_red_drake_elite',0,[{"op":"STAT","field":"attack","bp":-4556,"sec":3,"target":"TARGET"},{"op":"MARK","kind":"CAST_RECOIL","sec":3,"bp":8000,"charges":2}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_lava_red_drake',10548,[{"op":"STACK","kind":"DEFENSE","sec":3,"count":4,"bp":-250}],{"hits":1,"targets":1,"element":"FIRE","damageType":"PHYSICAL"});
addBp('mon_lava_fire_bomb_elite',0,[{"op":"BOMB","sec":2,"bp":8000,"spreadBp":3000,"targets":2}],{"hits":1,"targets":1,"damageType":"MAGICAL","cooldownSec":10.0});
addBp('mon_lava_fire_bomb',8306,[{"op":"STAT","field":"attackSpeed","bp":-1055,"sec":2,"target":"TARGET"},{"op":"SMOKE","radius":0.5,"sec":1}],{"hits":1,"targets":2,"radius":1,"damageType":"PHYSICAL","cooldownSec":5.0});
addBp('mon_lava_pirate_elite',0,[{"op":"ARM","kind":"HIT_COUNTER","sec":5,"target":"SELF","stackBp":450,"maxStacks":4,"damageBp":1125,"targets":3,"radius":1}],{"hits":1,"targets":1,"instant":true,"cooldownSec":12.0,"damageType":"PHYSICAL"});
addBp('mon_lava_pirate',0,[],{"hits":1,"targets":1,"passive":"EVADE","dodgeBp":295,"moveBp":738,"sec":2,"interval":10,"damageType":"PHYSICAL"});
addBp('mon_lava_deep_buffoon_elite',14766,[{"op":"MANA_DRAIN","bp":1476,"capBp":1000,"damagePerMpBp":738,"damageCapBp":2953}],{"hits":1,"targets":1,"damageType":"MAGICAL"});
addBp('mon_lava_deep_buffoon',13922,[{"op":"MANA_STOP","sec":0.5},{"op":"COOLDOWN","seconds":-0.5,"bp":0,"target":"SELF","longest":true}],{"hits":1,"targets":1,"damageType":"MAGICAL","cooldownSec":6.0});
addBp('mon_lava_fire_dog_elite',6699,[{"op":"MOVE","cells":3,"kind":"APPROACH","target":"SELF"},{"op":"DOT","bp":1225,"sec":3,"element":"FIRE","debuffKind":"BURN"}],{"hits":1,"targets":4,"shape":"LINE","damageType":"PHYSICAL"});
addBp('mon_lava_pianus_elite',9750,[{"op":"DOT","bp":1300,"sec":3,"element":"","debuffKind":"BLEED"},{"op":"BREAK_SHIELD","bp":4000,"capAttackBp":10000}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('invader_g2_scout',0,[{"op":"DOT","bp":3519,"sec":3,"element":"","debuffKind":"DOT","postDeathSec":1}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('invader_g2_raider',8701,[{"op":"DOT","bp":774,"sec":2,"element":"","debuffKind":"BLEED"}],{"hits":1,"targets":2,"shape":"LINE","range":3,"secondaryBp":10500,"projectile":true,"damageType":"PHYSICAL"});
addBp('invader_g2_elite',0,[{"op":"ARM_ALLIES","kind":"NEXT_ACTIVE","sec":4,"bp":8000,"capAttackBp":4000,"targets":3,"excludeSelf":true}],{"hits":1,"targets":1,"instant":true,"damageType":"PHYSICAL"});
addBp('invader_g4_scout',0,[],{"hits":1,"targets":1,"passive":"DOT_HEAL","reduceBp":7500,"healBp":8000,"capHpBp":375,"interval":1,"damageType":"PHYSICAL"});
addBp('mon_stige',0,[{"op":"COOLDOWN","seconds":0,"bp":-1000,"target":"ALLIES","targets":2,"radius":1,"capSeconds":0.5}],{"hits":1,"targets":1,"instant":true,"cooldownSec":10.0,"damageType":"PHYSICAL"});
addBp('mon_dark_stone_golem',9475,[{"op":"MANA_DRAIN","amount":1.12,"recipient":"SELF","minimum":0}],{"hits":1,"targets":1,"cooldownSec":10.0,"damageType":"PHYSICAL"});
addBp('mon_evil_eye',12568,[{"op":"CONTROL","sec":0.4,"kind":"STUN"}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_jr_wraith',0,[{"op":"MANA_STOP","sec":5},{"op":"STAT","field":"rangeCells","bp":-2000,"sec":1,"target":"TARGET"}],{"hits":1,"targets":1,"damageType":"PHYSICAL","cooldownSec":6.0});
addBp('boss_skelegon',0,[{"op":"MANA_DRAIN","bp":4000,"capBp":10000},{"op":"COOLDOWN","seconds":1,"bp":0,"interval":8}],{"hits":1,"targets":5,"radius":3,"damageType":"PHYSICAL"});
addBp('mon_thanatos',11312,[{"op":"MANA_DRAIN","bp":1688,"capBp":1000},{"op":"CONTROL","sec":0.6,"kind":"MANA_SEAL"}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('boss_papulatus',0,[{"op":"AREA","radius":2,"sec":4,"allies":3,"targets":5,"cooldownRateBp":6000,"stats":{"moveSpeed":-4000,"projectileSpeed":-4000}}],{"hits":1,"targets":1,"instant":true,"damageType":"PHYSICAL"});
addBp('mon_curse_eye',0,[{"op":"STAT","field":"attack","bp":-4183,"sec":2,"target":"TARGET"},{"op":"STAT","field":"physicalReductionBp","bp":-4183,"sec":2,"target":"TARGET"},{"op":"STAT","field":"magicReductionBp","bp":-4183,"sec":2,"target":"TARGET"},{"op":"STAT","field":"attackSpeed","bp":-4183,"sec":2,"target":"TARGET"}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_lupin',10441,[{"op":"STAT","field":"naturalManaRateBp","bp":1688,"sec":2,"target":"SELF"}],{"hits":2,"targets":1,"projectile":true,"damageType":"PHYSICAL"});
addBp('mon_zombie_lupin',8250,[{"op":"STACK","kind":"DECAY","sec":4,"count":3,"healHpBp":200,"interval":8}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_stone_golem',9844,[{"op":"CONTROL","sec":0.2,"kind":"STUN"},{"op":"ERODE_DEFENSE","seconds":0.5}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_cold_eye',0,[{"op":"COOLDOWN","seconds":1.0,"bp":0,"interval":6,"onlyRunning":true}],{"hits":1,"targets":2,"shape":"LINE","damageType":"PHYSICAL"});
addBp('boss_dimensional_ruins',0,[{"op":"COOLDOWN","seconds":0,"bp":-4000,"target":"ALLIES","targets":3,"capSeconds":3,"interval":12},{"op":"MANA_STOP","sec":1}],{"hits":1,"targets":5,"radius":3,"damageType":"PHYSICAL"});
addBp('mon_ruins_stone_ball',7446,[{"op":"STAT","field":"attackSpeed","bp":1100,"sec":2,"target":"SELF"}],{"hits":1,"targets":1,"projectile":true,"damageType":"PHYSICAL"});
addBp('mon_ruins_dark_leatty',0,[],{"hits":1,"targets":1,"passive":"DARK_HEAL","count":3,"stackInterval":1,"missingHpBp":375,"capHpBp":150,"interval":8,"damageType":"PHYSICAL"});
addBp('mon_ruins_samiho_elite',12170,[{"op":"MANA_DRAIN","amount":1.18,"recipient":"SELF","minimum":0},{"op":"ALL_HITS_CONTROL","sec":0.25,"kind":"CHARM"}],{"hits":3,"targets":1,"damageType":"MAGICAL","projectile":true,"homing":true});
addBp('mon_ruins_samiho',5860,[{"op":"MOVE","cells":0.5,"kind":"BACKSTEP","target":"SELF"},{"op":"STAT","field":"attackSpeed","bp":1250,"sec":2,"target":"SELF"},{"op":"STAT","field":"dodgeBp","bp":625,"sec":2,"target":"SELF"}],{"hits":1,"targets":1,"projectile":true,"damageType":"PHYSICAL"});
addBp('mon_ruins_blin_elite',9521,[{"op":"CONTROL","sec":0.2,"kind":"STUN"}],{"hits":1,"targets":2,"radius":0.75,"damageType":"PHYSICAL"});
passive('mon_ruins_blin','ALLY_MANA',{bp:800,sec:2,interval:8});
addBp('mon_ruins_coolie_zombie_elite',0,[{"op":"STAT","field":"naturalManaRateBp","bp":-8000,"sec":3,"target":"TARGET"},{"op":"STAT","field":"healingReductionBp","bp":8000,"sec":3,"target":"TARGET"}],{"hits":1,"targets":3,"shape":"LINE","damageType":"PHYSICAL","cooldownSec":6.0});
addBp('mon_ruins_coolie_zombie',10125,[{"op":"STAT","field":"moveSpeed","bp":-2250,"sec":2,"target":"TARGET"},{"op":"STAT","field":"attack","bp":-1125,"sec":2,"target":"TARGET"}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_ruins_eliza_elite',0,[{"op":"CONTROL","sec":5,"kind":"MANA_SEAL"},{"op":"COOLDOWN","seconds":4.8,"bp":0,"interval":8,"onlyRunning":true}],{"hits":1,"targets":3,"radius":1.5,"damageType":"PHYSICAL"});
addBp('mon_ruins_eliza',0,[{"op":"CONTROL","sec":4.8,"kind":"MANA_SEAL"},{"op":"MANA_DRAIN","amount":0.25,"recipient":"ALLY","minimum":0}],{"hits":1,"targets":1,"damageType":"PHYSICAL","cooldownSec":6.0});
addBp('mon_ruins_crimson_balrog_elite',9625,[{"op":"CONTROL","sec":0.6,"kind":"STUN"},{"op":"MANA_DRAIN","amount":1,"recipient":"NONE","minimum":0}],{"hits":1,"targets":4,"radius":1.5,"damageType":"PHYSICAL"});
addBp('mon_ruins_thanatos_elite',9521,[{"op":"MANA_DRAIN","bp":1875,"capBp":1000},{"op":"EXECUTE","hpBp":800,"elite":true,"fallbackBp":3516}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_dark_pepe',11074,[{"op":"MOVE","cells":1.5,"kind":"APPROACH","target":"SELF"},{"op":"STAT","field":"attackSpeed","bp":-1312,"sec":2,"target":"TARGET"}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_yeti_pepe',12890,[{"op":"CONTROL","sec":0.6,"kind":"STUN"}],{"hits":2,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_hector',0,[{"op":"AREA","radius":1,"sec":3,"stats":{"attackSpeed":-4500}}],{"hits":1,"targets":3,"radius":1,"damageType":"PHYSICAL"});
addBp('mon_dark_yeti',0,[{"op":"STAT","field":"skillDamageBp","bp":-8000,"sec":3,"target":"TARGET"}],{"hits":1,"targets":4,"radius":2,"damageType":"PHYSICAL"});
addBp('boss_zakum',0,[{"op":"ARM","kind":"SKILL_BLOCK","sec":3,"target":"SELF","charges":1,"afterBp":8000,"afterSec":3}],{"hits":1,"targets":1,"instant":true,"damageType":"PHYSICAL"});
addBp('mon_blue_centaur',9375,[{"op":"STAT","field":"naturalManaRateBp","bp":-2000,"sec":3,"target":"TARGET"}],{"hits":1,"targets":3,"shape":"LINE","element":"ICE","damageType":"PHYSICAL"});
addBp('mon_white_fang',0,[],{"hits":1,"targets":2,"passive":"FROST_STACK","count":3,"sec":4,"damageBp":1562,"radius":0.5,"controlSec":0.15,"interval":8,"damageType":"PHYSICAL"});
addBp('mon_coolie_zombie',0,[],{"hits":1,"targets":1,"passive":"HIT_SLOW","bp":-450,"count":3,"sec":3,"interval":1,"damageType":"PHYSICAL"});
addBp('mon_jr_yeti',7210,[{"op":"STAT","field":"attackSpeed","bp":1052,"sec":2,"target":"SELF"}],{"hits":2,"targets":1,"projectile":true,"damageType":"PHYSICAL"});
addBp('mon_ice_drake',9969,[{"op":"STAT","field":"attackSpeed","bp":-511,"sec":2,"target":"TARGET"},{"op":"STAT","field":"naturalManaRateBp","bp":-511,"sec":2,"target":"TARGET"}],{"hits":1,"targets":1,"damageType":"PHYSICAL","cooldownSec":16.0});
addBp('mon_yeti',0,[{"op":"STAT","field":"attackSpeed","bp":-5400,"sec":2,"target":"TARGET"},{"op":"MANA_STOP","sec":0.3}],{"hits":1,"targets":2,"shape":"LINE","damageType":"PHYSICAL"});
addBp('boss_snowman',11104,[{"op":"CONTROL","sec":0.3,"kind":"STUN"},{"op":"STAT","field":"attackSpeed","bp":-986,"sec":2,"target":"TARGET"}],{"hits":1,"targets":3,"radius":1.5,"damageType":"PHYSICAL"});
addBp('boss_dimensional_snow',0,[{"op":"PULSE","count":3,"interval":1,"actions":[{"op":"STACK","kind":"SNOW","sec":2,"count":3,"damageBp":13288,"controlSec":0.6,"rateBp":-1899,"rateSec":2}]}],{"hits":1,"targets":4,"radius":2,"damageType":"PHYSICAL"});
addBp('invader_g3_scout',0,[{"op":"MOVE","cells":1.5,"kind":"BLINK","target":"SELF"},{"op":"STAT","field":"naturalManaRateBp","bp":6000,"sec":3,"target":"SELF"}],{"hits":1,"targets":1,"instant":true,"damageType":"PHYSICAL"});
addBp('invader_g3_raider',7382,[{"op":"MARK","kind":"NEXT_ACTIVE_DOWN","sec":3,"bp":1125,"charges":1}],{"hits":1,"targets":2,"radius":1,"damageType":"PHYSICAL"});
addBp('invader_g3_elite',0,[{"op":"AREA","radius":2,"sec":3,"stats":{"attackSpeed":-3000,"projectileSpeed":-2250}}],{"hits":1,"targets":4,"radius":2,"damageType":"PHYSICAL"});
addBp('invader_g4_elite',3250,[{"op":"ARM","kind":"HIT_BLOCK","sec":2,"target":"SELF","charges":1}],{"hits":1,"targets":3,"shape":"LINE","damageType":"PHYSICAL"});
addBp('boss_horntail',0,[{"op":"STAT","field":"physicalDamageReductionBp","bp":1875,"sec":6,"target":"SELF"},{"op":"PULSE","count":3,"interval":2,"actions":[{"op":"MANA_GAIN","amount":2.25,"target":"SELF"}]}],{"hits":1,"targets":1,"instant":true,"damageType":"PHYSICAL"});
addBp('mon_bonefish',0,[{"op":"STAT","field":"physicalReductionBp","bp":8000,"sec":4,"target":"SELF"},{"op":"ARM","kind":"MELEE_REFLECT","sec":4,"target":"SELF","rateBp":4000,"capAttackBp":3000,"interval":1}],{"hits":1,"targets":1,"instant":true,"damageType":"PHYSICAL"});
addBp('mon_shark',0,[{"op":"ARM","kind":"THIRD_BASIC","sec":6,"target":"SELF","count":3,"damageBp":5625,"targets":3,"radius":1}],{"hits":1,"targets":1,"instant":true,"cooldownSec":12.0,"damageType":"PHYSICAL"});
addBp('mon_blood_harp',0,[{"op":"ALLY_STAT","field":"naturalManaRateBp","bp":8000,"sec":3,"targets":2,"radius":1}],{"hits":1,"targets":1,"instant":true,"damageType":"PHYSICAL"});
addBp('mon_krilla',7382,[{"op":"MOVE","cells":2,"kind":"APPROACH","target":"SELF"},{"op":"STAT","field":"physicalDamageReductionBp","bp":1969,"sec":3,"target":"SELF"}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('boss_leviathan',13781,[{"op":"MANA_GAIN","maxMpBp":2625,"target":"SELF"},{"op":"ARM","kind":"MISSING_HP_BASIC","sec":6,"target":"SELF","charges":3,"hpBp":175,"capAttackBp":4000}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_cyti',11391,[{"op":"MOVE","cells":2,"kind":"APPROACH","target":"SELF"},{"op":"STAT","field":"physicalReductionBp","bp":2250,"sec":3,"target":"SELF"},{"op":"STAT","field":"magicReductionBp","bp":2250,"sec":3,"target":"SELF"},{"op":"STAT","field":"naturalManaRateBp","bp":2250,"sec":3,"target":"SELF"}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});
addBp('mon_octopus',0,[{"op":"ARM","kind":"THIRD_BASIC","sec":4,"target":"SELF","count":3,"damageBp":1000,"hits":4,"targets":1},{"op":"STAT","field":"physicalReductionBp","bp":400,"sec":2,"target":"SELF"}],{"hits":1,"targets":1,"instant":true,"cooldownSec":10.0,"damageType":"PHYSICAL"});
addBp('mon_krapi',0,[],{"hits":1,"targets":1,"passive":"FIRST_PHYSICAL","reductionBp":1406,"defenseBp":562,"damageType":"PHYSICAL"});
addBp('mon_cickle',0,[{"op":"STAT","field":"physicalDamageReductionBp","bp":62,"sec":2,"target":"SELF"},{"op":"ARM","kind":"CRITICAL_BASIC","sec":4,"target":"SELF","charges":1,"forcedCriticalBp":12000}],{"hits":1,"targets":1,"instant":true,"damageType":"PHYSICAL"});
addBp('mon_martian',11212,[{"op":"STAT","field":"naturalManaRateBp","bp":1519,"sec":2,"target":"SELF"}],{"hits":1,"targets":1,"channelSec":0.5,"damageType":"MAGICAL"});
addBp('mon_kappa',0,[{"op":"STAT","field":"physicalDodgeBp","bp":844,"sec":2,"target":"SELF"},{"op":"STAT","field":"physicalReductionBp","bp":1582,"sec":2,"target":"SELF"}],{"hits":1,"targets":1,"instant":true,"damageType":"PHYSICAL"});
addBp('boss_water_spirit',0,[{"op":"PULL","cells":0.5},{"op":"CONTROL","sec":0.3,"kind":"ROOT"},{"op":"ALLY_STAT","field":"naturalManaRateBp","bp":750,"sec":3,"targets":2,"radius":1}],{"hits":1,"targets":2,"radius":1,"damageType":"PHYSICAL","cooldownSec":10.0});
addBp('boss_dimensional_underwater',10077,[{"op":"STAT","field":"rangedPhysicalReductionBp","bp":1791,"sec":3,"target":"SELF"}],{"hits":1,"targets":3,"shape":"LINE","damageType":"PHYSICAL"});
addBp('invader_g4_raider',11426,[{"op":"MOVE","cells":2,"kind":"APPROACH","target":"SELF"},{"op":"ARM","kind":"PIERCE_BASIC","sec":4,"target":"SELF","charges":2,"ignoreDefenseBp":3000,"shieldBypassBp":3000}],{"hits":1,"targets":1,"damageType":"PHYSICAL"});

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
    // Plan type U only selects the long cooldown band below; ultimate is grade-owned (2026-10-04),
    // so an active skill is ULTIMATE type exactly when its grade is ULTIMATE.
    const grade=grades[e.proposedGrade], skillType=e.type==='P'?'PASSIVE':(e.type==='A'||e.type==='U')?(grade==='ULTIMATE'?'ULTIMATE':'ACTIVE'):'';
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
  const ordinaryAdditions = base.filter(row=>row.skillId==='skill_monster_'+row.monsterId
    && !entries.has(row.monsterId));
  if(ordinaryAdditions.some(row=>!row.parameters?.rosterOrdinarySkill))
    throw Error('Additional representative requires an authored ordinary roster skill');
  const active = representatives.concat(structuredClone(ordinaryAdditions),structuredClone(additions));
  for(const row of active){
    const type=row.parameters.skillType;
    if((type==='PASSIVE')!==(row.kind==='PASSIVE') || row.kind==='ACTIVE' && (type==='ULTIMATE')!==(row.grade==='ULTIMATE'))
      throw Error('skillType must follow kind and ULTIMATE grade: '+row.skillId);
  }
  // Retired definitions are replaced during load; only current skills are executable.
  return active;
}
module.exports={rules,buildRows};
