-- Native shared-lifecycle verification. Isolated battle tables only; no account/save/UI mutations.
local prefix="DE-SKILL-LIFECYCLE "
local checks,failed=0,0
local function expect(label,condition,value)
 checks=checks+1
 if condition then log(prefix.."PASS "..label.." value="..tostring(value))
 else failed=failed+1;log_error(prefix.."FAIL "..label.." value="..tostring(value)) end
end
local function actor(id,team,cell)
 local point=_PlacementCombatGridLogic:Cell(cell)
 local unit={id=id,team=team,alive=true,hp=1000,maxHp=1000,attack=100,magic=100,
  cell=cell,gridQ=point.q,gridR=point.r,positionMilli=math.floor(point.x*10),rangeCells=3,
  statuses={},shieldStacks={},modifiers={},stats={},basicSkill={id="BASIC"},resolvingSkill={id="BASIC"},
  hitIFrameTicks=0,cooldownUntil={},skills={},mp=0,maxMp=3,state="IDLE",nextActionTick=0}
 _MonsterSkillV2CombatLogic:Initialize(unit)
 return unit
end
local cues={}
-- Exact freeze identity, registered lifecycle phases and shared unique-field diagnostics.
local fa,fb=actor("FREEZE_A","PARTY",19),actor("FREEZE_B","MONSTER",20)
fb.hp=10000;fb.maxHp=10000
fa.evolutions={}
_UniqueSkillEvolutionCombatLogic:AddState(fa,_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_frost",3))
_UniqueSkillEvolutionCombatLogic:AddState(fa,_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_frost",4))
local lower,higher=fa.evolutions[1],fa.evolutions[2]
fa.evolution=lower
local random={state=123,drawIndex=0}
local ctx=_UniqueSkillEvolutionCombatLogic:Context(fa,{fa,fb},cues,1,random)
for i=1,lower.rule.parameters.coldMax do _UniqueSkillEvolutionCombatLogic:Cold(ctx,fb) end
local first=_CombatStatusLogic:Get(fb,"STATUS","STUN")
ctx=_UniqueSkillEvolutionCombatLogic:ForState(ctx,higher,{});ctx.tick=2
for i=1,higher.rule.parameters.coldMax do _UniqueSkillEvolutionCombatLogic:Cold(ctx,fb) end
local second=_CombatStatusLogic:Get(fb,"STATUS","STUN")
expect("FREEZE_DISTINCT_INSTANCE",first.statusInstanceId~=second.statusInstanceId,true)
expect("FREEZE_EXACT_SKILL",second.sourceSkillId==higher.rule.stageSkillId,second.sourceSkillId)
ctx=_UniqueSkillEvolutionCombatLogic:ForState(ctx,lower,{});ctx.tick=3
_UniqueSkillEvolutionCombatLogic:OnBasicHit(ctx,fb,{coefficientBp=10000})
expect("SHATTER_PRESERVES_OTHER_SKILL",_CombatStatusLogic:Get(fb,"STATUS","STUN")==second,second.expireTick)
expect("OTHER_SKILL_COUNTER_LIVE",higher.owned[fb.id].frozenUntil>3,higher.owned[fb.id].frozenUntil)
expect("STALE_INSTANCE_CANNOT_REMOVE",not _CombatStatusLogic:RemoveOwnedInstance(fb,"STATUS","STUN",fa.id,lower.rule.stageSkillId,first.statusInstanceId,cues,3,"SHATTERED"),true)
_CombatStatusLogic:Put(fb,"STATUS","STUN",{id="STUN",sourceId=fa.id,expireTick=100})
fa.hp=0;fa.alive=false
_UniqueSkillEvolutionCombatLogic:Tick({fa,fb},cues,4,random)
expect("DEATH_PRESERVES_ORDINARY_STUN",_CombatStatusLogic:Has(fb,"STUN"),true)
local beforeId=_CombatStatusLogic:NewInstanceId(fb,fa.id,lower.rule.stageSkillId)
lower.owned={}
local afterId=_CombatStatusLogic:NewInstanceId(fb,fa.id,lower.rule.stageSkillId)
expect("RECREATED_COUNTER_UNIQUE_ID",beforeId~=afterId,true)
local missing=_MonsterSkillExecutionPolicyLogic:RuleError({coefficientBp=0,hits=1,targets=1,ops={{op="STAT",bp=1000,sec=3}}})
expect("REQUIRED_FIELD_DIAGNOSTIC",string.find(missing,"v2.ops[1].field: REQUIRED",1,true)~=nil,missing)
local bad=_MonsterSkillExecutionPolicyLogic:RuleError({coefficientBp=0,hits=1,targets=1,ops={{op="PULSE",count=2,interval=1,actions={{op="DOT",bp=1000,sec=-3}}}}})
expect("NESTED_RANGE_DIAGNOSTIC",string.find(bad,"v2.ops[1].actions[1].sec: RANGE",1,true)~=nil,bad)
local vitality=_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_vitality",3)
local badUnique=_MasterDataValueLogic:CopyValue(vitality.parameters);badUnique.radius=57
local reason=_MonsterSkillExecutionPolicyLogic:UniqueError("vitality",badUnique)
expect("UNIQUE_FIELD_DIAGNOSTIC",string.find(reason,"parameters.radius: RANGE",1,true)~=nil,reason)
local allUnique=true
for behavior,_ in pairs(_SkillEffectSchemaLogic.unique) do
 for stage=1,5 do
  local current=_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_"..behavior,stage)
  allUnique=allUnique and current~=nil and _MonsterSkillExecutionPolicyLogic:UniqueDefinitionError(behavior,current.parameters,current.activationMode)==""
 end
end
expect("ALL_UNIQUE_CONTRACTS",allUnique,50)
local allPhases=true
for kind,_ in pairs(_SkillEffectSchemaLogic.passives) do allPhases=allPhases and _MonsterSkillV2PassiveLogic:GetPassiveHandlers()[kind]~=nil end
for behavior,_ in pairs(_SkillEffectSchemaLogic.unique) do allPhases=allPhases and _UniqueSkillLifecycleLogic:GetHandlers()[behavior]~=nil end
expect("ALL_LIFECYCLE_REGISTRATIONS",allPhases,true)
expect("REGISTERED_ACTION_PHASES",_UniqueSkillActionEffectLogic:GetActionHooks().resonance.AfterProc~=nil,true)
expect("REGISTERED_OWNED_DOT",_UniqueSkillTimelineEffectLogic:GetOwnedHandlers().venom~=nil,true)
expect("REGISTERED_AREA_END",_UniqueSkillTimelineEffectLogic:GetAreaHandlers().gravity.Finish~=nil,true)
expect("REGISTERED_ARM_PHASES",_MonsterSkillV2PassiveLogic:GetArmHandlers().THIRD_BASIC.BasicHit~=nil,true)
log(prefix.."DONE checks="..tostring(checks).." failed="..tostring(failed))
