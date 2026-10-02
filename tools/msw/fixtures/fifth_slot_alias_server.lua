-- Authored component methods on detached roster ports; no player payload or storage writes.
local owner=nil
for _,user in ipairs(_UserService.UserEntities.Values) do owner=user break end
assert(owner~=nil,"loaded owner required")
local source=owner:GetComponent("script.CharacterDataComponent")
local original=source:GetData()
local originalJson=_HttpService:JSONEncode(original)
local detached=_HttpService:JSONDecode([=[{"dataVersion":11,"characters":[{"characterId":"dedicated-alias-review","uniqueSkillId":"unique_v2_vitality","uniqueSkillLevel":5,"promotion":4,"equippedUniqueSkillId":"unique_v2_vitality_s1","runLockId":"","retired":false,"equipmentVersion":0,"skillSlots":{"slot1":"","slot2":"","slot3":"","slot4":"","slot5":"unique_v2_vitality"},"skillSlotMetadata":{"schemaVersion":1,"slot5":{"skillId":"unique_v2_vitality","source":"INHERITED","inheritedLevel":4,"masteryLevel":7,"masteryExp":90}}}]}]=])
local dataJson=_HttpService:JSONEncode(detached)
local writes=0
local port={EquipUniqueSkill=source.EquipUniqueSkill,EquipFifthSlotUniqueSkill=source.EquipFifthSlotUniqueSkill,
 CreateWorkingCopy=function() return _HttpService:JSONDecode(dataJson) end,
 RestorePayload=function(_,raw) dataJson=raw writes=writes+1 end}
local before=dataJson
local r=port:EquipUniqueSkill("dedicated-alias-review","unique_v2_vitality_s4",11,"alias-duplicate",false)
assert(not r.ok and r.code=="SKILL_DUPLICATE","legacy fifth-slot duplicate accepted")
assert(dataJson==before and writes==0,"duplicate changed detached state")
r=port:EquipUniqueSkill("dedicated-alias-review","unique_v2_vitality_s3",11,"distinct-stage",false)
assert(r.ok and r.mutated and writes==1,"distinct acquired stage rejected")
local saved=_HttpService:JSONDecode(dataJson)
local c=saved.characters[1]
assert(saved.dataVersion==12 and c.equippedUniqueSkillId=="unique_v2_vitality_s3")
assert(c.skillSlots.slot5=="unique_v2_vitality" and c.skillSlotMetadata.slot5.masteryLevel==7
 and c.skillSlotMetadata.slot5.masteryExp==90 and c.skillSlotMetadata.slot5.inheritedLevel==4,"fifth mastery changed")
r=port:EquipUniqueSkill("dedicated-alias-review","unique_v2_vitality_s3",11,"distinct-stage",false)
assert(r.ok and not r.mutated and writes==1,"receipt wrote twice")
local sameBefore=dataJson
r=port:EquipFifthSlotUniqueSkill("dedicated-alias-review","unique_v2_vitality_s4",12,"same-fifth",false)
assert(r.ok and not r.mutated and r.masteryPreserved and r.masteryRefundStones==0,"same fifth-stage reset mastery")
assert(dataJson==sameBefore and writes==1,"same fifth-stage changed source, mastery or version")
r=port:EquipFifthSlotUniqueSkill("dedicated-alias-review","unique_v2_vitality_s4",12,"same-fifth-retry",false)
assert(r.ok and not r.mutated and dataJson==sameBefore and writes==1,"same fifth-stage retry changed state")
r=port:EquipFifthSlotUniqueSkill("dedicated-alias-review","unique_v2_vitality_s2",12,"different-fifth",false)
assert(r.ok and r.mutated and not r.masteryPreserved and r.masteryRefundStones==10,"different fifth-stage did not refund")
saved=_HttpService:JSONDecode(dataJson) c=saved.characters[1]
assert(saved.dataVersion==13 and writes==2 and c.skillSlots.slot5=="unique_v2_vitality_s2"
 and c.skillSlotMetadata.slot5.masteryLevel==1 and c.skillSlotMetadata.slot5.masteryExp==0
 and c.skillSlotMetadata.slot5.source=="OWNED_UNIQUE","different fifth-stage metadata incorrect")
r=port:EquipFifthSlotUniqueSkill("dedicated-alias-review","unique_v2_vitality_s2",12,"different-fifth",false)
assert(r.ok and not r.mutated and writes==2,"real fifth replacement replay wrote twice")
assert(_HttpService:JSONEncode(source:GetData())==originalJson,"live roster was changed")
log("FIFTH_SLOT_ALIAS_SERVER_PASS duplicateRejected=true distinctStageAccepted=true masteryPreserved=true receiptUnchanged=true sameFifthStagePreserved=true differentFifthStageRefund=10 detached=true noAccountMutation=true")
