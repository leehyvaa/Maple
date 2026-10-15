-- Origin tags and common offense capture. Uses isolated battle actors only.
local prefix="DE-SKILL-ORIGIN "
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
local a,b=actor("ORIGIN_A","PARTY",19),actor("ORIGIN_B","MONSTER",20)
local logic,calc=_UniqueSkillEvolutionCombatLogic,_CombatDamageCalculationLogic
a.evolutions={};logic:AddState(a,_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_resonance",3));a.evolution=a.evolutions[1]
expect("REAL_TAG_CASE",_SkillDefinitionCatalogLogic:HasNormalizedTag({tags={"AMBUSH","Lucky"}},"ambush") and _SkillDefinitionCatalogLogic:HasNormalizedTag({tags={"Lucky"}},"LUCKY"),true)
expect("REAL_TAG_EMPTY",not _SkillDefinitionCatalogLogic:HasNormalizedTag({tags={}},"ambush") and not _SkillDefinitionCatalogLogic:HasNormalizedTag(nil,"ambush"),true)
local original={id="ORIGIN",tags={"AMBUSH"},skillType="ACTIVE",effect={kind="DAMAGE"}}
local metadata=calc:CaptureSkillMetadata(original);original.tags[1]="lucky"
expect("METADATA_DEEP_COPY",metadata.id=="ORIGIN" and metadata.tags[1]=="AMBUSH" and metadata.effect==nil,metadata.tags[1])
expect("STAGE_ID",calc:CaptureSkillMetadata({id="FAMILY",stageSkillId="STAGE"}).id=="STAGE","STAGE")
a.stats={str=11};a.modifiers={ambushDamageBp=1000,luckySkillEffectBp=3000}
local snapshot=calc:CaptureOffense(a);a.stats.str=99;a.modifiers.ambushDamageBp=5000
local input=calc:BuildOffenseInput(a,snapshot)
expect("CAPTURE_DEEP_VALUES",snapshot.stats.str==11 and snapshot.modifiers.ambushDamageBp==1000,snapshot.stats.str)
expect("CAPTURE_APPLY_IDENTITY",input.stats==snapshot.stats and input.id==a.id and input.hp==a.hp,input.id)
expect("CAPTURE_DEFAULTS",snapshot.evolutionWeakenBp==0 and snapshot.v2SkillDamageBp==0,snapshot.v2SkillDamageBp)
a.modifiers={ambushDamageBp=1000,luckySkillEffectBp=3000};original.tags={"AMBUSH"}
logic:BeginAction(a,original,1)
expect("ACTION_TAG",original.evolutionActions[a.evolution.rule.stageSkillId].tags[1]=="AMBUSH",true)
a.resolvingSkill=original
local ctx=logic:Context(a,{a,b},{},1,{state=123,drawIndex=0})
logic:Schedule(ctx,b,.1,10000,"PHYSICAL","","ECHO")
local event=a.evolution.events[1];original.tags[1]="lucky";a.resolvingSkill={id="NEXT",tags={"lucky"}}
ctx=logic:Context(a,{a,b},{},event.tick,ctx.rng);ctx.reflection=true
local before=b.hp;logic:TickSchedules(ctx)
expect("SCHEDULE_ORIGIN_TAG",event.skill.id=="ORIGIN" and event.skill.tags[1]=="AMBUSH",event.skill.tags[1])
expect("SCHEDULE_ORIGIN_DAMAGE",before-b.hp==110,before-b.hp)
expect("SCHEDULE_LIVE_CREDIT",a.resolvingSkill.id=="NEXT" and a.damageDealt==110,a.damageDealt)
a.resolvingSkill={id="PLAIN",tags={}}
ctx=logic:Context(a,{a,b},{},event.tick+1,ctx.rng);logic:Schedule(ctx,b,.1,10000,"PHYSICAL","","ECHO")
event=a.evolution.events[1];a.resolvingSkill={id="NEXT_AMBUSH",tags={"AMBUSH"}}
ctx=logic:Context(a,{a,b},{},event.tick,ctx.rng);ctx.reflection=true
before=b.hp;logic:TickSchedules(ctx)
expect("UNTAGGED_ORIGIN_DAMAGE",before-b.hp==100,before-b.hp)
local c=actor("ORIGIN_C","MONSTER",21)
local burner=actor("BURN_A","PARTY",19)
burner.evolutions={};logic:AddState(burner,_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_ignition",3));burner.evolution=burner.evolutions[1]
burner.resolvingSkill={id="LUCKY_BURN",tags={"LUCKY"}}
local burnCtx=logic:Context(burner,{burner,b,c},{},1,{state=456,drawIndex=0})
logic:AddDot(burnCtx,b,1);b.hp=0;b.alive=false;burner.resolvingSkill={id="KILL",tags={"AMBUSH"}}
burnCtx=logic:Context(burner,{burner,b,c},{},2,burnCtx.rng);logic:SpreadFire(burnCtx,b)
local spread=burner.evolution.owned[c.id]
expect("DIRECT_KILL_SPREAD_TAG",spread~=nil and spread.skill.id=="LUCKY_BURN" and spread.skill.tags[1]=="LUCKY",spread~=nil)
local ds=_DataService:GetTable("PersonalityData")
local keenFound=false
for row=1,ds:GetRowCount() do
 if ds:GetCell(row,"personalityTag")=="KEEN" then
  keenFound=true
  local mods=_HttpService:JSONDecode(ds:GetCell(row,"modifiersJson"))
  a.modifiers=mods
  local effect=calc:ResolveDamageEffect(a,{kind="DAMAGE",damageType="PHYSICAL",coefficientBp=10000})
  expect("KEEN_REAL_DATA_TAG",effect.coefficientBp==10000+mods.ambushDamageBp,effect.coefficientBp)
  break
 end
end
expect("KEEN_DATA_FOUND",keenFound,keenFound)
log(prefix.."DONE checks="..checks.." failed="..failed)
