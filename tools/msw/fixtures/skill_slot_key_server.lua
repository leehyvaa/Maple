-- Actual slot policy and book application on detached tables; no account payload or storage writes.
local owner=nil
for _,user in ipairs(_UserService.UserEntities.Values) do owner=user break end
assert(owner~=nil,"loaded owner required")
local roster=owner:GetComponent("script.CharacterDataComponent"):GetData()
assert(roster~=nil and roster.characters[1]~=nil,"loaded roster required")
local function character()
    local c=_HttpService:JSONDecode(_HttpService:JSONEncode(roster.characters[1]))
    c.promotion=4
    c.skillSlots={slot1="",slot2="",slot3="",slot4="",slot5=""}
    c.skillSlotMetadata={schemaVersion=1}
    return c
end
local selected=""
for _,id in ipairs(_MonsterSkillCatalogLogic:GetAcquisitionIds()) do
    local rule=_SkillDefinitionCatalogLogic:GetSkill(id)
    if rule~=nil and rule.kind=="PASSIVE" and _SkillLoadoutPolicyLogic:PlacementGrade(rule)~="ULTIMATE"
        and _SkillLoadoutPolicyLogic:CanPlaceSkill(character(),id,"slot1",nil).ok then
        selected=_SkillDefinitionCatalogLogic:CanonicalSkillId(id) break
    end
end
assert(selected~="","eligible passive skill required")
local rejected=0
local function check(slot,valid)
    local c=character()
    local d={dataVersion=3,stackables={schemaVersion=1,["skill_stone."..selected]=1},appliedOps={schemaVersion=1}}
    local beforeC,beforeD=_HttpService:JSONEncode(c),_HttpService:JSONEncode(d)
    local result=_PlayerInventorySupportLogic:BuildApplySkillStone(d,c,selected,slot,3,"slot-key-review",nil)
    if valid then
        assert(result.ok and c.skillSlots[slot]==selected and d.stackables["skill_stone."..selected]==0,"valid canonical slot rejected")
    else
        assert(not result.ok and result.code=="SKILL_SLOT_INVALID","accepted malformed slot "..slot)
        assert(_HttpService:JSONEncode(c)==beforeC and _HttpService:JSONEncode(d)==beforeD,"invalid slot changed detached data")
        rejected=rejected+1
    end
end
for _,slot in ipairs({"slot01","slot1.0","slot1e0","slot+1","slot 1","slot1 ","slot1.5","slot5e0", "slot6", "slot"..string.rep("9",400)}) do check(slot,false) end
for index=1,5 do check("slot"..tostring(index),true) end
log("SKILL_SLOT_KEY_PASS invalidRejected="..tostring(rejected).." canonicalAccepted=5 noBookLost=true detached=true noAccountMutation=true")
