-- Run in Maker server_main. Uses only isolated combat tables and live catalogs; no player/save/UI mutation.
local prefix="DE-SKILL-CONTRACT "
local function check(value,label)
    assert(value,prefix.."FAIL "..label)
    log(prefix.."PASS "..label)
end
local function actor(id,team,cell)
    local pt=_PlacementCombatGridLogic:Cell(cell)
    local unit={id=id,team=team,alive=true,hp=1000,maxHp=1000,attack=100,magic=100,
        physicalReductionBp=0,magicReductionBp=0,positionMilli=math.floor(pt.x*10),
        cell=cell,gridQ=pt.q,gridR=pt.r,rangeCells=3,rangeMilli=3000,bodyWidthMilli=10,
        stableIndex=1,statuses={},shieldStacks={},modifiers={},stats={},threat=0,criticalBp=0,
        basicSkill={id="BASIC"},resolvingSkill={id="BASIC"},hitIFrameTicks=0,cooldownUntil={},
        skills={},mp=0,maxMp=3,naturalManaLastTick=0,state="IDLE",nextActionTick=0}
    _MonsterSkillV2CombatLogic:Initialize(unit)
    return unit
end
local a,b=actor("CONTRACT_A","PARTY",19),actor("CONTRACT_B","MONSTER",20)
local units,cues,rng={a,b},{},{state=1,drawIndex=0}
local function cast(id,tick)
    local skill=_CombatSkillCatalogLogic:GetHeadlessSkill("skill_monster_"..id)
    assert(skill,prefix..id)
    a.resolvingSkill=skill
    _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=skill.targetRule=="SELF" and a or b,
        effect=skill.effect,units=units,cues=cues,tick=tick,rng=rng})
    return skill
end
local passive=_MonsterSkillCatalogLogic:Get("skill_monster_invader_g4_scout")
_CombatSkillCatalogLogic:ApplyPassiveEffect(a,passive.effects[1])
_MonsterSkillV2CombatLogic:Initialize(a)
_MonsterSkillV2CombatLogic:Tick(units,{},cues,0,rng)
a.hp=500
local ctx={source=b,units=units,cues=cues,tick=1,rng=rng,id="DOT",rule={damageType="TRUE"},root="DOT"}
_CombatSkillPrimitiveLogic:Damage(ctx,a,0,{flatDamage=50,v2Dot=true,evolutionReflection=true})
check(a.hp==465,"DOT_DEFENSE hp="..tostring(a.hp))
a.hp=500
a.statuses.POISON={id="POISON",amount=50,tickInterval=10,nextTick=11,expireTick=100,sourceId=b.id}
_HeadlessCombatEffectLogic:TickStatuses(units,cues,11,{})
check(a.hp==465,"LEGACY_DOT_DEFENSE hp="..tostring(a.hp))
a.statuses={};a.monsterPassives={};a.hp=1000
cast("boss_dimensional_lava",20)
local outsider=actor("CONTRACT_C","PARTY",19);table.insert(units,outsider)
ctx.source=outsider;ctx.tick=21
local hp=b.hp;_CombatSkillPrimitiveLogic:Damage(ctx,b,0,{flatDamage=50,v2Dot=true})
check(b.hp==hp,"ISOLATION_DERIVED")
a.v2Isolation=nil;b.v2Isolation=nil
a.v2Jobs={};b.v2Jobs={};b.v2Marks={}
local movement=_CombatSkillCatalogLogic:GetHeadlessSkill("skill_monster_mon_orange_mushroom")
local channel=_CombatSkillCatalogLogic:GetHeadlessSkill("skill_monster_mon_martian")
check(not _UniqueSkillEvolutionCombatLogic:ReplayAllowed(movement.effect) and not _UniqueSkillEvolutionCombatLogic:ReplayAllowed(channel.effect),"REPLAY_FILTER")
cast("invader_g2_scout",30)
_HeadlessCombatEffectLogic:ApplyDispelKindEffect(a,b,{rateBp=10000},cues,31,10000,rng)
hp=b.hp;_MonsterSkillV2CombatLogic:Tick(units,{},cues,50,rng)
check(b.v2Marks["skill_monster_invader_g2_scout:DOT"]==nil and b.hp==hp,"CLEANSE_DOT")
b.statuses.TEMP_DAMAGE_DONE={id="TEMP_DAMAGE_DONE",sourceId="ALLY",valueBp=1000,expireTick=100}
check(_MonsterSkillV2EffectLogic:CountDebuffKinds(b,units,51)==0,"BENEFICIAL_EXCLUDED")
b.statuses={}
cast("boss_hidden_snow_witch__frost_shard",60)
local slow=b.uniqueTimedBonuses["skill_monster_boss_hidden_snow_witch__frost_shard:v2MoveSpeedBp:"]
local expiry=slow.expireTick
ctx.source=a;ctx.tick=61
_MonsterSkillV2EffectLogic:Apply(ctx,b,{op="EXTEND_DEBUFF",seconds=.5,capBp=12000})
check(slow.expireTick>expiry and slow.expireTick<=slow.startedTick+(slow.originalExpireTick-slow.startedTick)*1.2,"SLOW_EXTENSION")
local slime=_MonsterSkillCatalogLogic:Get("skill_monster_mon_slime")
local scaled=_SkillMasteryScalingLogic:ScaleMonsterPassive(slime.effects[1],2)
check(scaled.parameters.v2.rateBp>slime.effects[1].parameters.v2.rateBp,"PASSIVE_MASTERY")
a.ownerPartyId="CONTRACT_P1";a.partyId="CONTRACT_P1";a.bossCombatMode="SHARED_BOSS"
outsider.ownerPartyId="CONTRACT_P2";outsider.partyId="CONTRACT_P2";outsider.bossCombatMode="SHARED_BOSS"
b.boss=true;b.bossCombatMode="SHARED_BOSS";b.targetPartyId="CONTRACT_P1";b.committedAttackPartyId="CONTRACT_P1"
cast("mon_blood_harp",70)
check((outsider.naturalManaRateBp or 0)==0,"PARTY_BUFF_BOUNDARY")
ctx.source=b;ctx.tick=71
hp=outsider.hp;_CombatSkillPrimitiveLogic:Damage(ctx,outsider,0,{flatDamage=50})
check(outsider.hp==hp,"PARTY_DAMAGE_BOUNDARY")
local venom=_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_venom",3)
check(string.find(venom.descriptionTemplate,"주는 피해량",1,true)~=nil,"VENOM_DESCRIPTION")
local dark=_MonsterSkillCatalogLogic:Get("skill_monster_mon_dark_drake")
check(string.find(dark.description,"1칸 넉백",1,true)~=nil,"PUSH_DESCRIPTION")
-- Isolated volley: exercise native reflect and the surviving impact without replacing the collider service.
a.bossCombatMode=nil;b.bossCombatMode=nil;b.boss=false;a.hp=1000;b.hp=1000
cast("mon_forest_jr_balrog_elite",80)
b.resolvingSkill=_CombatSkillCatalogLogic:GetHeadlessSkill("skill_monster_mon_ruins_samiho_elite")
local projectile={impact=b.resolvingSkill.effect}
local reflected=_MonsterSkillV2PassiveLogic:ReflectProjectile(b,a,projectile,units,cues,81,rng)
local impact=_MasterDataValueLogic:CopyValue(projectile.impact)
impact.v2ProjectileImpact=true;impact.v2ReflectedHits=1
_HeadlessCombatEffectLogic:ApplyEffect({source=b,target=a,effect=impact,units=units,cues=cues,tick=81,rng=rng})
check(reflected and b.hp>=993 and b.hp<=997 and a.hp>=940 and a.hp<=960 and a.statuses.STUN==nil,
    "VOLLEY_REFLECTION attackerHp="..tostring(b.hp).." defenderHp="..tostring(a.hp))
log(prefix.."DONE")
