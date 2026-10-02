-- Native application and inventory method bodies, with detached data/storage ports only.
-- No player's payload, save flags or storage are modified, even if execution is interrupted.
local source=nil
for _,user in ipairs(_UserService.UserEntities.Values) do
    source=user:GetComponent("script.PlayerInventoryComponent") break
end
assert(source~=nil,"loaded inventory method source required")
local action="receipt-review"
local spends={{slot="slot1",count=2,expectedSkillId="frozen-skill",expectedCharacterVersion=1}}
local fingerprint=source:MasterySpendFingerprint("mastery_stone",{characterId="member"},spends,3)
local payload=_HttpService:JSONEncode({dataVersion=7,appliedOps={schemaVersion=1,[action]=true},
    stackables={schemaVersion=1,mastery_stone=4},itemUseBindings={schemaVersion=1,
        [action]={itemId="mastery_stone",fingerprint=fingerprint}}})
local inventory={PayloadJson=payload,MasterySpendFingerprint=source.MasterySpendFingerprint,
    UseMasteryItem=source.UseMasteryItem,
    CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end,
    GetData=function(self) return _HttpService:JSONDecode(self.PayloadJson) end,
    RestorePayload=function() error("receipt replay attempted inventory mutation") end}
local rosterReads=0
local characters={PayloadJson="",
    CreateWorkingCopy=function(self) rosterReads=rosterReads+1 return _HttpService:JSONDecode(self.PayloadJson) end,
    ReplaceData=function() error("receipt replay attempted roster mutation") end}
local manager={BuildClientSnapshotJson=function() return '{"schemaVersion":1}' end}
local owner={GetComponent=function(_,name)
    if name=="script.PlayerInventoryComponent" then return inventory end
    if name=="script.CharacterDataComponent" then return characters end
    if name=="script.PlayerDBManagerComponent" then return manager end
    error("receipt replay requested unexpected component")
end}
local states={
    '{"dataVersion":11,"characters":[{"characterId":"member","runLockId":"later-run"}]}',
    '{"dataVersion":12,"characters":[{"characterId":"member","retired":true}]}',
    '{"dataVersion":13,"characters":[]}'
}
local count=0
for _,state in ipairs(states) do
    characters.PayloadJson=state
    for _,legacy in ipairs({false,true}) do
        local result=nil
        if legacy then
            result=_SkillEquipmentApplicationLogic:UseMasteryStones(owner,"member",spends,3,action)
        else
            result=_SkillEquipmentApplicationLogic:UseMasteryItem(owner,"member","mastery_stone",spends,3,action)
        end
        assert(result.ok,"completed receipt rejected: "..tostring(result.code))
        assert(inventory.PayloadJson==payload and characters.PayloadJson==state,"detached data changed")
        count=count+1
    end
end
local conflict=_SkillEquipmentApplicationLogic:UseMasteryItem(owner,"member","different-item",spends,3,action)
assert(not conflict.ok and conflict.code=="REQUEST_CONFLICT","changed receipt arguments accepted")
assert(rosterReads==0,"completed receipt consulted current roster")
local fresh=_SkillEquipmentApplicationLogic:UseMasteryItem(owner,"member","mastery_stone",spends,7,"new-request")
assert(not fresh.ok and fresh.code=="CHARACTER_NOT_FOUND","new usage bypassed member validation")
assert(inventory.PayloadJson==payload,"inventory changed after rejected new usage")
log("MASTERY_RECEIPT_REPLAY_PASS cases="..tostring(count).." changedArgumentsRejected=true newUsageGuarded=true noDebit=true detached=true noAccountMutation=true")
