-- Real growth/catalog methods on detached characters and read-only booster ports.
local owner=nil
for _,user in ipairs(_UserService.UserEntities.Values) do owner=user break end
assert(owner~=nil,"loaded owner required")
local source=owner:GetComponent("script.CharacterDataComponent")
local roster=source:GetData()
assert(roster~=nil and roster.characters[1]~=nil,"loaded roster required")
local original=_HttpService:JSONEncode(roster)
local function offered(oldId,oldLevel,newId,newLevel)
 local c=_HttpService:JSONDecode(_HttpService:JSONEncode(roster.characters[1]))
 c.promotion=4
 c.skillSlots={slot1=oldId,slot2="",slot3="",slot4="",slot5=""}
 c.skillSlotMetadata={schemaVersion=1,slot1={skillId=oldId,source="INHERITED",inheritedLevel=oldLevel,masteryLevel=7,masteryExp=90}}
 _FacilityTrainingDomainLogic:NormalizeCharacter(c)
 c.pendingLevelUps={count=1,offersById={o={state="SKILL_CHOICE",result={inheritedSkillId=newId,inheritedSkillLevel=newLevel}}}}
 return c
end
local cases={{"unique_v2_vitality",4,"unique_v2_vitality_s4",4,true},
 {"unique_v2_vitality_s4",4,"unique_v2_vitality",4,true},
 {"unique_v2_vitality",2,"unique_v2_vitality",4,false},
 {"unique_v2_vitality",4,"unique_v2_vitality_s3",3,false}}
for _,case in ipairs(cases) do
 local c=offered(case[1],case[2],case[3],case[4])
 local r=_GrowthChoiceLogic:ResolveSkillChoice(c,"o",case[3],"slot1",false)
 assert(r.ok and r.masteryPreserved==case[5],"wrong stage identity")
 local meta=c.skillSlotMetadata.slot1
 if case[5] then assert(r.masteryRefundStones==0 and meta.masteryLevel==7 and meta.masteryExp==90)
 else assert(r.masteryRefundStones==10 and meta.masteryLevel==1 and meta.masteryExp==0 and meta.inheritedLevel==case[4]) end
 assert(_GrowthChoiceLogic:ResolveSkillChoice(c,"o",case[3],"slot1",false).duplicate,"offer replay changed")
end
local c=offered("unique_v2_vitality",4,"unique_v2_vitality_s4",4)
local before=_HttpService:JSONEncode(c)
local r=_GrowthChoiceLogic:ResolveSkillChoice(c,"o","unique_v2_vitality_s4","slot3",false)
assert(not r.ok and r.code=="SKILL_DUPLICATE" and _HttpService:JSONEncode(c)==before,"stage alias duplicate accepted")
c=offered("unique_v2_vitality",4,"unique_v2_vitality",2)
assert(_GrowthChoiceLogic:ResolveSkillChoice(c,"o","unique_v2_vitality","slot3",false).ok,"different stage rejected")
local resources={CreateWorkingCopy=function() return {appliedOps={schemaVersion=1}} end,
 GetData=function() return {wallet={inheritance_booster=1}} end}
for _,level in ipairs({2,4}) do
 c=offered("unique_v2_vitality",level,"unique_v2_vitality",4)
 c.instructorId="i" c.pendingLevelUps.offersById.o.state="PENDING"
 assert(_GrowthLogic:HasInheritedSkill(c,"unique_v2_vitality",4)==(level==4),"teacher predicate collapsed stages")
 local gate=_GrowthApplicationLogic:ResolveLevelUpMode_ValidateBooster({},c,"o","stage-review",
  {instructors={i={inheritedSkillId="unique_v2_vitality",inheritedSkillLevel=4}}},{resources=resources})
 assert(gate.ok==(level==2),"booster checked wrong inherited stage")
end
c=offered("unique_v2_frost",4,"unique_v2_frost",4)
c.skillSlots.slot2="unique_v2_frost_s2"
c.skillSlotMetadata.slot2={source="INHERITED",inheritedLevel=2}
r=_SkillLoadoutPolicyLogic:ValidateLoadout(c,{})
assert(r.ok and r.active==1,"valid inherited loadout rejected: "..tostring(r.code))
c.skillSlots.slot3="unique_v2_frost_s4" c.skillSlotMetadata.slot3={source="INHERITED",inheritedLevel=4}
r=_SkillLoadoutPolicyLogic:ValidateLoadout(c,{})
assert(not r.ok and r.code=="SKILL_DUPLICATE","same stage duplicate accepted")
c.skillSlots.slot3="" c.skillSlots.slot2="unique_v2_frost"
assert(_SkillLoadoutPolicyLogic:ValidateLoadout(c,{}).ok,"distinct inherited stages rejected")
c.skillSlotMetadata.slot2.inheritedLevel=4
r=_SkillLoadoutPolicyLogic:ValidateLoadout(c,{})
assert(not r.ok and r.code=="ACTIVE_SLOT_RESTRICTED" and r.slot=="slot2","passive slot accepted active")
c.skillSlots.slot2="" c.skillSlots.slot5="unique_v2_frost_s2"
c.skillSlotMetadata.slot5={source="INHERITED",inheritedLevel=2} c.promotion=0
r=_SkillLoadoutPolicyLogic:ValidateLoadout(c,{})
assert(not r.ok and r.code=="SKILL_SLOT_LOCKED" and r.slot=="slot5","locked inherited slot accepted")
assert(_HttpService:JSONEncode(source:GetData())==original,"live roster was changed")
log("INHERITED_STAGE_IDENTITY_SERVER_PASS replacements=4 duplicateRejected=true distinctStageAccepted=true teacherPredicate=true boosterEligibility=true loadoutValidation=true detached=true noAccountMutation=true")
