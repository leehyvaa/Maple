-- Frozen arithmetic inputs with live identity/credit. Uses isolated battle actors only.
local prefix="DE-SKILL-SNAPSHOT "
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
local a,b=actor("SNAP_A","PARTY",19),actor("SNAP_B","MONSTER",20)
local logic=_UniqueSkillEvolutionCombatLogic
a.evolutions={};logic:AddState(a,_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_resonance",3));a.evolution=a.evolutions[1]
local ctx=logic:Context(a,{a,b},{},1,{state=123,drawIndex=0})
ctx.rootActionId="OUTER";ctx.visualSkillId="OUTER_VISUAL"
a.evolution.events={{tick=1,targetId=b.id,eventKind="ECHO",attack=10,magic=20,coefficientBp=1000,damageType="PHYSICAL",element="",rootActionId="FROZEN"}}
local runtime={};for k,v in pairs(logic:GetBehaviorPorts()) do runtime[k]=v end
local reached=false
runtime.Damage=function(self,shot,target)
 reached=shot.offense.attack==10 and shot.offense.magic==20 and shot.source==a
 error("INJECTED_DAMAGE_FAILURE")
end
local ok,reason=pcall(function() _UniqueSkillTimelineEffectLogic:TickSchedules(runtime,ctx) end)
expect("INJECTED_PATH",not ok and reached and string.find(tostring(reason),"INJECTED_DAMAGE_FAILURE",1,true)~=nil,true)
expect("ERROR_PRESERVES_ATTACK",a.attack==100,a.attack)
expect("ERROR_PRESERVES_MAGIC",a.magic==100,a.magic)
expect("ERROR_PRESERVES_OUTER_METADATA",ctx.rootActionId=="OUTER" and ctx.visualSkillId=="OUTER_VISUAL",ctx.rootActionId)
local input=_CombatDamageCalculationLogic:BuildOffenseInput(a,{attack=40,magic=20,id="BAD",hp=0,cell=1})
expect("FROZEN_VALUES",input~=a and input.attack==40 and input.magic==20,input.attack)
expect("PROJECTION_IDENTITY",input.id==a.id and input.hp==a.hp and input.cell==a.cell,input.id)
expect("NO_SNAPSHOT_FAST_PATH",_CombatDamageCalculationLogic:BuildOffenseInput(a,{})==a,true)
local rates={amount=100}
_MonsterSkillImpactPolicyLogic:ApplyDamageRates(a,b,{damageType="MAGICAL",evolutionDerived=true,offenseSnapshot={v2SkillDamageBp=1000}},rates,1)
expect("FROZEN_SKILL_DAMAGE_RATE",rates.amount==110,rates.amount)
a.attack=10000;a.v2SkillDamageBp=5000;b.hp=10000;b.maxHp=10000
b.shieldStacks={{amount=20,sourceId=b.id,expireTick=100}}
local snapshot={attack=40,stats={str=5},modifiers={firstStrikeDamageBp=10000},v2SkillDamageBp=1000}
local shot=logic:ForOffense(ctx,snapshot)
shot.effectOverride={bonusStats={str=2},forcedCriticalBp=10000}
local hooks=_HeadlessCombatDamageResolutionLogic.DamageHooks
local previous=hooks.BeforeHit;local liveSeen=0
hooks.BeforeHit=function(source,target,effect,result,units,cues,tick)
 if source==a and target==b and source.attack==10000 then liveSeen=liveSeen+1 end
 previous(source,target,effect,result,units,cues,tick)
end
local one=logic:Damage(shot,b,10000,"PHYSICAL","",0)
local two=logic:Damage(shot,b,10000,"PHYSICAL","",0)
hooks.BeforeHit=previous
expect("DEFENSE_HOOK_LIVE_ACTOR",liveSeen==2,liveSeen)
expect("FIRST_STRIKE_LIVE_CONSUMPTION",a.firstStrikeConsumed==true,a.firstStrikeConsumed)
expect("LIVE_DAMAGE_CREDIT",a.damageDealt==one+two and b.damageTaken==one+two,a.damageDealt)
expect("LIVE_SHIELD_CREDIT",b.protectionDone==20,b.protectionDone)
expect("LIVE_OFFENSE_UNCHANGED",a.attack==10000 and a.v2SkillDamageBp==5000,a.attack)
expect("SNAPSHOT_UNCHANGED",snapshot.attack==40 and snapshot.modifiers.firstStrikeDamageBp==10000,snapshot.attack)
local frozen=_CombatDamageCalculationLogic:BuildOffenseInput(a,snapshot)
local firstStrikeCheck=_CombatDamageCalculationLogic:ResolveDamageEffectFor(frozen,{kind="DAMAGE",damageType="PHYSICAL",coefficientBp=10000},a)
expect("FIRST_STRIKE_NOT_REPEATED",firstStrikeCheck.coefficientBp==10000,firstStrikeCheck.coefficientBp)
log(prefix.."DONE checks="..checks.." failed="..failed)
