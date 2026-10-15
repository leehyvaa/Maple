-- Maker server regression: isolated combat tables, no account, save, UI or service overrides.
local prefix="DE-SYNERGY-FIX "
local checks,failed=0,0
local function expect(label,condition,value)
 checks=checks+1
 if condition then log(prefix.."PASS "..label.." value="..tostring(value))
 else failed=failed+1;log_error(prefix.."FAIL "..label.." value="..tostring(value)) end
end
local function actor(id,team,cell)
 local point=_PlacementCombatGridLogic:Cell(cell)
 local basic={id="BASIC",targetRule="NEAREST",cooldownTicks=20,windupTicks=1,recoveryTicks=1,
  effect={kind="DAMAGE",damageType="PHYSICAL",coefficientBp=10000}}
 local unit={id=id,team=team,alive=true,hp=1000,maxHp=1000,attack=100,magic=100,
  physicalReductionBp=0,magicReductionBp=0,cell=cell,gridQ=point.q,gridR=point.r,
  positionMilli=math.floor(point.x*10),rangeCells=3,rangeMilli=3000,bodyWidthMilli=10,
  stableIndex=1,statuses={},shieldStacks={},modifiers={},stats={},threat=0,criticalBp=0,hitBonusBp=10000,
  basicSkill=basic,resolvingSkill=basic,hitIFrameTicks=0,cooldownUntil={},skills={},mp=0,maxMp=3,
  naturalManaLastTick=0,state="IDLE",nextActionTick=0,speedPerTick=1}
 _MonsterSkillV2CombatLogic:Initialize(unit)
 return unit
end
local function fresh()
 local a,b=actor("FIX_A","PARTY",19),actor("FIX_B","MONSTER",20)
 return a,b,{a,b},{},{state=1,drawIndex=0}
end
local function cast(a,b,units,cues,rng,id,tick)
 local skill=_CombatSkillCatalogLogic:GetHeadlessSkill("skill_monster_"..id)
 a.resolvingSkill=skill
 _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=skill.targetRule=="SELF" and a or b,effect=skill.effect,
  units=units,cues=cues,tick=tick,rng=rng})
end
local function unique(unit,family,stage)
 unit.evolutions={}
 local rule=_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_"..family,stage)
 _UniqueSkillEvolutionCombatLogic:AddState(unit,rule)
 unit.evolution=unit.evolutions[1];unit.uniqueCombatRule=rule
end
expect("CLOCK_COOLDOWN",_CombatSkillCatalogLogic:GetHeadlessSkill("skill_monster_mon_red_drake").cooldownTicks==160,160)
expect("CLOCK_CHANNEL",_CombatSkillCatalogLogic:GetHeadlessSkill("skill_monster_mon_martian").windupTicks==10,10)
expect("CLOCK_DURATION",_CombatSkillCatalogLogic:DurationSecondsToTicks(2)==40,40)
local a,b,units,cues,rng=fresh()
cast(a,b,units,cues,rng,"mon_fire_boar",1)
local key="skill_monster_mon_fire_boar:v2HealingReductionBp:"
_MonsterSkillV2EffectLogic:Erode(b,.3,false,2)
expect("ERODE_HARMFUL",b.uniqueTimedBonuses[key].expireTick==41,b.uniqueTimedBonuses[key].expireTick)
_CombatManaStateLogic:ApplyTimedBonus(b,"ordinary",{attack=20},100)
_MonsterSkillV2EffectLogic:Erode(b,.3,false,2)
expect("ERODE_BUFF",b.uniqueTimedBonuses.ordinary.expireTick==94,b.uniqueTimedBonuses.ordinary.expireTick)
cast(a,b,units,cues,rng,"mon_lava_fire_stone_ball",3)
local burn=b.v2Marks["skill_monster_mon_fire_boar:DOT"]
expect("LINK_EXTENSION",burn.expireTick==49 and b.uniqueTimedBonuses[key].expireTick==49,b.uniqueTimedBonuses[key].expireTick)
_PlacementCombatManaLogic:TickPassives(units,cues,41)
expect("LINK_PERSISTS",b.v2HealingReductionBp==1000,b.v2HealingReductionBp)
_CombatManaStateLogic:ApplyTimedBonus(b,"independent",{v2HealingReductionBp=2000},100)
_HeadlessCombatVitalEffectLogic:ApplyDispelKindEffect(a,b,{rateBp=10000},cues,42,10000,rng)
expect("LINK_CLEANSE",b.v2HealingReductionBp==2000 and b.uniqueTimedBonuses[key]==nil,b.v2HealingReductionBp)
a,b,units,cues,rng=fresh();unique(a,"gravity",3);b.controlImmune=true;a.mp=3
_UniqueSkillEvolutionCombatLogic:Cast(_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng),b)
_UniqueSkillEvolutionCombatLogic:Tick(units,cues,21,rng)
local count=_MonsterSkillV2EffectLogic:CountDebuffKinds(b,units,21)
expect("GRAVITY_KINDS",count==2,count)
a,b,units,cues,rng=fresh();unique(a,"venom",3)
a.evolution.owned[b.id]={stacks=5,expire=100,nextTick=100}
count=_MonsterSkillV2EffectLogic:CountDebuffKinds(b,units,1)
expect("POISON_KINDS",count==3,count)
a,b,units,cues,rng=fresh()
local passive=_MonsterSkillCatalogLogic:Get("skill_monster_mon_white_fang")
_CombatSkillCatalogLogic:ApplyPassiveEffect(a,passive.effects[1]);_MonsterSkillV2CombatLogic:Initialize(a)
unique(a,"venom",2)
cast(a,b,units,cues,rng,"invader_g1_raider",1)
expect("ONHIT_PARTIAL",a.evolution.owned[b.id]==nil and a.evolution.basicProcProgressBp==6000,a.evolution.basicProcProgressBp)
cast(a,b,units,cues,rng,"invader_g1_raider",2)
local frost=(b.v2Stacks[passive.id] or {}).count or 0
local poison=(a.evolution.owned[b.id] or {}).stacks or 0
expect("ONHIT_SHARED",frost==1 and poison==1 and a.evolution.basicProcProgressBp==2000,tostring(frost)..":"..tostring(poison))
a,b,units,cues,rng=fresh();a.evolutionWeakenBp=1000
local effect=_HeadlessCombatDamageResolutionLogic:ResolveDamageEffect(a,{kind="DAMAGE",damageType="PHYSICAL",coefficientBp=10000,flatDamage=100,bonusStats={int=1}})
expect("WEAKEN_ALL",effect.coefficientBp==9000 and effect.flatDamage==90 and effect.bonusStatsScale==.9,tostring(effect.coefficientBp)..":"..tostring(effect.flatDamage))
for stage=4,5 do
 a,b,units,cues,rng=fresh();unique(a,"resonance",stage)
 local p=a.evolution.rule.parameters;a.evolution.charge=p.chargeMax
 local skill={id="FIX_ATTACK",skillType="ACTIVE",effect={kind="DAMAGE",damageType="PHYSICAL",coefficientBp=10000}}
 _UniqueSkillEvolutionCombatLogic:BeginAction(a,skill,1);a.resolvingSkill=skill
 _HeadlessCombatEffectLogic:ApplyDamageKindEffect(a,b,skill.effect,units,{},cues,1,rng,10000)
 local actual=a.evolution.events[1].coefficientBp
 local expected=math.floor(p.replayBp*(stage==5 and (10000+p.boostBp)/10000 or 1))
 expect("RESONANCE_"..tostring(stage),actual==expected,actual)
end
a,b,units,cues,rng=fresh();b.hitIFrameTicks=2
local previous=b.lastHitTick
_CombatSkillPrimitiveLogic:Damage({source=a,units=units,cues=cues,tick=10,rng=rng,id="DOT",rule={},root="DOT"},b,500,{v2Dot=true})
local before=b.hp;a.resolvingSkill=a.basicSkill
_HeadlessCombatEffectLogic:ApplyDamageKindEffect(a,b,a.basicSkill.effect,units,{},cues,11,rng,10000)
expect("DOT_ALLOWS_BASIC",b.hp<before and b.lastHitTick==11,before-b.hp)
before=b.hp
_HeadlessCombatEffectLogic:ApplyDamageKindEffect(a,b,a.basicSkill.effect,units,{},cues,12,rng,10000)
expect("DIRECT_IFRAME_RETAINED",b.hp==before,before-b.hp)
a,b,units,cues,rng=fresh();unique(a,"resonance",5);a.evolution.charge=3
local ultimate={id="FIX_ULT",grade="RARE",skillType="ULTIMATE",effect={kind="DAMAGE",coefficientBp=10000}}
_UniqueSkillEvolutionCombatLogic:BeginAction(a,ultimate,1)
expect("ULTIMATE_EXCLUDED",a.evolution.charge==3 and ultimate.evolutionBoostBp==nil,a.evolution.charge)
a,b,units,cues,rng=fresh();cast(a,b,units,cues,rng,"invader_g1_elite",1)
a.bossCombatMode="SHARED_BOSS";a.partyId="FIX_P1";b.bossCombatMode="SHARED_BOSS";b.boss=true
local outsider=actor("FIX_C","PARTY",19);outsider.bossCombatMode="SHARED_BOSS";outsider.partyId="FIX_P2";table.insert(units,outsider)
local mark=b.v2Marks.ALLY_DAMAGE
local markedResult={amount=100}
_MonsterSkillV2PassiveLogic:BeforeHit(outsider,b,{kind="DAMAGE",damageType="PHYSICAL"},markedResult,units,cues,2)
expect("MARK_EXCLUDES_OTHER_PARTY",markedResult.amount==100 and mark.remainingCap==60,markedResult.amount)
outsider.partyId="FIX_P1";markedResult={amount=100}
_MonsterSkillV2PassiveLogic:BeforeHit(outsider,b,{kind="DAMAGE",damageType="PHYSICAL"},markedResult,units,cues,3)
expect("MARK_INCLUDES_ALLY",markedResult.amount==110 and mark.remainingCap==50,markedResult.amount)
a,b,units,cues,rng=fresh();unique(a,"resonance",5)
_UniqueSkillEvolutionCombatLogic:AddState(a,_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_resonance",3))
for _,state in ipairs(a.evolutions) do state.charge=state.rule.parameters.chargeMax end
local combinedSkill={id="FIX_COMBINED",skillType="ACTIVE",effect={kind="DAMAGE",damageType="PHYSICAL",coefficientBp=10000}}
_UniqueSkillEvolutionCombatLogic:BeginAction(a,combinedSkill,1);a.resolvingSkill=combinedSkill
_HeadlessCombatEffectLogic:ApplyDamageKindEffect(a,b,combinedSkill.effect,units,{},cues,1,rng,10000)
expect("INHERITED_REPLAY",a.evolutions[1].events[1].coefficientBp==9360,a.evolutions[1].events[1].coefficientBp)
local replayDamage={}
for index=1,2 do
 a,b,units,cues,rng=fresh();unique(a,"resonance",5);a.evolution.charge=3
 a.evolutionWeakenBp=1000;a.v2SkillDamageBp=1000
 local frozenSkill={id="FIX_FROZEN",skillType="ACTIVE",effect={kind="DAMAGE",damageType="PHYSICAL",coefficientBp=10000}}
 _UniqueSkillEvolutionCombatLogic:BeginAction(a,frozenSkill,1);a.resolvingSkill=frozenSkill
 _HeadlessCombatEffectLogic:ApplyDamageKindEffect(a,b,frozenSkill.effect,units,{},cues,1,rng,10000)
 local event=a.evolution.events[1]
 if index==2 then a.evolutionWeakenBp=0;a.v2SkillDamageBp=2000 end
 local beforeReplay=b.hp
 _UniqueSkillEvolutionCombatLogic:Tick(units,cues,event.tick,rng)
 replayDamage[index]=beforeReplay-b.hp
end
expect("REPLAY_FROZEN_RATES",replayDamage[1]==replayDamage[2],tostring(replayDamage[1])..":"..tostring(replayDamage[2]))
a,b,units,cues,rng=fresh();cast(a,b,units,cues,rng,"mon_bonefish",1);a.v2SkillDamageBp=10000;b.attack=500
local beforeReflection=b.hp
_HeadlessCombatEffectLogic:ApplyDamageKindEffect(b,a,b.basicSkill.effect,units,{},cues,2,rng,10000)
expect("REFLECTION_CAP",beforeReflection-b.hp==30,beforeReflection-b.hp)
a,b,units,cues,rng=fresh();unique(a,"venom",4);a.resolvingSkill=a.basicSkill
for tick=1,3 do _HeadlessCombatEffectLogic:ApplyDamageKindEffect(a,b,a.basicSkill.effect,units,{},cues,tick,rng,10000) end
expect("POISON_IMMEDIATE",b.evolutionWeakenBp==600 and b.evolutionHealReductionBp==1500,b.evolutionWeakenBp)
_UniqueSkillEvolutionCombatLogic:Cast(_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,3,rng),b)
expect("HARVEST_IMMEDIATE",b.evolutionWeakenBp==0 and b.evolutionHealReductionBp==0,b.evolutionWeakenBp)
a,b,units,cues,rng=fresh();unique(a,"frost",3);a.resolvingSkill=a.basicSkill
_HeadlessCombatEffectLogic:ApplyDamageKindEffect(a,b,a.basicSkill.effect,units,{},cues,1,rng,10000)
expect("FROST_IMMEDIATE",b.evolutionSlowBp==1500,b.evolutionSlowBp)
a,b,units,cues,rng=fresh();unique(a,"gravity",3)
_UniqueSkillEvolutionCombatLogic:Cast(_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng),b)
expect("GRAVITY_IMMEDIATE",b.evolutionSlowBp==2000,b.evolutionSlowBp)
a,b,units,cues,rng=fresh();unique(b,"bulwark",3);b.team="RIVAL"
cast(a,b,units,cues,rng,"mon_forest_mix_golem_elite",1)
local rock=nil
for _,unit in ipairs(units) do if unit.isSkillObstacle then rock=unit end end
expect("ROCK_NO_UNIQUE",rock~=nil and #_UniqueSkillEvolutionCombatLogic:States(rock)==0,rock~=nil and #_UniqueSkillEvolutionCombatLogic:States(rock) or -1)
a,b,units,cues,rng=fresh();b.mp=3
local homingSkill=_CombatSkillCatalogLogic:GetHeadlessSkill("skill_monster_mon_ruins_samiho_elite");a.resolvingSkill=homingSkill
local flights={}
_HeadlessCombatEffectLogic:ApplyEffect({source=a,target=b,effect={kind="SPAWN_PROJECTILE",speedMilliPerTick=100,impact=homingSkill.effect},units=units,projectiles=flights,cues=cues,tick=1,rng=rng})
local movedPoint=_PlacementCombatGridLogic:Cell(21);b.cell=21;b.gridQ=movedPoint.q;b.gridR=movedPoint.r;b.positionMilli=math.floor(movedPoint.x*10)
_HeadlessCombatEffectLogic:LandProjectiles(units,flights,cues,100,rng,{})
expect("HOMING_MOVED_TARGET",b.hp<1000 and b.mp==2 and b.statuses.STUN~=nil,b.hp)
a,b,units,cues,rng=fresh()
local firstPoint=_PlacementCombatGridLogic:Cell(a.cell);local secondPoint=_PlacementCombatGridLogic:Cell(b.cell)
local dq,dr=secondPoint.q-firstPoint.q,secondPoint.r-firstPoint.r
local lineCell,farCell=nil,nil
for cell=1,56 do
 local point=_PlacementCombatGridLogic:Cell(cell)
 if point.q==firstPoint.q+2*dq and point.r==firstPoint.r+2*dr then lineCell=cell end
 if _PlacementCombatGridLogic:Distance(cell,b.cell)>3 then farCell=cell end
end
local lineTarget=actor("FIX_LINE","MONSTER",lineCell);table.insert(units,lineTarget)
local lineSkill=_CombatSkillCatalogLogic:GetHeadlessSkill("skill_monster_invader_g2_raider");a.resolvingSkill=lineSkill;flights={}
_HeadlessCombatEffectLogic:ApplyEffect({source=a,target=b,effect={kind="SPAWN_PROJECTILE",speedMilliPerTick=100,impact=lineSkill.effect},units=units,projectiles=flights,cues=cues,tick=1,rng=rng})
movedPoint=_PlacementCombatGridLogic:Cell(farCell);a.cell=farCell;a.gridQ=movedPoint.q;a.gridR=movedPoint.r;a.positionMilli=math.floor(movedPoint.x*10)
_HeadlessCombatEffectLogic:LandProjectiles(units,flights,cues,100,rng,{})
expect("FROZEN_PROJECTILE_LINE",b.hp<1000 and lineTarget.hp<1000,tostring(b.hp)..":"..tostring(lineTarget.hp))
local reflected={}
for index=1,4 do
 a,b,units,cues,rng=fresh()
 a.resolvingSkill=index==4 and a.basicSkill or {id="FIX_SPELL",skillType="ACTIVE"}
 if index==2 then a.v2SkillDamageBp=5000 end
 if index==3 then b.physicalDamageReductionBp=5000 end
 if index==4 then a.v2Arms.CRITICAL_BASIC={id="FIX_CRIT",charges=1,expireTick=100,forcedCriticalBp=12000} end
 b.v2Arms.PROJECTILE_REFLECT={id="FIX_REFLECT",charges=1,expireTick=100,rateBp=2000,capAttackBp=5000}
 _MonsterSkillV2PassiveLogic:ReflectProjectile(a,b,{impact={kind="DAMAGE",damageType="PHYSICAL",coefficientBp=10000}},units,cues,1,rng)
 reflected[index]=1000-a.hp
 if index==4 then expect("REFLECT_CRIT_NOT_CONSUMED",a.v2Arms.CRITICAL_BASIC.charges==1,a.v2Arms.CRITICAL_BASIC.charges) end
end
expect("REFLECT_SOURCE_RATE",math.abs(reflected[2]-reflected[1]*1.5)<=1,tostring(reflected[1])..":"..tostring(reflected[2]))
expect("REFLECT_INCOMING_RATE",math.abs(reflected[3]-reflected[1]*.5)<=1,tostring(reflected[1])..":"..tostring(reflected[3]))
expect("REFLECT_BASIC_CRIT",math.abs(reflected[4]-reflected[1]*1.2)<=1,tostring(reflected[1])..":"..tostring(reflected[4]))
a,b,units,cues,rng=fresh();cast(a,b,units,cues,rng,"boss_dimensional_lava",1)
local external=actor("FIX_OUT","PARTY",19);table.insert(units,external);unique(external,"venom",3);external.resolvingSkill=external.basicSkill
_HeadlessCombatEffectLogic:ApplyDamageKindEffect(external,b,external.basicSkill.effect,units,{},cues,2,rng,10000)
expect("ISOLATION_NO_ONHIT",b.hp==1000 and external.evolution.owned[b.id]==nil,b.hp)
cast(external,b,units,cues,rng,"mon_fire_boar",3)
expect("ISOLATION_NO_ATTACK_DEBUFF",next(b.v2Marks)==nil and (b.v2HealingReductionBp or 0)==0,b.v2HealingReductionBp or 0)
local ally=actor("FIX_ALLY","MONSTER",21);table.insert(units,ally)
_CombatSkillPrimitiveLogic:Stat({source=ally,units=units,cues=cues,tick=4,id="FIX_BUFF",rule={},root="FIX_BUFF"},b,"naturalManaRateBp",800,2,"")
expect("ISOLATION_ALLY_BUFF_RETAINED",b.naturalManaRateBp==800,b.naturalManaRateBp)
a,b,units,cues,rng=fresh();a.id="A";b.id="B"
local related=actor("BA","PARTY",19);local center=actor("D","MONSTER",21);units={related,a,b,center}
local ca={source=a,units=units,cues=cues,tick=1,rng=rng,id="AREA_TEST",root="A:AREA_TEST:1",rule={targets=4}}
local cb={source=related,units=units,cues=cues,tick=1,rng=rng,id="AREA_TEST",root="BA:AREA_TEST:1",rule={targets=4}}
local areaOp={op="AREA",radius=1,sec=3,stats={attackSpeed=-1200}}
_MonsterSkillV2SpatialLogic:Apply(ca,b,areaOp);_MonsterSkillV2SpatialLogic:Apply(cb,center,areaOp)
local exitCell=nil
for cell=1,56 do if _PlacementCombatGridLogic:Distance(cell,20)>1 and _PlacementCombatGridLogic:Distance(cell,21)<=1 then exitCell=cell break end end
movedPoint=_PlacementCombatGridLogic:Cell(exitCell);b.cell=exitCell;b.gridQ=movedPoint.q;b.gridR=movedPoint.r;b.positionMilli=math.floor(movedPoint.x*10)
ca.tick=2;cb.tick=2
_MonsterSkillV2SpatialLogic:AreaTick(cb,center,related.v2Jobs[1].op)
_MonsterSkillV2SpatialLogic:AreaTick(ca,b,a.v2Jobs[1].op)
expect("AREA_EXACT_OWNER",b.v2AttackSpeedBp==-1200,b.v2AttackSpeedBp)
a,b,units,cues,rng=fresh();unique(a,"venom",3);a.evolution.owned[b.id]={stacks=1,expire=100,nextTick=100}
cast(a,b,units,cues,rng,"boss_hidden_stumpy__spore_burst",1)
local poisonKinds=_MonsterSkillV2EffectLogic:CountDebuffKinds(b,units,1)
expect("POISON_KIND_DEDUP",poisonKinds==3,poisonKinds)
-- Repeated and overlapping casts retain independent proc and shield identities.
a,b,units,cues,rng=fresh()
cast(a,b,units,cues,rng,"mon_shark",1);cast(a,b,units,cues,rng,"mon_octopus",2)
local sharkKey="skill_monster_mon_shark:THIRD_BASIC"
local octopusKey="skill_monster_mon_octopus:THIRD_BASIC"
local shark=a.v2Arms[sharkKey];local octopus=a.v2Arms[octopusKey]
expect("ARMS_COEXIST",shark~=nil and octopus~=nil,tostring(shark~=nil)..":"..tostring(octopus~=nil))
cast(a,b,units,cues,rng,"mon_shark",3)
expect("ARM_RECAST_SELF_ONLY",a.v2Arms[sharkKey]~=shark and a.v2Arms[octopusKey]==octopus,a.v2Arms[sharkKey].expireTick)
a.resolvingSkill=a.basicSkill
local basicEffect={kind="DAMAGE",damageType="PHYSICAL",coefficientBp=10000,ignoreHitIFrame=true}
for tick=4,6 do _HeadlessCombatEffectLogic:ApplyDamageKindEffect(a,b,basicEffect,units,{},cues,tick,rng,10000) end
expect("BOTH_THIRD_BASIC_TRIGGER",a.v2Arms[sharkKey].charges==0 and octopus.charges==0,b.hp)
local damageEvents,consumed=0,0
for _,cue in ipairs(cues) do
 if cue.type=="DAMAGE" then damageEvents=damageEvents+1 end
 if cue.type=="STATUS_EXPIRE" and cue.reason=="CONSUMED" then consumed=consumed+1 end
end
expect("ARM_DAMAGE_AND_EXPIRY",damageEvents==8 and consumed==2,tostring(damageEvents)..":"..tostring(consumed))
a,b,units,cues,rng=fresh();cast(a,b,units,cues,rng,"mon_shark",1);a.resolvingSkill=a.basicSkill
for _,tick in ipairs({2,2,3}) do _HeadlessCombatEffectLogic:ApplyDamageKindEffect(a,b,basicEffect,units,{},cues,tick,rng,10000) end
expect("THIRD_BASIC_DEDUP",a.v2Arms[sharkKey].charges==1 and a.v2Arms[sharkKey].progress==2,a.v2Arms[sharkKey].progress)
a,b,units,cues,rng=fresh()
passive=_MonsterSkillCatalogLogic:Get("skill_monster_mon_iron_mutt")
_CombatSkillCatalogLogic:ApplyPassiveEffect(a,passive.effects[1]);_MonsterSkillV2CombatLogic:Initialize(a)
_MonsterSkillV2CombatLogic:Tick(units,{},cues,0,rng)
for tick=1,20 do _HeadlessCombatEffectLogic:ApplyDamageKindEffect(b,a,{kind="DAMAGE",damageType="PHYSICAL",coefficientBp=100,ignoreHitIFrame=true},units,{},cues,tick,rng,10000) end
local stored=0
for _,batch in ipairs(a.monsterPassives[1].batches or {}) do stored=stored+batch.amount end
expect("STORE_NO_PHANTOM",stored==0,stored)
local beforeStoreHp=a.hp
_HeadlessCombatEffectLogic:ApplyDamageKindEffect(b,a,basicEffect,units,{},cues,21,rng,10000)
stored=0;for _,batch in ipairs(a.monsterPassives[1].batches or {}) do stored=stored+batch.amount end
local raw=beforeStoreHp-a.hp+stored
expect("STORE_ACTUAL_PREVENTION",stored>0 and stored==math.floor(raw*.08),tostring(raw)..":"..tostring(stored))
a,b,units,cues,rng=fresh()
passive=_MonsterSkillCatalogLogic:Get("skill_monster_mon_forest_mix_golem")
_CombatSkillCatalogLogic:ApplyPassiveEffect(a,passive.effects[1]);_MonsterSkillV2CombatLogic:Initialize(a)
_MonsterSkillV2CombatLogic:Tick(units,{},cues,0,rng)
a.physicalReductionBp=8000;table.insert(a.shieldStacks,{amount=200,expireTick=100})
local shieldSkill=_CombatSkillCatalogLogic:GetHeadlessSkill("skill_monster_mon_lava_pianus_elite")
b.resolvingSkill=shieldSkill
_HeadlessCombatEffectLogic:ApplyEffect({source=b,target=a,effect=shieldSkill.effect,units=units,cues=cues,tick=1,rng=rng})
expect("SHIELD_BREAK_IMMEDIATE",a.monsterPassives[1].broken==true and b.hp<1000,b.hp)
local hpAfterBreak=b.hp
_MonsterSkillV2PassiveLogic:ShieldBroken(a,units,cues,2,rng)
expect("SHIELD_BREAK_ONCE",b.hp==hpAfterBreak,b.hp)
a.monsterPassives[1].broken=false
_MonsterSkillV2PassiveLogic:ShieldBroken(a,units,cues,a.monsterPassives[1].shield.expireTick,rng)
expect("SHIELD_EXPIRY_IGNORED",not a.monsterPassives[1].broken and b.hp==hpAfterBreak,b.hp)
log(prefix.."DONE checks="..tostring(checks).." failed="..tostring(failed))
