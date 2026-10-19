-- Real projectile impact with a deliberate post-damage hook failure. Isolated actors only.
local prefix="DE-SKILL-PROJECTILE "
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
local a,b=actor("PROJECTILE_A","PARTY",19),actor("PROJECTILE_B","MONSTER",20)
local units,cues,rng={a,b},{},{state=123,drawIndex=0}
a.modifiers={ambushDamageBp=1000,luckySkillEffectBp=3000}
local effect={kind="DAMAGE",damageType="PHYSICAL",coefficientBp=10000,ignoreHitIFrame=true,evolutionReflection=true}
local skill={id="LAUNCHED",tags={"AMBUSH"},effect=effect}
a.resolvingSkill=skill
local flights={}
_HeadlessCombatEffectLogic:ApplyEffect({source=a,target=b,effect={kind="SPAWN_PROJECTILE",speedMilliPerTick=100,impact=effect},units=units,projectiles=flights,cues=cues,tick=1,rng=rng})
expect("LAUNCH_QUEUE",#flights==1,#flights)
expect("LAUNCH_OWNS_VALUES",flights[1].skill~=skill and flights[1].impact~=effect,true)
skill.tags[1]="LUCKY";effect.coefficientBp=30000;a.resolvingSkill={id="NEXT",tags={"LUCKY"}}
_HeadlessCombatEffectLogic:LandProjectiles(units,flights,cues,100,rng,{})
expect("ORIGIN_DAMAGE",b.hp==890,b.hp)
expect("LIVE_CREDIT",a.damageDealt==110,a.damageDealt)
expect("CURRENT_ACTION_PRESERVED",a.resolvingSkill.id=="NEXT" and #flights==0,a.resolvingSkill.id)
a.evolutions={};_UniqueSkillEvolutionCombatLogic:AddState(a,_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_resonance",3));a.evolution=a.evolutions[1]
local launched={id="FAIL_AFTER_DAMAGE",tags={"AMBUSH"},effect={kind="DAMAGE",damageType="PHYSICAL",coefficientBp=10000,ignoreHitIFrame=true,evolutionReflection=true}}
_UniqueSkillEvolutionCombatLogic:BeginAction(a,launched,101)
flights={{sourceId=a.id,targetId=b.id,landingCell=b.cell,landingTick=10000,skill={id="FUTURE"},impact=launched.effect},
 {sourceId=a.id,targetId=b.id,landingCell=b.cell,landingTick=101,skill=launched,impact=launched.effect}}
local hooks=_UniqueSkillActionEffectLogic:GetActionHooks().resonance
local previous=hooks.AfterProc
hooks.AfterProc=function(runtime,event) error("INJECTED_POST_DAMAGE_FAILURE") end
local before=b.hp
local ok,reason=pcall(function() _HeadlessCombatEffectLogic:LandProjectiles(units,flights,cues,101,rng,{}) end)
hooks.AfterProc=previous
expect("INJECTED_FAILURE_REACHED",not ok and string.find(tostring(reason),"INJECTED_POST_DAMAGE_FAILURE",1,true)~=nil,reason)
expect("PARTIAL_DAMAGE_ONCE",before-b.hp==110,before-b.hp)
expect("FAILED_CONSUMED_FUTURE_PRESERVED",#flights==1 and flights[1].skill.id=="FUTURE",#flights)
expect("ERROR_PRESERVES_ACTION",a.resolvingSkill.id=="NEXT",a.resolvingSkill.id)
_HeadlessCombatEffectLogic:LandProjectiles(units,flights,cues,102,rng,{})
expect("NO_RETRY_DAMAGE",b.hp==before-110 and a.damageDealt==220,a.damageDealt)
log(prefix.."DONE checks="..checks.." failed="..failed)
