-- Queue failure regression on isolated actors; injected failures are expected diagnostics.
local prefix="DE-SKILL-QUEUE "
local checks,failed=0,0
local function expect(label,value)
 checks=checks+1
 if value then log(prefix.."PASS "..label)
 else failed=failed+1;log_error(prefix.."FAIL "..label) end
end
_PlacementCombatGridLogic:EnsureGeometry()
local function actor(id,team,cell)
 local point=_PlacementCombatGridLogic:Cell(cell)
 local unit={id=id,team=team,alive=true,hp=1000,maxHp=1000,attack=100,magic=100,
 cell=cell,gridQ=point.q,gridR=point.r,positionMilli=math.floor(point.x*10),rangeCells=3,
 statuses={},shieldStacks={},modifiers={},stats={},basicSkill={id="BASIC"},resolvingSkill={id="CURRENT"},
 hitIFrameTicks=0,cooldownUntil={},skills={},mp=0,maxMp=3,state="IDLE",nextActionTick=0}
 _MonsterSkillV2CombatLogic:Initialize(unit)
 return unit
end
local a,b=actor("QUEUE_A","PARTY",19),actor("QUEUE_B","MONSTER",20)
local logic=_UniqueSkillEvolutionCombatLogic
a.evolutions={};logic:AddState(a,_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_resonance",3));a.evolution=a.evolutions[1]
local state=a.evolution
local ctx=logic:Context(a,{a,b},{},1,{state=123,drawIndex=0})
ctx.rootActionId="OUTER"
local runtime={};for k,v in pairs(logic:GetBehaviorPorts()) do runtime[k]=v end
local function event(id,tick)
 return {tick=tick,targetId=b.id,eventKind="REPLAY",rootActionId=id,attack=10,magic=20,
 coefficientBp=1000,damageType="PHYSICAL",element=""}
end
state.events={event("BEFORE",100),event("FAIL",1),event("AFTER",100),event("DUE",1)}
runtime.Damage=function(self,shot,target)
 table.insert(state.events,event("CHILD",1));error("INJECTED_QUEUE_UNIQUE")
end
local ok,reason=pcall(function() _UniqueSkillTimelineEffectLogic:TickSchedules(runtime,ctx) end)
expect("UNIQUE_ERROR_PROPAGATES",not ok and string.find(tostring(reason),"INJECTED_QUEUE_UNIQUE",1,true)~=nil)
expect("UNIQUE_TAIL_AND_CHILD",#state.events==4 and state.events[1].rootActionId=="BEFORE" and state.events[2].rootActionId=="CHILD" and state.events[3].rootActionId=="AFTER" and state.events[4].rootActionId=="DUE")
expect("UNIQUE_CONTEXT_UNCHANGED",ctx.rootActionId=="OUTER" and a.attack==100 and a.resolvingSkill.id=="CURRENT")
local calls=0
runtime.Damage=function() calls=calls+1;return 0 end
_UniqueSkillTimelineEffectLogic:TickSchedules(runtime,ctx)
expect("UNIQUE_FAILED_ONESHOT_CONSUMED",calls==2 and #state.events==2)
local field={cell=b.cell,nextTick=1,expire=100,magic=20,rootActionId="FIELD"}
local other={cell=b.cell,nextTick=100,expire=100,magic=20,rootActionId="OTHER"}
state.fields={field,other};calls=0
runtime.Enemies=function() return {b} end
runtime.Damage=function() calls=calls+1;error("INJECTED_QUEUE_FIELD") end
ok=pcall(function() _UniqueSkillTimelineEffectLogic:TickFieldsAndLinks(runtime,ctx) end)
expect("FIELD_LIFESPAN_AND_TAIL",not ok and #state.fields==2 and state.fields[1]==field and state.fields[2]==other and field.nextTick>1)
_UniqueSkillTimelineEffectLogic:TickFieldsAndLinks(runtime,ctx)
expect("FIELD_FAILED_PULSE_NOT_REPEATED",calls==1 and #state.fields==2)
ctx.tick=100;state.fields={field,other};other.nextTick=101;other.expire=200
ok=pcall(function() _UniqueSkillTimelineEffectLogic:TickFieldsAndLinks(runtime,ctx) end)
expect("FIELD_FINAL_PULSE_CONSUMED",not ok and #state.fields==1 and state.fields[1]==other)
local function job(id,tick)
 return {id=id,tick=tick,targetId=b.id,cell=b.cell,root=id,rule={damageType="PHYSICAL"},op={op="DIRECT_DAMAGE",bp=1000}}
end
a.v2Jobs={job("FAIL",1),job("FUTURE",100),job("DUE",1)}
local primitive=_CombatSkillPrimitiveLogic
local previous=primitive.DamageDispatchPort
primitive.DamageDispatchPort=function(source)
 if source==a then table.insert(a.v2Jobs,job("CHILD",1));error("INJECTED_QUEUE_MONSTER") end
end
ok,reason=pcall(function() _MonsterSkillV2CombatLogic:Tick({a,b},{},{},1,{state=123,drawIndex=0}) end)
primitive.DamageDispatchPort=previous
expect("MONSTER_ERROR_PROPAGATES",not ok and string.find(tostring(reason),"INJECTED_QUEUE_MONSTER",1,true)~=nil)
expect("MONSTER_TAIL_FUTURE_CHILD",#a.v2Jobs==3 and a.v2Jobs[1].id=="FUTURE" and a.v2Jobs[2].id=="CHILD" and a.v2Jobs[3].id=="DUE")
local hooks=_UniqueSkillActionEffectLogic:GetActionHooks().resonance
local old=hooks.AfterProc
local reached=false
a.uniqueSkillId="LEGACY"
hooks.AfterProc=function(self,event)
 if event.ctx.source==a then
  reached=event.skill.id=="LEGACY" and a.resolvingSkill.id=="CURRENT"
  error("INJECTED_QUEUE_LEGACY")
 end
end
ok,reason=pcall(function()
 _PlacementCombatManaLogic:ExecuteDamage({units={a,b},projectiles={},cues={},tick=200,rng={state=123,drawIndex=0}},a,b,
 {targets=1,hits=1,percent=100,damageType="PHYSICAL"})
end)
hooks.AfterProc=old
expect("LEGACY_EXPLICIT_ACTION",reached and not ok and string.find(tostring(reason),"INJECTED_QUEUE_LEGACY",1,true)~=nil)
expect("LEGACY_ACTOR_UNCHANGED",a.resolvingSkill.id=="CURRENT" and a.attack==100 and b.hp<1000)
log(prefix.."DONE checks="..checks.." failed="..failed)
