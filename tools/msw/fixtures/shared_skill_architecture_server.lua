-- Native shared-lifecycle verification. Isolated battle tables only; no account/save/UI mutations.
local prefix="DE-SKILL-ARCH "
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
local a,b=actor("ARCH_A","PARTY",19),actor("ARCH_B","MONSTER",20)
local units,cues={a,b},{}
_CombatStatusLogic:ApplyBonus(a,"ONE",{attack=20},10)
_CombatStatusLogic:ApplyBonus(a,"TWO",{attack=30},20)
expect("ONE_STATUS_AUTHORITY",_CombatStatusLogic:State(a).channels.BONUS==a.uniqueTimedBonuses,a.attack)
_CombatStatusLogic:ApplyBonus(a,"ONE",{attack=40},15)
expect("REFRESH_OWN_DELTA",a.attack==170,a.attack)
_CombatStatusLogic:Expire(a,"BONUS",cues,15)
expect("EXPIRE_OWN_DELTA",a.attack==130 and a.uniqueTimedBonuses.TWO~=nil,a.attack)
_CombatStatusLogic:Remove(a,"BONUS","ONE",cues,15,"DISPEL",true)
expect("REMOVAL_IDEMPOTENT",a.attack==130,a.attack)
_CombatStatusLogic:Expire(a,"BONUS",cues,20)
expect("BASE_RESTORED",a.attack==100,a.attack)
_CombatStatusLogic:Put(a,"STATUS","V2_ROOT",{id="V2_ROOT",expireTick=10})
expect("ROOT_CAPABILITIES",not _CombatStatusLogic:CanMove(a) and _CombatStatusLogic:CanAttack(a) and _CombatStatusLogic:CanUseSkill(a),true)
_CombatStatusLogic:Put(a,"STATUS","MANA_SEAL",{id="MANA_SEAL",expireTick=10})
expect("SILENCE_CAPABILITIES",_CombatStatusLogic:CanAttack(a) and not _CombatStatusLogic:CanUseSkill(a),true)
_CombatStatusLogic:Put(a,"STATUS","STUN",{id="STUN",expireTick=10})
expect("STUN_CAPABILITIES",not _CombatStatusLogic:CanMove(a) and not _CombatStatusLogic:CanAttack(a),true)
_CombatStatusLogic:Expire(a,"STATUS",cues,10)
expect("CAPABILITIES_RESTORED",_CombatStatusLogic:CanMove(a) and _CombatStatusLogic:CanUseSkill(a),true)
_CombatStatusLogic:Put(a,"STATUS","EVENT",{id="SLOW",expireTick=1,eventSource=true,magnitudeBp=1500})
_CombatStatusLogic:Expire(a,"STATUS",cues,100)
expect("EVENT_BATTLE_LIFETIME",a.statuses.EVENT~=nil,true)
local rule=_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_venom",3)
a.evolutions={};b.evolutions={}
_UniqueSkillEvolutionCombatLogic:AddState(a,rule);_UniqueSkillEvolutionCombatLogic:AddState(b,rule)
a.evolutions[1].owned[b.id]={stacks=2,expire=100,nextTick=20}
b.evolutions[1].owned[a.id]={stacks=2,expire=100,nextTick=20}
_UniqueSkillEvolutionCombatLogic:RegisterStatuses(units,1)
expect("OWNED_SEMANTIC_QUERY",_CombatStatusLogic:CountDebuffKinds(b,1)==3,3)
local active={}
local function acyclic(value)
 if type(value)~="table" then return true end
 if active[value] then return false end
 active[value]=true
 for _,child in pairs(value) do if not acyclic(child) then return false end end
 active[value]=nil;return true
end
expect("NO_UNIT_REFERENCE_CYCLE",acyclic(units),true)
a.hp=0;a.alive=false
_UniqueSkillEvolutionCombatLogic:RegisterStatuses(units,2)
expect("OWNER_DEATH_REMOVES_SEMANTICS",_CombatStatusLogic:CountDebuffKinds(b,2)==0,0)
expect("EXECUTION_REGISTRY",_MonsterSkillV2EffectLogic:HasOperation("DOT") and _MonsterSkillV2EffectLogic:HasOperation("SHIELD")
 and not _MonsterSkillV2EffectLogic:HasOperation("DOT_TICK") and not _MonsterSkillV2EffectLogic:HasOperation("UNKNOWN"),true)
expect("CATALOG_REJECTS_UNREGISTERED",not _MonsterSkillCatalogLogic:ValidateV2({coefficientBp=0,hits=1,targets=1,ops={{op="UNKNOWN"}}}),true)
-- Both host and Maker consume the same malformed/valid authored inputs.
local validationCases=_HttpService:JSONDecode([=[[
  {"name":"valid signed stat","valid":true,"ops":[{"op":"STAT","field":"attack","bp":-1000,"sec":3}]},
  {"name":"missing stat field","valid":false,"ops":[{"op":"STAT","bp":1000,"sec":3}]},
  {"name":"misspelled stat field","valid":false,"ops":[{"op":"STAT","field":"atack","bp":1000,"sec":3}]},
  {"name":"numeric string","valid":false,"ops":[{"op":"DOT","bp":"oops","sec":3}]},
  {"name":"negative duration","valid":false,"ops":[{"op":"DOT","bp":1000,"sec":-3}]},
  {"name":"negative damage","valid":false,"ops":[{"op":"DOT","bp":-1000,"sec":3}]},
  {"name":"unknown element","valid":false,"ops":[{"op":"DOT","bp":1000,"sec":3,"element":"FLAME"}]},
  {"name":"unknown field","valid":false,"ops":[{"op":"DOT","bp":1000,"sec":3,"duration":3}]},
  {"name":"invalid target enum","valid":false,"ops":[{"op":"SHIELD","hpBp":800,"sec":3,"target":"EVERYONE"}]},
  {"name":"fractional proc count","valid":false,"ops":[{"op":"ARM","kind":"THIRD_BASIC","sec":3,"count":2.5,"damageBp":5000,"targets":1}]},
  {"name":"unknown armed subtype","valid":false,"ops":[{"op":"ARM","kind":"UNKNOWN","sec":3}]},
  {"name":"subtype missing charges","valid":false,"ops":[{"op":"ARM","kind":"HIT_BLOCK","sec":3}]},
  {"name":"unknown marked subtype","valid":false,"ops":[{"op":"MARK","kind":"UNKNOWN","sec":3,"bp":1000}]},
  {"name":"stack missing damage","valid":false,"ops":[{"op":"STACK","kind":"SNOW","sec":3,"count":3,"controlSec":1,"rateBp":-1000,"rateSec":2}]},
  {"name":"mana gain missing amount","valid":false,"ops":[{"op":"MANA_GAIN","target":"SELF"}]},
  {"name":"valid signed cooldown","valid":true,"ops":[{"op":"COOLDOWN","seconds":-0.5,"bp":-500,"target":"SELF"}]},
  {"name":"wrong boolean","valid":false,"ops":[{"op":"INTERRUPT","chanceBp":1000,"normalOnly":1}]},
  {"name":"nested invalid stat","valid":false,"ops":[{"op":"PULSE","count":2,"interval":1,"actions":[{"op":"STAT","bp":1000,"sec":3}]}]},
  {"name":"nested valid stat","valid":true,"ops":[{"op":"PULSE","count":2,"interval":1,"actions":[{"op":"STAT","field":"attackSpeed","bp":1000,"sec":3}]}]},
  {"name":"invalid area stat","valid":false,"ops":[{"op":"AREA","radius":1,"sec":3,"stats":{"unknown":1000}}]}
]
]=])
for _,case in ipairs(validationCases) do
 local valid=_MonsterSkillCatalogLogic:ValidateV2({coefficientBp=0,hits=1,targets=1,ops=case.ops})
 expect("FIELD_SCHEMA:"..case.name,valid==case.valid,valid)
end
local catalogValid=_MonsterSkillCatalogLogic:EnsureLoaded()
local count=#(_MonsterSkillCatalogLogic.Order or {})
expect("SHIPPED_CATALOG_SCHEMA",catalogValid and count>0,count)
a.hp=1000;a.alive=true
_UniqueSkillEvolutionCombatLogic:RegisterStatuses(units,3)
local unrelated=_CombatStatusLogic:State(a).owned
_UniqueSkillEvolutionCombatLogic:RefreshDebuffs(b,units,4)
expect("TARGET_REFRESH_SCOPE",_CombatStatusLogic:State(a).owned==unrelated,true)
expect("TARGET_REFRESH_SEMANTICS",_CombatStatusLogic:CountDebuffKinds(b,4)==3,3)
expect("REGISTERED_UNIQUE_HOOKS",_UniqueSkillActionEffectLogic:GetCastHandlers().venom~=nil
 and _UniqueSkillActionEffectLogic:GetBasicHandlers().flurry~=nil
 and _UniqueSkillTimelineEffectLogic:GetScheduleHandlers().vitality~=nil,true)
log(prefix.."DONE checks="..tostring(checks).." failed="..tostring(failed))
