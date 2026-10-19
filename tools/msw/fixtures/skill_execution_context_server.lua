-- Isolated skill state and injected-error checks; no player/account mutations.
local prefix="DE-SKILL-CONTEXT "
local checks,failed=0,0
local function expect(label,condition)
 checks=checks+1
 if condition then log(prefix.."PASS "..label)
 else failed=failed+1;log_error(prefix.."FAIL "..label) end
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
local a,b=actor("CONTEXT_A","PARTY",19),actor("CONTEXT_B","MONSTER",20)
a.evolutions={}
local logic=_UniqueSkillEvolutionCombatLogic
logic:AddState(a,_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_flurry",3))
logic:AddState(a,_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_frost",3))
local native,inherited=a.evolutions[1],a.evolutions[2]
a.evolution=native
local skill={id="SENTINEL"};a.resolvingSkill=skill
local ctx=logic:Context(a,{a,b},{},1,{state=123,drawIndex=0})
local hooks=_UniqueSkillActionEffectLogic:GetBasicHandlers()
local originalFlurry,originalFrost=hooks.flurry,hooks.frost
local outerSeen,innerSeen=false,false
hooks.flurry=function(runtime,outer,target,effect)
 outerSeen=outer.state==native and a.evolution==native
 runtime:OnBasicHit(runtime:ForState(outer,inherited,{}),target,effect)
 outerSeen=outerSeen and outer.state==native and a.evolution==native and a.resolvingSkill==skill
end
hooks.frost=function(runtime,inner,target,effect)
 innerSeen=inner.state==inherited and a.evolution==native and a.resolvingSkill==skill
end
local nestedOk=pcall(function() logic:OnBasicHit(ctx,b,{}) end)
hooks.frost=function() error("INJECTED_DISPATCH_FAILURE") end
local scoped=logic:ForState(ctx,inherited,{})
local ok,reason=pcall(function() logic:OnBasicHit(scoped,b,{}) end)
hooks.flurry,hooks.frost=originalFlurry,originalFrost
expect("NESTED_OUTER_STATE",nestedOk and outerSeen)
expect("NESTED_INNER_STATE",nestedOk and innerSeen)
expect("ERROR_INJECTION_REACHED",not ok and string.find(tostring(reason),"INJECTED_DISPATCH_FAILURE",1,true)~=nil)
expect("ERROR_PRESERVES_NATIVE",a.evolution==native)
expect("ERROR_PRESERVES_ACTION",a.resolvingSkill==skill)
expect("ERROR_PRESERVES_OUTER_CONTEXT",ctx.state==native and scoped.state==inherited)
logic:AddState(a,_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_venom",3))
local poison=a.evolutions[3]
local dotCtx=logic:ForState(ctx,poison,{})
logic:AddDot(dotCtx,b,1)
expect("OWNED_ROW_USES_EXPLICIT_INSTANCE",poison.owned[b.id].stacks==1 and native.owned[b.id]==nil)
logic:FindNextRelevantTick(a,1,100)
expect("DEADLINE_PRESERVES_NATIVE",a.evolution==native and a.resolvingSkill==skill)
log(prefix.."DONE checks="..tostring(checks).." failed="..tostring(failed))
