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
assert(_SkillRulePresentationLogic:PreviewMasteryRefundStones(rules,7,90)==10,"preview")
local response = _SkillProjectionDomainLogic:AttachMasteryRefundResult('{"inventory":{"stackables":{"mastery_stone":10}}}',changed)
assert(_HttpService:JSONDecode(response).masteryRefund.stones==10,"feedback")
log("MASTERY_REFUND_SERVER_PASS same=7/90 refundSame=0 refundChange=10 new=1/0 response=10 detached=true")

-- Reject a stale roster version through the actual application boundary without writing account data.
local inventory=owner:GetComponent("script.PlayerInventoryComponent"):GetData()
local beforeRoster=_HttpService:JSONEncode(owner:GetComponent("script.CharacterDataComponent"):GetData())
local beforeInventory=_HttpService:JSONEncode(inventory)
local stale=_SkillEquipmentApplicationLogic:UseSkillStone(owner,roster.characters[1].characterId,
    new,"slot5",inventory.dataVersion,roster.dataVersion-1,"refund-review-stale-".._UtilLogic:NewGuid())
assert(not stale.ok and stale.code=="VERSION_CONFLICT","stale roster must reject before book use")
assert(beforeRoster==_HttpService:JSONEncode(owner:GetComponent("script.CharacterDataComponent"):GetData()),"roster unchanged")
assert(beforeInventory==_HttpService:JSONEncode(owner:GetComponent("script.PlayerInventoryComponent"):GetData()),"inventory unchanged")
log("MASTERY_REFUND_STALE_BOOK_PASS rosterVersionChecked=true inventoryUnchanged=true noMutation=true")

-- Legacy inherited IDs are the same skill, so the metadata identity and its mastery survive.
character.skillSlots={slot1="SK_UNIQUE_01",slot2="",slot3="",slot4="",slot5=""}
character.skillSlotMetadata={schemaVersion=1,slot1={skillId="SK_UNIQUE_01",masteryLevel=7,masteryExp=90,source="INHERITED",inheritedLevel=3}}
character.pendingLevelUps={count=1,offersById={alias={state="SKILL_CHOICE",result={inheritedSkillId="unique_guard_stance"}}}}
local sameUnique=_GrowthChoiceLogic:ResolveSkillChoice(character,"alias","unique_guard_stance","slot1",false)
assert(sameUnique.ok and sameUnique.masteryPreserved and sameUnique.masteryRefundStones==0,"unique alias same-skill")
assert(character.skillSlotMetadata.slot1.masteryLevel==7 and character.skillSlotMetadata.slot1.masteryExp==90,"unique alias mastery")
assert(_GrowthChoiceLogic:ResolveSkillChoice(character,"alias","unique_guard_stance","slot1",false).duplicate,"unique alias retry")
log("MASTERY_REFUND_UNIQUE_ALIAS_PASS mastery=7/90 refund=0 offerConsumed=true detached=true")

-- Malformed rows are rejected by the real inventory method before any payload write.
local inventoryComponent=owner:GetComponent("script.PlayerInventoryComponent")
local beforePayload=inventoryComponent.PayloadJson
local manager=owner:GetComponent("script.PlayerDBManagerComponent")
local beforeReady,beforeUnsafe=manager.RequestReady,manager.UnsafeSession
local goodRow={slot="slot1",count=1,expectedSkillId=character.skillSlots.slot1,expectedCharacterVersion=roster.dataVersion}
local checked=0
for _,spends in ipairs({{true},{false},{2},{"invalid"},{goodRow,false}}) do
    assert(_RequestPayloadCodecLogic:IsRequestEnvelope({spends}),"wire envelope admits malformed row")
    local result=inventoryComponent:UseMasteryItem(character,"mastery_stone",spends,inventory.dataVersion,
        "mastery-invalid-review-".._UtilLogic:NewGuid(),roster.dataVersion)
    assert(not result.ok and result.code=="MASTERY_SPEND_INVALID" and not result.mutated,"malformed row rejected")
    assert(inventoryComponent.PayloadJson==beforePayload,"malformed row changed inventory")
    assert(beforeRoster==_HttpService:JSONEncode(owner:GetComponent("script.CharacterDataComponent"):GetData()),"malformed row changed roster")
    assert(manager.RequestReady==beforeReady and manager.UnsafeSession==beforeUnsafe,"save readiness changed")
    checked=checked+1
end
log("MASTERY_REFUND_INVALID_ROWS_PASS cases="..tostring(checked).." inventoryUnchanged=true rosterUnchanged=true readinessUnchanged=true noMutation=true")
