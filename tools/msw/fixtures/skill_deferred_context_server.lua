-- Shared deferred metadata and monster DOT. Never touches account/player data.
local prefix="DE-SKILL-DEFERRED "
local checks,failed=0,0
local function expect(label,condition,value)
 checks=checks+1
 if condition then log(prefix.."PASS "..label.." value="..tostring(value))
 else failed=failed+1;log_error(prefix.."FAIL "..label.." value="..tostring(value)) end
end
_PlacementCombatGridLogic:EnsureGeometry()
local function actor(id,team,cell)
 local point=_PlacementCombatGridLogic:Cell(cell)
 local unit={id=id,team=team,alive=true,hp=1000,maxHp=1000,attack=100,magic=100,
 cell=cell,gridQ=point.q,gridR=point.r,positionMilli=math.floor(point.x*10),rangeCells=3,
 statuses={},shieldStacks={},modifiers={},stats={},basicSkill={id="BASIC"},resolvingSkill={id="BASIC"},
 hitIFrameTicks=0,cooldownUntil={},skills={},mp=0,maxMp=3,state="IDLE",nextActionTick=0}
 _MonsterSkillV2CombatLogic:Initialize(unit)
 return unit
end
local a,b=actor("DEFER_A","PARTY",19),actor("DEFER_B","MONSTER",20)
local calc,primitive=_CombatDamageCalculationLogic,_CombatSkillPrimitiveLogic
local original={id="ORIGINAL",tags={"AMBUSH"}}
a.resolvingSkill=original;a.modifiers={ambushDamageBp=1000,luckySkillEffectBp=3000}
local units,cues,rng={a,b},{},{state=123,drawIndex=0}
local ctx={source=a,units=units,cues=cues,rng=rng,tick=1,id="ORIGINAL",root="ROOT",rule={damageType="PHYSICAL"},skill=original}
local snapshot={magic=25,modifiers={damageDoneBp=1000}}
local row=calc:CaptureDeferredMetadata(ctx,snapshot,{expire=100})
snapshot.magic=99;snapshot.modifiers.damageDoneBp=5000;original.tags[1]="LUCKY"
ctx.effectOverride={flatDamage=999};ctx.visualSkillId="STALE"
local shot=calc:BuildDeferredContext(ctx,row,":dot",nil)
expect("OWNED_METADATA",shot.skill.tags[1]=="AMBUSH" and shot.offense.magic==25 and shot.offense.modifiers.damageDoneBp==1000,row.expire)
expect("LIVE_PORT_IDENTITY",shot.source==a and shot.units==units and shot.rng==rng,true)
expect("CHILD_ISOLATION",shot.rootActionId=="ROOT:dot" and shot.effectOverride==nil and shot.visualSkillId==nil and ctx.effectOverride.flatDamage==999,shot.rootActionId)
local legacy=calc:BuildDeferredContext(ctx,{root="OLD_ROOT"},"",nil)
expect("LEGACY_ROOT_EMPTY_TAGS",legacy.root=="OLD_ROOT" and #(legacy.skill.tags or {})==0,legacy.root)
original.tags={"AMBUSH"};ctx.effectOverride=nil;ctx.visualSkillId=nil
_MonsterSkillV2EffectLogic:Apply(ctx,b,{op="DOT",bp=10000,sec=2})
local first=a.v2Jobs[1]
original.tags[1]="LUCKY";a.resolvingSkill={id="NEXT",tags={"LUCKY"}}
local prior=primitive.DamageDispatchPort
primitive.DamageDispatchPort=function(source,target,effect,all,projectiles,output,tick,random,basisPoints)
 if source==a then effect.evolutionReflection=true end
 prior(source,target,effect,all,projectiles,output,tick,random,basisPoints)
end
local ok,reason=pcall(function()
 local step=primitive:Ticks(1)
 _MonsterSkillV2CombatLogic:Tick(units,{},cues,1+step,rng)
 _MonsterSkillV2CombatLogic:Tick(units,{},cues,1+step*2,rng)
 expect("DOT_ORIGIN_DAMAGE",b.hp==780,b.hp)
 expect("DOT_ORIGIN_METADATA",first.skill.id=="ORIGINAL" and first.skill.tags[1]=="AMBUSH",first.skill.tags[1])
 expect("DOT_LIVE_CREDIT",a.damageDealt==220 and a.resolvingSkill.id=="NEXT",a.damageDealt)
 expect("DOT_FINAL_PULSE",#a.v2Jobs==0,#a.v2Jobs)
end)
primitive.DamageDispatchPort=prior
expect("PIPELINE_COMPLETE",ok,reason)
log(prefix.."DONE checks="..checks.." failed="..failed)
