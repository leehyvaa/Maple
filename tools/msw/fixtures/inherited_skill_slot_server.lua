-- Real catalogs and growth selection on detached roster copies; no account mutation or storage writes.
local owner=nil
for _,user in ipairs(_UserService.UserEntities.Values) do owner=user break end
assert(owner~=nil,"loaded owner required")
local roster=owner:GetComponent("script.CharacterDataComponent"):GetData()
assert(roster~=nil and roster.characters[1]~=nil,"loaded roster required")
local function offered(id,level)
    local c=_HttpService:JSONDecode(_HttpService:JSONEncode(roster.characters[1]))
    c.promotion=4
    c.skillSlots={slot1="",slot2="",slot3="",slot4="",slot5=""}
    c.skillSlotMetadata={schemaVersion=1}
    _FacilityTrainingDomainLogic:NormalizeCharacter(c)
    c.pendingLevelUps={count=1,offersById={o={state="SKILL_CHOICE",result={
        inheritedSkillId=id,inheritedSkillLevel=level,inheritedOriginInstructorId="slot-review"}}}}
    return c
end
for _,slot in ipairs({"slot2","slot4"}) do
    local c=offered("unique_v2_frost_s4",4)
    c.skillSlots[slot]="unique_v2_flurry_s1"
    c.skillSlotMetadata[slot]={skillId=c.skillSlots[slot],source="INHERITED",inheritedLevel=1,masteryLevel=7,masteryExp=90}
    _FacilityTrainingDomainLogic:NormalizeCharacter(c)
    local before=_HttpService:JSONEncode(c)
    local r=_GrowthChoiceLogic:ResolveSkillChoice(c,"o","unique_v2_frost_s4",slot,false)
    assert(not r.ok and r.code=="ACTIVE_SLOT_RESTRICTED","mixed unique accepted in "..slot)
    assert(_HttpService:JSONEncode(c)==before,"rejection changed mastery or offer")
    c=offered("unique_v2_frost_s1",1)
    assert(_GrowthChoiceLogic:ResolveSkillChoice(c,"o","unique_v2_frost_s1",slot,false).ok)
end
for _,slot in ipairs({"slot1","slot3","slot5"}) do
    local c=offered("unique_v2_frost_s4",4)
    assert(_GrowthChoiceLogic:ResolveSkillChoice(c,"o","unique_v2_frost_s4",slot,false).ok)
end
local c=offered("unique_v2_gravity_s2",2)
for slot,id in pairs({slot2="unique_v2_frost",slot3="unique_v2_shadow_s4",slot5="unique_v2_gravity_s4"}) do
    c.skillSlots[slot]=id
    c.skillSlotMetadata[slot]={skillId=id,source="INHERITED",inheritedLevel=4,masteryLevel=1,masteryExp=0}
end
assert(_SkillLoadoutPolicyLogic:CountEquippedKind(c,"ACTIVE","")==3,"legacy stage count mismatch")
local r=_GrowthChoiceLogic:ResolveSkillChoice(c,"o","unique_v2_gravity_s2","slot1",false)
assert(not r.ok and r.code=="ACTIVE_SKILL_LIMIT","active cap bypassed")
assert(_GrowthChoiceLogic:ResolveSkillChoice(c,"o","unique_v2_gravity_s2","slot3",false).ok,"outgoing active counted twice")
log("INHERITED_SKILL_SLOT_PASS passiveOnlyRejected=2 passiveAccepted=2 activeAccepted=3 legacyLevelCounted=true noAccountMutation=true detached=true")
