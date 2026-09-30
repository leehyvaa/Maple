-- Pure detached data only: no account mutation, payment request or storage write.
local owner = nil
for _, user in ipairs(_UserService.UserEntities.Values) do owner = user break end
assert(owner ~= nil, "loaded player required")
local roster = owner:GetComponent("script.CharacterDataComponent"):GetData()
assert(roster ~= nil and roster.characters[1] ~= nil, "loaded roster required")
local character = _HttpService:JSONDecode(_HttpService:JSONEncode(roster.characters[1]))
character.promotion = 4
character.runLockId = ""
character.skillSlots = { slot1="", slot2="", slot3="", slot4="", slot5="" }
character.skillSlotMetadata = { schemaVersion=1 }
local choices = {}
for _, id in ipairs(_MonsterSkillCatalogLogic:GetAcquisitionIds()) do
    local rule = _MonsterSkillCatalogLogic:Get(id)
    if rule.grade == "COMMON" and _SkillLoadoutPolicyLogic:CanPlaceSkill(character,id,"slot1",nil).ok then
        table.insert(choices,id)
        if #choices == 2 then break end
    end
end
assert(#choices == 2, "two eligible common skills required")
local old, new = choices[1], choices[2]
character.skillSlots.slot1 = old
character.skillSlotMetadata.slot1 = {skillId=old,masteryLevel=7,masteryExp=90,source="GENERAL"}
local record = character.skillSlotMetadata.slot1
character.pendingLevelUps = {count=1,offersById={same={state="SKILL_CHOICE",result={generalSkillId=old}}}}
local same = _GrowthChoiceLogic:ResolveSkillChoice(character,"same",old,"slot1",false)
assert(same.ok and same.masteryPreserved and same.masteryRefundStones==0, "same refund")
assert(character.skillSlotMetadata.slot1 == record and record.masteryLevel==7 and record.masteryExp==90,"same mastery")
assert(_GrowthChoiceLogic:ResolveSkillChoice(character,"same",old,"slot1",false).duplicate,"same retry")
character.pendingLevelUps = {count=1,offersById={change={state="SKILL_CHOICE",result={generalSkillId=new}}}}
local changed = _GrowthChoiceLogic:ResolveSkillChoice(character,"change",new,"slot1",false)
assert(changed.ok and not changed.masteryPreserved and changed.masteryRefundStones==10,"change refund")
assert(character.skillSlotMetadata.slot1.masteryLevel==1 and character.skillSlotMetadata.slot1.masteryExp==0,"change reset")
local rules = _SkillProjectionDomainLogic:BuildClientRuleSnapshot()
assert(_SkillProjectionDomainLogic:PreviewMasteryRefundStones(rules,7,90)==10,"preview")
local response = _SkillProjectionDomainLogic:AttachMasteryRefundResult('{"inventory":{"stackables":{"mastery_stone":10}}}',changed)
assert(_HttpService:JSONDecode(response).masteryRefund.stones==10,"feedback")
log("MASTERY_REFUND_SERVER_PASS same=7/90 refundSame=0 refundChange=10 new=1/0 response=10 detached=true")
